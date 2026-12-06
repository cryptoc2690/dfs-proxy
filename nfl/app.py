"""NFL — server, builder and DK upload writer, for both DraftKings formats.

Showdown (1 CPT + 5 FLEX from one game) and Classic (the Sunday main slate,
QB/RB/RB/WR/WR/WR/TE/FLEX/DST) share this file, the simulator, the readers and
the page; the roster rules, construction and selection live in `engine.py` and
`classic.py` respectively. Which one a build is comes from the files, not from
the user: the DK entries export names its roster slots in the header, and
failing that a showdown board is one game against a main slate's twelve. Getting
that wrong is not a subtle bug — it is a six-player lineup written into nine
columns — so it is decided once, said out loud, and passed down.

Run it with no arguments and it opens the drop-your-files page, the same way
the WNBA tool does:

    python3 nfl/app.py

Or drive it from the command line for scripted runs:

    python3 nfl/app.py --proj proj.csv --field lineups.csv --dk DKEntries.csv \
        --n 150 --split 75 --out upload.csv

Only the projections file is strictly required. Without the DK entries export
there is no uploadable file — that export is the only thing carrying your Entry
IDs and DK's per-slot player IDs. Without the vendor lineup pool you lose the
opponent set and the duplication model, which is the one component that cannot
be built with no results history.

`split` runs the A/B: that many entries from our builder, the rest re-ranked out
of the vendor pool, tagged in the log. Splitting inside ONE contest is the only
design that removes slate luck from the comparison. `--split 0` is an all-vendor
set and omitting the flag is all-ours; both ends are reachable on purpose.
"""

from __future__ import annotations

import argparse
import bisect
import collections
import csv
import io
import json
import os
import random
import re
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import classic as C
import engine as E
from dk import SALARY_CAP, normalize_name
from gui import INDEX_HTML
from sources import (read_dk_entries, read_field, read_linestar,
                     read_projections, read_sharp, read_standings,
                     payout_ladder, _roster_key)

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "logs", "nfl_builds.jsonl")
PORT = int(os.environ.get("PORT", "8010"))


def _code_version():
    """The commit this build ran on, '+dirty' if the files differ from it.

    The week-4 check-in had to date every build against the commit log by hand
    to know which rules it ran under. One string per row settles that.
    """
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=here,
                             capture_output=True, text=True, timeout=5).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=here,
                               capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return (sha + ("+dirty" if dirty else "")) if sha else None


_CODE_VERSION = _code_version()


def _read(path):
    """Read a dropped file. Standings arrive zipped from DK often enough that
    unzipping by hand was a step people skipped, so a .zip with one CSV in it
    is read straight through."""
    if not path:
        return ""
    if str(path).lower().endswith(".zip"):
        import zipfile
        with zipfile.ZipFile(path) as z:
            inner = [n for n in z.namelist()
                     if n.lower().endswith(".csv") and "__MACOSX" not in n]
            if not inner:
                return ""
            with z.open(inner[0]) as fh:
                return fh.read().decode("utf-8-sig", errors="replace")
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _i(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _share(v, d):
    """A cap or share. "28" means 28%, not 2,800% — the CLI used to take it."""
    x = _f(v, d)
    return x / 100.0 if x > 1.0 else x


# One player and one percentage per line: "Frank Gore Jr. 10". The number may
# carry a % and may be separated by a comma, a colon, an equals or just spaces,
# because a list like this gets typed by hand against a clock.
_CAP_LINE = re.compile(r"^(.*?)[\s,:=]+(\d{1,3}(?:\.\d+)?)\s*%?$")


def _player_caps(text, players):
    """-> ({dk_id: share}, {dk_id: captain share}, [unmatched], [misread])

    A line starting "CPT " caps that player in the captain seat only (showdown),
    e.g. "CPT Bijan Robinson 15"; any other line caps him in every seat.

    A cap is your instruction about one player, so an unmatched name is
    reported rather than dropped: silently ignoring "Gore 10" and then building
    60 Gore lineups is the failure this control exists to prevent.
    """
    by_name = {normalize_name(p.name): p for p in players}
    caps, cpt_caps, missing, bad = {}, {}, [], []
    for raw in re.split(r"[\r\n;]+", text or ""):
        line = raw.strip()
        if not line:
            continue
        is_cpt = bool(re.match(r"(?i)cpt\b", line))
        m = _CAP_LINE.match(re.sub(r"(?i)^cpt\b[\s:]*", "", line))
        if not m:
            bad.append(line)
            continue
        name, pct = m.group(1).strip(), float(m.group(2))
        key = normalize_name(name)
        p = by_name.get(key)
        if p is None:                       # tolerate a partial or misspelt name
            hits = [v for k, v in by_name.items() if k.startswith(key)] if key else []
            p = hits[0] if len(hits) == 1 else None
        if p is None:
            missing.append(line)
            continue
        (cpt_caps if is_cpt else caps)[p.dk_id] = min(1.0, max(0.0, pct / 100.0))
    return caps, cpt_caps, missing, bad


def _pool_gaps(players, min_proj):
    """-> (off-pool players a legal classic roster needs, which seats are short)

    Classic needs a QB, two RBs, three WRs, a TE and a flex out of the sheet. A
    pool that cannot cover them is not a constraint, it is a build that returns
    nothing — and the failure is silent and slow, because the builder spends its
    whole try budget rejecting rosters it can never complete. So work out up
    front exactly how many seats the sheet cannot fill, and say which ones.

    The DST seat is not one of them: see `classic.pool_exempt`. Sheets do not
    carry defences, so counting that seat made a full sheet look one short and
    dropped the constraint on the other eight.
    """
    have, dst_ok = {}, False
    for p in players:
        if C.pool_exempt(p):
            dst_ok = dst_ok or (p.proj >= min_proj and p.salary > 0)
            continue
        if p.in_pool and p.proj >= min_proj and p.salary > 0:
            have[p.pos] = have.get(p.pos, 0) + 1
    short = [f"{need} {pos}" + ("s" if need > 1 else "")
             for pos, need in (("QB", 1), ("RB", 2), ("WR", 3), ("TE", 1))
             if have.get(pos, 0) < need]
    # The most seats a legal roster could fill from the sheet. Count the REQUIRED
    # seats one position at a time and the flex separately, because pooling them
    # lets a surplus cover a seat it is not eligible for: a sheet with no tight
    # end used to come back needing nothing, since three spare receivers pushed
    # the combined RB/WR/TE count to seven. That reported a full sheet, kept the
    # hard filter on, and the build then returned nothing with no reason given.
    # The DST comes from the slate, so it fills its seat whenever a slate has one.
    rb, wr, te = have.get("RB", 0), have.get("WR", 0), have.get("TE", 0)
    spare = max(0, rb - 2) + max(0, wr - 3) + max(0, te - 1)
    usable = (min(have.get("QB", 0), 1) + min(rb, 2) + min(wr, 3) + min(te, 1)
              + (1 if dst_ok else 0) + (1 if spare else 0))
    need_off = max(0, C.ROSTER_SIZE - usable)
    # Seats covered is not enough: a sheet of fifteen studs covers every seat
    # and still cannot make a roster under the cap. Price the cheapest legal
    # roster the sheet allows so the failure has a reason attached — with the
    # cheapest DST on the SLATE, since that seat is not the sheet's to fill.
    cheapest = 0
    if need_off == 0:
        sal = {pos: sorted(p.salary for p in players
                           if p.in_pool and p.proj >= min_proj and p.salary > 0
                           and p.pos == pos)
               for pos in ("QB", "RB", "WR", "TE")}
        dst = sorted(p.salary for p in players
                     if C.pool_exempt(p) and p.proj >= min_proj and p.salary > 0)
        base = (sal["QB"][:1] + sal["RB"][:2] + sal["WR"][:3] + sal["TE"][:1]
                + dst[:1])
        rest = sorted(sal["RB"][2:] + sal["WR"][3:] + sal["TE"][1:])
        cheapest = sum(base) + (rest[0] if rest else 0)
    return need_off, short, cheapest


def _stack_targets(raw):
    """'3:45,2:40,1:15' -> {3: 0.45, 2: 0.40, 1: 0.15}.

    Weights are normalised to sum to one, so the page can send whole percents
    and the command line can send fractions and both mean the same thing. Left
    un-normalised, "45" would ask for 45 x 150 lineups at that depth.
    """
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            try:
                out[int(k)] = float(v)
            except (TypeError, ValueError):
                return dict(C.STACK_TARGETS)
    else:
        for part in str(raw or "").replace(";", ",").split(","):
            if ":" not in part:
                continue
            d, w = part.split(":", 1)
            try:
                out[int(d.strip())] = float(w.strip())
            except ValueError:
                continue
    out = {d: w for d, w in out.items() if w > 0}
    total = sum(out.values())
    if not out or total <= 0:
        return dict(C.STACK_TARGETS)
    return {d: w / total for d, w in out.items()}


# A name has to clear both bars to be called a gap: real upside for its
# position, and ownership that lags that upside by a wide margin. Measured on a
# 204-player main slate against a 60-name sheet, these return one name. The old
# slate-wide medians returned twenty-four, of which nine were quarterbacks whose
# ceilings only looked high because they were being compared to receivers.
GAP_MIN_CEILING = 0.70     # top 30% of the position on simulated upside
GAP_MIN_LEVERAGE = 0.20    # ceiling rank must beat ownership rank by this much
GAP_MIN_POS = 5            # below this, rank against the whole board instead
GAP_SHOW = 12              # listed in full up to here, then a count
STACK_GAP_SHOW = 5         # orphaned teams listed before it becomes a count
QB_FLOOR = 0.04            # share of our arm for a pooled QB the build left at 0
GAP_TOP_OWNED = 5          # pool-gaps note: the most-owned plays off the sheet
GAP_QB_PROJ = 16.0         # ...plus any QB off the sheet projected this high
VALUE_ADD_N = 5            # cheap value plays added to a main-slate pool
VALUE_ADD_MAX_SAL = 4000
VALUE_ADD_MIN_PROJ = 4.0
TIER_BAND = 800            # tier leverage: salary band of a tier, same position
TIER_MATCH = 0.10          # ...tier-mates within this share of the chalk's projection
TIER_MIN_OWN = 1.0         # ...players under this projected ownership are not in a tier
TIER_MIN_SALARY = 5000     # ...nor players under this salary: the near-equal evidence
                           # came from the real-player tiers (streamer RB tiers
                           # start at $5,800); cheap tiers are mostly punts


def _stack_gaps(players, min_proj):
    """-> {team: (pooled pass-catchers, best QBs available)} for teams whose
    receivers are on the sheet but whose quarterback is not.

    The main-slate builder constructs every lineup AROUND a quarterback and
    stacks him with his own pass-catchers. So a receiver whose QB is not in the
    pool can only ever reach a roster as unstacked filler — he will be rare, and
    never in the correlated shape that actually wins. The sheet looks fine; the
    player is simply unbuildable in the shape he is there for.

    This is the mirror of the check that already runs on a SUGGESTED quarterback
    with no receiver on the sheet, which came from Josh Allen reaching 0 of
    4,000 candidates as the only Buffalo name on a 61-player sheet. Same failure,
    other direction, and this direction is the common one — a sharp lists the
    pass-catchers he likes far more often than he lists the quarterbacks.
    """
    pooled = [p for p in players
              if (p.in_pool or p.core) and p.proj >= min_proj and p.team]
    have_qb = {p.team for p in pooled if p.is_qb}
    orphan = {}
    for p in pooled:
        if p.pos in ("WR", "TE") and p.team not in have_qb:
            orphan.setdefault(p.team, []).append(p)
    out = {}
    for team, ps in orphan.items():
        qbs = sorted((q for q in players
                      if q.is_qb and q.team == team and q.proj >= min_proj),
                     key=lambda q: -q.proj)
        out[team] = (sorted(ps, key=lambda q: -q.proj), qbs[:2])
    return out


def _pool_gaps_note(players, mat, sims, min_proj):
    """Strong, low-owned plays the sharp's sheet does not list. -> [(Player, ceiling)]

    Advisory only: the tool never adds these, it surfaces the miss and leaves
    the call where it belongs. The list recomputes every build, so once a name
    is added to the pool it drops off on its own.

    Upside is the simulated 90th percentile — the real one out of the correlated
    sim, not a vendor Ceiling column, which is just projection plus 0.675 sigma
    and says nothing new.

    Everything else here is a correction of the first version, which showed the
    top four of a set it never revealed the size of. On a 204-player main slate
    that set held TWENTY-FOUR names: add the four it showed and the next four
    appeared, six builds in a row, with no way to tell whether you were nearly
    done or had barely started. A suggestion list you cannot finish is a
    treadmill, so this one shows all of it and is built to be exhaustible.

    Two things made that set so large:

    RANK WITHIN THE POSITION, not the slate. Compared across all positions a
    quarterback's ceiling beats nearly every receiver's — the positional median
    ceiling here was 26.2 for QBs against 17.2 for WRs — so "above median
    upside" quietly meant "is a quarterback", and nine of those twenty-four
    were. The old code capped the list at two per position, which treated the
    symptom. Ranked among quarterbacks, the same names are unremarkable.

    OWNERSHIP AS A RANK GAP, not a level. Ownership is heavily skewed: the
    positional median is 3.5% for QBs and 0.9% for RBs, because half of every
    position is a body nobody rosters. "Below median ownership" therefore
    excluded every real player and admitted the entire tail. What actually
    marks a leverage play is ownership that is LOW FOR ITS OWN UPSIDE — so the
    test is the gap between where a player ranks on ceiling and where he ranks
    on ownership within his position.
    """
    playable = [p for p in players
                if p.proj >= min_proj and p.salary > 0 and p.dk_id in mat]
    if len(playable) < 12:
        return []
    p90 = {}
    for p in playable:
        row = sorted(mat[p.dk_id])
        p90[p.dk_id] = row[min(int(sims * 0.90), sims - 1)]

    # Percentiles within the position, falling back to the whole board where a
    # position is too thin to rank against itself — a showdown board can carry
    # three quarterbacks, and a percentile over three players is noise.
    pct = {}
    for pos in {p.pos for p in playable}:
        grp = [p for p in playable if p.pos == pos]
        ref = grp if len(grp) >= GAP_MIN_POS else playable
        ups = sorted(p90[q.dk_id] for q in ref)
        owns = sorted(q.ownership for q in ref)
        for p in grp:
            pct[p.dk_id] = (
                sum(1 for x in ups if x < p90[p.dk_id]) / len(ups),
                sum(1 for x in owns if x < p.ownership) / len(owns))

    # A defence is never a gap in the sheet — the sheet is not expected to hold
    # one, so suggesting it is noise on every main slate build.
    gaps = [p for p in playable
            if not p.in_pool and not p.core and not p.is_dst
            and pct[p.dk_id][0] >= GAP_MIN_CEILING
            and pct[p.dk_id][0] - pct[p.dk_id][1] >= GAP_MIN_LEVERAGE]
    gaps.sort(key=lambda p: -(pct[p.dk_id][0] - pct[p.dk_id][1]))
    return [(p, p90[p.dk_id], pct[p.dk_id]) for p in gaps]


def _pool_gaps_owned(players, min_proj, skip=()):
    """The most-owned plays the sheet does not list, plus any QB off it
    projected 16+. -> [Player]   (main slate)

    This replaced the upside-vs-ownership leverage test on the main slate. On 7
    main contests (2026-10-12) 34 unpooled players reached the top 1% at 2x
    their ownership or more; the leverage test had flagged 0 of them. They were
    not hidden gems, they were the market's own mid-priced plays the sheet
    skipped: among unpooled players, projected ownership of 3%+ hit 13.4% of
    the time against 2.7% below it, and it separates within projection, so it
    is not the projection again. The five most-owned caught 7 of the 34 at 20%
    precision; QBs projected 16-18 that the sheet left off were one of them in
    5 of 7 contests (Young, Love, Stroud, Darnold, Dak).

    The top five went into the pool on every main-slate build (option
    ownedAdds): +$34 a slate with each build's best lineup removed (CI +7..+59),
    +4.8 cashes a contest, on 5 slates. That rule was picked on the same slates
    it was scored on, so the interval flattered it. Re-run 2026-10-26 on 7
    slates with the code as it now stands (tier leverage and the QB floor added
    since): OFF beats on by $9.4 a slate (CI +3.1..+16.2), 2.7 cashes, better on
    7 of 7. So it is OFF by default and the five are listed as advice;
    ownedAdds=on puts them back.
    """
    off = [p for p in players
           if not p.in_pool and not p.core and not p.is_dst
           and p.dk_id not in skip and p.salary > 0 and p.proj >= min_proj]
    top = sorted(off, key=lambda p: (-p.ownership, -p.proj))[:GAP_TOP_OWNED]
    qbs = sorted((p for p in off if p.is_qb and p.proj >= GAP_QB_PROJ
                  and p not in top), key=lambda p: -p.proj)
    return top + qbs


def _tier_leverage(players, chosen, n, user_caps=None):
    """Projection-matched tier leverage (main slate). -> (caps, floors, moves)

    Inside a salary tier (same position, within TIER_BAND of the tier's top
    salary, projected ownership TIER_MIN_OWN+), take the chalk member and his
    tier-mates projected within TIER_MATCH of him. If the build holds the chalk
    above his share of the group's field ownership, cap him at that share and
    give the excess to the mates the build holds under their share, in
    proportion to how far under they are. The group's total exposure does not
    change; only who carries it.

    Measured 2026-10-19 on 6 main slates (theory T18): the build sits 7-8
    points chalkier than the field inside every tier while the top 1% and top
    0.1% lean slightly away; among tier-mates projected within 10% of each
    other the chalk member did not hit more often (he hit less). Moving
    exposure across a whole salary tier lost money; this narrow version was
    neutral on 150-entry sets (-$18.7/slate, CI -48..+9) and positive on the
    20-max contests (+$39/contest, CI -10..+83; top-0.1% +0.58). On 10-18 it is
    the Bijan-vs-Walker case: 1.8x the field on one, 0.25x on the other.

    caps and floors are lineup counts out of n; moves is [(player, before,
    target)] for the note.
    """
    user_caps = user_caps or {}
    cnt = {}
    for lu in chosen:
        for i in lu.ids():
            cnt[i] = cnt.get(i, 0) + 1
    caps, floors, moves = {}, {}, []
    for pos in ("QB", "RB", "WR", "TE"):
        grp = sorted((p for p in players
                      if p.pos == pos and p.proj > 0
                      and p.salary >= TIER_MIN_SALARY
                      and p.ownership >= TIER_MIN_OWN and (p.in_pool or p.core)),
                     key=lambda p: -p.salary)
        while grp:
            top = grp[0].salary
            tier = [p for p in grp if p.salary >= top - TIER_BAND]
            grp = grp[len(tier):]
            chalk = max(tier, key=lambda p: (p.ownership, p.proj))
            mates = [p for p in tier if p is not chalk
                     and abs(p.proj - chalk.proj) <= TIER_MATCH * chalk.proj]
            if not mates:
                continue
            g = [chalk] + mates
            tot = sum(cnt.get(p.dk_id, 0) for p in g)
            own = sum(p.ownership for p in g)
            if tot == 0 or own <= 0:
                continue
            cap = int(round(chalk.ownership / own * tot))
            excess = cnt.get(chalk.dk_id, 0) - cap
            if excess <= 0:
                continue
            deficit = {p.dk_id: max(0.0, p.ownership / own * tot
                                    - cnt.get(p.dk_id, 0)) for p in mates}
            room = {p.dk_id: max(0, int(user_caps.get(p.dk_id, 1.0) * n)
                                 - cnt.get(p.dk_id, 0)) for p in mates}
            want = sum(min(deficit[i], room[i]) for i in deficit)
            if want < 1:
                continue
            give = min(excess, int(round(want)))
            share = {i: min(deficit[i], room[i]) / want * give for i in deficit}
            alloc = {i: int(v) for i, v in share.items()}
            for i in sorted(share, key=lambda i: -(share[i] - alloc[i])):
                if sum(alloc.values()) >= give:
                    break
                alloc[i] += 1
            moved = sum(alloc.values())
            if moved <= 0:
                continue
            caps[chalk.dk_id] = cnt.get(chalk.dk_id, 0) - moved
            moves.append((chalk, cnt.get(chalk.dk_id, 0), caps[chalk.dk_id]))
            for p in mates:
                if alloc.get(p.dk_id):
                    floors[p.dk_id] = cnt.get(p.dk_id, 0) + alloc[p.dk_id]
                    moves.append((p, cnt.get(p.dk_id, 0), floors[p.dk_id]))
    return caps, floors, moves


def _value_adds(players, min_proj):
    """Cheap value plays to add to a main-slate pool. -> [Player]

    Off the sheet, $4,000 or less, projected 4+, the best five by projection
    per $1,000. Measured 2026-10-12 on 7 main contests, rebuilt on real
    standings: +5.3 cashes per contest (90% CI +1.1..+9.6), better on 5 of 7,
    leave-one-slate-out chose it on 7 of 7; dollars +$15 per contest (CI
    -6.5..+36), top-1% -0.1. They land in ~20% of lineups, mostly cheap TEs.
    """
    cand = [p for p in players
            if not p.in_pool and not p.core and not p.is_dst
            and 0 < p.salary <= VALUE_ADD_MAX_SAL
            and p.proj >= max(VALUE_ADD_MIN_PROJ, min_proj)]
    cand.sort(key=lambda p: (-p.proj / p.salary, p.name))
    return cand[:VALUE_ADD_N]


def _stack_targets_valid(raw):
    if isinstance(raw, dict):
        return any(_f(v) > 0 for v in raw.values())
    return any(_f(part.split(":", 1)[1]) > 0
               for part in str(raw).replace(";", ",").split(",") if ":" in part)


def _attach_dk_ids(players, dk):
    """Swap in DK's real player IDs.

    Showdown lists every player twice under two different ids — once as CPT at
    1.5x salary, once as FLEX — so both are carried and the writer picks by
    slot. A flex id in the captain cell is a file DK will not accept.

    A record with an EMPTY flex id counts as a miss, not a hit. It used to count
    as a hit, which meant the player kept the placeholder id `read_projections`
    gave him — his own normalised name — and that name string went into the
    upload file where a number belongs.
    """
    if not dk or not dk.get("pool"):
        return 0, [], []
    hit, miss, no_cpt = 0, [], []
    for p in players:
        rec = dk["pool"].get(normalize_name(p.name))
        if rec and rec.get("dk_id"):
            p.dk_id = rec["dk_id"]
            p.cpt_dk_id = rec["cpt_dk_id"]
            if not p.cpt_dk_id:
                no_cpt.append(p.name)
            hit += 1
        else:
            # Listed regardless of projection. A player projected 0 today can
            # still be carried into a lineup by the vendor arm, which resolves
            # its rosters by name.
            miss.append(p.name)
    return hit, miss, no_cpt


def _exposure(chosen, fmt, players=(), field_cpt=None):
    """Who and what you actually ended up on. -> {"players": [...], "teams": [...]}

    Exposure is reported against the field's projected ownership rather than on
    its own, because a share is only meaningful next to what everyone else has.
    Being on a player 40% of the time is aggressive at 8% field ownership and
    timid at 60%, and the raw number alone cannot tell you which — that gap is
    the whole reason to look.

    Showdown counts a captain as exposure to the player, not to a separate
    thing: he is the same body, and splitting him in two would understate how
    concentrated the set really is. The captain share is carried alongside,
    next to the field's: the vendor's projected captain ownership, or, when the
    projections file has none, the captain share of the vendor's field lineups.
    On showdown the table also lists anyone the field is on (5%+ overall or as
    captain) that you are not, so a faded chalk captain is visible at 0%.
    """
    n = len(chosen) or 1
    ply, teams, cpt = {}, {}, {}
    for lu in chosen:
        for p in lu.players:
            rec = ply.setdefault(p.dk_id, {"name": p.name, "pos": p.pos,
                                           "team": p.team, "n": 0, "own": p.ownership,
                                           "core": p.core,
                                           "off": _off_sheet(p, fmt)})
            rec["n"] += 1
            teams.setdefault(p.team, {"team": p.team, "slots": 0, "lineups": 0})["slots"] += 1
        for t in {p.team for p in lu.players}:
            teams.setdefault(t, {"team": t, "slots": 0, "lineups": 0})["lineups"] += 1
        if fmt == "showdown" and lu.cpt is not None:
            cpt[lu.cpt.dk_id] = cpt.get(lu.cpt.dk_id, 0) + 1
    by_id = {p.dk_id: p for p in players}
    has_cpt_own = any((p.cpt_own or 0) > 0 for p in players)

    def field_cpt_of(k):
        p = by_id.get(k)
        if has_cpt_own:
            return round(p.cpt_own, 1) if p else 0.0
        return round((field_cpt or {}).get(k, 0.0), 1)

    if fmt == "showdown":
        for p in players:
            if p.dk_id not in ply and (p.ownership >= 5.0
                                       or field_cpt_of(p.dk_id) >= 5.0):
                ply[p.dk_id] = {"name": p.name, "pos": p.pos, "team": p.team,
                                "n": 0, "own": p.ownership, "core": p.core,
                                "off": _off_sheet(p, fmt)}
    out = []
    for k, r in ply.items():
        pct = 100.0 * r["n"] / n
        out.append({"name": r["name"], "pos": r["pos"], "team": r["team"],
                    "n": r["n"], "pct": round(pct, 1),
                    "own": round(r["own"], 1),
                    "core": r["core"], "off": r["off"],
                    # The leverage number: how far above or below the field you
                    # are on this player, in points of ownership.
                    "edge": round(pct - r["own"], 1),
                    "cpt": cpt.get(k, 0),
                    "cptPct": round(100.0 * cpt.get(k, 0) / n, 1),
                    "cptOwn": field_cpt_of(k) if fmt == "showdown" else None})
    out.sort(key=lambda r: -r["n"])
    tm = []
    for t, r in teams.items():
        tm.append({"team": t, "lineups": r["lineups"],
                   "pct": round(100.0 * r["lineups"] / n, 1), "slots": r["slots"]})
    tm.sort(key=lambda r: -r["lineups"])
    return {"players": out, "teams": tm}


def _field_cpt_share(field):
    """{dk_id: % of the vendor's field captaining him}, weighted by Dupes."""
    tot, cnt = 0.0, {}
    for e in field or []:
        c = e.get("cpt")
        if c is None:
            continue
        w = 1.0 + (e.get("dupes") or 0.0)
        cnt[c.dk_id] = cnt.get(c.dk_id, 0.0) + w
        tot += w
    return {k: 100.0 * v / tot for k, v in cnt.items()} if tot else {}


def _logged_side(ps):
    """Which team a LOGGED lineup leaned on, or None if it leaned on neither.

    Computed from the logged player records rather than read from the row's
    `major_team`, so entries written before the side work can still be graded:
    every log row has carried each player's team from the start.
    """
    counts = {}
    for p in ps:
        t = (p.get("team") or "").strip()
        if t:
            counts[t] = counts.get(t, 0) + 1
    best = sorted(counts.items(), key=lambda kv: -kv[1])
    if not best:
        return None
    if len(best) < 2 or best[0][1] > best[1][1]:
        return best[0][0]
    return None


def _field_sides(field, fmt):
    """How the OPPONENT field split itself between the two teams.

    The leverage baseline, and the one number in this whole question that is
    knowable before lock: on SF @ LAR the vendor's pool ran 42% LAR-major to
    24% SF-major, the real contest ran 49% to 19%, and the shape the crowd
    skipped took 82 of the top 100. Stored per build because the vendor file is
    a one-off download — recomputing it a week later is not an option.
    """
    if fmt != "showdown" or not field:
        return None
    out = {}
    for e in field:
        cpt, flex = e.get("cpt"), e.get("flex") or []
        if cpt is None:
            continue
        counts = {}
        for p in [cpt] + list(flex):
            if p is not None and p.team:
                counts[p.team] = counts.get(p.team, 0) + 1
        best = sorted(counts.items(), key=lambda kv: -kv[1])
        w = 1.0 + (e.get("dupes") or 0.0)      # by ENTRIES, not distinct rosters
        k = "even" if (len(best) > 1 and best[0][1] == best[1][1]) else best[0][0]
        out[k] = out.get(k, 0.0) + w
    total = sum(out.values()) or 1.0
    return {k: round(100.0 * v / total, 1) for k, v in sorted(out.items())}


def _roster(lu, fmt):
    """The lineup's players in the order DK's columns expect them."""
    if fmt == "showdown":
        return [lu.cpt] + lu.flex
    return lu.slots()          # QB, RB, RB, WR, WR, WR, TE, FLEX, DST


def _check_upload(entries, lineups, slots, fmt, dk):
    """Everything that would make DK reject the file. -> [problem strings]

    This is the last gate before an upload file exists, and it is deliberately
    written against the FINISHED rows rather than trusting the builder that
    produced them. Every rule the builder already enforces is checked again here
    from the other side, because the builder enforcing it is exactly the
    assumption that has failed before: a name that did not join DK, a captain
    with no captain id, the same player reaching a roster twice through two
    projection rows. None of those raise; they just produce a file DK bounces,
    and by then the slate has locked.
    """
    bad = []
    width = len(slots)
    flex_ids = {v["dk_id"] for v in (dk or {}).get("pool", {}).values() if v["dk_id"]}
    cpt_ids = {v["cpt_dk_id"] for v in (dk or {}).get("pool", {}).values()
               if v["cpt_dk_id"]}
    seen_entries = set()
    for e, lu in zip(entries, lineups):
        eid = e["entry_id"]
        where = f"entry {eid}"
        if eid in seen_entries:
            bad.append(f"{where}: written more than once")
        seen_entries.add(eid)
        ps = _roster(lu, fmt)
        if len(ps) != width or any(p is None for p in ps):
            bad.append(f"{where}: {sum(1 for p in ps if p is not None)} players "
                       f"for {width} roster slots")
            continue
        ids = [p.upload_id(i == 0) if fmt == "showdown" else p.dk_id
               for i, p in enumerate(ps)]
        for p, pid in zip(ps, ids):
            if not str(pid).isdigit():
                bad.append(f"{where}: {p.name.strip()} has no DK player ID "
                           f"(got “{pid}”) — that name never matched the DK file")
        if len({p.dk_id for p in ps}) != width:
            names = [p.name.strip() for p in ps]
            dup = [n for n in names if names.count(n) > 1]
            bad.append(f"{where}: the same player appears twice"
                       + (f" ({dup[0]})" if dup else ""))
        if flex_ids or cpt_ids:
            if fmt == "showdown":
                if ids[0] not in cpt_ids:
                    bad.append(f"{where}: {ps[0].name.strip()} is in the CAPTAIN "
                               f"cell with a non-captain ID — DK will reject it")
                for p, pid in zip(ps[1:], ids[1:]):
                    if pid not in flex_ids:
                        bad.append(f"{where}: {p.name.strip()} has an ID that is "
                                   f"not in the DK player list")
            else:
                for p, pid in zip(ps, ids):
                    if pid not in flex_ids:
                        bad.append(f"{where}: {p.name.strip()} has an ID that is "
                                   f"not in the DK player list")
        if lu.salary > SALARY_CAP:
            bad.append(f"{where}: ${lu.salary:,} is over the ${SALARY_CAP:,} cap")
        if fmt == "showdown" and len({p.team for p in ps if p.team}) < 2:
            bad.append(f"{where}: every player is from one team — showdown needs "
                       f"both")
        if fmt == "classic":
            want = {"QB": 1, "DST": 1}
            got = {}
            for p in ps:
                got[p.pos] = got.get(p.pos, 0) + 1
            for pos, need in want.items():
                if got.get(pos, 0) != need:
                    bad.append(f"{where}: {got.get(pos, 0)} {pos} where DK wants "
                               f"{need}")
            if ps[7].pos not in C.FLEX_POS:
                bad.append(f"{where}: a {ps[7].pos} is in the FLEX slot")
    return bad


# DK keeps about 16% of entry fees, so a contest's max entries is its prize pool
# over the fee over 0.84. NBA checked it against 23 real contests: within 0.5%
# on 22 (the miss did not fill). Read from the contest name in the DK file.
DK_PAYOUT = 0.8406
SMALL_SET = 20              # a contest this size or smaller gets its own set


def contest_size(name, fee):
    """-> max entries from a DK contest name ('NFL $500K mini-MAX') and fee
    ('$0.50'), or 0 when either can't be read."""
    m = re.search(r"\$\s*([\d.,]+)\s*([KkMm]?)", name or "")
    f = re.search(r"([\d.]+)", (fee or "").replace(",", ""))
    if not m or not f:
        return 0
    try:
        prize = float(m.group(1).replace(",", "")) * {"k": 1e3, "m": 1e6}.get(
            m.group(2).lower(), 1.0)
        fee_v = float(f.group(1))
    except ValueError:
        return 0
    return int(prize / fee_v / DK_PAYOUT) if fee_v > 0 else 0


def _dk_state(text):
    """-> {"teams": set, "locked": int, "started": [game info]} from a DK export.

    A file downloaded after lock carries "(LOCKED)" on entered players and
    "In Progress"/"Final" in the player list's Game Info; building over it
    would write lineups into entries that can no longer change.
    """
    rows = list(csv.reader(io.StringIO((text or "").lstrip("\ufeff"))))
    teams, started, gi, ti = set(), set(), None, None
    for r in rows:
        if gi is None:
            cells = [(c or "").strip() for c in r]
            if "Name + ID" in cells and "Game Info" in cells:
                gi, ti = cells.index("Game Info"), (cells.index("TeamAbbrev")
                                                    if "TeamAbbrev" in cells else None)
                continue
        elif len(r) > gi:
            g = (r[gi] or "").strip()
            if re.search(r"(?i)in progress|\bfinal\b", g):
                started.add(g)
            if ti is not None and len(r) > ti and (r[ti] or "").strip():
                teams.add(r[ti].strip().upper())
    return {"teams": teams, "locked": (text or "").count("(LOCKED)"),
            "started": sorted(started)}


def _contests(entries):
    """Split a DK export into its contests, in file order. -> [(id, name, [entry])]

    One download can carry entries for several contests at once — a 150-max at
    $0.50 and a 150-entry qualifier at a cent come back in the same file, 300
    rows deep. Reading it as one flat list filled the first contest and left the
    second empty, which looks exactly like a working build right up until the
    second contest locks with no lineups in it.
    """
    order, byid = [], {}
    for e in entries:
        cid = e.get("contest_id") or ""
        if cid not in byid:
            byid[cid] = []
            order.append(cid)
        byid[cid].append(e)
    return [(cid, (byid[cid][0].get("contest") or "").strip(), byid[cid])
            for cid in order]


def _assign(contests, lineups, slices=False):
    """Give every contest its own copy of the ranked lineups. -> [(entry, lineup)]

    The same 150 lineups go into each contest rather than being split between
    them. They are separate contests with separate prize pools, so a lineup
    entered in both is two independent shots at first place, not a duplicate —
    the duplication that costs you is two of YOUR entries on one roster inside
    ONE contest, and that is still forbidden.

    A contest smaller than the build takes the top of the ranking rather than a
    slice of it: if a qualifier holds fifteen entries, it gets the fifteen best
    lineups, not fifteen arbitrary ones.

    With `slices` (showdown, Nov 9) each contest of SMALL_SET entries or fewer
    takes the NEXT block of the ranking instead: the first 20-max the top 20,
    the second lineups 21-40, so two 20-maxes never hold the same set.
    """
    pairs, at = [], 0
    for _cid, _name, ents in contests:
        if slices and len(ents) <= SMALL_SET:
            block = lineups[at:at + len(ents)]
            if len(block) < len(ents):          # not enough: wrap to the top
                block = (block + lineups)[:len(ents)]
            at += len(ents)
        else:
            block = lineups
        for e, lu in zip(ents, block):
            pairs.append((e, lu))
    return pairs


def _dk_rows(entries, lineups, header, fmt):
    lines = [header]
    for e, lu in zip(entries, lineups):
        ps = _roster(lu, fmt)
        cells = [f'"{p.name.strip()} ({p.upload_id(i == 0) if fmt == "showdown" else p.dk_id})"'
                 for i, p in enumerate(ps)]
        cname = (e["contest"] or "").replace('"', '""')
        lines.append(f'{e["entry_id"]},"{cname}",{e["contest_id"]},{e["fee"]},'
                     + ",".join(cells))
    return "\n".join(lines) + "\n"


def _log(lineups, meta):
    """One JSON line per ENTRY, not per build.

    The source arm is what makes the comparison possible; without it recorded at
    build time there is no way to answer whether the custom builder earned its
    complexity. The structure fields are logged so a later review can test the
    mechanism — was it the lopsided splits? — and not just the outcome.
    """
    fmt = meta.get("format", "showdown")
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        ts = datetime.now().astimezone().isoformat(timespec="seconds")
        ids = meta.get("entry_ids") or []
        lotto = meta.get("lottery_keys") or set()
        fees = meta.get("entry_fees") or []
        emx = meta.get("entry_metrics") or []
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            for i, lu in enumerate(lineups):
                ps = _roster(lu, fmt)
                row = {
                    "ts": ts, "slate": meta.get("slate"), "format": fmt,
                    "code": meta.get("code"),
                    "contest_id": ((meta.get("contest_ids") or [])[i]
                                   if i < len(meta.get("contest_ids") or [])
                                   else meta.get("contest_id")),
                    "entry_id": ids[i] if i < len(ids) else None,
                    "fee": fees[i] if i < len(fees) else None,
                    # A ticket is built by our builder, so its source stays
                    # "mine"; this flag is what lets a review take it out.
                    "source": lu.source, "lottery": lu.key() in lotto,
                    "players": [{"name": p.name, "id": p.dk_id, "pos": p.pos,
                                 "team": p.team, "salary": p.salary,
                                 "proj": p.proj, "own": p.ownership,
                                 "boom": p.boom, "core": p.core,
                                 "pool": p.in_pool}
                                for p in ps if p is not None],
                    "salary": lu.salary, "leftover": SALARY_CAP - lu.salary,
                    "proj": lu.proj, "own_sum": lu.own_sum,
                    "has_dst": any(p.is_dst for p in lu.players),
                    "metrics": emx[i] if i < len(emx) else lu.metrics,
                    "settings": meta.get("settings", {}),
                    "contest_state": meta.get("contest_state", {}),
                }
                if fmt == "showdown":
                    row.update({"captain": lu.cpt.name,
                                "captain_id": lu.cpt.dk_id,
                                "split": lu.split_label(),
                                "major_team": lu.major_team()})
                else:
                    # The structure fields a later review needs to test the
                    # MECHANISM — was it the stack depth? — and not just the
                    # outcome. Stack depth is to classic what the split is to
                    # showdown, so it is logged with the same care.
                    q = lu.qb()
                    row.update({"qb": q.name if q else None,
                                "qb_id": q.dk_id if q else None,
                                "qb_team": q.team if q else None,
                                "stack": lu.stack_depth(),
                                "bring_back": lu.bring_back(),
                                "shape": lu.stack_label()})
                if i == 0:
                    # The notes are per build, not per entry: the first row
                    # carries them so 150 rows do not repeat the same text.
                    row["notes"] = [dict(n) for n in meta.get("notes") or []]
                    row["contests"] = meta.get("contests") or []
                    row["build"] = _build_summary(meta.get("built") or lineups, fmt)
                fh.write(json.dumps(row) + "\n")
    except Exception as exc:                     # never let logging break a build
        print(f"  ! log write failed: {exc}", file=sys.stderr)


def _build_summary(lineups, fmt):
    """The realised shape of the whole set, for the log's first row. -> dict

    The per-entry rows already carry each lineup's shape; this is the total the
    week-10 review asked for, so a build can be read without re-adding it.
    """
    out = {"n": len(lineups)}
    if not lineups:
        return out
    if fmt == "showdown":
        mix = {}
        for lu in lineups:
            mix[lu.split_label()] = mix.get(lu.split_label(), 0) + 1
        sal = sorted(lu.cpt.salary for lu in lineups)
        out.update({"split_mix": mix, "captain_salary_min": sal[0],
                    "captain_salary_median": sal[len(sal) // 2]})
    else:
        mix = {}
        for lu in lineups:
            mix[lu.stack_label()] = mix.get(lu.stack_label(), 0) + 1
        out.update({"stack_mix": mix,
                    "bring_back": sum(1 for lu in lineups if lu.bring_back())})
    return out


def _off_sheet(p, fmt):
    """Is this player an addition the sharp did not ask for? -> bool

    Not the same as `not in_pool`. On a main slate the DST seat is exempt from
    the sheet by design (see classic.pool_exempt), so every defence reads as
    off-pool and would swamp the marker: on a 150-lineup build that is 150
    slots of noise hiding the hundred that are real additions.
    """
    if p is None or p.in_pool or p.core:
        return False
    return not (fmt == "classic" and C.pool_exempt(p))


def _lineup_payload(lu, fmt="showdown"):
    if fmt == "showdown":
        players = [{"slot": "CPT" if i == 0 else "FLEX", "name": p.name.strip(),
                    "team": p.team, "pos": p.pos,
                    "salary": p.cpt_salary() if i == 0 else p.salary,
                    "proj": round(p.proj * (1.5 if i == 0 else 1.0), 1),
                    "own": round(p.cpt_own if i == 0 else p.ownership, 1),
                    "core": p.core, "pool": p.in_pool,
                    "off": _off_sheet(p, fmt)}
                   for i, p in enumerate([lu.cpt] + lu.flex)]
        shape = lu.split_label()
    else:
        players = [{"slot": s, "name": p.name.strip(), "team": p.team,
                    "pos": p.pos, "salary": p.salary, "proj": round(p.proj, 1),
                    "own": round(p.ownership, 1), "core": p.core,
                    "pool": p.in_pool, "off": _off_sheet(p, fmt)}
                   for s, p in zip(C.ROSTER, lu.slots()) if p is not None]
        shape = lu.stack_label()
    return {
        "source": lu.source, "split": shape,
        "salary": lu.salary, "leftover": SALARY_CAP - lu.salary,
        "proj": lu.proj, "ownSum": lu.own_sum,
        "win": round(lu.metrics.get("win", 0.0), 5),
        # The vendor arm ranks on Top 10%, not Win% — show the number that
        # actually drove the ordering rather than one that did not.
        "top10": round(lu.metrics.get("top10", 0.0), 5),
        "dupes": round(lu.metrics.get("dupes", 0.0), 2),
        "set": lu.metrics.get("set"),
        "players": players,
    }


def _sha1(text):
    import hashlib
    return hashlib.sha1((text or "").encode("utf-8", "replace")).hexdigest()[:12]


def _file_lineups(text):
    """Stokastic's classic lineups file -> [tuple of normalised names].

    Read from its `Lineups` column ("Dak Prescott, Emmett Johnson, ..."), or
    from the roster columns ("Dak Prescott (45061197)") when that is missing."""
    if not (text or "").strip():
        return []
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    if len(rows) < 2:
        return []
    hdr = [h.strip() for h in rows[0]]
    out = []
    if "Lineups" in hdr:
        i = hdr.index("Lineups")
        for r in rows[1:]:
            if len(r) > i and r[i].strip():
                out.append(tuple(normalize_name(x) for x in r[i].split(",") if x.strip()))
    else:
        cols = [j for j, h in enumerate(hdr)
                if h.upper() in ("QB", "RB", "WR", "TE", "FLEX", "DST")]
        for r in rows[1:]:
            names = [normalize_name(re.sub(r"\s*\(\d+\)\s*$", "", r[j]))
                     for j in cols if j < len(r) and r[j].strip()]
            if names:
                out.append(tuple(names))
    return [t for t in out if len(t) == 9]


def _floor_lines(text, players):
    """'Name 2' lines -> ({dk_id: fewest lineups}, [unmatched or misread])."""
    by_name = {normalize_name(p.name): p for p in players}
    out, bad = {}, []
    for raw in re.split(r"[\r\n;]+", text or ""):
        line = raw.strip()
        if not line:
            continue
        m = _CAP_LINE.match(line)
        if not m:
            bad.append(line)
            continue
        key = normalize_name(m.group(1).strip())
        p = by_name.get(key)
        if p is None:
            hits = [v for k, v in by_name.items() if k.startswith(key)] if key else []
            p = hits[0] if len(hits) == 1 else None
        if p is None:
            bad.append(line)
            continue
        out[p.dk_id] = int(float(m.group(2)))
    return out, bad


def _save_inputs(files, typed):
    """Every build's input files and what was typed, so the analysis chat can
    rebuild the night (and its shadow sets) exactly. -> folder or None

    logs/inputs/<date>/<HHMMSS>/: proj.csv, field.csv, dk.csv, linestar.csv
    (whichever were given) and typed.json. logs/ is not committed."""
    try:
        now = datetime.now().astimezone()
        folder = os.path.join(os.path.dirname(LOG_PATH), "inputs",
                              now.date().isoformat(), now.strftime("%H%M%S"))
        os.makedirs(folder, exist_ok=True)
        for name, text in files.items():
            if (text or "").strip():
                with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
                    fh.write(text)
        typed = dict(typed, saved_at=now.isoformat(timespec="seconds"),
                     code=_CODE_VERSION)
        with open(os.path.join(folder, "typed.json"), "w", encoding="utf-8") as fh:
            json.dump(typed, fh, indent=1, default=str)
        return folder
    except OSError as exc:
        print(f"  ! inputs not saved: {exc}", file=sys.stderr)
        return None


def run_build(proj_text, field_text="", dk_text="", options=None,
              linestar_text=""):
    """The build (Nov 9). Main slate: newbuild.py, the Stage 3 spec. Showdown:
    the old build, unchanged, fed by the same streamlined inputs.

    What the page no longer asks for, it reads from the files: the contests (and
    which are ticked), the lineup count (the biggest ticked contest), each
    20-max's own set, the ours/Stokastic split by contest type, and the contest
    size from the contest name. Returns plain dicts for the CLI and the page."""
    o = dict(options or {})
    players0, rep0 = read_projections(proj_text or "")
    if rep0.get("error"):
        return {"error": f"Projections file: {rep0['error']}"}
    teams0 = sorted({p.team for p in players0 if p.team})
    dk0 = read_dk_entries(dk_text) if (dk_text or "").strip() else None
    fmt = o.get("format") or ""
    if fmt not in ("showdown", "classic"):
        if dk0 and dk0.get("entries"):
            fmt = "showdown" if dk0["slots"][0].strip().upper() == "CPT" else "classic"
        else:
            fmt = "showdown" if len(teams0) <= 2 else "classic"

    # The two NBA traps, checked before anything is built.
    if dk0 and dk0.get("entries"):
        st = _dk_state(dk_text)
        if (st["locked"] or st["started"]) and not o.get("allowLocked"):
            return {"error": "Not building: this DK file was downloaded after lock — "
                             + (f"{st['locked']} locked player cell(s)" if st["locked"]
                                else "")
                             + (" and " if st["locked"] and st["started"] else "")
                             + (f"games already started ({', '.join(st['started'][:3])})"
                                if st["started"] else "")
                             + ". Those entries cannot change. Download the entries "
                               "file again before lock (late swap is Stokastic's job)."}
        live = {p.team for p in players0 if p.team and p.proj > 0}
        miss = sorted(st["teams"] - live)
        if st["teams"] and len(miss) > 0.2 * len(st["teams"]):
            return {"error": "Not building: the projections and the DK file are "
                             "different slates. The DK file's teams "
                             + ", ".join(miss[:12]) + " have no projected player. "
                             "One of the two is the wrong night — replace it."}

    contests_all = _contests(dk0["entries"]) if dk0 and dk0.get("entries") else []
    picked = o.get("contests")
    if picked is not None:
        picked = {str(x) for x in picked}
        contests = [c for c in contests_all if str(c[0]) in picked]
        if contests_all and not contests:
            return {"error": "No contest is ticked in Settings — tick the contests "
                             "the tool should fill."}
    else:
        contests = contests_all
    skipped = [c for c in contests_all if c not in contests]
    big = [c for c in contests if len(c[2]) > SMALL_SET]
    small = [c for c in contests if len(c[2]) <= SMALL_SET]

    def size_of(c):
        return contest_size(c[1], c[2][0].get("fee") if c[2] else "")

    def contest_line(builds):
        if not contests:
            return ""
        return (f"{len(contests)} contest{'s' if len(contests) > 1 else ''}: "
                + "; ".join(f"{nm or cid} ({len(es)}, {builds(len(es), i)})"
                            for i, (cid, nm, es) in enumerate(contests)))

    o["_inputsDir"] = _save_inputs(
        {"proj.csv": proj_text, "field.csv": field_text, "dk.csv": dk_text,
         "linestar.csv": linestar_text},
        {"format": fmt, "options": {k: v for k, v in o.items()
                                    if not k.startswith("_")}})
    if fmt == "classic" and not o.get("oldBuild"):
        return _run_main(players0, rep0, dk0, dk_text, contests, skipped, big, small,
                         o, proj_text, field_text, linestar_text, size_of)

    # ---- the old build: every showdown, or main with the fallback ticked ----
    o2 = dict(o)
    o2["format"] = fmt
    if fmt == "showdown":
        o2["smallSets"] = True
    if contests:
        o2["contests"] = [c[0] for c in contests]
        n_small = sum(len(c[2]) for c in small)
        need = max([len(c[2]) for c in big] + [0]) if fmt == "classic" else \
            max([len(c[2]) for c in big] + [n_small])
        need = need or max(len(c[2]) for c in contests)
    else:
        need = 150
    if str(o.get("n") or "").strip().lower() in ("", "auto", "0", "none"):
        o2["n"] = need
    if str(o.get("split") if o.get("split") is not None else "").strip().lower() \
            in ("", "auto", "none"):
        n_use = _i(o2.get("n"), need)
        o2["split"] = (max(n_use // 2, min(n_use, sum(len(c[2]) for c in small)))
                       if fmt == "showdown" else n_use // 2)
        auto_split = True
    else:
        auto_split = False
    biggest = max(contests, key=lambda c: (len(c[2]), size_of(c))) if contests else None
    if not _i(o.get("fieldCap"), 0) and biggest is not None and size_of(biggest):
        o2["fieldCap"] = size_of(biggest)
    res = run_build_old(proj_text, field_text, dk_text, o2, linestar_text)
    if res.get("error"):
        return res
    arms = (res.get("summary") or {}).get("arms") or {}
    bits = []
    if fmt == "showdown":
        at = [0]

        def sd_build(k, i):
            if k > SMALL_SET:
                return "top of the ranking"
            a = at[0]
            at[0] += k
            return f"lineups {a + 1}-{a + k}"
        bits.append(contest_line(sd_build))
    elif contests:
        bits.append(contest_line(lambda k, i: "top of the ranking"))
    bits.append(f"ours/Stokastic {arms.get('mine', 0)}/{arms.get('vendor', 0)}"
                + (" (auto)" if auto_split else " (typed)"))
    if o2.get("fieldCap"):
        bits.append(f"contest size {_i(o2['fieldCap']):,}"
                    + (" (from the contest name)" if not _i(o.get("fieldCap"), 0) else ""))
    if skipped:
        bits.append("left alone: " + ", ".join(nm or cid for cid, nm, _e in skipped))
    if o.get("oldBuild") and fmt == "classic":
        bits.append("OLD main-slate build (fallback)")
    res["check"] = " · ".join(b for b in bits if b)
    res["contests"] = [{"id": cid, "name": nm, "entries": len(es)}
                       for cid, nm, es in contests_all]
    return res


def _dk_price_tag(missed, dk_text, dk, matched_keys):
    """Names that differ between Stokastic and DraftKings ("Eli Mitchell" /
    "Elijah Mitchell"). A projected player with no DK name is matched to the
    ONE DK player nobody matched by name, on his team, at his position and his
    salary, with his last name. Anything less certain is left unmatched.
    -> [(projection name, DK name)], {DK-spelling key: projection key}.
    Adds the projection's spelling to dk["pool"] as a second key."""
    rows, hdr = [], None
    for r in csv.reader(io.StringIO((dk_text or "").lstrip("\ufeff"))):
        cells = [(c or "").strip() for c in r]
        if hdr is None:
            if "Name + ID" in cells and "TeamAbbrev" in cells and "Salary" in cells:
                hdr = {h: cells.index(h) for h in ("Position", "Name", "Salary",
                                                   "TeamAbbrev") if h in cells}
            continue
        if len(hdr) < 4 or len(cells) <= max(hdr.values()):
            continue
        nm = cells[hdr["Name"]]
        if nm:
            rows.append((normalize_name(nm), nm, cells[hdr["Position"]].upper(),
                         cells[hdr["TeamAbbrev"]].upper(),
                         _f(cells[hdr["Salary"]])))
    free = [t for t in rows if t[0] not in matched_keys and dk["pool"].get(t[0], {}).get("dk_id")]
    last = lambda k: (k.split() or [""])[-1]
    made, fixes = [], {}
    for p in missed:
        pk = normalize_name(p.name)
        pos = "DST" if p.pos in ("DST", "D", "DEF") else p.pos
        c = [t for t in free if t[3] == (p.team or "").upper() and t[2] == pos
             and t[4] == p.salary and last(t[0]) == last(pk)]
        if len(c) == 1 and c[0][0] not in fixes:
            dk["pool"][pk] = dk["pool"][c[0][0]]
            fixes[c[0][0]] = pk
            made.append((p.name.strip(), c[0][1]))
    return made, fixes


def _run_main(players, rep, dk, dk_text, contests, skipped, big, small, o,
              proj_text, field_text, linestar_text, size_of):
    """Main slate, Stage 3 spec (newbuild.py). See README "Main slate"."""
    import newbuild as NB
    notes = []

    def say(kind, text):
        notes.append({"type": kind, "text": text})

    if rep.get("loose"):
        say("warn", "Columns matched by GUESS, not by exact name — check these: "
                    + ", ".join(f"{k} <- “{h}”" for k, h in rep["loose"]))
    if rep.get("bad_proj"):
        say("warn", f"{len(rep['bad_proj'])} player(s) have a non-numeric projection "
                    f"and were treated as 0: " + ", ".join(rep["bad_proj"][:6]))
    own_sum = sum(p.ownership for p in players)
    # The own-sum window is placed on this slate (Nov 19): the field's expected
    # own sum over every player in the projections file, as the analysis chat
    # computes it (10-4: 101.0, 11-15: 157.3).
    field_sum = NB.field_own_sum(players)
    R = NB.slate_ranges(field_sum)
    # Small slates (3 or 4 games, Shapes Build List 11-24): every lineup leaves
    # $500-1,500 and QB+3 is allowed at the share of Stokastic's file that day.
    n_games = NB.slate_games(players)
    small_slate = n_games in NB.SMALL_SLATE_GAMES
    if n_games == 2:
        say("warn", "This is a 2-game slate. The tested rules cannot fill a set on "
                    "four teams (a DST facing nobody in the lineup, no QB's RB and "
                    "at most two opponents cannot all hold), so expect far fewer "
                    "lineups than entries. The analysis chat has not set rules for "
                    "2 games yet.")
    if not 800 <= own_sum <= 1000:
        say("warn", f"Ownership: {own_sum:.0f}% across nine roster slots. Expected "
                    f"about 900. The ranges are on projected ownership, so check "
                    f"which column was read.")

    name_fixes = {}
    if dk:
        if not dk.get("pool"):
            return {"error": f"The DK file has {len(dk['entries'])} entry rows but no "
                             f"player pool, so it is an upload file, not DK's export. "
                             f"Download the entries file from DK again.", "notes": notes}
        st = _dk_state(dk_text)
        on_slate = [p for p in players if not st["teams"] or p.team in st["teams"]]
        hit, miss, _nc = _attach_dk_ids(on_slate, dk)
        name_fixes = {}
        if miss:
            # Never allowed to stop a build: on any fault the names stay unmatched.
            try:
                mset = set(miss)
                made, name_fixes = _dk_price_tag(
                    [p for p in on_slate if p.name in mset], dk_text, dk,
                    {normalize_name(p.name) for p in on_slate if p.name not in mset})
                if made:
                    hit, miss, _nc = _attach_dk_ids(on_slate, dk)
                    say("info", "Same player, two spellings (matched by team, "
                                "position, salary and last name): " + "; ".join(
                                    f"{a_} = DK's {b_}" for a_, b_ in made))
            except Exception:
                name_fixes = {}
        live_miss = [p.name.strip() for p in on_slate if p.name in miss and p.proj >= NB.MIN_PROJ]
        if live_miss:
            say("warn", f"{len(live_miss)} projected player(s) have no DK match by name "
                        f"and cannot be used: " + ", ".join(live_miss[:10]))
        if hit < 0.8 * (hit + len(miss)):
            return {"error": f"Only {hit} of {hit + len(miss)} players matched the DK "
                             f"entries file — almost certainly the wrong slate's export.",
                    "notes": notes}
        players = [p for p in on_slate if str(p.dk_id).isdigit()]
    teams = sorted({p.team for p in players if p.team})

    # LineStar: the QB's game total (VegasTotals) is one of the ranges.
    ls, vegas = {}, None
    if (linestar_text or "").strip():
        ls, lrep = read_linestar(linestar_text)
        if lrep.get("error"):
            say("warn", f"LineStar file: {lrep['error']}")
            ls = {}
        elif lrep.get("is_results"):
            say("warn", "That LineStar file already has scores in it — a post-game "
                        "export. Download the pre-game one.")
            ls = {}
        vegas = lrep.get("teams") or None
    P, obj, tmap = NB.player_table(players, ls)
    # The pile build (Dec 5): main slates of 5+ games. Smaller slates and the
    # "previous build" tick box stay on the Nov 24 build.
    pile_mode = bool(NB.PILE_BUILD and n_games >= NB.PILE_MIN_GAMES
                     and not o.get("prevBuild"))
    file_lus9 = []
    if pile_mode:
        file_lus9 = _file_lineups(field_text)
        if not file_lus9:
            return {"error": "This build needs Stokastic's lineups file in slot 2: "
                             "the list reads the file's 40 most used players from "
                             "it. Drop the classic lineups export for this slate, "
                             "or tick \"Previous build (Nov 24)\" in Settings.",
                    "notes": notes}
        on9 = sum(1 for t in file_lus9 if all(x in P for x in t))
        if on9 < 0.5 * len(file_lus9):
            return {"error": f"The Stokastic lineups file in slot 2 does not look "
                             f"like this slate (only {on9:,} of {len(file_lus9):,} "
                             f"lineups use players in the projections). Drop the "
                             f"lineups export for this slate.", "notes": notes}
    elif NB.PILE_BUILD and not o.get("prevBuild"):
        say("info", f"{n_games}-game slate: the Dec 5 pile build was measured on "
                    f"main slates only, so this is the Nov 24 build.")
    # QB+3 at the field's share (Nov 24): read from Stokastic's lineups file.
    qb3 = 0.0
    qb3_off = "turned off"
    if pile_mode:
        qb3_off = "not used by the pile build"
    elif small_slate or NB.QB3_SHARE_MAIN:
        file_lus = _file_lineups(field_text)
        on_slate_lus = [t for t in file_lus if all(x in P for x in t)]
        qb3_off = ("no Stokastic lineups file" if not file_lus
                   else "the Stokastic lineups file is for another slate")
        if not file_lus:
            say("warn", "No Stokastic lineups file in slot 2, so QB+3 stays off: "
                        "its share is read from that file. Drop the classic "
                        "lineups export for this slate to allow it.")
        elif len(on_slate_lus) < 0.5 * len(file_lus):
            say("warn", f"The Stokastic lineups file does not look like this slate "
                        f"(only {len(on_slate_lus):,} of {len(file_lus):,} lineups "
                        f"use players in the projections), so QB+3 stays off. "
                        f"Drop the lineups export for this slate.")
        else:
            qb3 = NB.qb3_share(on_slate_lus, P)
            qb3_off = "Stokastic's file has none"
    if not ls:
        say("warn", "No LineStar file, so the QB game-total floor (41.5) is NOT "
                    "applied: QBs from every game are eligible. The tested build "
                    "used it — drop the pre-game LineStar export.")
    else:
        no_tot = sorted(t for t in teams if t not in tmap)
        if no_tot:
            say("warn", "No LineStar game total for " + ", ".join(no_tot)
                        + " — their QBs are not held to the game-total range.")

    import difflib
    nf = name_fixes
    pool = read_sharp(o.get("pool") or "") | read_sharp(o.get("cores") or "")
    pool = {nf.get(x, x) for x in pool}          # a sheet typed with DK's spelling
    known = set(P)
    missed = sorted(pool - known)
    if missed:
        def hint(x):
            c = difflib.get_close_matches(x, known, n=1, cutoff=0.8)
            return f"{x} (did you mean {obj[c[0]].name.strip()}?)" if c else x
        say("warn", f"{len(missed)} name(s) on your sheet match no player on this "
                    f"slate and were ignored: " + ", ".join(hint(x) for x in missed[:12])
                    + ". Check the spelling, or they are not playing.")
    removed = {nf.get(x, x) for x in read_sharp(o.get("remove") or "")}
    rem_missing = sorted(removed - known)
    if rem_missing:
        say("warn", "Not on this slate, so NOT removed: " + ", ".join(rem_missing))
    for p in players:
        p.in_pool = normalize_name(p.name) in pool
        p.core = False
    elig = NB.eligible(P, pool, removed)
    if not pool:
        say("info", "No pool typed, so the whole board (projection 2+) is eligible. "
                    "The tested build used your sheet.")
    named = NB.named_backs(P, pool, removed)    # clear lead backs off the sheet, 5%+
    if pool:
        say("info", "Lead backs off your sheet (projected 5%+): "
                    + ("; ".join(f"{obj[k_].name.strip()} ({P[k_]['team']}, "
                                 f"${P[k_]['sal']:,.0f}, {P[k_]['proj']:.1f} pts, "
                                 f"{P[k_]['pown']:.1f}% owned)" for k_ in named)
                       if named else "none") + ".")

    by_id = {p.dk_id: p for p in players}
    key_of = {p.dk_id: normalize_name(p.name) for p in players}
    pcaps, cpt_caps, cap_missing, cap_bad = _player_caps(o.get("capPlayers"), players)
    if cap_missing:
        say("warn", "No player on this slate matches these caps, so they are NOT in "
                    "force: " + "; ".join(cap_missing))
    if cap_bad:
        say("warn", "These cap lines need a name and a percentage, e.g. \"Josh "
                    "Allen 20\" — ignored: " + "; ".join(cap_bad))
    if cpt_caps:
        say("warn", "CPT caps only apply to showdown — ignored here.")
    floors, floor_bad = _floor_lines(o.get("floorPlayers"), players)
    if floor_bad:
        say("warn", "Minimum lines not read (need a name and a number of lineups, "
                    "e.g. \"Josh Allen 2\"): " + "; ".join(floor_bad))

    seed = _i(o.get("seed"), 0)
    plan = []                         # (label, n, nqb, seed, contests)
    pile = None
    if pile_mode:
        if pcaps or floors:
            say("warn", "Typed caps and minimum lines are NOT applied by this build: "
                        "the 150 is a random draw from the pile, with no pass to "
                        "hold them in. Scratches still work.")
            pcaps, floors = {}, {}
        # The pile once (the draw as drawn, then the eight-step list), then one
        # draw a contest. Unedited from the handover: README "Dec 5".
        quota_p = NB.qb_quotas(P, elig, NB.PILE_QUOTA_N, NB.NQB_BIG, NB.ALPHA,
                               vt_range=R["vt"])
        if not quota_p:
            return {"error": "No QB is eligible: check the pool has QBs and their "
                             "game totals are 41.5 or more.", "notes": notes}
        L = NB.list_setup(P, pool, file_lus9)
        order, pile_qb, draws = NB.build_pile(P, elig, quota_p, {"left": R["left"]},
                                              L, seed)
        if not order:
            return {"error": "The list left no lineups. Check the pool covers every "
                             "position, has QBs from the top games with their pass "
                             "catchers, and that the lineups file is this slate's.",
                    "notes": notes}
        score_p = {k: sum(P[x]["proj"] for x in k) for k in order}
        # The second set: the same draws again with the named backs allowed in.
        order2, draws2 = (NB.build_second(P, elig, quota_p, {"left": R["left"]}, L,
                                          named, [d["seed"] for d in draws])
                          if (NB.SECOND_SET and named) else ([], []))
        for k2 in order2:
            score_p[k2] = sum(P[x]["proj"] for x in k2)
        if named:
            say("info", (f"Second set ON: {NB.SECOND_SET} of every 150 hold one of "
                         f"those lead backs, drawn from {len(order2):,} such lineups; "
                         f"the other {150 - NB.SECOND_SET} are from your pool only. "
                         f"A 20-max is not changed."
                         if NB.SECOND_SET and order2 else
                         "Those lead backs are in no lineup (the second set is off)."
                         if not NB.SECOND_SET else
                         "Second set: no lineup with those lead backs passed the "
                         "list, so every lineup is from your pool."))
        thrown = collections.Counter()
        for d in draws:
            thrown.update(d["thrown"])
        off_q = [q for q in quota_p if not (L["ngames"] <= NB.GAMES_FIRST
                                             or L["qgame"].get(q, 99) <= NB.GAMES_FIRST)]
        pile = {"order": order, "score": score_p, "quota": quota_p, "L": L,
                "draws": draws, "picks": {}, "seeds": {}, "order2": order2,
                "draws2": draws2,
                "tries": sum(d["tries"] for d in draws)}
        if len(order) < NB.PILE_TARGET:
            say("warn", f"The list left {len(order):,} lineups after {len(draws)} "
                        f"draws, under the {NB.PILE_TARGET:,} the build was measured "
                        f"with. A thin pool or a small slate does this.")
        j = k = 0
        nb_, ns_ = len(big), len(small)
        for c in contests:
            m = len(c[2])
            if m > NB.SMALL_SET:
                lab = "150" if nb_ == 1 else f"150 #{j + 1}"
                sd_ = f"{seed}|150|{j}"
                pile["picks"][lab] = NB.pick_150(order, order2, m, sd_, NB.SECOND_SET)
                j += 1
            else:
                lab = "20-max" if ns_ == 1 else f"20-max {k + 1}"
                sd_ = f"{seed}|20|{k}"
                pile["picks"][lab] = NB.pick_highest(order, score_p, m, random.Random(sd_))
                k += 1
            pile["seeds"][lab] = sd_
            plan.append((lab, m, NB.NQB_BIG, sd_, [c]))
        if not plan:
            n_req = max(1, _i(o.get("n"), 150)) if str(o.get("n") or "").strip().lower() \
                not in ("", "auto") else 150
            if n_req > NB.SMALL_SET:
                lab, sd_ = "150", f"{seed}|150|0"
                pile["picks"][lab] = NB.pick_150(order, order2, n_req, sd_, NB.SECOND_SET)
            else:
                lab, sd_ = "20-max", f"{seed}|20|0"
                pile["picks"][lab] = NB.pick_highest(order, score_p, n_req,
                                                     random.Random(sd_))
            pile["seeds"][lab] = sd_
            plan.append((lab, n_req, NB.NQB_BIG, sd_, []))
        nm_ = lambda x: obj[x].name.strip()
        say("info", "Top five games (only their QBs are kept): "
                    + ", ".join(f"{g[0]}/{g[1]}" for g, _v, r in L["G"]
                                if r <= NB.GAMES_FIRST) + ".")
        say("info", "QBs from your pool removed by that cut: "
                    + (", ".join(nm_(q) for q in sorted(off_q)) if off_q else "none")
                    + ". QBs with lineups: "
                    + ", ".join(nm_(q) for q in sorted(quota_p) if q not in off_q) + ".")
        say("info", f"Most owned at ${NB.STAR_PRICE:,}+ (at most one of these in a "
                    f"lineup): " + ", ".join(nm_(x) for x in L["exp_order"]) + ".")
        say("info", f"Could-be-breakers (your pool among Stokastic's 40 most used): "
                    f"{len(L['A'])}. The pile: {len(order):,} lineups kept, from "
                    f"{len(draws)} draws.")
        if len(L["A"]) < 15:
            say("warn", f"Only {len(L['A'])} could-be-breakers (pool players among "
                        f"the file's 40 most used). The list needs two in every "
                        f"lineup, so check the pool and the lineups file.")
    elif big:
        plan.append(("150", max(len(c[2]) for c in big), NB.NQB_BIG, seed, big))
    for k, c in enumerate(small if not pile_mode else []):
        plan.append((f"20-max {k + 1}" if len(small) > 1 else "20-max", len(c[2]),
                     NB.NQB_SMALL, seed + k, [c]))
    if not plan:
        n_req = max(1, _i(o.get("n"), 150)) if str(o.get("n") or "").strip().lower() \
            not in ("", "auto") else 150
        plan.append(("150" if n_req > NB.SMALL_SET else "20-max", n_req,
                     NB.NQB_BIG if n_req > NB.SMALL_SET else NB.NQB_SMALL, seed, []))

    sets, set_meta = {}, {}
    for label, n, nqb, sd, _cs in plan:
        caps = {key_of[i]: int(round(v * n)) for i, v in pcaps.items() if i in key_of}
        fl = {key_of[i]: min(v, n) for i, v in floors.items() if i in key_of}
        if pile_mode:
            res = {"lineups": pile["picks"][label], "candidates": len(pile["order"]),
                   "candidates3": 0, "k3": 0, "left": list(R["left"]),
                   "tries": pile["tries"], "quota": pile["quota"], "notes": []}
        else:
            res = NB.build_set(P, elig, n, sd, nqb, caps=caps, floors=fl, ranges=R,
                               small=small_slate, qb3=qb3)
        if not res["lineups"]:
            return {"error": f"Built no legal lineups for the {label} set"
                             + (f" — {res['notes'][0]}" if res["notes"] else "")
                             + ". Check the pool covers every position and has QBs "
                               "with pass-catchers.", "notes": notes}
        lus = []
        for names in res["lineups"]:
            lu = C.Lineup([obj[x] for x in names], source="mine")
            ft = NB.lineup_feats(names, P)
            lu.metrics = {"set": label, "seed": sd, "score": round(ft["proj"], 2),
                          **{k: ft[k] for k in ("pown", "lt5p", "lt2p", "left", "npc",
                                                "nbb", "qbrb", "dvo", "vt")}}
            lu.metrics["pown"] = round(lu.metrics["pown"], 1)
            lus.append(lu)
        sets[label] = lus
        qb_n = collections.Counter(lu.qb().name.strip() for lu in lus)
        set_meta[label] = {"n": n, "nqb": nqb, "seed": sd, "candidates": res["candidates"],
                           "candidatesQb3": res.get("candidates3", 0),
                           "qb3Allowed": res.get("k3", 0), "left": res.get("left"),
                           "tries": res["tries"],
                           "quota": {obj[q].name.strip(): v for q, v in res["quota"].items()},
                           "caps": caps, "floors": fl}
        if len(lus) < n:
            say("warn", f"{label}: only {len(lus)} distinct lineups for {n} entries — "
                        f"widen the pool.")
        over = [(obj[x].name.strip(), sum(1 for lu in lus if obj[x] in lu.players), v)
                for x, v in caps.items()]
        over = [t for t in over if t[1] > t[2]]
        if over:
            say("warn", f"{label}: these ran over your cap: " + ", ".join(
                f"{a} {b} of {len(lus)} against {c}" for a, b, c in over))
        short = [(obj[x].name.strip(), sum(1 for lu in lus if obj[x] in lu.players), v)
                 for x, v in fl.items()]
        short = [t for t in short if t[1] < t[2]]
        if short:
            say("warn", f"{label}: these minimums could not be met inside the "
                        f"ranges and caps: " + ", ".join(
                            f"{a} {b} of {c}" for a, b, c in short))
        npc2 = sum(1 for lu in lus if lu.metrics["npc"] == 2)
        bb = sum(1 for lu in lus if lu.metrics["nbb"])
        if pile_mode:
            use = collections.Counter(p.name.strip() for lu in lus for p in lu.players
                                      if p.pos != "QB")
            top = use.most_common(1)[0] if use else ("", 0)
            say("info", f"{label} set: {len(lus)} lineups, {len(qb_n)} QBs (top "
                        + ", ".join(f"{k} {v}" for k, v in qb_n.most_common(3))
                        + f"), QB+2 {100 * npc2 // max(1, len(lus))}%, QB+3 "
                        f"{100 * sum(1 for lu in lus if lu.metrics['npc'] == 3) // max(1, len(lus))}%, "
                        f"bring-back {100 * bb // max(1, len(lus))}%, most used "
                        f"{top[0]} {top[1]}, projected "
                        f"{sum(lu.metrics['score'] for lu in lus) / len(lus):.1f} avg, "
                        f"${sum(lu.metrics['left'] for lu in lus) / len(lus):.0f} left avg; "
                        + ((f"{sum(1 for lu in lus if any(normalize_name(p.name) in set(named) for p in lu.players))} hold a lead back off your sheet; "
                            if (named and n > NB.SMALL_SET) else "")
                           + "random in fixed shares by QB" if n > NB.SMALL_SET
                           else f"highest projected of {NB.SEED_WORTH:,} drawn at random")
                        + f" (seed {sd}).")
            continue
        say("info", f"{label} set: {len(lus)} lineups, {len(qb_n)} QBs (top "
                    + ", ".join(f"{k} {v}" for k, v in qb_n.most_common(3))
                    + f"), QB+2 {100 * npc2 // max(1, len(lus))}%, "
                    + (f"QB+3 {sum(1 for lu in lus if lu.metrics['npc'] == 3)} of "
                       f"{res.get('k3', 0)} allowed, " if (small_slate or qb3) else "")
                    + "bring-back "
                    f"{100 * bb // max(1, len(lus))}%, ownership sum "
                    f"{sum(lu.metrics['pown'] for lu in lus) / len(lus):.0f} avg, "
                    f"${sum(lu.metrics['left'] for lu in lus) / len(lus):.0f} left avg; "
                    f"{res['candidates'] + res.get('candidates3', 0):,} lineups "
                    f"inside the ranges from {res['tries']:,} tries (seed {sd}).")

    # The upload: each contest gets its own set's lineups.
    slots = list(C.ROSTER)
    dk_csv, log_lus, ents, per_contest = None, [], [], []
    label_of = {id(c): lab for lab, _n, _q, _s, cs in plan for c in cs}
    if contests:
        if tuple(s.upper() for s in dk["slots"]) != C.ROSTER:
            say("warn", f"The DK file's slots are {', '.join(dk['slots'])}, not DK's "
                        f"NFL classic slots — no upload file written.")
        else:
            for c in contests:
                cid, nm, es = c
                lus = sets[label_of[id(c)]]
                if len(es) > len(lus):
                    say("warn", f"{nm or cid} has {len(es)} entries but only "
                                f"{len(lus)} lineups were built.")
                per_contest.append((nm or cid, lus[:len(es)]))
                for e, lu in zip(es, lus):
                    ents.append(e)
                    log_lus.append(lu)
            problems = _check_upload(ents, log_lus, dk["slots"], "classic", dk)
            if problems:
                say("warn", f"NOT writing an upload file — {len(problems)} problem(s) "
                            f"DraftKings would reject:")
                for line in problems[:12]:
                    say("warn", "    " + line)
            else:
                dk_csv = _dk_rows(ents, log_lus, "Entry ID,Contest Name,Contest ID,"
                                  "Entry Fee," + ",".join(dk["slots"]), "classic")
                say("good", f"Upload file checked: {len(ents)} rows across "
                            f"{len(contests)} contest(s), every player ID valid for its "
                            f"slot, no repeats, none over the cap.")
    else:
        say("warn", "No DK entries file, so there is no uploadable CSV — that export is "
                    "the only source of your Entry IDs and DK's player IDs.")
        for lab in sets:
            log_lus += sets[lab]

    for lab, lus in sets.items():
        keys = [lu.key() for lu in lus]
        if len(keys) != len(set(keys)):
            say("warn", f"{lab}: {len(keys) - len(set(keys))} entries duplicate another "
                        f"exactly — do not upload until that is looked at.")

    # The check line: what was applied, without opening anything.
    def built(c):
        if pile_mode:
            return ("random from the pile, its own draw" if len(c[2]) > SMALL_SET
                    else "top projected of its own 8,000")
        return ("150 build" if len(c[2]) > SMALL_SET
                else f"own 20-max set, seed {set_meta[label_of[id(c)]]['seed']}")
    bits = []
    if contests:
        bits.append(f"{len(contests)} contest{'s' if len(contests) > 1 else ''}: "
                    + "; ".join(f"{nm or cid} ({len(es)}, {built(c)})"
                                for c in contests for cid, nm, es in [c]))
    bits.append("all ours (no Stokastic half)")
    bg = max(contests, key=lambda c: (len(c[2]), size_of(c))) if contests else None
    if bg is not None and size_of(bg):
        bits.append(f"contest size {size_of(bg):,}")
    if small_slate:
        bits.append(f"SMALL SLATE ({n_games} games): every lineup leaves "
                    f"${NB.SMALL_LEFT[0]:,}–{NB.SMALL_LEFT[1]:,}")
    if pile_mode:
        bits.append(f"PILE BUILD (Dec 5): {len(pile['order']):,} lineups after the "
                    f"eight-step list, {len(pile['draws'])} draws")
        bits.append((f"second set: {NB.SECOND_SET} of a 150 with "
                     + ", ".join(obj[x].name.strip() for x in named))
                    if (NB.SECOND_SET and pile["order2"]) else
                    "second set: nobody named, every lineup from your pool"
                    if NB.SECOND_SET else "second set off")
    else:
        bits.append("QB+3 on up to "
                    + ", ".join(f"{m['qb3Allowed']} of {m['n']}" for m in set_meta.values())
                    + f" (Stokastic's share {100 * qb3:.1f}%)" if qb3
                    else f"QB+3 off ({qb3_off})")
        bits.append(f"own sum {R['pown'][0]:.0f}–{R['pown'][1]:.0f} (field {field_sum:.0f})")
        if NB.PILE_BUILD and n_games >= NB.PILE_MIN_GAMES:
            bits.append("PREVIOUS build (Nov 24), ticked")
    bits.append(f"LineStar totals for {len(tmap)} of {len(teams)} teams" if ls
                else "NO LineStar — game-total range off")
    bits.append(f"pool {sum(1 for p in players if p.in_pool)}" if pool else "whole board")
    if removed:
        bits.append(f"{len(removed) - len(rem_missing)} scratched")
    if skipped:
        bits.append("left alone: " + ", ".join(nm or cid for cid, nm, _e in skipped))
    check = " · ".join(bits)

    names = o.get("fileNames") or {}
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    files = {k: {"name": names.get(k), "sha1": _sha1(t), "read_at": ts}
             for k, t in (("proj", proj_text), ("field", field_text), ("dk", dk_text),
                          ("linestar", linestar_text)) if (t or "").strip()}
    pile_log = None
    if pile_mode:
        L = pile["L"]
        nm_ = lambda x: obj[x].name.strip()
        pile_log = {"size": len(pile["order"]), "target": NB.PILE_TARGET,
                    "draws": len(pile["draws"]),
                    "fingerprint": NB.fingerprint(pile["order"]),
                    "drawn": sum(d["drawn"] + d["added_by_the_qb3_draw"]
                                 for d in pile["draws"]),
                    "thrownByStep": {s: thrown.get(s, 0) for s in NB.STEPS},
                    "games": [{"game": list(g), "top5": v, "rank": r}
                              for g, v, r in L["G"]],
                    "quota": {nm_(q): v for q, v in pile["quota"].items()},
                    "qbsOutOfTheFirstFive": sorted(nm_(q) for q in off_q),
                    "couldBeBreakers": [nm_(x) for x in sorted(
                        L["A"], key=lambda x: (L["rank"][x], x))],
                    "threeMostOwnedAt7500": [nm_(x) for x in L["exp_order"]],
                    "setSeeds": pile["seeds"], "seedWorth": NB.SEED_WORTH,
                    "secondSet": NB.SECOND_SET,
                    "namedBacks": [nm_(x) for x in named],
                    "secondPile": len(pile["order2"]),
                    "secondPileFingerprint": (NB.fingerprint(pile["order2"])
                                              if pile["order2"] else None),
                    "fileLineups": len(file_lus9)}
    settings = {"build": (NB.PILE_SPEC + (f"+second{NB.SECOND_SET}" if NB.SECOND_SET else "")
                          if pile_mode else NB.SPEC),
                "pile": pile_log, "format": "classic", "seed": seed,
                # "first" from 11-9 on; builds before that (the 11-8 main
                # slate, week 9) were DST-last and carry no dstRule key.
                "dstRule": "first" if NB.DST_FIRST else "last",
                "ranges": {k: [None if x == float("inf") else round(x, 2) for x in v]
                           for k, v in R.items()},
                "fieldOwnSum": round(field_sum, 2),
                "games": n_games,
                "smallSlate": small_slate,
                "left": list(NB.SMALL_LEFT) if small_slate else list(R["left"]),
                "qb3Share": round(qb3, 4),
                "qb3Rule": ("first" if (NB.QB3_FIRST_MAIN and not small_slate)
                            else "file-share" if qb3 else "off"),
                "ownSumRel": list(NB.POWN_REL),
                "fixedRanges": {k: [None if x == float("inf") else x for x in v]
                                for k, v in NB.FIXED_RANGES.items()},
                "topGameTotal": max(tmap.values()) if tmap else None,
                "qbsWithLineups": sorted({lu.qb().name.strip() for lus in sets.values()
                                          for lu in lus}),
                "inputsDir": o.get("_inputsDir"),
                "cap": NB.CAP, "share2": NB.SHARE2, "p_bb": NB.P_BB,
                "stack_probs": NB.STACK_PROBS, "alpha": NB.ALPHA,
                "sets": set_meta,
                "pool": sorted(pool), "remove": sorted(removed),
                "capPlayers": o.get("capPlayers") or "",
                "floorPlayers": o.get("floorPlayers") or "",
                "qbTotals": {obj[q].name.strip(): P[q]["total"] for q in P
                             if P[q]["pos"] == "QB" and q in elig},
                # Shadow: what the removed add-ons would have touched.
                "wouldBeValueAdds": [obj[x].name.strip()
                                     for x in NB.would_be_value_adds(P, pool)] if pool else [],
                "contestsTicked": [{"id": cid, "name": nm, "entries": len(es),
                                    "size": size_of((cid, nm, es))}
                                   for cid, nm, es in contests],
                "contestsSkipped": [cid for cid, _n, _e in skipped],
                "fileNames": {k: str(v)[:120] for k, v in names.items() if v},
                "files": files, "check": check}
    meta = {"slate": datetime.now().astimezone().date().isoformat(),
            "format": "classic", "code": _CODE_VERSION, "lottery_keys": set(),
            "notes": notes, "settings": settings,
            "contest_state": {"vegas": vegas,
                              "field_cap": size_of(bg) if bg is not None else None}}
    if ents and dk_csv:
        meta["entry_ids"] = [e["entry_id"] for e in ents]
        meta["contest_ids"] = [e["contest_id"] for e in ents]
        meta["entry_fees"] = [e.get("fee") for e in ents]
        meta["contests"] = settings["contestsTicked"]
    _log(log_lus, meta)

    show = sets[plan[0][0]]
    views = [{"label": f"{lab} set ({len(lus)})", "exposure": _exposure(lus, "classic")}
             for lab, lus in sets.items()]
    if len(per_contest) > 1:
        allx = [lu for _nm, lus in per_contest for lu in lus]
        views.insert(0, {"label": f"All entries ({len(allx)})",
                         "exposure": _exposure(allx, "classic")})
    shapes = collections.Counter(f"QB+{lu.metrics['npc']}" for lu in show)
    heads = collections.Counter(lu.qb().name.strip() for lu in show)
    every = [lu for lus in sets.values() for lu in lus]
    return {
        "notes": notes, "check": check, "format": "classic", "build": "new",
        "teams": teams,
        "contests": [{"id": cid, "name": nm, "entries": len(es)}
                     for cid, nm, es in _contests(dk["entries"])] if dk else [],
        "summary": {"n": len(show), "arms": {"mine": len(show)},
                    "set": plan[0][0], "headLabel": "QBs", "shapeLabel": "stack",
                    "splits": dict(sorted(shapes.items(), reverse=True)),
                    "captains": len(heads),
                    "topCaptains": heads.most_common(6),
                    "salaryLo": min(lu.salary for lu in show),
                    "salaryHi": max(lu.salary for lu in show),
                    "projAvg": round(sum(lu.proj for lu in show) / len(show), 1),
                    "ownAvg": round(sum(lu.own_sum for lu in show) / len(show), 1),
                    "dupeAvg": 0.0},
        "exposure": _exposure(show, "classic"),
        "exposures": views,
        "lineups": [_lineup_payload(lu, "classic") for lu in every],
        "dkCsv": dk_csv,
        "logPath": LOG_PATH,
    }


def run_build_old(proj_text, field_text="", dk_text="", options=None,
                  linestar_text=""):
    """The OLD build: every showdown, and a main slate only with oldBuild on.

    Kept as it was (the fallback). The only additions are the streamlining
    hooks the new page sends: ticked contests, late scratches, and each
    showdown 20-max getting the next 20 of the ranking (smallSets)."""
    o = options or {}
    notes = []

    def say(kind, text):
        notes.append({"type": kind, "text": text})

    players, rep = read_projections(proj_text or "")
    if rep.get("error"):
        return {"error": f"Projections file: {rep['error']}"}
    # The column map, the skipped columns and the de-duplicated rows were three
    # notes at the top of every build. They are startup diagnostics — they matter
    # once against a new file format and never again — so they fold into the one
    # tick at the end. A parse that actually fails still errors out above.
    # A column that matched by prefix or substring rather than by name is a
    # guess, and a guess about which column is the projection is the kind of
    # thing that has silently poisoned a whole build before. Say it.
    if rep.get("loose"):
        say("warn", "Columns matched by GUESS, not by exact name — check these: "
                    + ", ".join(f"{k} <- “{h}”" for k, h in rep["loose"]))
    if rep.get("bad_proj"):
        say("warn", f"{len(rep['bad_proj'])} player(s) have a non-numeric "
                    f"projection (“-”, “N/A”…) and were treated as 0: "
                    + ", ".join(rep["bad_proj"][:6]))
    if rep.get("unknown_pos"):
        say("warn", f"{len(rep['unknown_pos'])} projected player(s) have a blank "
                    f"or unknown position and cannot be rostered: "
                    + ", ".join(rep["unknown_pos"][:6]))

    teams = sorted({p.team for p in players if p.team})
    if len(teams) == 2:
        for p in players:
            if not p.opponent and p.team:
                p.opponent = teams[1] if p.team == teams[0] else teams[0]

    dk = read_dk_entries(dk_text) if (dk_text or "").strip() else None
    # Streamlining hooks (Nov 9): only the ticked contests are built and
    # written, and late scratches leave the board before anything else.
    if dk and o.get("contests") is not None:
        keep = {str(x) for x in o.get("contests")}
        dk["entries"] = [e for e in dk["entries"] if str(e.get("contest_id")) in keep]
    scratched = read_sharp(o.get("remove") or "")
    if scratched:
        gone = [p.name.strip() for p in players if normalize_name(p.name) in scratched]
        players = [p for p in players if normalize_name(p.name) not in scratched]
        if gone:
            say("info", "Late scratches removed: " + ", ".join(gone) + ".")

    # Which game is this? A showdown board is one game, two teams, and DK heads
    # its first roster column CPT; a main slate is a dozen games and starts at
    # QB. Both files say so independently, so ask whichever is present rather
    # than making the user pick — a wrong answer here is not a subtle bug, it is
    # a six-player lineup uploaded into nine slots.
    fmt = o.get("format") or ""
    why = "you chose it"
    if fmt not in ("showdown", "classic"):
        if dk and dk.get("slots"):
            fmt = "showdown" if dk["slots"][0].strip().upper() == "CPT" else "classic"
            why = f"the DK file's slots are {', '.join(dk['slots'])}"
        else:
            fmt = "showdown" if len(teams) <= 2 else "classic"
            why = f"the projections cover {len(teams)} teams"
    M = E if fmt == "showdown" else C
    if fmt == "showdown" and len(teams) != 2:
        say("warn", f"Expected exactly two teams for a showdown, found {teams}.")
    if fmt == "classic" and len(teams) < 4:
        say("warn", f"Only {len(teams)} teams on a main-slate build — check the "
                    f"projections file covers the whole slate.")

    if dk:
        if not dk.get("pool"):
            # Entry rows but no player pool: an UPLOAD file (ours, or one
            # already filled in) dropped where DK's export belongs. Without
            # the pool there are no DK ids, so nothing downstream can work.
            return {"error": f"The DK file has {len(dk['entries'])} entry rows "
                             f"but no player pool, so it is an upload file, not "
                             f"DK's export. Download the entries file from DK "
                             f"again — the one with the player list to the right "
                             f"of the entries.",
                    "notes": notes}
        hit, miss, no_cpt = _attach_dk_ids(players, dk)
        say("good", f"DK entries: {len(dk['entries'])} entries, {hit} player IDs matched.")
        if miss:
            say("warn", f"{len(miss)} player(s) in the projections file have no "
                        f"DK match by name and cannot be used: "
                        + ", ".join(miss[:10]) + (" …" if len(miss) > 10 else ""))
        if hit < 0.8 * (hit + len(miss)):
            return {"error": f"Only {hit} of {hit + len(miss)} players matched "
                             f"the DK entries file. That is almost certainly the "
                             f"wrong slate's DK export — check the download.",
                    "notes": notes}
        if no_cpt and fmt == "showdown":
            say("info", f"{len(no_cpt)} player(s) have no CAPTAIN id in the DK "
                        f"file, so they will not be captained: "
                        + ", ".join(no_cpt[:6]))
        # A player with no DK id cannot go in the file, so he cannot go in a
        # lineup either. Warning and then rostering him anyway only moved the
        # failure to the write gate, where the whole file is refused.
        players = [p for p in players if str(p.dk_id).isdigit()]

    by_id = {p.dk_id: p for p in players}
    by_name = {normalize_name(p.name): p for p in players}
    field, frep = [], {}
    if (field_text or "").strip():
        field, frep = read_field(field_text, by_id=by_id, by_name=by_name)
        if frep.get("error"):
            say("warn", f"Vendor lineup file: {frep['error']}")
        elif frep.get("format") != fmt:
            say("warn", f"That lineup file is a {frep['format']} pool but this is "
                        f"a {fmt} build — ignoring it. Download the lineups for "
                        f"the right slate.")
            field = []
        else:
            say("good", f"Vendor pool: {frep['parsed']:,} of {frep['rows']:,} "
                        f"lineups read as the opponent field.")
            if frep.get("unresolved_rosters"):
                say("warn", f"{frep['unresolved_rosters']:,} of those lineups held "
                            f"a player the projections file does not list, so they "
                            f"were skipped.")

    pool_names = read_sharp(o.get("pool") or "")
    core_names = read_sharp(o.get("cores") or "")
    for p in players:
        n = normalize_name(p.name)
        p.core = n in core_names
        p.in_pool = p.core or (n in pool_names)
    if pool_names or core_names:
        say("info", f"Sharp's sheet: {sum(1 for p in players if p.core)} cores, "
                    f"{sum(1 for p in players if p.in_pool)} in pool.")
        # A name that matches nobody is silent otherwise: the sheet just comes
        # back smaller than you typed. That matters more now the sheet can be
        # pasted as one comma-separated line, where a typo or a stray field
        # looks exactly like a name that did not make this slate.
        known = {normalize_name(p.name) for p in players}
        missed = sorted((pool_names | core_names) - known)
        if missed:
            say("warn", f"{len(missed)} name(s) on your sheet match no player on "
                        f"this slate and were ignored: "
                        + ", ".join(missed[:12])
                        + (" …" if len(missed) > 12 else "")
                        + ". Check the spelling, or they are not playing.")

    # The arithmetic check for the per-slot ownership trap. Showdown reports
    # ownership per ROSTER SLOT across two columns on different denominators:
    # flex sums to 500% (five slots), captain to 100% (one). Neither one is
    # "total ownership", and reading the wrong one silently corrupts every
    # leverage and duplication figure — so this runs on every build.
    flex_own = sum(p.ownership for p in players)
    if fmt == "showdown":
        cpt_own = sum(p.cpt_own for p in players)
        ok_own = 450 <= flex_own <= 650 and 550 <= flex_own + cpt_own <= 650
        if not ok_own:
            say("warn",
                f"Ownership: {flex_own:.0f}% across the five flex slots + "
                f"{cpt_own:.0f}% captain = {flex_own + cpt_own:.0f}% over six "
                f"slots. Expected about 500 + 100. Check which ownership column "
                f"was read — they are different quantities.")
    else:
        # Classic has one ownership column and nine roster slots, so it must sum
        # to 900. Anything else means the wrong column was matched, and every
        # leverage and duplication figure downstream would be quietly wrong.
        # Silent when it sums to ~900, loud when it does not: a wrong ownership
        # column makes every leverage and duplication figure downstream wrong,
        # so the failure has to shout. The pass does not.
        ok_own = 800 <= flex_own <= 1000
        if not ok_own:
            say("warn", f"Ownership: {flex_own:.0f}% across nine roster slots. "
                        f"Expected about 900. Check which ownership column was "
                        f"read.")

    sims = _i(o.get("sims"), 4000)
    seed = _i(o.get("seed"), 0)
    n = max(1, _i(o.get("n"), 150))
    # How many of the N come from OUR builder; the rest are re-ranked out of the
    # vendor pool. None/absent means "no preference" and falls back to all-ours,
    # which is what 0 used to mean. 0 now means what it reads as: ZERO from our
    # builder, i.e. an all-vendor set. That set was previously inexpressible —
    # the closest you could type was 1 — which mattered because comparing the
    # two arms at full size is the main experiment this tool exists to run.
    split = o.get("split")
    split = None if split in (None, "") else _i(split, 0)
    # Never build more lineups than there are entries to carry them. Building
    # 150 against a 40-entry DK file used to write the first 40 and drop the
    # rest, which quietly deleted the whole vendor arm and left the diagnostics
    # describing 150 lineups that were never uploaded.
    # Size against the BIGGEST contest in the file, not the total entry count.
    # One download can hold several contests, and each gets its own copy of the
    # ranked lineups — so 150 lineups fill a 150-entry contest and a 150-entry
    # qualifier alike, and summing them to 300 would build twice what is needed.
    biggest = 0
    if dk and dk.get("entries"):
        per = {}
        for e in dk["entries"]:
            per[e.get("contest_id") or ""] = per.get(e.get("contest_id") or "", 0) + 1
        biggest = max(per.values())
        if o.get("smallSets"):
            # Each 20-max takes its own 20 of the ranking (the first the top
            # 20, the next the next 20), so the build needs at least that many.
            biggest = max([v for v in per.values() if v > SMALL_SET] + [0]
                          + [sum(v for v in per.values() if v <= SMALL_SET)])
    if biggest and biggest < n:
        say("warn", f"The biggest contest in the DK file holds {biggest} entries, "
                    f"so building {biggest} lineups, not {n}. Enter or reserve "
                    f"the rest on DK and download again if you want more.")
        if split:          # keep the A/B ratio you asked for, at the new size
            split = max(1, round(split * biggest / n))
        n = biggest
        if split is not None:
            split = min(split, n)

    mat = E.simulate(players, sims=sims, seed=seed)
    bar, sampled = M.field_bar(field, mat, sims, seed=seed) if field else (None, 0)
    idx = M.dupe_index(field) if field else {}
    modelled = M.field_size(field) if field else 0
    # NFL contests of this size fill, so the contest's max entries IS the field
    # size unless told otherwise. Leaving it blank used to mean duplication was
    # measured against the ~50,000 opponents the vendor models instead of the
    # 237,812 that actually enter — understating it by nearly 5x.
    # LineStar, if given, is read for Vegas ONLY. Its projections were tested
    # against actual results and land on r = 0.618 where Stokastic is 0.630 —
    # the same number twice — and every one of its extra columns correlates
    # NEGATIVELY with what Stokastic's projection got wrong, which is regression
    # to the mean, not information. The Vegas lines are the one thing here that
    # Stokastic's showdown export does not carry, and the team split is a bet on
    # game script, so they are logged against every build to be tested later.
    vegas = None
    if (linestar_text or "").strip():
        _ls, lrep = read_linestar(linestar_text)
        if lrep.get("error"):
            say("warn", f"LineStar file: {lrep['error']}")
        else:
            vegas = lrep.get("teams") or None
            if vegas and len(vegas) <= 2:
                say("info", "Vegas, logged for later testing: "
                            + "; ".join(f"{t} {v['implied']:.1f} implied"
                                        for t, v in vegas.items())
                            + (f" | total {list(vegas.values())[0]['total']:.1f}"
                               if list(vegas.values())[0].get("total") else "")
                            + ". Not used in the build.")
            elif vegas:
                say("info", f"Vegas logged for {len(vegas)} teams, for later "
                            f"testing. Not used in the build.")
            if lrep.get("is_results"):
                say("warn", "That LineStar file already has scores in it — it is "
                            "a post-game export. Use it with --grade, not here.")

    field_cap = _i(o.get("fieldCap"), 0)
    fill_pct = _f(o.get("fillPct"), 100.0)
    fill_pct = min(max(fill_pct, 1.0), 100.0)
    expect = _i(o.get("expectEntries"), 0) or int(round(field_cap * fill_pct / 100.0))
    # Raw ratio of real entries to modelled ones. How many opponents actually
    # hold a given roster is no longer a flat share of this — see
    # M.expected_copies, which fits the floor and the slope separately.
    dupe_scale = max(1.0, expect / modelled) if (modelled and expect) else 1.0

    if bar:
        if expect:
            say("info", f"Scaling duplication ×{dupe_scale:.2f} for a "
                        f"{expect:,}-entry field"
                        + (f" ({fill_pct:.0f}% of {field_cap:,})"
                           if field_cap and fill_pct < 100 else "")
                        + ".")
    else:
        say("warn", "No vendor lineup file, so there is no opponent field: "
                    "lineups are ranked on simulated score alone, with no win "
                    "rate and no real duplication estimate.")

    # The sharp's pool is a real build constraint when one is given. On a ~40
    # player showdown board a hard filter is defensible; the brief argued
    # against it only for main slates, where intersecting a 25-name sheet with a
    # 300-player board over-constrains badly.
    raw_off = o.get("maxOffPool")
    if not pool_names:
        off_pool = None
    elif raw_off is None or raw_off == "":
        off_pool = 0          # not specified: a pool means the pool
    elif isinstance(raw_off, str) and raw_off.lower() in ("none", "off", "nolimit"):
        # "No limit" has to MEAN no limit. It used to fall into the same branch
        # as "not set" and become 0 — the strictest setting there is, the exact
        # opposite of what the option says. Note the ordering: an unset CLI flag
        # arrives as the None OBJECT and must not be read as the word "none".
        off_pool = None
    else:
        off_pool = _i(raw_off, 0)
    if pool_names and off_pool == 0 and fmt == "classic":
        need_off, short, cheapest = _pool_gaps(players, _f(o.get("minProj"), M.MIN_PROJ))
        if not need_off and cheapest > SALARY_CAP:
            off_pool = None
            say("warn", f"Your pool covers every seat, but the cheapest legal "
                        f"roster it allows costs ${cheapest:,} — over the "
                        f"${SALARY_CAP:,} cap. Treating it as a shortlist rather "
                        f"than a hard filter. Your cores still get their "
                        f"guaranteed share.")
        elif need_off:
            # A sheet that cannot fill nine seats is a shortlist, not a build
            # constraint, and any partial allowance would be a number invented
            # here rather than one the sharp meant. Drop the constraint and say
            # so — the cores keep their guaranteed floors, which is where the
            # conviction actually lives.
            off_pool = None
            say("warn", (("Your pool is short of " + ", ".join(short) + ", so ")
                         if short else "Your pool cannot fill all nine seats, so ")
                        + f"it only covers {C.ROSTER_SIZE - need_off} of "
                          f"{C.ROSTER_SIZE}. Treating it as a shortlist rather "
                          f"than a hard filter. Your cores still get their "
                          f"guaranteed share.")
    if pool_names and off_pool == 0 and fmt == "showdown":
        sal = sorted(p.salary for p in players
                     if p.in_pool and p.proj > 0 and p.salary > 0)
        if len(sal) < 6:
            off_pool = None
            say("warn", f"Your pool holds only {len(sal)} playable names and a "
                        f"showdown roster needs six. Treating it as a shortlist.")
        else:
            cheapest = int(round(sal[0] * 1.5)) + sum(sal[1:6])
            if cheapest > SALARY_CAP:
                off_pool = None
                say("warn", f"The cheapest legal roster your pool allows costs "
                            f"${cheapest:,} — over the ${SALARY_CAP:,} cap. "
                            f"Treating it as a shortlist.")
    if pool_names and off_pool is not None:
        pass   # restates your own maxOffPool setting; the exposure table shows it

    # Main-slate pool additions. Both lists go into the ordinary pool, so
    # either arm can pick them; neither gets a dedicated lineup. Chosen here,
    # applied after the notes, so the notes describe the sheet as typed.
    value_adds, owned_adds, owned_qbs = [], [], []
    if fmt == "classic" and pool_names:
        min_p = _f(o.get("minProj"), M.MIN_PROJ)
        if o.get("valueAdds", "on") != "off":
            value_adds = _value_adds(players, min_p)
        owned = _pool_gaps_owned(players, min_p,
                                 skip={p.dk_id for p in value_adds})
        top, owned_qbs = owned[:GAP_TOP_OWNED], owned[GAP_TOP_OWNED:]
        if o.get("ownedAdds", "off") == "on":
            owned_adds = top
        else:
            owned_qbs = owned            # advice only: the whole list
    auto_ids = {p.dk_id for p in value_adds + owned_adds}

    if pool_names:
        # Everything the SHEET is missing, in one place: plays with upside it
        # does not list, and pass-catchers it lists whose quarterback it does
        # not. Both are "add this to the pool"; they just fail differently.
        if fmt == "classic":
            orphans = _stack_gaps(players, _f(o.get("minProj"), M.MIN_PROJ))
            if orphans:
                # Ranked by the best pass-catcher stranded, and capped — this
                # note exists to shorten the page, not to add a wall to it. The
                # tail is counted rather than listed; a sheet with fifteen
                # orphaned teams has a bigger problem than any one line can fix.
                rank = sorted(orphans.items(),
                              key=lambda kv: -max(q.proj for q in kv[1][0]))
                bits, extra = [], max(0, len(rank) - STACK_GAP_SHOW)
                for team, (recs, qbs) in rank[:STACK_GAP_SHOW]:
                    who = ", ".join(q.name.strip() for q in recs[:3])
                    if len(recs) > 3:
                        who += f" +{len(recs) - 3}"
                    fix = (" — add " + " or ".join(f"{q.name.strip()} (${q.salary:,})"
                                                   for q in qbs)) if qbs else ""
                    bits.append(f"{team}: {who}{fix}")
                say("good", f"Stack gaps — {len(orphans)} team"
                            + ("" if len(orphans) == 1 else "s")
                            + " with pass-catchers on your sheet and no "
                              "quarterback, so they can only land as unstacked "
                              "filler"
                            + (f" (top {STACK_GAP_SHOW})" if extra else "")
                            + ": " + "; ".join(bits)
                            + (f"; and {extra} more team"
                               + ("" if extra == 1 else "s") if extra else "")
                            + ".")
        if fmt == "classic":
            if owned_qbs:
                say("good", "Pool gaps — not added, your call: "
                            + "; ".join(f"{p.name.strip()} ({p.pos}, "
                                        f"{p.proj:.1f} proj, "
                                        f"{p.ownership:.1f}% owned, "
                                        f"${p.salary:,})" for p in owned_qbs)
                            + ". The field's most-owned plays and QBs projected "
                              f"{GAP_QB_PROJ:.0f}+ that the sheet skipped are "
                              "where the catchable top-1% misses have been. A "
                              "QB you add gets the QB floor if the build would "
                              "leave him out.")
            # A QB with no pass-catcher on the sheet cannot be stacked, so name
            # the partners alongside him rather than after the build.
            for q in owned_adds + owned_qbs:
                if not q.is_qb:
                    continue
                mates = [r for r in players
                         if r.team == q.team and r.pos in ("WR", "TE")
                         and r.proj >= _f(o.get("minProj"), M.MIN_PROJ)]
                if any(r.in_pool or r.core for r in mates):
                    continue
                best = sorted(mates, key=lambda r: -r.proj)[:3]
                if best:
                    say("info", f"{q.name.strip()} has no {q.team} pass-catcher "
                                f"on your sheet, so he cannot be stacked; add "
                                f"one: " + ", ".join(
                                    f"{r.name.strip()} ({r.proj:.0f} proj, "
                                    f"${r.salary:,})" for r in best) + ".")
            gaps = []
        else:
            gaps = _pool_gaps_note(players, mat, sims,
                                   _f(o.get("minProj"), M.MIN_PROJ))
        if gaps:
            shown = gaps[:GAP_SHOW]
            say("good", f"Pool gaps — {len(gaps)} play"
                        + ("" if len(gaps) == 1 else "s")
                        + " with real upside for the position and ownership "
                          "that lags it, NOT on your sheet"
                        + (f" (showing {len(shown)})" if len(gaps) > len(shown) else "")
                        + ": "
                        + "; ".join(f"{p.name.strip()} ({up:.0f} ceiling, top "
                                    f"{100 - cp * 100:.0f}% of {p.pos}s, "
                                    f"{p.ownership:.0f}% owned, ${p.salary:,})"
                                    for p, up, (cp, _op) in shown)
                        + ". That is the whole list, not a sample. Adding a name "
                          "to the POOL only makes him legal, and on a contested "
                          "seat that can mean no lineups at all — make him a "
                          "CORE to guarantee he is used. Your sharp may have "
                          "passed on purpose.")
            # A suggestion you can act on and get nothing from is worse than no
            # suggestion. The main slate stacks every quarterback with at least
            # one of his own pass-catchers, so a suggested QB whose team has
            # none on the sheet cannot be built AT ALL — measured, Josh Allen
            # reached 0 of 4,000 candidates as the only Buffalo name on a
            # 61-player sheet. Say what else has to be added, and name the best
            # partner rather than leaving it to be worked out.
            if fmt == "classic":
                for p, _up, _pc in shown:
                    if not p.is_qb:
                        continue
                    mates = [q for q in players
                             if q.team == p.team and q.pos in ("WR", "TE")
                             and q.proj >= _f(o.get("minProj"), M.MIN_PROJ)]
                    if any(q.in_pool or q.core for q in mates):
                        continue
                    best = sorted(mates, key=lambda q: -q.proj)[:3]
                    say("info", f"{p.name.strip()} has no {p.team} receiver or "
                                f"tight end on this sheet, so he will be built "
                                f"UNSTACKED and ranked on merit like any other "
                                f"lineup. That is taken as your call, not an "
                                f"oversight — add a pass-catcher if you wanted "
                                f"him stacked"
                                + (": " + ", ".join(f"{q.name.strip()} "
                                                    f"({q.proj:.0f} proj, ${q.salary:,})"
                                                    for q in best) if best else "."))
        elif fmt == "showdown":
            say("info", "No pool gaps. On a ~30 player showdown board ownership "
                        "tracks upside closely, so there is rarely anything both "
                        "strong and unowned — expect this line most nights.")

    if value_adds or owned_adds:
        for p in value_adds + owned_adds:
            p.in_pool = True
        show = lambda ps, own: ", ".join(
            f"{p.name.strip()} ({p.pos}, ${p.salary:,}, {p.proj:.1f} proj"
            + (f", {p.ownership:.1f}% owned" if own else "") + ")" for p in ps)
        say("info", "Added to the pool, off your sheet"
            + (f" — most owned: {show(owned_adds, True)}" if owned_adds else "")
            + (f"{';' if owned_adds else ' —'} value at "
               f"${VALUE_ADD_MAX_SAL:,} or less: {show(value_adds, False)}"
               if value_adds else "")
            + ". They are in the pool like any name you typed, for either arm "
              "to use, with no dedicated lineups. Cap one at 0 to drop him.")

    read = {"kdst_cap": None, "both_qb": 0.0, "throwing": 0.0}
    if fmt == "showdown":
        read = E.slate_read(players)
        if read["kdst_cap"] is None:
            say("info", f"Slate read: the two quarterbacks project "
                        f"{read['both_qb']:.1f} between them, below the "
                        f"{E.QB_PASS_LO:.0f} where this starts to bite, so the game "
                        f"reads as a GRIND and kickers and defences are left "
                        f"entirely alone. On the two lowest-passing games in the "
                        f"logged data the winning tier held one in 83% and 78% of "
                        f"its lineups.")
        else:
            say("good", f"Slate read: the two quarterbacks project "
                        f"{read['both_qb']:.1f} between them, {read['throwing']:.0%} "
                        f"of the way to a full pass-first read, so kickers and "
                        f"defences are held to {read['kdst_cap']:.0%} of the set. A "
                        f"defence scores when a drive stalls and is taking the same "
                        f"cheap seat as the receivers that volume feeds. On the two "
                        f"passing games in the logged data the winning tier held one "
                        f"in 6% and 7% of its lineups against a field at ~58%.")
        say("info", "That read is set from four showdowns and is NOT proven. "
                    "QB_PASS_LO, QB_PASS_HI and KDST_CAP_TIGHT in engine.py are "
                    "where to argue with it.")

    n_mine = n if split is None else max(0, min(split, n))
    n_vendor = n - n_mine
    chosen = []
    # Core floors are computed inside the our-arm branch but consumed by the
    # vendor arm and the top-up below, so they have to exist even when that
    # branch never runs. n_mine = 0 (an all-vendor set) is reachable now that
    # --split 0 means what it reads as, and it used to raise here.
    floors = floors_total = None
    core_ids = [p.dk_id for p in players if p.core and p.proj > 0]
    shape_targets = E.SPLIT_TARGETS
    if fmt == "classic":
        shape_targets = _stack_targets(o.get("stackTargets"))
        if o.get("stackTargets") and shape_targets == dict(C.STACK_TARGETS) \
                and not _stack_targets_valid(o.get("stackTargets")):
            say("warn", "The stack-shape boxes did not add up to anything usable, "
                        "so the default 30/50/20 is in force.")
    caps = dict(player_cap=_share(o.get("playerCap"), M.PLAYER_CAP))
    pcaps, cpt_caps, cap_missing, cap_bad = _player_caps(o.get("capPlayers"),
                                                         players)
    if pcaps:
        caps["player_caps"] = pcaps
        shown = ", ".join(
            f"{p.name} {round(pcaps[p.dk_id] * 100)}% "
            f"({max(0, int(round(pcaps[p.dk_id] * n)))} of {n})"
            for p in players if p.dk_id in pcaps)
        say("info", f"Per-player caps in force — {shown}.")
    if cap_missing:
        say("warn", "No player on this slate matches these caps, so they are "
                    "NOT in force: " + "; ".join(cap_missing))
    if cap_bad:
        say("warn", "These cap lines need a name and a percentage, e.g. "
                    "\"Frank Gore Jr. 10\" — ignored: " + "; ".join(cap_bad))
    if fmt == "showdown":
        caps.update(captain_cap=_share(o.get("captainCap"), E.CAPTAIN_CAP),
                    side_cap=_share(o.get("sideCap"), E.SIDE_CAP))
        if cpt_caps:
            caps["captain_caps"] = cpt_caps
            say("info", "Captain caps in force — " + ", ".join(
                f"{p.name} {round(cpt_caps[p.dk_id] * 100)}% as CPT "
                f"({max(0, int(round(cpt_caps[p.dk_id] * n)))} of {n})"
                for p in players if p.dk_id in cpt_caps) + ".")
    elif cpt_caps:
        say("warn", "CPT caps only apply to showdown; on a main slate drop the "
                    "CPT and the line caps the player: " + ", ".join(
                        p.name for p in players if p.dk_id in cpt_caps))
    else:
        caps.update(qb_cap=_share(o.get("qbCap"), C.QB_CAP),
                    dst_cap=_share(o.get("dstCap"), C.DST_CAP))

    # Trial switches, main slate only, both off by default; see classic.py.
    ceil_rank = fmt == "classic" and o.get("ceilingRank", "off") == "on"
    game_w, game_src = {}, ""
    if fmt == "classic" and o.get("gameFirst", "off") == "on":
        game_w, game_src = C.game_weights(players, vegas)
        if game_w:
            top3 = sorted(game_w.items(), key=lambda kv: -kv[1])[:3]
            say("info", f"Game-first (trial): QBs drawn by {game_src}, squared. "
                        "Heaviest: " + ", ".join(f"{t} ×{w:.2f}" for t, w in top3)
                        + ".")
    if ceil_rank:
        say("info", "Ceiling ranking (trial): our arm is ordered on the summed "
                    "ceiling (projection + 0.675 sd) instead of the simulated "
                    "win rate. The vendor arm is unchanged.")

    def rank_forced(lus):
        """Score lineups built around a forced player on the build's objective."""
        if bar:
            M.rank(lus, mat, bar, sims, idx,
                   own_lean=_f(o.get("ownLean"), M.OWN_LEAN),
                   dupe_scale=dupe_scale, field_n=modelled)
        else:
            for lu in lus:
                sc = M.score_lineup(lu, mat, sims)
                d = M.estimated_dupes(lu, idx, scale=dupe_scale, field_n=modelled)
                lu.metrics = {"mean": round(sum(sc) / sims, 2), "dupes": round(d, 2)}
                lu.metrics["score"] = (lu.metrics["mean"]
                                       / (1 + d) ** getattr(M, "DUPE_EXP", 1.0))
        if ceil_rank:            # keeps win/mean/dupes for display, reorders
            C.rank_ceiling(lus)

    qb_floors = {}                       # dk_id -> lineups promised, main slate
    mine_pool, v_rows, tier_moves = None, None, []
    if n_mine:
        rng = __import__("random").Random(seed)
        common = dict(rng=rng, max_off_pool=off_pool,
                      max_leftover=_i(o.get("maxLeftover"), M.MAX_LEFTOVER),
                      min_proj=_f(o.get("minProj"), M.MIN_PROJ))
        if game_w:
            common["qb_weight"] = game_w
        if fmt == "showdown":
            # Only players DK gave a captain id can go in the captain cell. The
            # writer used to fall back to their flex id, which produces a file
            # DK rejects — and the build merely warned, then captained them.
            cpt_pool = [p for p in players
                        if p.proj >= _f(o.get("minProj"), E.MIN_PROJ)
                        and p.salary > 0 and (p.cpt_dk_id or not dk)]
            cands = E.build_candidates(players, max(4000, n_mine * 30),
                                       teams=teams,
                                       cpt_pool=cpt_pool or None, **common)
        else:
            cands = C.build_candidates(
                players, max(4000, n_mine * 30), stack_targets=shape_targets,
                bring_back_share=_share(o.get("bringBack"), C.BRING_BACK_SHARE),
                **common)
        if not cands:
            return {"error": "Built no legal lineups. Check the salaries, "
                             "positions and teams in the projections file"
                             + (" — and whether your pool can cover all nine "
                                "roster slots." if pool_names else "."),
                    "notes": notes}
        dupe_kw = {"field_n": modelled}
        if bar:
            M.rank(cands, mat, bar, sims, idx,
                   own_lean=_f(o.get("ownLean"), M.OWN_LEAN),
                   dupe_scale=dupe_scale, **dupe_kw)
        else:
            # No vendor field, so no bar: rank on the mean, charged for
            # duplication at the format's own exponent (0 on showdown, 1 on main).
            for lu in cands:
                sc = M.score_lineup(lu, mat, sims)
                d = M.estimated_dupes(lu, idx, scale=dupe_scale, **dupe_kw)
                lu.metrics = {"mean": round(sum(sc) / sims, 2), "dupes": round(d, 2)}
                lu.metrics["score"] = lu.metrics["mean"] / (1 + d) ** getattr(M, "DUPE_EXP", 1.0)
            cands.sort(key=lambda l: -l.metrics["score"])
        if ceil_rank:
            C.rank_ceiling(cands)
        # Every core the sharp set is guaranteed a share of the entries, so a
        # conviction pick cannot be squeezed out by the tool's own preferences.
        if core_ids:
            per = max(1, -(-n_mine // (len(core_ids) + 1)))
            floors = {cid: per for cid in core_ids}
            # The second arm and any top-up inherit this arm's counts and work
            # toward the floor for ALL n, which is what the final check tests.
            floors_total = {cid: max(1, -(-n // (len(core_ids) + 1)))
                            for cid in core_ids}
            # The promise is not worth a line — the realised count at the end
            # says whether it was kept, which is the part you can act on.
        if fmt == "showdown":
            chosen += E.select(cands, n_mine, split_targets=shape_targets,
                               core_floors=floors, kdst_cap=read["kdst_cap"], **caps)
        else:
            chosen += C.select(cands, n_mine, stack_targets=shape_targets,
                               core_floors=floors, **caps)
            mine_pool = cands
            # QB floor. A QB on your sheet that the ranking left at zero gets
            # QB_FLOOR of our arm, each lineup built around him by the ordinary
            # builder, so he is stacked with his own pass-catchers like any
            # other QB. Measured 2026-10-12 on 7 main contests: 7 of 11 names
            # added on the tool's own advice came back at 0 of 150, and the
            # three that beat their ownership by a mile were all at zero
            # (Allen 38.7, Bowers 30.6, Winston 29.7). A 4% floor cost nothing
            # measurable: +$16/slate with each build's best lineup removed
            # (CI -3..+37), cashes +0.3. QBs only, by design: forcing the QB
            # brings his receivers with him. Full max-entry sets only, the
            # same line the lottery draws; it was tested at 150.
            if pool_names and n >= E.LOTTERY_MIN_N:
                used = {i for lu in chosen for i in lu.ids()}
                zero = [p for p in players
                        if p.is_qb and (p.in_pool or p.core) and p.proj > 0
                        and p.dk_id not in used and p.dk_id not in auto_ids]
                k = max(1, round(QB_FLOOR * n_mine))
                extra, unbuilt = [], []
                for q in zero:
                    tc = [lu for lu in C.build_candidates(
                              players, 300, stack_targets=shape_targets,
                              bring_back_share=_share(o.get("bringBack"),
                                                      C.BRING_BACK_SHARE),
                              force=q, **common)
                          if q.dk_id in lu.ids()]
                    if not tc:
                        unbuilt.append(q.name)
                        continue
                    rank_forced(tc)
                    extra += tc
                    qb_floors[q.dk_id] = k
                if qb_floors:
                    # Re-select the whole arm with the floors in force, so the
                    # floored lineups come in under the same caps, overlap and
                    # stack quotas, and push out the weakest rather than the
                    # last rows.
                    mine_pool = sorted(cands + extra,
                                       key=lambda l: -l.metrics.get("score", 0.0))
                    chosen = C.select(
                        mine_pool, n_mine, stack_targets=shape_targets,
                        core_floors={**(floors or {}), **qb_floors}, **caps)
                    got_n = {q: sum(1 for lu in chosen if q in lu.ids())
                             for q in qb_floors}
                    say("info", "QB floor: " + ", ".join(
                        f"{p.name} {got_n[p.dk_id]}" for p in players
                        if p.dk_id in qb_floors)
                        + f" of our {n_mine}. These QBs on your sheet were in "
                          f"no lineup, so each is built in with his own "
                          f"pass-catchers.")
                if unbuilt:
                    say("warn", "QB floor: no legal stacked lineup could be "
                                "built around " + ", ".join(unbuilt)
                                + " from your pool, so they stay at 0.")


    if n_vendor:
        if not field:
            say("warn", f"The vendor half of the split needs the vendor lineup "
                        f"file. Building all {n} from our own builder instead, "
                        f"so every entry still gets a lineup.")
            shape_kw = ({"split_targets": shape_targets} if fmt == "showdown"
                        else {"stack_targets": shape_targets})
            chosen += M.select(cands, n_vendor, core_floors=floors_total,
                               prior=chosen, **shape_kw, **caps)
            if len(chosen) < n:
                say("warn", f"Only {len(chosen)} distinct lineups could be built "
                            f"for {n} entries.")
        else:
            # What our own arm already took. Both arms rank the same player pool
            # on the same objective, so they land on the same rosters — a real
            # 75/75 showdown split produced three identical pairs before this.
            # The pool and the cores are your instructions, not our preference,
            # so they have to bind on ALL 150 entries. They used to apply only
            # to our own half while the notes said "every player must come from
            # it" — and 70 of the vendor 75 held off-pool players.
            vfield = field
            # Their lineups can captain a player DK gave no captain id — the
            # writer would then put his flex id in the captain cell, which DK
            # rejects. Drop those rosters rather than let the whole file fail
            # the gate below.
            if fmt == "showdown" and dk:
                before = len(vfield)
                vfield = [e for e in vfield
                          if e.get("cpt") is not None and e["cpt"].cpt_dk_id]
                if len(vfield) < before:
                    say("info", f"Skipped {before - len(vfield):,} of their "
                                f"lineups that captain a player with no DK "
                                f"captain ID.")
            if off_pool is not None:
                def _off(e):
                    ps = ([e["cpt"]] + e["flex"]) if fmt == "showdown" else e["flex"]
                    # Same exemption the builder uses, or their lineups would be
                    # judged against a sheet the sheet was never meant to cover
                    # and almost all of them would be thrown out over a defence.
                    return sum(1 for p in ps if p and not p.in_pool and not p.core
                               and not (fmt == "classic" and C.pool_exempt(p)))
                vfield = [e for e in vfield if _off(e) <= off_pool]
                say("info" if vfield else "warn",
                    f"Vendor pool filtered to your player pool: "
                    f"{len(vfield):,} of {len(field):,} of their lineups qualify.")
                if not vfield:
                    say("warn", "None of their lineups fit your pool, so the "
                                "vendor half is built from ours instead.")
            if vfield and fmt == "showdown":
                chosen += E.vendor_arm(vfield, n_vendor, kdst_cap=read["kdst_cap"],
                                       dupe_scale=dupe_scale,
                                       core_floors=floors_total, prior=chosen,
                                       **caps)
            elif vfield:
                v_rows = vfield
                chosen += C.vendor_arm(vfield, n_vendor, dupe_scale=dupe_scale,
                                       core_floors=floors_total, prior=chosen,
                                       **caps)
            else:
                shape_kw = ({"split_targets": shape_targets} if fmt == "showdown"
                            else {"stack_targets": shape_targets})
                chosen += M.select(cands, n_vendor, core_floors=floors_total,
                                   prior=chosen, **shape_kw, **caps)

    # Top up from our own candidates if either arm came up short — a vendor pool
    # thinned by the pool filter or by missing captain IDs can leave entries
    # with no lineup at all, and an entry with no lineup is an entry that scores
    # zero. This is the last chance to notice.
    if len(chosen) < n and n_mine and cands:
        shape_kw = ({"split_targets": shape_targets} if fmt == "showdown"
                    else {"stack_targets": shape_targets})
        need = n - len(chosen)
        chosen += M.select(cands, need, core_floors=floors_total, prior=chosen,
                           **shape_kw, **caps)
        say("info", f"Topped up {need} entries from our own builder to cover "
                    f"all {n}.")

    # Tier leverage (main slate, on by default). Reads the finished set, then
    # re-runs the same selections with the chalk capped and his projection-
    # matched tier-mates floored, so the group's total exposure is unchanged.
    if (fmt == "classic" and mine_pool and chosen
            and o.get("tierLeverage", "on") != "off"):
        t_caps, t_floors, tier_moves = _tier_leverage(players, chosen, n, pcaps)
        if t_floors:
            pc = dict(caps.get("player_caps") or {})
            for i, c in t_caps.items():
                pc[i] = min(pc.get(i, 1.0), c / n)
            caps2 = {**caps, "player_caps": pc}
            fl_mine = {**(floors or {}), **qb_floors,
                       **{i: max(1, round(v * n_mine / n))
                          for i, v in t_floors.items()}}
            fl_all = {**(floors_total or {}), **t_floors}
            # A floored mate needs lineups built around him to choose from, the
            # way the QB floor and the lottery get theirs: the ordinary builder
            # with him seeded, so every normal rule still applies.
            by_id = {p.dk_id: p for p in players}
            extra_t = []
            for i in t_floors:
                tc = [lu for lu in C.build_candidates(
                          players, 300, stack_targets=shape_targets,
                          bring_back_share=_share(o.get("bringBack"),
                                                  C.BRING_BACK_SHARE),
                          force=by_id[i], **common)
                      if i in lu.ids()]
                if tc:
                    rank_forced(tc)
                    extra_t += tc
            pool2 = sorted(mine_pool + extra_t,
                           key=lambda l: -l.metrics.get("score", 0.0))
            redo = C.select(pool2, n_mine, stack_targets=shape_targets,
                            core_floors=fl_mine, **caps2)
            if n_vendor:
                redo += (C.vendor_arm(v_rows, n_vendor, dupe_scale=dupe_scale,
                                      core_floors=fl_all, prior=redo, **caps2)
                         if v_rows else
                         M.select(pool2, n_vendor, core_floors=fl_all, prior=redo,
                                  stack_targets=shape_targets, **caps2))
            if len(redo) < n:
                redo += M.select(pool2, n - len(redo), core_floors=fl_all,
                                 prior=redo, stack_targets=shape_targets, **caps2)
            if len(redo) >= len(chosen):
                chosen = redo
                after = {}
                for lu in chosen:
                    for i in lu.ids():
                        after[i] = after.get(i, 0) + 1
                say("info", "Tier leverage: " + "; ".join(
                    f"{p.name.strip()} {was}→{after.get(p.dk_id, 0)} "
                    f"({p.ownership:.0f}% owned)" for p, was, _t in tier_moves)
                    + f" of {len(chosen)}. Near-equal tier-mates (same position, "
                      f"${TIER_MIN_SALARY:,}+, within ${TIER_BAND} and "
                      f"{TIER_MATCH:.0%} projection): the chalk's excess over his "
                      f"field share goes to the under-owned mate. Turn off with "
                      f"tierLeverage=off.")
            else:
                tier_moves = []

    # Lottery tickets. Runs LAST, once both arms and the top-up are in, because
    # "nobody used him" is a question about the whole entered set rather than
    # about one arm. BOTH formats — a main slate has far more places for a
    # pooled player to vanish than a 30-man showdown board, so if anything it
    # needs this more. Only on a full max-entry set: below 150 the entries are
    # too few to spare five, and the pool is what the user typed, so taking
    # someone off the sheet is the control.
    lotto_keys = set()                   # which entries are tickets, for the log
    if (pool_names and n_mine and cands and o.get("lottery", "on") != "off"
            and len(chosen) >= E.LOTTERY_MIN_N):
        take, leftover = E.lottery_targets(
            chosen, {p.dk_id: p for p in players
                     if p.in_pool and p.proj > 0 and p.dk_id not in auto_ids})
        got, stuck, tickets, tcache = [], [], [], {}
        seen = {lu.key() for lu in chosen}
        for want in take:
            # Built by the ORDINARY builder with one player seeded, the way a
            # core is seeded. Every normal rule still applies — the QB stack
            # and bring-back policy on a main slate, the split shape and
            # captain pool on showdown, position limits, the salary rail, the
            # pool. A ticket is a normal lineup that happens to contain him,
            # not a special case with its own physics.
            if want.dk_id not in tcache:
                tcache[want.dk_id] = (
                    E.build_candidates(players, 600, teams=teams,
                                       cpt_pool=cpt_pool or None, force=want,
                                       **common)
                    if fmt == "showdown" else
                    C.build_candidates(
                        players, 600, stack_targets=shape_targets,
                        bring_back_share=_share(o.get("bringBack"),
                                                C.BRING_BACK_SHARE),
                        force=want, **common))
            # `seen` grows as tickets are taken, so a player given a second
            # ticket gets a DIFFERENT roster rather than the same one twice.
            tc = [lu for lu in tcache[want.dk_id]
                  if want.dk_id in lu.ids() and lu.key() not in seen]
            if not tc:
                stuck.append(want.name)
                continue
            rank_forced(tc)
            best = max(tc, key=lambda l: l.metrics.get("score", 0.0))
            seen.add(best.key())
            tickets.append(best)
            got.append(want)

        def show(ps):
            seen_n, out_n = {}, []
            for q in ps:                 # a repeat reads as "x2", not twice
                if q.name not in seen_n:
                    seen_n[q.name] = len(out_n)
                    out_n.append([q, 1])
                else:
                    out_n[seen_n[q.name]][1] += 1
            return ", ".join(f"{q.name} ${q.salary:,}"
                             + (f" x{c}" if c > 1 else "") for q, c in out_n)

        if tickets:                      # spend our arm's weakest on them
            # OUR arm's weakest, by its own score. This used to be the last k
            # rows of the set, and the vendor arm sits after ours, so every
            # ticket replaced a vendor lineup (the week-4 check-in caught it
            # from the 80/70 arm counts). A lineup holding a core goes last, so
            # a ticket cannot cost a core its floor; vendor rows only if our
            # arm is somehow shorter than the ticket count.
            ours = sorted((i for i, lu in enumerate(chosen) if lu.source == "mine"),
                          key=lambda i: (any(p.core or p.dk_id in qb_floors
                                             for p in chosen[i].players),
                                         chosen[i].metrics.get("score", 0.0)))
            drop = set(ours[:len(tickets)])
            if len(drop) < len(tickets):
                rest = [i for i in range(len(chosen)) if i not in drop]
                drop |= set(rest[len(rest) - (len(tickets) - len(drop)):])
            chosen = [lu for i, lu in enumerate(chosen) if i not in drop] + tickets
            lotto_keys = {lu.key() for lu in tickets}
            # WHO GOT ONE is the line that matters. These are the players the
            # rest of the set never touched, so this is the first and only
            # place they appear. If one of them is somebody you looked at and
            # passed on, the fix is to take him off the pool — which is why the
            # queue behind them is on the same line.
            msg = (f"Lottery: {len(tickets)} lineup(s), one punt each, went to "
                   + show(got) + ".")
            msg += ((" Next in line if you drop one: " + show(leftover) + ".")
                    if leftover else
                    " Nobody else was missed, so dropping one just hands the "
                    "lineup back to the normal build.")
            say("info", msg)
        elif leftover:
            say("info", "No lottery ticket could be placed. Missed by every "
                        "entry: " + show(leftover) + ".")
        if stuck:
            say("warn", "No legal lineup could be built around "
                        + ", ".join(stuck)
                        + " under the normal rules — salary, the split shapes, "
                          "or your pool.")

    # The caps are enforced per arm, so the number that matters — what lands in
    # the uploaded file across both arms and the top-up — is checked HERE, once,
    # against what you typed. A cap that could not be met is reported to the
    # lineup rather than left for you to find in the exposure table.
    if pcaps and chosen:
        real = {}
        for lu in chosen:
            for p in lu.players:
                real[p.dk_id] = real.get(p.dk_id, 0) + 1
        over = [(p, real.get(p.dk_id, 0), int(round(pcaps[p.dk_id] * len(chosen))))
                for p in players if p.dk_id in pcaps
                and real.get(p.dk_id, 0) > int(round(pcaps[p.dk_id] * len(chosen)))]
        if over:
            say("warn", "The board could not fill the set under your caps, so "
                        "these ran over: " + ", ".join(
                            f"{p.name} {got} of {len(chosen)} against {want}"
                            for p, got, want in sorted(over, key=lambda x: -x[1])))

    if fmt == "showdown" and cpt_caps and chosen:
        real = {}
        for lu in chosen:
            real[lu.cpt.dk_id] = real.get(lu.cpt.dk_id, 0) + 1
        over = [(p, real.get(p.dk_id, 0), int(round(cpt_caps[p.dk_id] * len(chosen))))
                for p in players if p.dk_id in cpt_caps
                and real.get(p.dk_id, 0) > int(round(cpt_caps[p.dk_id] * len(chosen)))]
        if over:
            say("warn", "These captains ran over their CPT cap: " + ", ".join(
                f"{p.name} {got} of {len(chosen)} against {want}"
                for p, got, want in over)
                + ". The lottery tickets are built after the caps and can add a "
                  "few; everything else holds the cap.")

    if not chosen:
        return {"error": "No lineups produced.", "notes": notes}
    if len(chosen) < n:
        say("warn", f"Only {len(chosen)} lineups could be built for {n} entries. "
                    f"The remaining entries will have no lineup and score zero — "
                    f"widen the pool or lower the minimum projection.")

    # Did the core floors hold across ALL the entries, not just our own half?
    # Never assume they did. The one failure this tool has been bitten by twice
    # is a core landing in a fraction of the entries the user was told it would,
    # and it fails QUIETLY — the top-up loop stops when no legal swap exists and
    # says nothing. So check the finished set, name the player, say how short.
    if core_ids:
        want = max(1, -(-n // (len(core_ids) + 1)))
        short = []
        for p in players:
            if not p.core or p.proj <= 0:
                continue
            got = sum(1 for lu in chosen if p.dk_id in lu.ids())
            if got < want:
                short.append(f"{p.name.strip()} is in {got} of {len(chosen)}, "
                             f"not {want}")
        if short:
            say("warn", "A core could not be given its full share — "
                        + "; ".join(short) + ". Usually the pool, the salary cap "
                        "or the stack rules leave nowhere legal to put them.")
        else:
            say("good", f"Every core is in at least {want} of {len(chosen)} "
                        f"entries.")
        # Did the floor actually DO anything? A core the ranking already wanted
        # past its floor is a setting that changed nothing, and that is invisible
        # otherwise — the build reports a guarantee met either way. It matters
        # because the two cases mean opposite things: a core sitting near its
        # floor is being carried by the guarantee, and one far above it would
        # have been there regardless. Measured on the real slate, naming the
        # chalk as cores moved one of three players; naming three the ranking
        # disliked moved all three by 20 to 30 entries each.
        held = []
        for p in players:
            if not p.core or p.proj <= 0:
                continue
            got = sum(1 for lu in chosen if p.dk_id in lu.ids())
            held.append((p.name.strip(), got,
                         "carried by the floor" if got <= want * 1.25
                         else "wanted anyway"))
        if held:
            say("info", "What the cores changed: "
                        + "; ".join(f"{nm} in {got} of {len(chosen)} — {why}"
                                    for nm, got, why in held)
                        + ". A core only moves a player the ranking would "
                          "otherwise under-use; on one it already likes, the "
                          "setting is close to inert.")


    # Belt and braces. Every path above dedupes, but this is the one error that
    # is invisible in the output and costs a real entry, so it is checked on the
    # finished set rather than trusted.
    keys = [lu.key() for lu in chosen]
    dupes = len(keys) - len(set(keys))
    if dupes:
        say("warn", f"{dupes} of these {len(chosen)} entries duplicate another "
                    f"one exactly. That should not happen — do not upload until "
                    f"it is looked at.")
    else:
        pass                       # folded into the one tick at the end

    # Where these entries sit against the actual opponents, on the two axes the
    # brief says decide a main slate. Ownership is the least-trusted finding in
    # the whole report, so the honest thing is to SHOW the size of the bet being
    # made rather than bake a direction in and stay quiet about it.
    if field:
        # Count the field's ownership over the same slots ours is counted over.
        # A showdown captain carries his OWN ownership number on a different
        # denominator, and leaving it out of the field's total while keeping it
        # in ours compared a six-slot sum against a five-slot one — which made
        # these lineups look far chalkier against the field than they are.
        def _own_of(e):
            flex = sum(p.ownership for p in (e.get("flex") or []))
            cpt = e.get("cpt")
            return flex + (cpt.cpt_own if cpt is not None else 0.0)
        f_own = sorted(_own_of(e) for e in field)
        if f_own:
            mine_own = sum(lu.own_sum for lu in chosen) / len(chosen)
            pct = 100.0 * sum(1 for v in f_own if v < mine_own) / len(f_own)
            # Silent in the normal band. Outside it you are making a large bet on
        # one direction and that is worth interrupting for.
        if not 10 <= pct <= 90:
            say("warn",
                f"Ownership: your lineups average {mine_own:.0f}% against the "
                f"field's {f_own[len(f_own) // 2]:.0f}% median, which is higher "
                f"than {pct:.0f}% of the field. That is a large bet on one "
                f"direction; the ownership lean setting is what moves it.")
    # "Off-sheet additions" — who the builder reached for outside the sheet —
    # lived here and is gone. It described what the build DID, which the
    # exposure table already shows by name. What is worth a line before the
    # build is what the sheet is MISSING, and that is the pool-gaps note.

    field_sides = _field_sides(field, fmt) if field else None
    if field_sides:
        ours = {}
        for lu in chosen:
            ours[lu.major_side() or "even"] = ours.get(lu.major_side() or "even", 0) + 1
        say("info", "Which side you are on, yours vs the field: " + "; ".join(
            f"{k} {100.0 * ours.get(k, 0) / len(chosen):.0f}% vs {field_sides.get(k, 0.0):.0f}%"
            for k in sorted(set(ours) | set(field_sides))))
        lean = max((v for k, v in field_sides.items() if k != "even"), default=0.0)
        light = min((v for k, v in field_sides.items() if k != "even"), default=0.0)
        if lean >= 2.0 * max(light, 0.1):
            heavy = max((k for k in field_sides if k != "even"),
                        key=lambda k: field_sides[k])
            thin = min((k for k in field_sides if k != "even"),
                       key=lambda k: field_sides[k])
            # Said plainly and then left alone. This is the leverage number and
            # it is the one thing about the side question that is knowable
            # before lock, but two showdown slates is not enough to act on, so
            # the tool reports it and the call stays yours.
            say("info", f"The field is {lean:.0f}% on {heavy} against "
                        f"{light:.0f}% on {thin}. Your entries are capped at an "
                        f"even split, so you are not following that bet — but "
                        f"nothing here is fading it either. Raise --side-cap "
                        f"toward 1.0 to let a lean through.")

    if fmt == "classic" and field:
        def _depth(ps):
            q = next((p for p in ps if p.is_qb), None)
            return 0 if not q else sum(
                1 for p in ps if p is not q and p.team == q.team
                and p.pos in ("WR", "TE"))
        fd, n_f = {}, 0
        for e in field:
            ps = e.get("flex") or []
            if len(ps) == C.ROSTER_SIZE:
                fd[_depth(ps)] = fd.get(_depth(ps), 0) + 1
                n_f += 1
        if n_f:
            mine = {}
            for lu in chosen:
                mine[lu.stack_depth()] = mine.get(lu.stack_depth(), 0) + 1
            say("info", "Stack depth, yours vs the field: " + "; ".join(
                f"QB+{d} {100.0 * mine.get(d, 0) / len(chosen):.0f}% "
                f"vs {100.0 * fd.get(d, 0) / n_f:.0f}%"
                for d in sorted(set(mine) | set(fd))))

    settings = {"n": n, "split": split, "sims": sims, "seed": seed,
                "format": fmt,
                "ownLean": _f(o.get("ownLean"), M.OWN_LEAN),
                "playerCap": _share(o.get("playerCap"), M.PLAYER_CAP),
                "minProj": _f(o.get("minProj"), M.MIN_PROJ),
                "maxOffPool": off_pool,
                "cores": sorted(core_names), "pool": sorted(pool_names),
                # The week-4 check-in could not test these because they were
                # never written down: the caps you typed, the rails, the read.
                "playerCaps": {p.name: pcaps[p.dk_id]
                               for p in players if p.dk_id in (pcaps or {})},
                "maxLeftover": _i(o.get("maxLeftover"), M.MAX_LEFTOVER),
                "maxOverlap": M.MAX_OVERLAP,
                "lottery": o.get("lottery", "on") != "off",
                "valueAdds": [p.name for p in value_adds],
                "tierLeverage": o.get("tierLeverage", "on") != "off",
                "tierMoves": [[p.name, was, tgt] for p, was, tgt in tier_moves],
                "captainCaps": {p.name: cpt_caps[p.dk_id]
                                for p in players if p.dk_id in cpt_caps},
                # Asked for by the 2026-10-12 midway review, so week 10 can tell
                # builds apart without dating them against the commit log. Name
                # the field file with its type and percent-to-first (e.g.
                # "..._low_10.csv") and this records which one was used.
                "fileNames": {k: str(v)[:120] for k, v in
                              (o.get("fileNames") or {}).items() if v},
                "vendorSignal": M.VENDOR_SIGNAL,
                "sim": {k: getattr(E, k) for k in
                        ("GAME_SD", "TEAM_SD", "PASS_SD", "RUSH_SD",
                         "SUB_SD_RB", "SUB_SD_REC", "DST_OPP", "DST_OPP_PASS")},
                "captainSalaryFloor": None,     # no rail yet (theory T1)
                "ownedAdds": [p.name for p in owned_adds],
                "ceilingRank": ceil_rank,
                "gameFirst": game_src or False,
                "inputsDir": o.get("_inputsDir"),
                "qbFloor": {p.name: qb_floors[p.dk_id]
                            for p in players if p.dk_id in qb_floors}}
    if fmt == "showdown":
        settings.update({"captainCap": caps["captain_cap"],
                         "sideCap": caps["side_cap"],
                         "splitTargets": shape_targets,
                         "slateRead": {"both_qb": round(read["both_qb"], 2),
                                       "throwing": round(read["throwing"], 3),
                                       "kdst_cap": read["kdst_cap"]}})
    else:
        settings.update({"qbCap": caps["qb_cap"], "dstCap": caps["dst_cap"],
                         "stackTargets": {str(k): v for k, v in shape_targets.items()},
                         "bringBack": _share(o.get("bringBack"), C.BRING_BACK_SHARE)})
    meta = {
        "slate": datetime.now().astimezone().date().isoformat(),
        "format": fmt,
        "code": _CODE_VERSION,
        "lottery_keys": lotto_keys,
        "notes": notes,
        "settings": settings,
        "contest_state": {"field_cap": field_cap or None,
                          "fill_pct": fill_pct,
                          "expect_entries": expect or None,
                          "vendor_field_modelled": modelled,
                          "dupe_scale": round(dupe_scale, 3),
                          "field_sides": field_sides,
                          "vegas": vegas},
    }

    dk_csv = None
    if dk and dk["entries"]:
        if len(dk["slots"]) != len(_roster(chosen[0], fmt)):
            say("warn", f"The DK file has {len(dk['slots'])} roster slots but a "
                        f"{fmt} lineup has {len(_roster(chosen[0], fmt))} — no "
                        f"upload file written. Is that the entries export for "
                        f"this slate?")
        else:
            contests = _contests(dk["entries"])
            if len(contests) > 1:
                say("info", f"{len(contests)} contests in this DK file"
                            + (". Each 20-max takes the next block of the "
                               "ranking (the first the top 20); bigger contests "
                               "take the top: " if o.get("smallSets") else
                               f". The same {len(chosen)} lineups go into each — "
                               f"separate prize pools, so a lineup entered in "
                               f"both is two shots at first place, not a "
                               f"duplicate: ")
                            + "; ".join(f"{len(ents)} entries in {name or cid}"
                                        for cid, name, ents in contests))
            short = [(name or cid, len(ents)) for cid, name, ents in contests
                     if len(ents) > len(chosen)]
            for name, have in short:
                say("warn", f"{name} has {have} entries but only {len(chosen)} "
                            f"lineups were built — {have - len(chosen)} of its "
                            f"entries will have no lineup. Raise the lineup count "
                            f"to fill it.")
            pairs = _assign(contests, chosen, slices=bool(o.get("smallSets")))
            ents = [e for e, _lu in pairs]
            rostered = [lu for _e, lu in pairs]
            header = ("Entry ID,Contest Name,Contest ID,Entry Fee,"
                      + ",".join(dk["slots"]))
            # Check the finished rows before there is a file to download. A file
            # DK bounces is worse than no file: you find out at lock, with no
            # time to rebuild.
            problems = _check_upload(ents, rostered, dk["slots"], fmt, dk)
            if problems:
                say("warn", f"NOT writing an upload file — {len(problems)} "
                            f"problem(s) DraftKings would reject:")
                for line in problems[:12]:
                    say("warn", "    " + line)
                if len(problems) > 12:
                    say("warn", f"    …and {len(problems) - 12} more.")
                say("warn", "Fix the input files and build again. Almost always "
                            "this means a player's name differs between the "
                            "Stokastic and DK exports — re-download both.")
            else:
                dk_csv = _dk_rows(ents, rostered, header, fmt)
                say("good", f"Upload file checked: {len(ents)} rows"
                            + (f" across {len(contests)} contests"
                               if len(contests) > 1 else "")
                            + f", every player ID valid for its slot, no repeats, "
                              f"none over the cap.")
                meta["entry_ids"] = [e["entry_id"] for e in ents]
                meta["contest_id"] = ents[0]["contest_id"]
                # One log row per ENTRY, each with its own contest (Nov 9: every
                # row used to carry the first contest's id, and the rows were
                # the 150 lineups paired with the first 150 entry ids, so a
                # 20-max block listed first shifted every mini row).
                meta["contest_ids"] = [e["contest_id"] for e in ents]
                meta["log_lineups"] = rostered
                meta["contests"] = [{"id": cid, "name": name, "entries": len(es),
                                     "fee": es[0].get("fee") if es else None,
                                     "size": contest_size(name, es[0].get("fee")
                                                          if es else "")}
                                    for cid, name, es in contests]
                meta["entry_fees"] = [e.get("fee") for e in ents]
                # The duplicate estimate per entry, at THAT contest's size. The
                # build's own estimate uses the biggest ticked contest, which
                # over-stated 20-max copies 1.7-2.8x on 11-8. On showdown it is
                # a logged number only (DUPE_EXP 0: the ranking ignores it), so
                # this changes no lineup.
                size_of_c = {c["id"]: c["size"] for c in meta["contests"]}
                ent_metrics = []
                for e, lu in zip(ents, rostered):
                    mx = dict(lu.metrics)
                    sz = size_of_c.get(e["contest_id"]) or 0
                    if sz and modelled:
                        mx["dupes"] = round(M.estimated_dupes(
                            lu, idx, scale=max(1.0, sz / modelled),
                            field_n=modelled), 2)
                    mx["contestSize"] = sz or None
                    ent_metrics.append(mx)
                meta["entry_metrics"] = ent_metrics
    else:
        say("warn", "No DK entries file, so there is no uploadable CSV — that "
                    "export is the only source of your Entry IDs and DK's "
                    "per-slot player IDs.")

    # One tick for everything that silently worked. Six notes used to say this
    # between them — the column map, the skipped columns, the de-duplicated
    # rows, the format, the ownership sum and "all entries are distinct". None
    # of them is actionable when it passes, and each failure still shouts on its
    # own line above. So: pass quietly, fail loudly.
    distinct = len({lu.key() for lu in chosen})
    dupes = len(chosen) - distinct
    dup_rows = len(rep.get("duplicate_rows") or [])
    say("good" if not dupes else "warn",
        ("✓ " if not dupes else "")
        + f"{'Showdown' if fmt == 'showdown' else 'Main'} · "
        + f"{rep['players']} players read"
        + (f" ({dup_rows} duplicate row(s) merged)" if dup_rows else "")
        + f" · {len(chosen)} lineups, "
        + (f"all distinct" if not dupes else f"{dupes} REPEATED"))

    meta["built"] = chosen
    _log(meta.get("log_lineups") or chosen, meta)

    arms, shapes, heads = {}, {}, {}
    for lu in chosen:
        arms[lu.source] = arms.get(lu.source, 0) + 1
        if fmt == "showdown":
            shapes[lu.split_label()] = shapes.get(lu.split_label(), 0) + 1
            head = lu.cpt
        else:
            key = f"QB+{lu.stack_depth()}"
            shapes[key] = shapes.get(key, 0) + 1
            head = lu.qb()
        if head is not None:
            heads[head.name.strip()] = heads.get(head.name.strip(), 0) + 1
    return {
        "notes": notes,
        "format": fmt,
        "teams": teams,
        "summary": {
            "n": len(chosen), "arms": arms,
            "headLabel": "captains" if fmt == "showdown" else "QBs",
            "shapeLabel": "team split" if fmt == "showdown" else "stack",
            "splits": dict(sorted(shapes.items(), reverse=True)),
            "captains": len(heads),
            "topCaptains": sorted(heads.items(), key=lambda kv: -kv[1])[:6],
            "salaryLo": min(lu.salary for lu in chosen),
            "salaryHi": max(lu.salary for lu in chosen),
            "projAvg": round(sum(lu.proj for lu in chosen) / len(chosen), 1),
            "ownAvg": round(sum(lu.own_sum for lu in chosen) / len(chosen), 1),
            "dupeAvg": round(sum(lu.metrics.get("dupes", 0) for lu in chosen)
                             / len(chosen), 2),
        },
        "exposure": _exposure(chosen, fmt, players, _field_cpt_share(field)
                              if fmt == "showdown" else None),
        "lineups": [_lineup_payload(lu, fmt) for lu in chosen],
        "dkCsv": dk_csv,
        "logPath": LOG_PATH,
    }


def _res(v):
    """The result columns, appended to a stats line only when they exist."""
    if "best_rank" not in v:
        return ""
    out = f"  | best #{v['best_rank']:,}  med {v['median_pct']:.0f}%"
    if "cash_rate" in v:
        out += f"  cash {v['cashed']}/{v['n']} ({v['cash_rate']:.0f}%)  ${v['paid']:,.0f}"
    if "copies_median" in v:
        out += f"  copies {v['copies_median']}/{v['copies_max']}"
    return out


def grade(results_text, slate=None, standings_text="", ladder=None):
    """Score already-logged entries against actual results. -> report dict

    This is the only way any of the construction beliefs in this tool ever get
    settled. Every one of them — the 5-1 team split, the QB+3 stack, the
    bring-back share, the ownership lean — was measured inside the vendor's own
    SIMULATION, which is a model of the field and not the field. One real slate
    already disagreed with the biggest of them by a factor of four in the wrong
    direction, and one slate is not evidence either. Six to ten of these is.

    The LineStar export doubles as the results file: its Scored column is actual
    fantasy points, which nothing in the Stokastic exports carries after the
    fact.

    Pass `standings_text` (DK's contest standings export) and the whole thing
    becomes evidence instead of a points summary. Raw points cannot settle
    anything: an entry is good or bad only relative to the field that beat it,
    and the field is in that file and nowhere else. With it, every entry gets
    its real RANK, its percentile, whether it CASHED, and how many opponents
    actually held the same roster — which is the only measurement of
    duplication that is not a model of itself. `ladder`, if supplied, turns
    rank into dollars; without it everything except the money columns still
    works.
    """
    stand, srep, spts = [], {}, []
    if (standings_text or "").strip():
        stand, srep = read_standings(standings_text)
        if srep.get("error"):
            return {"error": f"Standings file: {srep['error']}"}
        spts = srep.get("points_sorted") or []
    by_entry = {e["entry_id"]: e for e in stand if e.get("entry_id")}

    res, rep = read_linestar(results_text or "")
    if rep.get("error"):
        return {"error": f"Results file: {rep['error']}"}
    if not rep.get("is_results"):
        return {"error": "That LineStar file has no scores in it yet — it is a "
                         "pre-game export. Download it again after the games."}
    scored = {k: v.get("scored", 0.0) for k, v in res.items()}
    try:
        with open(LOG_PATH, encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
    except OSError:
        return {"error": "No build log yet — nothing to grade."}
    if slate:
        rows = [r for r in rows if r.get("slate") == slate]
        if not rows:
            return {"error": f"No logged entries for {slate}."}
    else:
        # The most recent build this results file actually COVERS, not simply
        # the most recent build. A results file is for one slate; the last thing
        # in the log may be a different slate, or a test run.
        stamps = sorted({r["ts"] for r in rows if r.get("ts")}, reverse=True)
        best = None
        for ts in stamps:
            grp = [r for r in rows if r.get("ts") == ts]
            names = {normalize_name(p["name"])
                     for r in grp for p in (r.get("players") or [])}
            if not names:
                continue
            cover = len(names & set(scored)) / len(names)
            if cover >= 0.9:
                best = grp
                break
            if best is None and cover >= 0.5:
                best = grp             # fall back to the best partial match
        if best is None:
            return {"error": "No build in the log matches that results file — "
                             "its players do not appear in any logged slate. "
                             "Is it the right game?"}
        rows = best
    fmt = rows[0].get("format", "showdown")
    graded, unknown = [], set()
    for r in rows:
        ps = r.get("players") or []
        total, ok = 0.0, True
        for i, p in enumerate(ps):
            key = normalize_name(p["name"])
            if key not in scored:
                unknown.add(p["name"])
                ok = False
                break
            mult = 1.5 if (fmt == "showdown" and i == 0) else 1.0
            total += scored[key] * mult
        if ok:
            g = {"score": round(total, 2), "source": r.get("source"),
                 "shape": (r.get("split") or r.get("shape") or "?").split(" |")[0],
                 "side": _logged_side(ps),
                 "entry_id": r.get("entry_id"),
                 "head": r.get("captain") or r.get("qb"),
                 "proj": r.get("proj"), "own": r.get("own_sum")}
            # Where it actually finished. Joined on DK's own Entry ID where the
            # log has one; otherwise placed by score against the field, which
            # is exact for rank even when the entry cannot be identified.
            hit = by_entry.get(str(r.get("entry_id") or "").strip())
            if hit is not None:
                g["rank"] = hit["rank"]
            elif spts:
                g["rank"] = max(1, len(spts) - bisect.bisect_left(spts, total))
            if g.get("rank") and spts:
                g["pct"] = round(100.0 * g["rank"] / len(spts), 2)
                if ladder:
                    g["paid"] = round(ladder(g["rank"]), 2)
                    g["cashed"] = g["paid"] > 0
                key = _roster_key([normalize_name(p["name"]) for p in ps])
                g["copies"] = (srep.get("copies") or {}).get(key, 0)
            graded.append(g)
    if not graded:
        return {"error": "Could not score any logged entry — the results file "
                         "does not cover these players."}
    graded.sort(key=lambda g: -g["score"])
    def stat(rowset):
        sc = sorted((g["score"] for g in rowset), reverse=True)
        out = {"n": len(sc), "best": sc[0], "median": sc[len(sc) // 2],
               "mean": round(sum(sc) / len(sc), 2)}
        # Points describe the entry; rank, cash and dollars describe the
        # RESULT. Only the second set can settle whether a build rule works,
        # so they lead wherever the standings were supplied.
        rk = [g["rank"] for g in rowset if g.get("rank")]
        if rk:
            rk.sort()
            out["best_rank"] = rk[0]
            out["median_pct"] = round(100.0 * rk[len(rk) // 2] / len(spts), 1)
        cash = [g for g in rowset if g.get("cashed") is not None]
        if cash:
            n_cash = sum(1 for g in cash if g["cashed"])
            out["cashed"] = n_cash
            out["cash_rate"] = round(100.0 * n_cash / len(cash), 1)
            out["paid"] = round(sum(g.get("paid") or 0.0 for g in cash), 2)
        cp = [g["copies"] for g in rowset if g.get("copies") is not None]
        if cp:
            cp.sort()
            out["copies_median"] = cp[len(cp) // 2]
            out["copies_max"] = cp[-1]
        return out
    arms, shapes, byside, byhead = {}, {}, {}, {}
    for g in graded:
        arms.setdefault(g["source"] or "?", []).append(g)
        shapes.setdefault(g["shape"] or "?", []).append(g)
        byside.setdefault(g["side"] or "even", []).append(g)
        byhead.setdefault(g["head"] or "?", []).append(g)
    contest = {}
    if spts:
        contest = {"field": len(spts), "winning_score": spts[-1],
                   "median_score": spts[len(spts) // 2],
                   "matched": sum(1 for g in graded if g.get("rank"))}
        if ladder:
            contest["returned"] = round(sum(g.get("paid") or 0.0 for g in graded), 2)
            contest["cashed"] = sum(1 for g in graded if g.get("cashed"))
    return {
        "slate": rows[0].get("slate"), "format": fmt,
        "entries": len(graded),
        "contest": contest or None,
        # Captain is the highest-variance decision in showdown and the one the
        # tool has least evidence on, so it gets its own cut once results exist.
        "by_head": ({k: stat(v) for k, v in sorted(byhead.items())}
                    if spts else None),
        "unscored": sorted(unknown)[:8],
        "overall": stat(graded),
        "by_arm": {k: stat(v) for k, v in sorted(arms.items())},
        "by_shape": {k: stat(v) for k, v in sorted(shapes.items())},
        # Which team you leaned on, against what the field's lean was at build
        # time. One slate says nothing — the pair only becomes an answer across
        # a season, which is why the field's lean is stored per build rather
        # than recomputed later from a file that may be gone.
        "by_side": {k: stat(v) for k, v in sorted(byside.items())},
        "field_sides": rows[0].get("contest_state", {}).get("field_sides"),
        "top": graded[:5],
        "vegas": rows[0].get("contest_state", {}).get("vegas"),
    }


def _describe(kind, text):
    """Read a dropped file just far enough to say what it is.

    A drop slot that silently accepts anything is worse than no slot at all —
    you find out at build time, or not at all. Each file is checked against what
    that slot actually needs and the answer goes straight back to the page.
    """
    text = text or ""
    if not text.strip():
        return {"ok": False, "msg": "that file is empty"}
    try:
        if kind == "proj":
            if "linestarid" in text.split("\n", 1)[0].lower():
                return {"ok": False, "msg": "that is a LineStar export — it goes "
                                            "in slot 4, not here"}
            players, rep = read_projections(text)
            if rep.get("error"):
                return {"ok": False,
                        "msg": f"not a projections export ({rep['error']})"}
            live = [p for p in players if p.proj > 0]
            teams = sorted({p.team for p in live if p.team})
            if not live:
                return {"ok": False, "msg": "no projected players in that file"}
            where = (" @ ".join(teams) if len(teams) <= 2
                     else f"{len(teams)} teams / {len(teams) // 2} games")
            return {"ok": True, "msg": f"{len(live)} players, {where}",
                    "teams": teams,
                    "format": "showdown" if len(teams) <= 2 else "classic"}
        if kind == "field":
            _entries, rep = read_field(text)
            if rep.get("error"):
                return {"ok": False,
                        "msg": f"not a lineups export ({rep['error']})"}
            return {"ok": True, "msg": f"{rep['rows']:,} opponent lineups "
                                       f"({rep.get('format', '?')})",
                    "format": rep.get("format")}
        if kind == "linestar":
            _ls, rep = read_linestar(text)
            if rep.get("error"):
                return {"ok": False,
                        "msg": f"not a LineStar export ({rep['error']})"}
            n_t = len(rep.get("teams") or {})
            if rep.get("is_results"):
                return {"ok": True, "results": True,
                        "msg": f"post-game: {rep['with_scores']} actual scores, "
                               f"{n_t} teams with Vegas"}
            return {"ok": True, "results": False,
                    "msg": f"pre-game: {rep['players']} players, {n_t} teams "
                           f"with Vegas (main slate: the QB game-total range)"}
        if kind == "dk":
            dk = read_dk_entries(text)
            n_e, n_p = len(dk["entries"]), len(dk["pool"])
            if not n_p:
                return {"ok": False, "msg": "no player pool found — is this the "
                                            "DK entries export?"}
            if not n_e:
                return {"ok": False, "msg": f"{n_p} players but no entries — "
                                            f"enter the contest on DK first, "
                                            f"then download again"}
            slots = dk["slots"]
            sd = bool(slots) and slots[0].strip().upper() == "CPT"
            st = _dk_state(text)
            if st["locked"] or st["started"]:
                return {"ok": False, "msg": "downloaded AFTER lock (locked players or "
                                            "started games) — download it again "
                                            "before lock"}
            cs = _contests(dk["entries"])
            big = max(cs, key=lambda c: (len(c[2]), contest_size(c[1], c[2][0].get("fee"))))
            size = contest_size(big[1], big[2][0].get("fee"))
            return {"ok": True, "format": "showdown" if sd else "classic",
                    "teams": sorted(st["teams"]),
                    "contests": [{"id": cid, "name": nm, "entries": len(es),
                                  "size": contest_size(nm, es[0].get("fee"))}
                                 for cid, nm, es in cs],
                    "msg": f"{'showdown' if sd else 'main'} · {len(cs)} contest"
                           + ("s" if len(cs) > 1 else "")
                           + f" · biggest {len(big[2])} entries"
                           + (f" · size {size:,}" if size else "")}
    except Exception as exc:                                 # noqa: BLE001
        return {"ok": False, "msg": f"could not read that file: {exc}"}
    return {"ok": False, "msg": "unknown file kind"}


# ---------------- server ----------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX_HTML, "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path not in ("/api/build", "/api/players", "/api/check",
                             "/api/grade"):
            return self._send(404, json.dumps({"error": "not found"}))
        try:
            length = int(self.headers.get("Content-Length", "0"))
            p = json.loads(self.rfile.read(length) or b"{}")

            # The page asks for the slate's players as soon as the projections
            # file lands, so the pool and core boxes can type-ahead. Parsed
            # server-side deliberately: the column matching already lives here
            # and a second implementation in JS would drift from it.
            if self.path == "/api/players":
                players, rep = read_projections(p.get("proj") or "")
                if rep.get("error"):
                    return self._send(400, json.dumps({"error": rep["error"]}))
                teams = sorted({q.team for q in players if q.team})
                return self._send(200, json.dumps({
                    "teams": teams,
                    "format": "showdown" if len(teams) <= 2 else "classic",
                    "players": [{"name": q.name.strip(), "team": q.team,
                                 "pos": q.pos, "salary": q.salary,
                                 "proj": round(q.proj, 1),
                                 "own": round(q.ownership, 1)}
                                for q in sorted(players, key=lambda x: -x.proj)
                                if q.proj > 0],
                }))

            if self.path == "/api/grade":
                g = grade(p.get("results") or "", p.get("slate"))
                return self._send(400 if g.get("error") else 200, json.dumps(g))

            # Confirm a dropped file is the thing the slot expects, so a wrong
            # or unreadable file says so instead of sitting there looking loaded.
            if self.path == "/api/check":
                return self._send(200, json.dumps(
                    _describe(p.get("kind") or "", p.get("text") or "")))

            if not (p.get("proj") or "").strip():
                return self._send(400, json.dumps(
                    {"error": "Drop the Stokastic projections CSV first."}))
            result = run_build(p.get("proj") or "", p.get("field") or "",
                               p.get("dk") or "", p.get("options") or {},
                               linestar_text=p.get("linestar") or "")
            self._send(400 if result.get("error") else 200, json.dumps(result))
        except Exception as exc:                             # noqa: BLE001
            self._send(500, json.dumps({"error": str(exc)}))


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"NFL optimizer (showdown and main slate) — {url}")
    print("Drop your files in the browser. Ctrl-C here to stop.")
    try:
        webbrowser.open(url)
    except Exception:                                        # noqa: BLE001
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


# ---------------- command line ----------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="DK NFL lineup builder — showdown and main slate")
    ap.add_argument("--proj", help="Stokastic projections CSV")
    ap.add_argument("--field", help="Stokastic lineups CSV (the opponent field)")
    ap.add_argument("--dk", help="DK entries export (needed for an upload file)")
    ap.add_argument("--linestar", help="LineStar export — Vegas lines, logged only")
    ap.add_argument("--grade", help="LineStar POST-GAME export: score the last "
                                    "logged build against actual results")
    ap.add_argument("--grade-slate", help="which logged slate to grade (YYYY-MM-DD)")
    ap.add_argument("--standings", help="DK contest standings export (.csv or "
                                        ".zip). Turns --grade from a points "
                                        "summary into rank, cash and real "
                                        "duplication per entry.")
    ap.add_argument("--prize-pool", type=float, help="contest prize pool, for "
                                                     "dollars per entry")
    ap.add_argument("--first-prize", type=float, help="first place payout")
    ap.add_argument("--paid-from", type=int, help="first rank paying the minimum")
    ap.add_argument("--paid-to", type=int, help="last paid rank")
    ap.add_argument("--pool", help="sharp's pool, one name per line")
    ap.add_argument("--cores", help="sharp's cores, one name per line")
    ap.add_argument("--n", type=int, default=None,
                    help="lineups; default: read from the DK file (the biggest "
                         "ticked contest), 150 without one")
    ap.add_argument("--contests", help="contest IDs to fill, comma separated "
                                       "(default: every contest of 20+ entries)")
    ap.add_argument("--remove", help="late scratches, one name per line")
    ap.add_argument("--floors", help="main slate: minimum lineups, 'Name 2' per line")
    ap.add_argument("--caps", help="per-player caps, 'Name 20' per line")
    ap.add_argument("--prev-build", action="store_true",
                    help="main slate: the Nov 24 build (picks by projected points) "
                         "instead of the Dec 5 pile build")
    ap.add_argument("--old-build", action="store_true",
                    help="main slate: the OLD builder (fallback)")
    ap.add_argument("--split", type=int, default=None,
                    help="entries from OUR builder; the rest come from the "
                         "re-ranked vendor pool. 0 = all vendor, N = all ours, "
                         "omitted = all ours.")
    ap.add_argument("--sims", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--format", choices=("showdown", "classic"), default=None,
                    help="override the auto-detected slate format")
    ap.add_argument("--own-lean", type=float, default=None)
    ap.add_argument("--captain-cap", type=float, default=E.CAPTAIN_CAP)
    ap.add_argument("--side-cap", type=float, default=E.SIDE_CAP,
                    help="showdown: most of your entries that may lean on one "
                         "team (0.50 = neutral, 1 = off)")
    ap.add_argument("--player-cap", type=float, default=None)
    ap.add_argument("--qb-cap", type=float, default=C.QB_CAP)
    ap.add_argument("--dst-cap", type=float, default=C.DST_CAP)
    ap.add_argument("--bring-back", type=float, default=C.BRING_BACK_SHARE)
    ap.add_argument("--stack-targets", default=None,
                    help="classic stack quotas, e.g. 3:45,2:55 (default)")
    ap.add_argument("--max-leftover", type=int, default=None)
    ap.add_argument("--min-proj", type=float, default=None)
    ap.add_argument("--max-off-pool", type=int, default=None)
    ap.add_argument("--field-cap", type=int, default=None,
                    help="contest max entries")
    ap.add_argument("--fill-pct", type=float, default=100.0,
                    help="how full it will get, %% of max (default 100)")
    ap.add_argument("--expect-entries", type=int, default=None)
    ap.add_argument("--out", default="nfl_upload.csv")
    a = ap.parse_args(argv)

    if a.grade:
        lad = payout_ladder(a.prize_pool, a.first_prize, a.paid_from, a.paid_to)
        if a.standings and not lad:
            print("note: standings given without the four payout anchors "
                  "(--prize-pool --first-prize --paid-from --paid-to), so rank "
                  "and duplication are reported but dollars are not.")
        g = grade(_read(a.grade), a.grade_slate, _read(a.standings), lad)
        if g.get("error"):
            print(f"ERROR: {g['error']}")
            return 2
        print(f"\n== {g['entries']} entries graded — {g['slate']} ({g['format']}) ==")
        c = g.get("contest")
        if c:
            line = (f"  contest   {c['field']:,} entries   winner "
                    f"{c['winning_score']:.1f}   median {c['median_score']:.1f}"
                    f"   matched {c['matched']} of {g['entries']}")
            if "returned" in c:
                fees = g["entries"] * 0.5
                line += (f"\n  money     ${c['returned']:,.2f} back on ${fees:,.2f} "
                         f"of entries ({c['returned']/fees:.2f}x)   "
                         f"{c['cashed']} cashed")
            print(line)
        o = g["overall"]
        print(f"  overall   best {o['best']:.1f}  median {o['median']:.1f}  "
              f"mean {o['mean']:.1f}" + _res(o))
        print("  by arm:")
        for k, v in g["by_arm"].items():
            print(f"    {k:<8} n={v['n']:<4} best {v['best']:6.1f}  "
                  f"median {v['median']:6.1f}  mean {v['mean']:6.1f}" + _res(v))
        print("  by shape:")
        for k, v in sorted(g["by_shape"].items(), key=lambda kv: -kv[1]["best"]):
            print(f"    {k:<12} n={v['n']:<4} best {v['best']:6.1f}  "
                  f"median {v['median']:6.1f}  mean {v['mean']:6.1f}" + _res(v))
        if len(g.get("by_side") or {}) > 1:
            fs = g.get("field_sides") or {}
            print("  by side (the field's share of entries in brackets):")
            for k, v in sorted(g["by_side"].items(), key=lambda kv: -kv[1]["best"]):
                shr = f"[field {fs[k]:.0f}%]" if k in fs else ""
                print(f"    {k:<8} n={v['n']:<4} best {v['best']:6.1f}  "
                      f"median {v['median']:6.1f}  mean {v['mean']:6.1f}  {shr}"
                      + _res(v))
        if g.get("by_head"):
            print("  by captain (top 8 by best finish):")
            top8 = sorted(g["by_head"].items(),
                          key=lambda kv: kv[1].get("best_rank", 1 << 30))[:8]
            for k, v in top8:
                print(f"    {str(k)[:20]:<21} n={v['n']:<4} best "
                      f"{v['best']:6.1f}" + _res(v))
        print("  best five:")
        for t in g["top"]:
            extra = ""
            if t.get("rank"):
                extra = f"  #{t['rank']:,} ({t.get('pct', 0):.2f}%)"
                if t.get("copies"):
                    extra += f"  held by {t['copies']}"
                if t.get("paid") is not None:
                    extra += f"  ${t['paid']:,.2f}"
            print(f"    {t['score']:6.1f}  {str(t['shape']):<12} "
                  f"{str(t['head'])[:20]:<21}{extra}")
        if g.get("vegas"):
            print(f"  vegas: {g['vegas']}")
        if g.get("unscored"):
            print(f"  ! no score found for: {', '.join(g['unscored'])}")
        return 0

    if not a.proj:                    # no files named -> open the page
        return serve()

    dk_text = _read(a.dk)
    if a.contests:
        picked = [x.strip() for x in a.contests.split(",") if x.strip()]
    elif dk_text.strip():
        # The page's default: tick every contest of 20 or more entries.
        picked = [cid for cid, _nm, es in _contests(read_dk_entries(dk_text)["entries"])
                  if len(es) >= SMALL_SET]
    else:
        picked = None
    res = run_build(_read(a.proj), _read(a.field), dk_text, {
        "contests": picked, "remove": _read(a.remove),
        "floorPlayers": _read(a.floors), "capPlayers": _read(a.caps),
        "oldBuild": a.old_build,
        "prevBuild": a.prev_build,
        "pool": _read(a.pool), "cores": _read(a.cores),
        "n": a.n, "split": a.split, "sims": a.sims, "seed": a.seed,
        "format": a.format,
        "ownLean": a.own_lean, "captainCap": a.captain_cap,
        "sideCap": a.side_cap, "playerCap": a.player_cap,
        "qbCap": a.qb_cap, "dstCap": a.dst_cap, "bringBack": a.bring_back,
        "stackTargets": a.stack_targets,
        "maxLeftover": a.max_leftover, "minProj": a.min_proj,
        "maxOffPool": a.max_off_pool,
        "fieldCap": a.field_cap, "fillPct": a.fill_pct,
        "expectEntries": a.expect_entries,
    }, linestar_text=_read(a.linestar))
    for note in res.get("notes", []):
        print(f"  [{note['type']}] {note['text']}")
    if res.get("check"):
        print(f"\n  CHECK  {res['check']}")
    if res.get("error"):
        print(f"\nERROR: {res['error']}")
        return 2
    s = res["summary"]
    print(f"\n== {s['n']} lineups ({res.get('format')}) ==")
    print(f"  arms      {s['arms']}")
    print(f"  {s['shapeLabel']:<9} {s['splits']}")
    print(f"  {s['headLabel']:<9} {s['captains']} distinct, top "
          + ", ".join(f"{k} {v}" for k, v in s["topCaptains"][:5]))
    print(f"  salary    {s['salaryLo']}-{s['salaryHi']}")
    print(f"  proj avg  {s['projAvg']}   own avg {s['ownAvg']}   "
          f"dupes avg {s['dupeAvg']}")
    exp = res.get("exposure") or {}
    if exp.get("teams"):
        print("\n  teams — lineups holding at least one, and total roster slots:")
        for t in exp["teams"]:
            print(f"    {t['team']:<5} {t['pct']:>5.1f}%  ({t['lineups']:>3} of "
                  f"{s['n']})   {t['slots']:>3} slots")
    if exp.get("players"):
        top = exp["players"][:20]
        print(f"\n  players — your share against the field's projected ownership "
              f"(top {len(top)} of {len(exp['players'])}):")
        print(f"    {'player':<22}{'pos':<5}{'team':<6}{'yours':>7}{'field':>7}"
              f"{'edge':>7}")
        print("    (* = not on your sheet, ^ = a core)")
        for p in top:
            cpt = f"  ({p['cpt']} as CPT)" if p.get("cpt") else ""
            mark = "*" if p.get("off") else ("^" if p.get("core") else " ")
            print(f"  {mark} {p['name'][:21]:<22}{p['pos']:<5}{p['team']:<6}"
                  f"{p['pct']:>6.1f}%{p['own']:>6.1f}%{p['edge']:>+7.1f}{cpt}")
    if res.get("dkCsv"):
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(res["dkCsv"])
        print(f"\n  wrote {a.out}")
    print(f"  logged to {res['logPath']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
