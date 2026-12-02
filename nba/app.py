"""NBA — server, builder and DK upload writer, for both DraftKings formats.

Classic builds run the Nov 7 build (newbuild.py: your pool and Stokastic's
lineups by slate size, see README). Showdown, and after-the-fact replays of the
old classic build, run run_build_old (simulation, bar, win-rate score). A DK
entries export is filled and checked for upload. Which format a build is comes
from the files — the DK export names its slots — and is said out loud.

    python3 nba/app.py                      # opens the drop-your-files page

    python3 nba/app.py --proj proj.csv --field lineups.csv --dk DKEntries.csv \\
        --n 150 --split 75 --field-cap 47000 --out upload.csv

    python3 nba/app.py --grade contest-standings-123.csv   # after the slate

Late swap: lateswap.py (outs, then late news by itself: see_news.py, news_swap.py).
"""

from __future__ import annotations

import argparse
import collections
import bisect
import json
import os
import re
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import classic as C
import engine as E
import boxread as BR
import field as FP
import leverage as LV
import matchup as MU
from dk import (CLASSIC_SIZE, CLASSIC_SLOTS, SALARY_CAP, SD_ROSTER_SIZE,
                ShowdownLineup, normalize_name, positions_of, slots_for)
from gui import INDEX_HTML
from sources import (read_dk_entries, read_field, read_linestar,
                     read_projections, read_sharp, stokastic_problem,
                     read_standings, payout_ladder, _roster_key)

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "logs", "nba_builds.jsonl")
PORT = int(os.environ.get("PORT", "8020"))


def _read(path):
    """Read a dropped file; a DK standings .zip with one CSV is read through."""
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
    """A cap or share. "28" means 28%, not 2,800%."""
    x = _f(v, d)
    return x / 100.0 if x > 1.0 else x


_CAP_LINE = re.compile(r"^(.*?)[\s,:=]+(\d{1,4}(?:\.\d+)?)\s*(%?)$")


def _player_caps(text, players, n=None):
    """-> ({dk_id: share}, [unmatched lines], [unreadable lines], [too big]).

    "Reed Sheppard 50" = at most 50 LINEUPS, the same as the minimum box;
    "Reed Sheppard 33%" = a percentage. Thorough Review 10-27: caps were typed as
    lineup counts on three nights while the box read percentages (Booker "2" was
    2%, 3 of 150). A count bigger than the set caps nothing and is named back.
    An unmatched name is reported, never dropped: silently ignoring a cap you
    typed is the failure this control exists to prevent."""
    by_name = {normalize_name(p.name): p for p in players}
    caps, missing, bad, big = {}, [], [], []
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
        if p is None and key:
            hits = [v for k, v in by_name.items() if k.startswith(key)]
            p = hits[0] if len(hits) == 1 else None
        if p is None:
            missing.append(line)
            continue
        v = float(m.group(2))
        if m.group(3):
            if v > 100:
                bad.append(line)
                continue
            caps[p.dk_id] = v / 100.0
        elif n and v > n:
            big.append(line)
        else:
            caps[p.dk_id] = v / n if n else min(1.0, v / 100.0)
    return caps, missing, bad, big


_FLOOR_LINE = re.compile(r"^(.*?)[\s,:=]+(\d{1,3})\s*(%?)$")


def _player_floors(text, players):
    """-> ({dk_id: lineups}, [unmatched lines], [unreadable lines])

    "Andre Drummond 2" = at least two lineups. A COUNT, not a percentage: the
    point is a game-script play in a lineup or two without making him a core
    (Oct 20: Drummond, named by the sharp, was pool-eligible in 2-3% of the
    candidates and the score-first selector picked none). Unmatched names are
    reported, never dropped.
    """
    by_name = {normalize_name(p.name): p for p in players}
    out, missing, bad = {}, [], []
    for raw in re.split(r"[\r\n;]+", text or ""):
        line = raw.strip()
        if not line:
            continue
        m = _FLOOR_LINE.match(line)
        if not m:
            bad.append(line)
            continue
        key = normalize_name(m.group(1).strip())
        p = by_name.get(key)
        if p is None and key:
            hits = [v for k, v in by_name.items() if k.startswith(key)]
            p = hits[0] if len(hits) == 1 else None
        if p is None:
            missing.append(line)
            continue
        out[p.dk_id] = int(m.group(2))
    return out, missing, bad


def _floor_lineups(text, players, n, n_big=0):
    """-> ({dk_id: lineups of this set}, [unmatched lines], [unreadable lines])

    What a typed minimum means for a set of n lineups (Minimum Box quick ask,
    Nov 22). "Victor Wembanyama 49" is 49 lineups of the 150. A 20-max built
    beside a 150 (n_big) gets the same share of its 20, and never fewer than 2
    (1 if 1 was typed), so "Andre Drummond 2" stays 2 of each 20. With no 150
    entered a count is lineups of the 20 itself. "Victor Wembanyama 33%" is
    that share of every set, at least 1 lineup. Each 20 meets its minimum by
    itself."""
    counts, missing, bad = _player_floors(text, players)
    pct = set()
    by_name = {normalize_name(p.name): p for p in players}
    for raw in re.split(r"[\r\n;]+", text or ""):
        m = _FLOOR_LINE.match(raw.strip())
        if m and m.group(3):
            key = normalize_name(m.group(1).strip())
            p = by_name.get(key)
            if p is None and key:
                hits = [v for k, v in by_name.items() if k.startswith(key)]
                p = hits[0] if len(hits) == 1 else None
            if p is not None:
                pct.add(p.dk_id)
    out = {}
    for k, v in counts.items():
        if v <= 0:
            continue
        if k in pct:
            out[k] = min(n, max(1, int(round(min(v, 100) / 100.0 * n))))
        elif n_big and n < n_big:
            out[k] = min(n, max(int(round(v * n / float(n_big))), min(v, 2)))
        else:
            out[k] = min(v, n)
    return out, missing, bad


def _fingerprint(text):
    """Short content hash, logged per build so a wrong file is visible later."""
    import hashlib
    return hashlib.sha1((text or "").encode("utf-8", "replace")).hexdigest()[:12] \
        if (text or "").strip() else None



def _old_slate(players, log_path=None):
    """The date of an EARLIER day whose logged build had exactly these games.

    Oct 21: Stokastic's Data Hub still served Oct 20's slate that morning. The
    file passed every check — it IS Stokastic's — and tonight's pool was pasted
    into a picker holding yesterday's players, matched nobody, and said so only
    at the bottom of the page. Nothing in the file says which day it is for, so
    the log does: the same set of games on two different days does not happen
    on a multi-game slate. One game can (a back-to-back), so showdown is left
    alone. -> "YYYY-MM-DD" or None.
    """
    games = sorted({p.game for p in players if p.proj > 0 and "@" in (p.game or "")})
    if len(games) < 2:
        return None
    today = datetime.now().astimezone().date().isoformat()
    hit = None
    try:
        with open(log_path or LOG_PATH, encoding="utf-8") as fh:
            for line in fh:
                if '"games"' not in line:
                    continue
                r = json.loads(line)
                day = r.get("slate") or ""
                if day and day < today and sorted(r.get("games") or []) == games:
                    hit = max(hit or day, day)
    except (OSError, ValueError):
        return None
    return hit


def _old_slate_msg(day, players):
    games = sorted({p.game for p in players if p.proj > 0 and "@" in (p.game or "")})
    return (f"OLD SLATE — this file has the same games you built on {day} "
            f"({', '.join(games)}), not tonight's. Download tonight's projections "
            f"from Stokastic and drop that file here.")

# ---------------- late scratch: the WNBA removal ----------------
# A player ruled out after the projections were pulled (the Stephon Castle case:
# out five minutes before lock, and Stokastic could not update in time). Done
# exactly as WNBA does it, by decision: zero him, and push about 65% of his
# production onto teammates, weighted toward the same position — his minutes
# and usage do not vanish, they flow to the next men up. Ownership is left
# alone: it is the field's number, and our redistribution must not inflate a
# replacement's ownership.
#
# The constants are WNBA's and have not been measured on NBA — where scoring
# runs about a third higher the 8-point per-player cap may bind more. A fresh
# Stokastic pull is always the better fix when there is time for one.
REMOVE_SHARE = 0.65
REMOVE_SAME_POS = 1.6
REMOVE_CAP_SHARE = 0.40
REMOVE_CAP_PTS = 8.0


def apply_removals(players, names, redistribute=False):
    """-> ([{"name","proj","salary"}], [unmatched names])

    Since Nov 7 nothing is shifted to teammates unless `redistribute` is set (the
    old build, kept for after-the-fact replays). 11-05 report: the Poeltl
    removal bumped Barnes, Barrett, Murray-Boyles and Walter, and all four
    landed under even their unbumped projection."""
    names = set(names or ())
    known = {normalize_name(p.name) for p in players}
    unmatched = sorted(n for n in names if n not in known)
    removed = [(p, p.proj) for p in players
               if normalize_name(p.name) in names and p.proj > 0]
    for p, _ in removed:
        p.proj = 0.0
        p.removed = True
        p.notes.append("removed — ruled out after the projections")
    for p, vac in (removed if redistribute else []):
        mates = [q for q in players if q.team == p.team and q.proj > 0 and not q.removed]
        if not mates:
            continue
        mine = positions_of(p.pos)
        w = {id(q): q.proj * (REMOVE_SAME_POS if positions_of(q.pos) & mine else 1.0)
             for q in mates}
        tot = sum(w.values()) or 1.0
        for q in mates:
            bump = min(REMOVE_SHARE * vac * w[id(q)] / tot,
                       REMOVE_CAP_SHARE * q.proj, REMOVE_CAP_PTS)
            if bump <= 0.3:
                continue
            ratio = (q.proj + bump) / q.proj
            q.proj = round(q.proj + bump, 2)
            q.sd = round(q.sd * ratio, 2) if q.sd > 0 else q.sd
            q.notes.append(f"+{bump:.1f} ({p.name} out)")
    return ([{"name": p.name, "proj": round(v, 1), "salary": p.salary}
             for p, v in removed], unmatched)


# ---------------- DK ids, eligibility, and the field ----------------
def _attach_dk(players, dk, fields=()):
    """Swap in DK's ids, and take DK's word on eligibility and tip time.

    An empty id counts as a miss, not a hit: a hit on an empty id once put a
    player's normalised NAME into the upload file where a number belongs (NFL).

    Nov 26: with NB.NAME_MATCH_ON the name match (namefix.py) runs first, so a
    player DK spells another way is found by the join below. What it did is
    left in dk["nameFix"]. fields: the lineups file text(s), when loaded.
    """
    if not dk or not dk.get("pool"):
        return 0, [], []
    import newbuild as _NB
    if getattr(_NB, "NAME_MATCH_ON", False):
        import namefix as _NF
        dk["nameFix"] = _NF.alias(dk, players, fields)
    hit, miss, no_cpt = 0, [], []
    for p in players:
        rec = dk["pool"].get(normalize_name(p.name))
        if rec and rec.get("dk_id"):
            p.dk_id = rec["dk_id"]
            p.cpt_dk_id = rec.get("cpt_dk_id") or ""
            if rec.get("eligible"):
                p.eligible = set(rec["eligible"])
            p.start = rec.get("start") or ""
            p.team = p.team or rec.get("team") or ""
            if not p.cpt_dk_id:
                no_cpt.append(p.name)
            hit += 1
        else:
            miss.append(p.name)
    return hit, miss, no_cpt


def _field_lineups(entries, fmt):
    """Vendor rows -> lineup objects the engine can score. Illegal rows (a
    roster DK would refuse) are dropped here: they cannot be entered, so they
    cannot be the vendor arm, though they still count as opponents."""
    out, bad = [], 0
    for e in entries:
        if fmt == "showdown":
            if e.get("cpt") is None or len(e.get("flex") or []) != SD_ROSTER_SIZE - 1:
                bad += 1
                continue
            lu = ShowdownLineup(e["cpt"], e["flex"], source="vendor")
        else:
            ps = e.get("flex") or []
            if len(ps) != CLASSIC_SIZE:
                bad += 1
                continue
            lu = C.Lineup(ps, slotting=ps, source="vendor")
        lu.metrics = {"vdupes": e.get("dupes") or 0.0, "win": e.get("win", 0.0),
                      "top10": e.get("top10", 0.0)}
        out.append(lu)
    return out, bad


def _enterable(lu, fmt):
    """Can this vendor roster actually be entered today?"""
    if any(p.proj <= 0 or p.removed for p in lu.players):
        return False
    if fmt == "showdown":
        return (lu.salary <= SALARY_CAP and len({p.team for p in lu.players}) >= 2)
    return C.legal(lu.players) == ""


def _pool_short(players, min_proj):
    """Which classic slots the sharp's sheet cannot fill. -> [slot, ...]"""
    elig = [p for p in players if p.in_pool and p.proj >= min_proj and p.salary > 0]
    if len(elig) < CLASSIC_SIZE:
        return list(CLASSIC_SLOTS)
    return [s for s in CLASSIC_SLOTS if not any(s in p.eligible for p in elig)] or \
        ([] if C.assignments(_greedy_cover(elig), limit=1) else ["(no legal eight)"])


def _greedy_cover(elig):
    """Eight pool players that between them try to cover every slot — only used
    to ask whether the sheet can make ANY legal eight."""
    chosen = []
    for s in CLASSIC_SLOTS:
        c = next((p for p in sorted(elig, key=lambda p: len(p.eligible))
                  if s in p.eligible and p not in chosen), None)
        if c:
            chosen.append(c)
    for p in elig:
        if len(chosen) >= CLASSIC_SIZE:
            break
        if p not in chosen:
            chosen.append(p)
    return chosen[:CLASSIC_SIZE]


# ---------------- rounding out the pool (classic) ----------------
# The sharp's sheet cannot cover everything (Oct 20: Andre Drummond, $4,500, 18.0
# projected, 1% owned, scored 43 and sat in 6-7 of each contest's top 10 — off
# the sheet). The user's rule, Oct 21: on every classic build with a pool, add the
# five best points-per-$1,000 plays off the sheet in two bands, both projected
# 14+. They become legal, nothing more: the ranking decides whether they are
# used (Oct 20: Drummond in the pool alone reached 0-1 of 150 lineups). On Oct
# 20 this rule would have added Drummond. UNMEASURED on NBA — every add is logged
# and graded; option poolAdds=off turns it off; cap a name at 0 to drop him.
ADD_N = 5
ADD_MIN_PROJ = 14.0
ADD_CHEAP_MAX = 4500
ADD_MID_MIN, ADD_MID_MAX = 4600, 7500

# The stud band (user's call, Oct 22). Oct 21: the low-owned studs were off the
# sheet — Edwards $8,800, 3.3% projected, scored 72 and sat in 8 of the field's
# top 10 — and nothing above $7,500 was ever added. Pool eligibility alone left
# him in 1-3% of 150 (the ranker sees no ownership at this field size and ranks
# studs on points per dollar), so each stud add carries a MINIMUM: twice his
# projected ownership, in lineups, at least one. Rebuilt Oct 21 over 10 seeds,
# median mini-MAX net +$105 -> +$132; Oct 20 the rule adds nobody. Two slates
# are not evidence: logged and graded, keep it if it beats the same seeds
# without it on 8 of 12 mini-MAX nights. Cap a stud at 0 and the next one in
# line takes his place; a minimum you type for him wins over this one.
STUD_N = 3
STUD_MIN_SALARY = 7500     # strictly above
STUD_MAX_OWN = 10.0        # projected ownership, percent, strictly below
STUD_FLOOR_X = 2.0

# Small sets (the 20-max) under neutral — see run_build.
SMALL_SET = 20
SMALL_SPLIT = 0.75          # 15 of 20 ours on 5+ games
SMALL_TIER_CAP = 0.5
TIER_SALARY = 600
TIER_MATES = 10
SMALL_DEPTH = 1000

# Simulated nights per build. 4,000 came over from NFL and WNBA untested. Oct 27,
# same candidates, two draws: the chosen 75 matched 37 of 75 at 4,000, 46 at
# 10,000 and 52 at 20,000 (player exposures were stable at all three). 20,000
# costs about 25 seconds a build.
SIMS = 20000


def _stud_adds(players, n, skip=()):
    """-> [(player, minimum lineups)]: the top STUD_N by projection off the sheet,
    above STUD_MIN_SALARY and under STUD_MAX_OWN projected ownership. `skip` is
    the dk_ids capped at 0 — a player you have ruled out is passed over."""
    off = [p for p in players if not p.in_pool and not p.core and not p.removed
           and p.proj > 0 and p.salary > STUD_MIN_SALARY
           and p.ownership < STUD_MAX_OWN and p.dk_id not in skip]
    top = sorted(off, key=lambda p: (-p.proj, p.name))[:STUD_N]
    return [(p, max(1, round(STUD_FLOOR_X * p.ownership / 100.0 * n))) for p in top]


def _pool_adds(players):
    """-> (cheap adds, mid adds), each the top ADD_N by projection per $1,000."""
    off = [p for p in players if not p.in_pool and not p.core and not p.removed
           and p.proj >= ADD_MIN_PROJ and p.salary > 0]
    val = lambda p: -p.proj / p.salary
    cheap = sorted((p for p in off if p.salary <= ADD_CHEAP_MAX),
                   key=lambda p: (val(p), p.name))[:ADD_N]
    mid = sorted((p for p in off if ADD_MID_MIN <= p.salary <= ADD_MID_MAX),
                 key=lambda p: (val(p), p.name))[:ADD_N]
    return cheap, mid


# ---------------- pool gaps (advisory; showdown only now) ----------------
GAP_MIN_CEILING = 0.70     # top 30% of the position on simulated upside
GAP_MIN_LEVERAGE = 0.20    # ceiling rank must beat ownership rank by this much
GAP_MIN_POS = 5
GAP_SHOW = 12


def _pool_gaps_note(players, mat, sims, min_proj):
    """Strong, low-owned plays the sharp's sheet does not list. NFL's rule,
    ranked within the PRIMARY position (the first one listed), because across
    positions a center's upside and a guard's are not the same number. Advisory:
    the tool never adds these."""
    playable = [p for p in players if p.proj >= min_proj and p.salary > 0
                and p.dk_id in mat and not p.removed]
    if len(playable) < 12:
        return []
    prim = lambda p: (p.pos.split("/")[0] if p.pos else "?")
    p90 = {p.dk_id: sorted(mat[p.dk_id])[min(int(sims * 0.9), sims - 1)] for p in playable}
    pct = {}
    for pos in {prim(p) for p in playable}:
        grp = [p for p in playable if prim(p) == pos]
        ref = grp if len(grp) >= GAP_MIN_POS else playable
        ups = sorted(p90[q.dk_id] for q in ref)
        owns = sorted(q.ownership for q in ref)
        for p in grp:
            pct[p.dk_id] = (sum(1 for x in ups if x < p90[p.dk_id]) / len(ups),
                            sum(1 for x in owns if x < p.ownership) / len(owns))
    gaps = [p for p in playable if not p.in_pool and not p.core
            and pct[p.dk_id][0] >= GAP_MIN_CEILING
            and pct[p.dk_id][0] - pct[p.dk_id][1] >= GAP_MIN_LEVERAGE]
    gaps.sort(key=lambda p: -(pct[p.dk_id][0] - pct[p.dk_id][1]))
    return [(p, p90[p.dk_id]) for p in gaps]


# ---------------- the coach: a read on the build, not edits ----------------
# WNBA's _coach, carried over by request. It explains what the data supports and
# flags where the settings diverge from it, so an override (a weak core, a cut
# the data liked) is made consciously rather than by reflex. It checks the DATA,
# never the outcome, and it never changes the build — the call stays yours.
#
# WNBA graded a core on ceiling, Vegas spot and ownership. Stokastic's NBA file
# carries no Vegas, so the spot half is replaced by what it does carry: the
# starting flag and projected minutes. The ceiling is the simulated 90th
# percentile ranked within the core's own position, because an absolute bar
# (WNBA's 25) does not travel between sports or positions.
CORE_THIN_PCT = 0.50       # below the position's median simulated upside
CORE_LOW_MINUTES = 24.0


def _p90(mat, p, sims):
    row = mat.get(p.dk_id)
    return sorted(row)[min(int(sims * 0.9), sims - 1)] if row else 0.0


def _coach(players, chosen, mat, sims, removed, pool_names, off_pool, floors_total):
    notes = []
    n = len(chosen) or 1
    live = [p for p in players if p.proj > 0 and p.dk_id in mat]
    prim = lambda p: (p.pos.split("/")[0] if p.pos else "?")
    up = {p.dk_id: _p90(mat, p, sims) for p in live}
    count = {}
    for lu in chosen:
        for p in lu.players:
            count[p.dk_id] = count.get(p.dk_id, 0) + 1

    cores = sorted((p for p in players if p.core), key=lambda p: -p.ownership)
    for c in cores:
        if c.proj <= 0:
            notes.append(("warn", f"Core check — {c.name}: projected 0 (out, or removed). "
                                  f"He is in no lineup; drop him from the cores.",
                          {"tag": "core", "name": c.name, "n": 0, "why": "projected 0"}))
            continue
        grp = [q for q in live if prim(q) == prim(c)] or live
        pct = sum(1 for q in grp if up[q.dk_id] < up[c.dk_id]) / len(grp)
        why = []
        if pct < CORE_THIN_PCT:
            why.append(f"a thin ceiling for a {prim(c)} ({up[c.dk_id]:.0f}, "
                       f"{pct:.0%} of the position below him)")
        if c.starting is False:
            why.append("not listed as starting")
        if 0 < c.minutes < CORE_LOW_MINUTES:
            why.append(f"{c.minutes:.0f} projected minutes")
        own = f"{c.ownership:.0f}% owned"
        if why:
            notes.append(("warn", f"Core check — {c.name}: " + ", ".join(why) + f", {own}. "
                                  f"That is mandatory-exposure territory, not a "
                                  f"build-around — the data would lean lighter here.",
                          {"tag": "core", "name": c.name, "n": count.get(c.dk_id, 0),
                           "why": ", ".join(why)}))
        else:
            notes.append(("good", f"Core check — {c.name}: {up[c.dk_id]:.0f} ceiling "
                                  f"(top {100 - pct * 100:.0f}% of {prim(c)}s), {own}"
                                  + (f", {c.minutes:.0f} min" if c.minutes else "")
                                  + ". Solid anchor.",
                          {"tag": "core", "name": c.name, "n": count.get(c.dk_id, 0),
                           "why": None}))
    if len(cores) >= 2:
        by_game = {}
        for c in cores:
            by_game.setdefault(c.game, []).append(c.name)
        g, names = max(by_game.items(), key=lambda kv: len(kv[1]))
        if len(names) >= 2:
            notes.append(("info", f"{len(names)} of your {len(cores)} cores are in {g} "
                                  f"({', '.join(names)}) — they rise and fall together.",
                          {"tag": "coregame"}))
    if floors_total:
        want = next(iter(floors_total.values()))
        held = []
        for c in cores:
            if c.proj <= 0:
                continue
            got = count.get(c.dk_id, 0)
            held.append(f"{c.name} in {got} of {n} — "
                        + ("carried by the floor" if got <= want * 1.25 else "wanted anyway"))
        if held:
            notes.append(("info", f"Core floor: each core is guaranteed at least {want} of "
                                  f"{n} lineups (the floor is n / (cores + 1), so more cores "
                                  f"spread it thinner). What that did: " + "; ".join(held)
                                  + ". A core only moves a player the ranking would "
                                    "otherwise under-use.", {"tag": "hide"}))

    non_core = [(count.get(p.dk_id, 0), p) for p in live if not p.core]
    if non_core:
        c, p = max(non_core, key=lambda t: t[0])
        pct = 100.0 * c / n
        if pct >= 55:
            value = p.proj / max(p.salary / 1000.0, 0.1)
            notes.append(("good" if value >= 5.0 else "info",
                          f"{p.name} is your heaviest play ({pct:.0f}% of lineups, field "
                          f"{p.ownership:.0f}%): ${p.salary:,}, proj {p.proj:.1f}, "
                          f"{value:.1f}x value. "
                          + ("Earned — don't cut it on a hunch." if value >= 5.0 else
                             "Modest value; know the set leans on that one spot."),
                          {"tag": "hide"}))

    slots, teams_n = {}, len({p.team for p in live if p.team}) or 1
    for lu in chosen:
        for p in lu.players:
            slots[p.team] = slots.get(p.team, 0) + 1
    if slots and teams_n >= 3:
        t, ct = max(slots.items(), key=lambda kv: kv[1])
        share, even = ct / sum(slots.values()), 1.0 / teams_n
        if share >= even * 1.5:
            notes.append(("info", f"Team lean: {share:.0%} of your roster slots are {t} "
                                  f"(an even split is {even:.0%}). They share one game "
                                  f"script — if {t} gets blown out, that lean goes with it."))

    for r in removed:
        notes.append(("info", f"You removed {r['name']} (projected {r['proj']} at "
                              f"${r['salary']:,}). Right call if it is a confirmed scratch; "
                              f"if it is a hunch, the data liked this play.", {"tag": "hide"}))
    if pool_names and off_pool:
        notes.append(("info", f"Up to {off_pool} off-pool player(s) per lineup allowed — "
                              f"they are marked in the lineup and exposure tables."))
    return [{"type": t[0], "text": t[1], **(t[2] if len(t) > 2 else {})} for t in notes]


# ---------------- the info section: zeroes and overweights ----------------
# Oct 23, the user's call after the 2-game Oct 22: "I need to know who I have
# zero of from my pool / the added pool" and "if this person hits his floor, am I
# justified in being 20% over the field?". Neither changes the build — they put
# the decision in front of him before he downloads.
OVERWEIGHT_MIN = 15.0      # points over projected ownership before a player is shown
OVERWEIGHT_SHOW = 5
PEER_SALARY = 600          # Range Of Outcomes Report 10-23: direct peers are within
PEER_LO, PEER_HI = 0.40, 0.60   # $600 and a coin flip (40-60%) to outscore him


def _zeroes(players, chosen, adds, pfloors, pool_names):
    """Every player you put in play — pool, core, added, or given a minimum — who
    is in no lineup. Empty when no pool was typed (then everyone is in play)."""
    if not pool_names:
        return []
    used = {p.dk_id for lu in chosen for p in lu.players}
    out = []
    for p in sorted(players, key=lambda q: -q.proj):
        if p.proj <= 0 or p.dk_id in used:
            continue
        why = ("core" if p.core else p.added if getattr(p, "added", None)
               else "minimum" if p.dk_id in pfloors else "pool" if p.in_pool else None)
        if why:
            out.append({"name": p.name, "salary": p.salary, "proj": round(p.proj, 1),
                        "own": round(p.ownership, 1), "from": why})
    return out


def _overweights(players, chosen, mat, bar, sims):
    """Players the set is OVERWEIGHT_MIN+ points over the field on, with what the
    report measured: the share of the set's chance of beating the field's top-1%
    line that survives his floor nights (his simulated 10th percentile and
    below) and what his ceiling nights (90th and up) add — and his direct peers,
    players within $600 who are a coin flip to outscore him, with our exposure
    and the field's. A number to decide on, not a rule."""
    if not bar or not chosen:
        return []
    n = len(chosen)
    count = {}
    for lu in chosen:
        for p in lu.players:
            count[p.dk_id] = count.get(p.dk_id, 0) + 1
    live = [p for p in players if p.proj > 0 and p.dk_id in mat]
    over = sorted(((100.0 * count.get(p.dk_id, 0) / n - p.ownership, p) for p in live),
                  key=lambda t: -t[0])
    over = [(d, p) for d, p in over if d >= OVERWEIGHT_MIN][:OVERWEIGHT_SHOW]
    if not over:
        return []
    cache = {}
    scores = [E.score_lineup(lu, mat, cache) for lu in chosen]
    beat = [sum(1 for sc in scores if sc[s] > bar[s]) / n for s in range(sims)]
    whole = sum(beat) / sims or 1e-9
    out = []
    for d, p in over:
        row = mat[p.dk_id]
        srt = sorted(row)
        lo, hi = srt[int(0.10 * (sims - 1))], srt[int(0.90 * (sims - 1))]
        floor = [beat[s] for s in range(sims) if row[s] <= lo]
        ceil = [beat[s] for s in range(sims) if row[s] >= hi]
        peers = []
        for q in live:
            if q.dk_id == p.dk_id or abs(q.salary - p.salary) > PEER_SALARY:
                continue
            qr = mat[q.dk_id]
            win = sum(1 for s in range(sims) if qr[s] > row[s]) / sims
            if PEER_LO <= win <= PEER_HI:
                peers.append({"name": q.name, "ours": round(100.0 * count.get(q.dk_id, 0) / n),
                              "field": round(q.ownership), "beats": round(100 * win)})
        peers.sort(key=lambda r: -r["field"])
        out.append({"name": p.name, "salary": p.salary,
                    "ours": round(100.0 * count.get(p.dk_id, 0) / n), "field": round(p.ownership),
                    "over": round(d),
                    "floorKeeps": round(100 * (sum(floor) / len(floor)) / whole) if floor else None,
                    "ceilingAdds": round(100 * ((sum(ceil) / len(ceil)) / whole - 1)) if ceil else None,
                    "peers": peers[:4]})
    return out


# ---------------- exposure ----------------
def _exposure(chosen, fmt):
    n = len(chosen) or 1
    ply, teams, cpt = {}, {}, {}
    for lu in chosen:
        for p in lu.players:
            rec = ply.setdefault(p.dk_id, {"name": p.name, "pos": p.pos, "team": p.team,
                                           "n": 0, "own": p.ownership, "core": p.core,
                                           "off": _off_sheet(p)})
            rec["n"] += 1
            teams.setdefault(p.team, {"team": p.team, "slots": 0, "lineups": 0})["slots"] += 1
        for t in {p.team for p in lu.players}:
            teams.setdefault(t, {"team": t, "slots": 0, "lineups": 0})["lineups"] += 1
        if fmt == "showdown":
            cpt[lu.cpt.dk_id] = cpt.get(lu.cpt.dk_id, 0) + 1
    out = []
    for k, r in ply.items():
        pct = 100.0 * r["n"] / n
        out.append({"name": r["name"], "pos": r["pos"], "team": r["team"], "n": r["n"],
                    "pct": round(pct, 1), "own": round(r["own"], 1), "core": r["core"],
                    "off": r["off"], "edge": round(pct - r["own"], 1),
                    "cpt": cpt.get(k, 0)})
    out.sort(key=lambda r: -r["n"])
    tm = [{"team": t, "lineups": r["lineups"], "pct": round(100.0 * r["lineups"] / n, 1),
           "slots": r["slots"]} for t, r in teams.items()]
    tm.sort(key=lambda r: -r["lineups"])
    return {"players": out, "teams": tm}


def _off_sheet(p):
    return p is not None and bool(getattr(p, "_sheet", False)) and not p.in_pool and not p.core


# ---------------- the upload file ----------------
def _roster(lu, fmt, start_of=None):
    """Players in the order DK's columns expect."""
    if fmt == "showdown":
        return [lu.cpt] + lu.flex
    if start_of:
        s = C.best_slotting(lu.players, start_of)
        if s:
            lu.slotting = s
    return lu.slots()


def _check_upload(entries, rosters, slots, fmt, dk):
    """Everything that would make DK reject the file, checked against the
    FINISHED rows rather than trusting the builder (NFL's last gate)."""
    bad = []
    pool = (dk or {}).get("pool", {})
    flex_ids = {v["dk_id"] for v in pool.values() if v.get("dk_id")}
    cpt_ids = {v["cpt_dk_id"] for v in pool.values() if v.get("cpt_dk_id")}
    elig = {v["dk_id"]: v.get("eligible") or set() for v in pool.values() if v.get("dk_id")}
    seen = set()
    for e, ps in zip(entries, rosters):
        where = f"entry {e['entry_id']}"
        if e["entry_id"] in seen:
            bad.append(f"{where}: written more than once")
        seen.add(e["entry_id"])
        if ps is None or len(ps) != len(slots) or any(p is None for p in ps):
            bad.append(f"{where}: roster does not fill the {len(slots)} slots")
            continue
        ids = [p.upload_id(i == 0) if fmt == "showdown" else p.dk_id
               for i, p in enumerate(ps)]
        for p, pid in zip(ps, ids):
            if not str(pid).isdigit():
                bad.append(f"{where}: {p.name} has no DK player ID — that name "
                           f"never matched the DK file")
        if len({p.dk_id for p in ps}) != len(ps):
            bad.append(f"{where}: the same player appears twice")
        sal = (ps[0].cpt_salary() + sum(p.salary for p in ps[1:])) if fmt == "showdown" \
            else sum(p.salary for p in ps)
        if sal > SALARY_CAP:
            bad.append(f"{where}: ${sal:,} is over the ${SALARY_CAP:,} cap")
        if fmt == "showdown":
            if cpt_ids and ids[0] not in cpt_ids:
                bad.append(f"{where}: {ps[0].name} is in the CAPTAIN cell with a "
                           f"non-captain ID — DK will reject it")
            if flex_ids and any(pid not in flex_ids for pid in ids[1:]):
                bad.append(f"{where}: a UTIL id is not in the DK player list")
            if len({p.team for p in ps}) < 2:
                bad.append(f"{where}: every player is from one team")
        else:
            if flex_ids and any(pid not in flex_ids for pid in ids):
                bad.append(f"{where}: an id is not in the DK player list")
            for s, p in zip(slots, ps):
                if elig and s not in elig.get(p.dk_id, set()):
                    bad.append(f"{where}: {p.name} is in the {s} slot and DK does "
                               f"not list him there ({'/'.join(sorted(elig.get(p.dk_id, [])))})")
            if len({p.game for p in ps}) < 2:
                bad.append(f"{where}: only one game — DK requires two")
    return bad


# DK keeps about 16% of entry fees, so a contest's max entries is its prize pool
# over the fee over 0.84. Checked against 23 NBA standings files, Oct 20-27: the
# count matched within 0.5% on 22 (e.g. $30K mini-MAX at $0.50 -> 71,343; $20K
# And-One at $1 -> 23,781). The one miss (opening night And-One, 84% full) was a
# contest that did not fill.
DK_PAYOUT = 0.8406
AUTO_SMALL_OURS = 11        # a 20-max is 11 ours / 9 Stokastic (15/5 on 5-7 games)


def contest_size(name, fee):
    """-> max entries from a DK contest name ('NBA $30K mini-MAX') and fee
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


def auto_ours(n):
    """Our arm when the page leaves it to the tool: half of a big set, 11 of a
    20-max (the build itself makes that 15/5 on 5-7 games)."""
    return min(n, AUTO_SMALL_OURS) if n <= SMALL_SET else n // 2


def _stack_kind(name):
    """The stack's own read of a contest name: the mini-MAX, a 20-entry contest,
    or None (ticked by hand on the page)."""
    import stack
    return stack.kind_of(name or "")


def _contests(entries):
    """Split a DK export into its contests, in file order. One download carries
    several — a real NBA export held three, including a $0 free contest."""
    order, byid = [], {}
    for e in entries:
        cid = e.get("contest_id") or ""
        if cid not in byid:
            byid[cid] = []
            order.append(cid)
        byid[cid].append(e)
    return [(cid, (byid[cid][0].get("contest") or "").strip(), byid[cid]) for cid in order]


def _assign(contests, lineups):
    """Every contest gets the TOP of one ranked list (NFL, by decision): a
    20-max takes the best 20, a 150-max all 150. Separate prize pools, so the
    same lineup in two contests is two shots at first, not a duplicate."""
    pairs = []
    for _cid, _name, ents in contests:
        for e, lu in zip(ents, lineups):
            pairs.append((e, lu))
    return pairs


def _dk_rows(entries, rosters, header, fmt):
    lines = [header]
    for e, ps in zip(entries, rosters):
        cells = [f'"{getattr(p, "dk_name", "") or p.name} ({p.upload_id(i == 0) if fmt == "showdown" else p.dk_id})"'
                 for i, p in enumerate(ps)]
        cname = (e["contest"] or "").replace('"', '""')
        lines.append(f'{e["entry_id"]},"{cname}",{e["contest_id"]},{e["fee"]},'
                     + ",".join(cells))
    return "\n".join(lines) + "\n"


# ---------------- the build log ----------------
def _log(lineups, rosters, meta):
    """One JSON line per ENTRY — the asset every later review reads.

    It has to answer "what did we believe, and what did we build, at this
    moment" on its own: the projection and its spread, minutes and starting
    flag, ownership, the settings, the contest, the vendor field's size, and
    each lineup's SHAPE — the game and team blocks against the slate's game
    count, which is where WNBA found construction inverting with slate size and
    where NBA's version of that finding will have to come from.
    """
    fmt = meta.get("format")
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        now = datetime.now().astimezone()
        ts = now.isoformat(timespec="seconds")
        # One id per BUILD. The timestamp is not enough: two builds in the same
        # second shared one, and grading then read them as a single 80-entry
        # build of 40 entries.
        build_id = now.isoformat(timespec="microseconds")
        ids = meta.get("entry_ids") or []
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            for i, (lu, ps) in enumerate(zip(lineups, rosters)):
                row = {
                    "ts": ts, "build_id": build_id, "slate": meta.get("slate"),
                    "games": meta.get("games"),
                    "format": fmt, "contest_id": meta.get("contest_ids", [None] * (i + 1))[i]
                    if i < len(meta.get("contest_ids") or []) else None,
                    "entry_id": ids[i] if i < len(ids) else None,
                    "source": lu.source,
                    "players": [{"name": p.name, "id": p.dk_id, "pos": p.pos,
                                 "slot": s, "team": p.team, "salary": p.salary,
                                 "proj": p.proj, "sd": round(E.player_sd(p), 2),
                                 "own": p.ownership,
                                 "cpt_own": p.cpt_own if fmt == "showdown" else None,
                                 "minutes": p.minutes, "starting": p.starting,
                                 "ls_proj": p.ls_proj, "ls_status": p.ls_status,
                                 "file_share": p.file_share,
                                 "core": p.core, "pool": p.in_pool,
                                 "added": p.added or None}
                                for s, p in zip(meta.get("slots") or [], ps)],
                    "salary": lu.salary, "leftover": SALARY_CAP - lu.salary,
                    "ownSum": round(sum(p.ownership or 0 for p in ps), 1),
                    "proj": lu.proj, "own_sum": lu.own_sum,
                    "metrics": lu.metrics,
                    "settings": meta.get("settings", {}),
                    "projection": meta.get("projection", {}),
                    "contest_state": meta.get("contest_state", {}),
                    "removed": meta.get("removed", []),
                    "files": meta.get("files", {}),
                }
                if fmt == "showdown":
                    row.update({"captain": lu.cpt.name, "captain_id": lu.cpt.dk_id,
                                "shape": lu.split_label(), "major_team": lu.major_side()})
                else:
                    gb, bg, tb, bt, used = lu.blocks()
                    row.update({"shape": lu.shape_label(), "game_block": gb,
                                "block_game": bg, "team_block": tb, "block_team": bt,
                                "games_used": used,
                                "slate_games": len(meta.get("games") or []),
                                "studs": sum(1 for p in lu.players
                                             if p.salary >= C.STUD_SALARY)})
                fh.write(json.dumps(row) + "\n")
        return None
    except Exception as exc:                  # never let logging break a build…
        return f"Build log not written ({exc.__class__.__name__}: {exc})."  # …or vanish


# ---------------- the build ----------------
def _slate_day(o):
    """The night being built: options slateDate (YYYY-MM-DD, for after-the-fact
    rebuilds), else today. Role marks read only games before it."""
    s = str((o or {}).get("slateDate") or "").strip()
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return datetime.now().astimezone().date()


def _bad_chalk(text, players):
    """The sharp's "bad chalk" calls, one per line: a name, then optionally a
    dash or colon and a word of reason. -> [{name, reason, matched}]. Logged
    only (Cheap Chalk and Weak Chalk Rebuild reports, Nov 13)."""
    by_name = {normalize_name(p.name): p for p in players}
    out = []
    for raw in re.split(r"[\r\n;]+", text or ""):
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"^(.*?)(?:\s+-\s+|\s*[:—–,]\s*)(.*)$", line)
        nm, why = (m.group(1), m.group(2)) if m else (line, "")
        key = normalize_name(nm)
        p = by_name.get(key)
        if p is None and key:
            hits = [v for k, v in by_name.items() if k.startswith(key)]
            p = hits[0] if len(hits) == 1 else None
        out.append({"typed": line, "name": p.name if p else nm.strip(),
                    "reason": (why or "").strip(), "matched": p is not None})
    return out


def _optimal(text, players):
    """Stokastic's Optimal % from the projections file when it is the Data Hub
    export (the same numbers as the Pre-Contest export, plus Optimal % and
    Leverage): {norm name: %}, empty for the Pre-Contest file. Logged only (Sim
    Chalk report, Nov 19: the sim against the real night)."""
    import csv
    import io
    out = {}
    if not (text or "").strip():
        return out
    try:
        rows = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))
    except csv.Error:
        return out
    if not rows:
        return out
    cols = list(rows[0].keys())
    name_c = next((c for c in cols if (c or "").strip().lower() in ("player", "name", "player name")),
                  None)
    opt_c = next((c for c in cols if "optimal" in (c or "").lower()
                  and "cpt" not in (c or "").lower()), None)
    if not name_c or not opt_c:
        return out
    for r in rows:
        k = normalize_name(r.get(name_c) or "")
        if k:
            out[k] = _f(str(r.get(opt_c) or "").replace("%", "").strip(), None)
    return out


def _dk_calls(text, players):
    """DK's (the usual sharp's) starter and if/then calls, one per line, typed as he
    posted them ("Looney starts", "Shannon bench — Cody Williams instead", "If
    Avdija out: Dame, Jrue usage; Scoot minutes", "4:16pm ..."). -> [{typed,
    names, kind, matched}]. Logged only (Rotation Read, Nov 19): graded against
    Stokastic's starters at about 20 calls."""
    by_name = {normalize_name(p.name): p for p in players}
    last = collections.defaultdict(list)
    for k in by_name:
        parts = k.split()
        if len(parts) >= 2:
            last[parts[-1]].append(k)
    out = []
    for raw in re.split(r"[\r\n]+", text or ""):
        line = raw.strip()
        if not line:
            continue
        low = normalize_name(line)
        found = [by_name[k].name for k in by_name if len(k) > 4 and k in low]
        for w in low.split():
            if len(last.get(w, [])) == 1 and by_name[last[w][0]].name not in found:
                found.append(by_name[last[w][0]].name)
        kind = ("ifthen" if re.match(r"\s*if\b", line, re.I) else
                "notStarting" if re.search(r"bench|n't start|not start|not starting", line, re.I)
                else "starting" if re.search(r"\bstart", line, re.I) else "other")
        tm = re.search(r"\b(\d{1,2}:\d{2}\s*[ap]m)\b", line, re.I)
        out.append({"typed": line, "names": found, "kind": kind, "matched": bool(found),
                    "posted": tm.group(1) if tm else None})
    return out


def role_night(players, inj, history, n_games, o):
    """The night's role marks (role.py): weak chalk calls, the Bones-type list,
    the slate traits. Fetches any missing ESPN box scores first.

    On 2-4 game slates the calls not kept by hand (options weakKeep) and not
    given a typed minimum are left out of the build; on 5+ they are a shadow.
    The rule is not applied when box scores are missing (it would be judging
    every player's role with no games on record)."""
    import newbuild as NB
    import role as RL
    o = o or {}
    day = _slate_day(o)
    sync = RL.sync(day)
    logs = RL.load_logs(day)
    active = [p for p in players if NB.is_active(p, inj)]
    hits = NB.takeover(players, active, NB.normals(history, players), inj)
    M = RL.marks(active, set(hits), logs)
    keep = read_sharp(o.get("weakKeep") or "")
    floors, _m, _b = _player_floors(o.get("floorPlayers"), players)
    calls = sorted((p for p in active if M[normalize_name(p.name)]["weak"]),
                   key=lambda p: -p.ownership)
    kept = [p for p in calls if normalize_name(p.name) in keep or p.dk_id in floors]
    out_ids = {p.dk_id for p in calls if p not in kept}
    complete = not sync["missing"] and logs["days"] > 0
    applied = n_games <= 4 and complete and not o.get("weakChalkOff")
    bones = sorted((p for p in active if M[normalize_name(p.name)]["bones"]),
                   key=lambda p: -p.proj)
    # The Nov 19 box-score reads (boxread.py): G20's part-time starters, G21's
    # owned bench players whose role has not changed (left out on every slate,
    # unless kept by hand or given a minimum), and the shown and shadow lists.
    import boxread as BR
    jk = RL._joiner(logs["games"])
    BX = BR.night(players, active, logs, jk)
    g21_kept = [p for p in BX["g21"] if normalize_name(p.name) in keep or p.dk_id in floors]
    g21_out = ({p.dk_id for p in BX["g21"] if p not in g21_kept}
               if complete and not o.get("g21Off") else set())
    g20 = BX["g20"] if complete and not o.get("g20Off") else []
    return {"day": day.isoformat(), "date": day, "logs": logs, "active": active, "jk": jk,
            "box": BX, "g21Kept": g21_kept, "g21Out": g21_out, "g20": g20,
            "sync": sync, "days": logs["days"],
            "complete": complete, "applied": applied, "marks": M, "hits": hits,
            "calls": calls, "kept": kept, "out_ids": out_ids, "bones": bones,
            "noGames": RL.chalk_without_games(active, logs),
            "traits": RL.slate_traits(active)}


def leverage_night(players, history, n_games, o, R, proj_text):
    """The Nov 14 rules (Matchup and Leverage reports), from the role night R:
    G10, the easy-matchup floor: the night's calls (pool players at 5-20% own in
    the most generous matchups), floored at 2x own in the 150 and the 20s;
    G11, the leverage block: the named studs and the pick, 30 of the 150 built
    around him on 5+ game slates. Options: matchupSkip (names unticked),
    leverPick ("" = the tool's pick, a name, or "none"), and matchupOff /
    leverOff (the grader, rebuilding a night built before them)."""
    import leverage as LV
    import matchup as MU
    o = o or {}
    out = {"mu": None, "muList": [], "muCalls": [], "lev": None, "levPick": None,
           "levApplied": False, "levWhy": ""}
    if not R["complete"]:
        out["levWhy"] = "box scores missing"
        return out
    active = R["active"]
    if not o.get("matchupOff"):
        mu = MU.tonight(active, R["logs"], history, R["date"])
        out["mu"] = mu
        if mu["ready"]:
            ln = mu["line"]
            fig = mu["figures"]
            lst = [p for p in active if MU.OWN_LO <= p.ownership < MU.OWN_HI
                   and fig.get(p.opponent) is not None and fig[p.opponent] >= ln]
            lst.sort(key=lambda p: (-fig[p.opponent], -p.ownership))
            out["muList"] = [{"name": p.name, "id": p.dk_id, "team": p.team,
                              "opp": p.opponent, "salary": p.salary,
                              "own": round(p.ownership, 1), "proj": round(p.proj, 1),
                              "figure": fig[p.opponent], "inPool": bool(p.in_pool)}
                             for p in lst]
            skip = read_sharp(o.get("matchupSkip") or "")
            out["muSkipped"] = [c["name"] for c in mu["calls"] if normalize_name(c["name"]) in skip]
            sheet = any(p.in_pool for p in active)
            out["muCalls"] = [c for c in out["muList"] if (c["inPool"] or not sheet)
                              and normalize_name(c["name"]) not in skip][:MU.MAX_CALLS]
    if not o.get("leverOff"):
        lev = LV.named_studs(players, active, R["logs"], history, R["date"],
                             LV.ceilings(proj_text), n_games, set(R["hits"]))
        out["lev"] = lev
        want = (o.get("leverPick") or "").strip()
        pick = lev["pick"]
        if want.lower() == "none":
            pick = None
            out["levWhy"] = "set to none by hand"
        elif want:
            pick = next((r for r in lev["named"] if normalize_name(r["name"]) == normalize_name(want)),
                        pick)
        out["levPick"] = pick
        if pick and n_games < LV.MIN_GAMES:
            out["levWhy"] = f"{n_games} games: the block is for 5+ game slates"
        elif pick:
            out["levApplied"] = True
        elif not out["levWhy"]:
            out["levWhy"] = "no named stud tonight"
    return out


def _call_line(R, p):
    m = R["marks"][normalize_name(p.name)]
    return f"{p.name} (${p.salary:,}, {p.ownership:.0f}% own, {m['why']})"


def weak_preview(proj_text, options=None):
    """What the page shows once the projections are dropped: tonight's weak
    chalk calls (tick to keep one) and the Bones-type players."""
    import newbuild as NB
    players, rep = read_projections(proj_text or "")
    if rep.get("error"):
        return {"error": rep["error"]}
    inj = NB.injury_tags(proj_text)
    n_games = len({p.game for p in players if "@" in (p.game or "") and p.proj > 0})
    history = NB.load_history()
    # T1 (Nov 20): the lists are still worked out and shown, and none of them
    # moves the build (rulesOff).
    R = role_night(players, inj, history, n_games, dict(options or {}, weakChalkOff=True))
    L = leverage_night(players, history, n_games, options, R, proj_text)
    mk = lambda p: R["marks"][normalize_name(p.name)]
    return {"games": n_games, "group": NB.slate_group(n_games), "applied": R["applied"],
            "rulesOff": True,
            "complete": R["complete"], "days": R["days"], "missing": R["sync"]["missing"],
            "fetchError": R["sync"]["error"],
            "calls": [{"name": p.name, "team": p.team, "salary": p.salary,
                       "own": round(p.ownership, 1), "proj": round(p.proj, 1),
                       "why": mk(p)["why"]} for p in R["calls"]],
            "bones": [{"name": p.name, "team": p.team, "salary": p.salary,
                       "own": round(p.ownership, 1), "proj": round(p.proj, 1),
                       "mins": mk(p)["mins"], "ppm": mk(p)["ppm"],
                       "n6x": mk(p)["n6xSmall"]} for p in R["bones"]],
            "noGames": R["noGames"],
            "g21": [{"name": p.name, "team": p.team, "salary": p.salary,
                     "own": round(p.ownership, 1), "proj": round(p.proj, 1),
                     "mins": R["box"]["reads"][p.dk_id]["mins"],
                     "last3": R["box"]["reads"][p.dk_id]["rA"]} for p in R["box"]["g21"]],
            "matchup": {"ready": bool(L["mu"] and L["mu"]["ready"]),
                        "why": (L["mu"] or {}).get("why", "box scores missing"),
                        "line": (L["mu"] or {}).get("line"),
                        "list": L["muList"][:12], "max": 5},
            "leverage": {"named": (L["lev"] or {}).get("named", []),
                         "pick": (L["levPick"] or {}).get("name"),
                         "applied": L["levApplied"], "why": L["levWhy"],
                         "games": n_games}}


# The build the page's button runs (Stack Handover report, Dec 2): Stokastic's
# whole lineup file through the conditions and chop 4, the 150 spread apart,
# each 20 drawn at random; after lock a ruled-out player is replaced
# (stackbuild.py, stack_lib.py, stack.py). False = the build as it was. Showdown
# and run_build itself (the grader, the replays) are not touched.
STACK_BUILD = True


def _showdown_ask(p):
    """True when the request is a showdown slate (the stack is classic only)."""
    if ((p.get("options") or {}).get("format") or "") == "showdown":
        return True
    head = (p.get("dk") or "").lstrip("\ufeff").split("\n", 1)[0]
    return "CPT" in head.upper().split(",")


T1_OFF = ("weakChalkOff", "matchupOff", "leverOff", "liveOff", "g20Off", "g21Off")

# ---- the chalk sheet (Chalk Sheet handover, Nov 20; chalk_sheet.py) ----------
# One line per chalk player: what he needs at his price and ownership, the
# marks, the old rules as votes, and ticks. Nothing on it moves the build until
# a line is ticked; a tick becomes a cap or a minimum, the same as typing one.
NOTES_PATH = os.environ.get("NBA_NOTES") or os.path.expanduser(
    "~/Downloads/NBA Results 1/NBA Team Notes (master).md")
# Nov 21: "hold at his projected own" is gone (no rule puts a player into a set
# number of lineups). An off-pool player is let in with the option "letIn".
SHEET_TICKS = ("cap at half", "cap at three-quarters", "out")


def _needs_path():
    """The break-even table: the morning's refit (logs/needs.json) when there is
    one, else the table shipped with the tool."""
    import newbuild as NB
    p = os.path.join(NB.LOG_DIR, "needs.json")
    return p if os.path.exists(p) else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                    "needs.json")


_REFIT = {"running": False}


def refit_needs(wait=False):
    """Refit the break-even table from the saved nights (fit_needs.py) into
    logs/needs.json. A finished night is kept in logs/needs_cache.json, so only
    a new night is worked out (10 seconds to 3 minutes). Runs in the background:
    when the app starts and after a night is graded."""
    import threading
    import newbuild as NB

    def work():
        try:
            import fit_needs as FN
            os.makedirs(NB.LOG_DIR, exist_ok=True)
            os.environ["NBA_NEEDS_CACHE"] = os.path.join(NB.LOG_DIR, "needs_cache.json")
            T = FN.fit()
            if T.get("nights"):
                path = os.path.join(NB.LOG_DIR, "needs.json")
                with open(path + ".tmp", "w", encoding="utf-8") as fh:
                    json.dump(T, fh, indent=1)
                os.replace(path + ".tmp", path)
            # The players behind each mark, remade from the same saved nights (Nov 22):
            # the sheet prints its records from this file and the page shows the lists.
            # In its own process: it loads its own copies of the sheet and the fit.
            import subprocess
            here = os.path.dirname(os.path.abspath(__file__))
            out = os.path.join(NB.LOG_DIR, "mark_records.json")
            done = subprocess.run([sys.executable, os.path.join(here, "mark_records.py"),
                                   "--out", out + ".tmp"], capture_output=True, text=True,
                                  timeout=1200, env=dict(os.environ))
            if done.returncode == 0 and os.path.exists(out + ".tmp"):
                os.replace(out + ".tmp", out)
            else:
                print(f"mark lists not remade: {(done.stderr or '').strip()[-300:]}")
        except Exception as e:                # the shipped table stays in use
            print(f"break-even table not refit: {type(e).__name__}: {e}")
        finally:
            _REFIT["running"] = False

    if _REFIT["running"]:
        return
    _REFIT["running"] = True
    if wait:
        work()
    else:
        threading.Thread(target=work, daemon=True).start()


def _left_off_path():
    import newbuild as NB
    return os.path.join(NB.LOG_DIR, "left_off.json")


def _left_off_read():
    try:
        with open(_left_off_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def left_off_counts(day):
    """{name key: how many EARLIER nights he was marked "left off on purpose"}."""
    iso = day.isoformat()
    return {k: sum(1 for d in v if d < iso) for k, v in _left_off_read().items()
            if any(d < iso for d in v)}


def left_off_save(day, names):
    """Tonight's "left off on purpose" marks, by name with the night (it replaces
    anything saved for the same night by an earlier build)."""
    iso = day.isoformat()
    cur = _left_off_read()
    keys = {normalize_name(n) for n in (names or []) if (n or "").strip()}
    for k in list(cur):
        cur[k] = [d for d in cur[k] if d != iso]
    for k in keys:
        cur.setdefault(k, []).append(iso)
    cur = {k: sorted(v) for k, v in cur.items() if v}
    try:
        os.makedirs(os.path.dirname(_left_off_path()), exist_ok=True)
        with open(_left_off_path(), "w", encoding="utf-8") as fh:
            json.dump(cur, fh, indent=1)
    except OSError:
        pass


def sheet_night(players, active, logs, history, n_games, ls_map, pool_names, day, proj_text, inj):
    """Tonight's chalk sheet, from what the build already has."""
    import chalk_sheet as CS
    import leverage as LV
    return CS.chalk_sheet(players, active, logs, history, n_games, ls_map or {}, pool_names,
                          today=day, ceil=LV.ceilings(proj_text), inj=inj, needs=_needs_path(),
                          notes=NOTES_PATH, left_off=left_off_counts(day))


def sheet_ticks(o):
    """The ticks the page sent: {player name: tick}, only the ticks the sheet offers."""
    t = (o or {}).get("sheetTicks") or {}
    return {str(k): v for k, v in t.items() if v in SHEET_TICKS} if isinstance(t, dict) else {}


def sheet_preview(proj_text, linestar_text="", options=None):
    """What the page shows once the projections are dropped: the chalk sheet."""
    import chalk_sheet as CS
    import newbuild as NB
    import role as RL
    o = options or {}
    players, rep = read_projections(proj_text or "")
    if rep.get("error"):
        return {"error": rep["error"]}
    inj = NB.injury_tags(proj_text)
    n_games = len({p.game for p in players if "@" in (p.game or "") and p.proj > 0})
    pool_names = read_sharp(o.get("pool") or "") | read_sharp(o.get("cores") or "")
    for p in players:
        p.in_pool = normalize_name(p.name) in pool_names
    apply_removals(players, read_sharp(o.get("remove") or ""))
    ls_map = {}
    if (linestar_text or "").strip():
        ls, lrep = read_linestar(linestar_text)
        if not lrep.get("error") and not lrep.get("is_results"):
            ls_map = ls
    day = _slate_day(o)
    sync = RL.sync(day)
    logs = RL.load_logs(day)
    history = NB.load_history()
    active = [p for p in players if NB.is_active(p, inj)]
    S = sheet_night(players, active, logs, history, n_games, ls_map, pool_names, day,
                    proj_text, inj)
    if sync["missing"]:
        S["top"]["alerts"].append("ESPN box scores are missing for "
                                  + ", ".join(sync["missing"][:4])
                                  + (f" ({sync['error']})" if sync["error"] else "") + ".")
    # The players behind each mark on tonight's sheet, for the hover on its record
    # (mark_records.py makes the lists each morning; the counts printed are these lists).
    recs = CS.mark_records()
    on_sheet = {m["mark"] for x in S["lines"] for m in x["marks"]}
    keep = ("night", "games", "player", "team", "price", "projected_own", "needs", "big_game_score",
            "projection", "gap", "scored", "played", "reached_it", "big_game", "who_was_out")
    lists = {k: [{f: r.get(f) for f in keep} for r in v["players"]]
             for k, v in recs.items() if k in on_sheet}
    return {"sheet": S, "plan": CS.tick_plan(S, sheet_ticks(o), n_games), "markLists": lists,
            # for the page's flags: where the sheet's one suggested cap starts
            "flag": {"heavyOwn": CS.HEAVY_OWN, "heavyGap": CS.HEAVY_GAP, "games": n_games}}


def run_build(proj_text, field_text="", dk_text="", options=None, linestar_text=""):
    """The build (Nov 7 spec, newbuild.py). Showdown still goes to the old build.

    `field_text` may be one Stokastic lineups file or a list of them: every file
    saved for the night is read as one set (Before The Build, section 2)."""
    import newbuild as NB
    o = dict(options or {})
    # T1 (Top 10, Chalk Check And The Pick, 20s Spread And Pool reports, Nov 20):
    # the live build is the plain Nov 7 tool with G17. G7, G10, G11, G14, G20,
    # G21 and G1 (the file picked by projection) are off unless a caller passes
    # the switch itself (the grader, rebuilding a night built with them).
    for k_ in T1_OFF:
        o.setdefault(k_, True)
    o.setdefault("filePick", "top10")
    fields = [t for t in (field_text if isinstance(field_text, list) else [field_text])
              if (t or "").strip()]
    fields += [t for t in (o.get("fieldMore") or []) if (t or "").strip()]
    first_field = fields[0] if fields else ""
    dk0 = read_dk_entries(dk_text) if (dk_text or "").strip() else None
    players0, rep0 = read_projections(proj_text or "")
    teams0 = sorted({p.team for p in players0 if p.team})
    fmt0 = o.get("format") or (("showdown" if dk0["slots"][0] == "CPT" else "classic")
                               if dk0 and dk0.get("entries") else
                               ("showdown" if len(teams0) <= 2 else "classic"))
    if fmt0 == "showdown" or o.get("oldBuild"):
        return run_build_old(proj_text, first_field, dk_text, options, linestar_text)

    notes = []

    def say(kind, text, tag=None, label=None):
        notes.append({"type": kind, "text": text, "tag": tag, "label": label})

    players, rep = players0, rep0
    if rep.get("error"):
        return {"error": f"Projections file: {rep['error']}"}
    why_not = stokastic_problem(rep)
    if why_not and not o.get("allowNonStokastic"):
        return {"error": f"Not building: the projections file in slot 1 is not "
                         f"Stokastic's — {why_not}. Drop Stokastic's projections "
                         f"export (DK_NBA_…_Pre_Contest_Projections.csv) there.",
                "notes": notes}
    old_day = None if o.get("allowOldSlate") else _old_slate(players)
    if old_day:
        return {"error": "Not building: " + _old_slate_msg(old_day, players), "notes": notes}
    NB.save_pull(proj_text, "build")
    names = o.get("fileNames") or {}
    files = {k: {"name": names.get(k), "sha1": _fingerprint(t)}
             for k, t in (("proj", proj_text), ("field", first_field), ("dk", dk_text),
                          ("linestar", linestar_text)) if (t or "").strip()}
    say("info", f"Projections: {rep['players']} players.", "check",
        f"Stokastic projections ({rep['players']} players)")
    if rep.get("loose"):
        say("warn", "Columns matched by GUESS, not exact name — check these: "
                    + ", ".join(f"{k} <- “{h}”" for k, h in rep["loose"]))
    inj = NB.injury_tags(proj_text)

    dk = dk0
    if dk:
        if not dk.get("pool"):
            return {"error": "The DK file has entry rows but no player pool, so it is an "
                             "upload file, not DK's export. Download the entries file "
                             "again.", "notes": notes}
        hit, miss, _no_cpt = _attach_dk(players, dk, fields)
        say("good", f"DK entries: {len(dk['entries'])} entries, {hit} player IDs matched.",
            "check", f"DK entries ({len(dk['entries'])}, {hit} player IDs matched)")
        if NB.NAME_MATCH_ON:
            # The name match: say who was matched, and do not go on without a
            # player who matters (in the typed pool, named in Stokastic's
            # lineups, or projected 2%+ owned) unless he is typed under Remove.
            import namefix as NF
            nf_ = dk.get("nameFix") or {}
            for p_, rec_, how_ in nf_.get("matched") or ():
                if p_.proj > 0:
                    say("good", f"Name match: Stokastic's {p_.name} is DK's {rec_['name']} "
                                f"({how_}). He is on the slate.", "check",
                        f"name match: {p_.name} = {rec_['name']}")
            seat_ = NF.seats(fields)
            typed_ = read_sharp(o.get("pool") or "") | read_sharp(o.get("cores") or "")
            gone_ = read_sharp(o.get("remove") or "")
            stop_ = [(p_, why_) for p_, why_ in nf_.get("unmatched") or ()
                     if NF.matters(p_, why_, typed_, seat_) and normalize_name(p_.name) not in gone_]
            if stop_:
                return {"error": "Not building: " + "; ".join(
                    f"{p_.name} ({p_.team}, ${p_.salary:,}, projected {p_.proj:.1f}, "
                    f"{p_.ownership:.0f}% owned"
                    + (", in your pool" if normalize_name(p_.name) in typed_ else "")
                    + (f", in {sum((seat_.get(normalize_name(p_.name)) or {}).values())} of "
                       f"Stokastic's lineups" if seat_.get(normalize_name(p_.name)) else "")
                    + f") has no DK player the tool can match him to: {why_}"
                    for p_, why_ in stop_[:6])
                    + ". He cannot be entered and every lineup of the file holding him would be "
                      "skipped. Download the DK entries file again if it is the wrong slate's; "
                      "to build without him, type his name under Remove.", "notes": notes}
        live_miss = [p.name for p in players if p.name in miss and p.proj > 0]
        if live_miss:
            say("warn", f"{len(live_miss)} projected player(s) have no DK match by name "
                        f"and cannot be used: " + ", ".join(live_miss[:10]))
        if hit < 0.8 * (hit + len(miss)):
            return {"error": f"Only {hit} of {hit + len(miss)} players matched the DK "
                             f"entries file — almost certainly the wrong slate's export.",
                    "notes": notes}
        if tuple(dk["slots"]) != CLASSIC_SLOTS:
            say("warn", f"The DK file's slots are {', '.join(dk['slots'])}, not DK's NBA "
                        f"classic slots. Is this the right export?")
        players = [p for p in players if str(p.dk_id).isdigit()]
    games = sorted({p.game for p in players if "@" in (p.game or "") and p.proj > 0})
    n_games = len(games)
    say("info", f"{n_games} games ({NB.slate_group(n_games)}).", "check",
        f"{n_games} games")

    # LineStar: its projection is logged only, used for the 0-projection scratch
    # check; its own feeds the field predictor (field.py), logged and shadow only.
    ls_map = {}
    if (linestar_text or "").strip():
        ls, lrep = read_linestar(linestar_text)
        if not lrep.get("error") and not lrep.get("is_results"):
            if NB.NAME_MATCH_ON and dk:      # LineStar spells him DK's way
                import namefix as NF
                NF.also(ls, (dk.get("nameFix") or {}).get("fixes"))
            ls_map = ls
            zeroed = []
            for p in players:
                rec = ls.get(normalize_name(p.name))
                if rec:
                    p.ls_proj = rec.get("proj")
                    p.ls_status = rec.get("status") or ""
                    if p.proj > 0 and p.ls_proj is not None and (p.ls_proj <= 0
                                                                  or p.ls_status == "4"):
                        zeroed.append(p)
            if zeroed:
                say("warn", "LineStar has these at 0 or out while Stokastic still projects "
                            "them: " + ", ".join(f"{p.name} ({p.proj:.1f})" for p in zeroed[:10])
                            + ". If one is a real scratch, put him in Late scratch.")

    # Pool (cores are pool players), removals, caps and minimums.
    pool_names = read_sharp(o.get("pool") or "") | read_sharp(o.get("cores") or "")
    known = {normalize_name(p.name) for p in players}
    if NB.NAME_MATCH_ON and dk:              # a pool typed with DK's spelling of him
        import namefix as NF
        fx_ = (dk.get("nameFix") or {}).get("fixes") or {}
        pool_names = NF.also_names(pool_names, fx_)
        known |= set(fx_.values())
    for p in players:
        p.in_pool = normalize_name(p.name) in pool_names
        p._sheet = bool(pool_names)
    missed = sorted(pool_names - known)
    if missed:
        say("warn", f"{len(missed)} name(s) on your sheet match no player on this slate "
                    f"and were ignored: " + ", ".join(missed[:12]))
    if pool_names:
        say("info", f"Your pool: {sum(1 for p in players if p.in_pool)} players.", "check",
            f"pool of {sum(1 for p in players if p.in_pool)}")
    removed_names = read_sharp(o.get("remove") or "")
    removed, rem_missing = apply_removals(players, removed_names)
    if rem_missing:
        say("warn", "Not on this slate, so NOT removed: " + ", ".join(rem_missing))
    for r in removed:
        say("info", f"Removed {r['name']} (was {r['proj']}). Nothing is shifted to his "
                    f"teammates; a fresh Stokastic pull is the better fix when there is time.")

    # Contests: a 20-entry (or smaller) contest gets the 20-max build, anything
    # bigger the 150 build. One set per kind, shared by the contests of that kind.
    contests = _contests(dk["entries"]) if dk and dk.get("entries") else []
    # Only the contests ticked on the page (Nov 7: hand-built contests are left
    # out of the upload file, so DK keeps them as entered). None = all of them.
    picked = o.get("contests")
    if contests and picked is not None:
        picked = {str(x) for x in picked}
        skipped = [(cid, nm, es) for cid, nm, es in contests if str(cid) not in picked]
        contests = [(cid, nm, es) for cid, nm, es in contests if str(cid) in picked]
        if skipped:
            say("info", "Left alone (not ticked, not in the upload file): " + "; ".join(
                f"{nm or cid} ({len(es)} entr{'y' if len(es) == 1 else 'ies'})"
                for cid, nm, es in skipped), "check",
                f"{len(skipped)} contest(s) left alone")
        if not contests:
            return {"error": "No contest is ticked in Settings — tick the contests the "
                             "tool should fill.", "notes": notes}
    if contests:
        n_big = max([len(es) for _c, _n, es in contests if len(es) > NB.SMALL_SET] or [0])
        n_small = max([len(es) for _c, _n, es in contests if len(es) <= NB.SMALL_SET] or [0])
    else:
        n_req = 150 if str(o.get("n") or "auto").lower() == "auto" else max(1, _i(o.get("n"), 150))
        n_big, n_small = (n_req, 0) if n_req > NB.SMALL_SET else (0, n_req)

    by_id = {p.dk_id: p for p in players}
    by_name = {normalize_name(p.name): p for p in players}
    field = []
    for t in fields:
        raw, frep = read_field(t, by_id=by_id, by_name=by_name)
        if frep.get("error") or frep.get("format") != "classic":
            say("warn", "A Stokastic lineups file could not be read as classic lineups "
                        f"({frep.get('error') or frep.get('format')}) — skipped.")
            continue
        got, _bad = _field_lineups(raw, "classic")
        field += got
    if fields:
        say("good", f"Stokastic lineups: {len(field):,} read from {len(fields)} file(s).",
            "check", f"Stokastic lineups ({len(field):,})")

    seed = _i(o.get("seed"), 0)
    history = NB.load_history()

    # Weak chalk (Weak Chalk Rebuild report, Nov 13): on 2-4 games left out of
    # the build; on 5+ a shadow build, logged only.
    R = role_night(players, inj, history, n_games, o)
    if not R["complete"]:
        say("warn", "ESPN box scores are missing for "
                    + (", ".join(R["sync"]["missing"][:6]) or "every night")
                    + (f" ({R['sync']['error']})" if R["sync"]["error"] else "")
                    + ", so the weak chalk rule is NOT applied tonight. Check the "
                      "internet connection and build again.")
    if R["calls"]:
        lines = "; ".join(_call_line(R, p) for p in R["calls"] if p not in R["kept"])
        if R["applied"] and R["out_ids"]:
            say("info", "Weak chalk left out of every lineup (2-4 games): " + lines
                + ". To keep one, untick him under Weak chalk and build again.",
                "check", f"weak chalk out: {len(R['out_ids'])}")
        elif R["out_ids"]:
            say("info", f"Weak chalk tonight ({NB.slate_group(n_games)}, shadow only — "
                        f"the build is unchanged): " + lines + ". The set without "
                        f"them is saved for the review.")
        if R["kept"]:
            say("info", "Weak chalk kept by hand: " + ", ".join(p.name for p in R["kept"]))
    if R["bones"]:
        say("info", "Bones type tonight (small role, has smashed in it; shown, not used): "
                    + ", ".join(f"{p.name} (${p.salary:,}, {p.proj:.0f} proj, "
                                f"{p.ownership:.0f}%{'' if p.in_pool else ', not in your pool'}, "
                                f"{R['marks'][normalize_name(p.name)]['ppm']} a minute, "
                                f"{R['marks'][normalize_name(p.name)]['n6xSmall']} games of 6x "
                                f"in under 24 min)" for p in R["bones"]))
    bad = _bad_chalk(o.get("badChalk"), players)
    if bad:
        say("info", "Your bad chalk calls (logged, no effect on the build): " + "; ".join(
            f"{b['name']}{' — ' + b['reason'] if b['reason'] else ''}"
            + ("" if b["matched"] else " (no player by that name)")
            + (" — also a weak chalk call" if b["matched"] and any(
                p.name == b["name"] for p in R["calls"]) else "") for b in bad))
    weak_caps = R["out_ids"] if R["applied"] else set()
    shadow = {}
    BXr = R["box"]["reads"]
    if R["complete"]:
        g21_live = [p for p in R["box"]["g21"] if p.dk_id in R["g21Out"]]
        if g21_live:
            say("info", "Owned bench players whose role hasn't changed, left out of every "
                        "lineup (G21): " + "; ".join(
                            f"{p.name} (${p.salary:,}, {p.ownership:.0f}% own, Stokastic "
                            f"{BXr[p.dk_id]['mins']:.0f} min, last 3 avg {BXr[p.dk_id]['rA']:.0f})"
                            for p in g21_live)
                + ". To keep one, untick him under Weak chalk and build again.",
                "check", f"bench role unchanged out: {len(g21_live)}")
        if R["g21Kept"]:
            say("info", "Bench role-unchanged kept by hand: "
                + ", ".join(p.name for p in R["g21Kept"]))
        if R["g20"]:
            say("info", "Part-time starters floored at 2x their own in the 150 and the 20s "
                        "(G20): " + "; ".join(
                            f"{p.name} (${p.salary:,}, {p.ownership:.0f}% own, "
                            f"{BXr[p.dk_id]['starts']} start{'s' if BXr[p.dk_id]['starts'] != 1 else ''}"
                            f" this season, {BXr[p.dk_id]['minStarts']:.0f} min and "
                            f"{BXr[p.dk_id]['dkStarts']:.1f} DK in them; out: "
                            f"{', '.join(BXr[p.dk_id]['regularOut'][:2])})" for p in R["g20"]),
                "check", f"part-time starters: {len(R['g20'])}")
        fs = R["box"]["firstStarts"]
        if fs:
            say("warn", "Stokastic has these starting and they have NOT started a game this "
                        "season; their lineups aren't out yet, so the start is a guess "
                        "(68% of these really started): " + "; ".join(
                            f"{p.name} ({BXr[p.dk_id]['games']} games, 0 starts"
                            + (f", tips in {m} min" if m is not None else "") + ")"
                            for p, m in fs)
                + ". A fresh pull after his lineup is out settles it.")
    waves = BR.tip_waves([p for p in players if NB.is_active(p, inj)])
    if waves:
        say("info", "Later tip waves — pull a fresh Stokastic file and run late swap "
                    "from: " + "; ".join(
                        f"{BR.clock(w['pullBy'])} for the {BR.clock(w['tip'])} tip "
                        f"({', '.join(w['teams'])})" for w in waves)
            + ". Each wave's lineups are out about 30 minutes before its tip (G22).")
    dk_calls = _dk_calls(o.get("dkCalls"), players)
    if dk_calls:
        say("info", "DK's calls (logged, no effect on the build): " + "; ".join(
            c["typed"] + ("" if c["matched"] else " (no player by that name)")
            for c in dk_calls))
    splits = []
    if R["complete"]:
        try:
            import rotation as RT
            splits = RT.center_splits(R["box"]["outs"], R["active"], R["jk"], R["date"])
        except Exception:                                    # noqa: BLE001
            splits = []
        sp = [s for s in splits if s["split"]]
        if sp:
            say("info", "Center split tonight (logged, no effect): " + "; ".join(
                f"{s['backup']} with {s['out']} out ({100 * s['shared']:.0f}% of their "
                f"minutes together; {s['own']:.0f}% own, Stokastic {s['mins']:.0f} min)"
                for s in sp))

    # The field predictor (Predicting The Field report, Nov 13): every player's
    # predicted own and the named over-drafts, logged; a shadow set with each
    # over-draft capped at half his projected own. The build is unchanged.
    FD = FP.tonight([p for p in players if NB.is_active(p, inj)], R["marks"], ls_map,
                    set(R["hits"]), n_games)
    od_calls = FD["over"] if FD and FD["lineStar"] else []
    if FD and not FD["lineStar"]:
        say("info", "No LineStar file: the field predictor's over-draft calls need its "
                    "own (most of the predictor), so there are none tonight. Drop "
                    "LineStar with the projections to log them.")
    elif FD:
        if od_calls:
            say("info", "The field's over-drafts tonight (predicted 3+ points over projected "
                        "own; shadow only, the build is unchanged): " + "; ".join(
                            f"{r['name']} ({r['own']:.0f}% \u2192 {r['own'] + r['miss']:.0f}%)"
                            for r in od_calls) + ".")
        if FD["under"]:
            say("info", "Predicted 3+ under projected own (logged): " + "; ".join(
                f"{r['name']} ({r['own']:.0f}% \u2192 {r['own'] + r['miss']:.0f}%)"
                for r in FD["under"]))

    # The Nov 14 rules (Matchup and Leverage reports). G10, the easy-matchup
    # floor: pool players at 5-20% own in the most generous matchups, floored at
    # 2x their projected own in the 150 and the 20s. G11, the leverage block: on
    # 5+ game slates, 30 of the 150 built around the named stud with the most
    # reasons, replacing the lineups that hold the most scattered positions.
    LN = leverage_night(players, history, n_games, o, R, proj_text)
    mu_raise = {c["id"]: MU.FLOOR_K * c["own"] / 100.0 for c in LN["muCalls"]}
    lev_anchor = {"id": LN["levPick"]["id"], "k": LV.BLOCK} if LN["levApplied"] else None
    lev20_shadow = {}
    if not o.get("matchupOff"):
        if not LN["mu"]:
            say("warn", "Box scores missing, so there is NO easy-matchup floor tonight.")
        elif not LN["mu"]["ready"]:
            say("info", "No easy-matchup floor tonight: " + LN["mu"]["why"] + ".")
        elif LN["muCalls"]:
            say("info", "Easy matchups, raised to 2x their projected own in the 150 and the "
                        "20s: " + "; ".join(
                            f"{c['name']} (v {c['opp']}, {100 * c['figure']:+.1f}%, "
                            f"{c['own']:.0f}% own)" for c in LN["muCalls"])
                + f". The line tonight is {100 * LN['mu']['line']:+.1f}%. To skip one, "
                  f"untick him under Easy matchups and build again.", "check",
                f"easy matchups: {len(LN['muCalls'])}")
        else:
            say("info", "No pool player at 5-20% own is in an easy matchup tonight "
                        f"(the line is {100 * LN['mu']['line']:+.1f}%).")
        if LN.get("muSkipped"):
            say("info", "Easy matchups skipped by hand: " + ", ".join(LN["muSkipped"]))
    if not o.get("leverOff") and LN["lev"]:
        named = LN["lev"]["named"]
        pk = LN["levPick"]
        if LN["levApplied"]:
            say("info", f"Leverage stud: {pk['name']} (${pk['salary']:,}, {pk['own']:.0f}% own, "
                        f"{pk['proj']:.0f} proj{'' if pk['inPool'] else ', added from off your pool'}"
                        f"; {LV.why(pk)}). {LV.BLOCK} of the 150 are built around him, "
                        f"replacing the {LV.BLOCK} lineups holding the most scattered "
                        f"positions. To change or drop him, use Leverage stud and build again.",
                "check", f"leverage: {pk['name']}")
        elif named:
            say("info", "Named studs tonight, no leverage block (" + LN["levWhy"] + "): "
                + ", ".join(r["name"] for r in named))
        others = [r for r in named if not pk or r["id"] != pk["id"]]
        if LN["levApplied"] and others:
            say("info", "Other named studs (not used): " + "; ".join(
                f"{r['name']} ({r['own']:.0f}%, {r['nReasons']} reasons)" for r in others))
    lever = _bad_chalk(o.get("leverage"), players)
    if lever:
        say("info", "Your sharp's leverage calls (logged, no effect on the build): " + "; ".join(
            f"{b['name']}{' — ' + b['reason'] if b['reason'] else ''}"
            + ("" if b["matched"] else " (no player by that name)") for b in lever))

    # G14 (Win Not Cash and Juice The Live Piece reports, Nov 15): on 5-7 games
    # the 150 takes only Stokastic's lineups with one live piece (the fewest-owned
    # player at 2-10% own). The 20s and other slates are unchanged. G12 (the
    # low-owned stud floor) is a shadow since Nov 17 (Contest Review 11-17);
    # studFloor=True only when the grader rebuilds Nov 15-16.
    win = None if o.get("liveOff") else NB.win_spec(n_games, stud_floor=o.get("studFloor"))
    win_shadow = {}
    act_now = [p for p in players if NB.is_active(p, inj)]
    if win and n_big:
        say("info", "One live piece tonight (5-7 games): the 150 is picked only from "
                    "Stokastic's lineups whose fewest-owned player is projected at 2-10% own.")

    # The Nov 19 build (Step Back, Box Score Read, Rotation Read, Sim Chalk):
    # G17 the 20s from the 150 on 5+ games; G20 the part-time-starter floor
    # (2x own, in the 150 and the 20s, beside G10's raises); G21 the owned bench
    # player whose role has not changed, left out on every slate.
    BX = R["box"]
    g20_raise = {p.dk_id: BR.G20_K * p.ownership / 100.0 for p in R["g20"]}
    raises = dict(mu_raise)
    for k, v in g20_raise.items():
        raises[k] = max(raises.get(k, 0.0), v)
    g21_caps = {k: 0 for k in R["g21Out"]}
    from150 = n_games >= NB.FROM150_GAMES and not o.get("from150Off")
    # T1: the 150 is spread (no two lineups sharing more than 5 players; on 5-7
    # games the file is cut to the top-10 shape first and no player is in more
    # than 60%). The 20s on 5+ games are every 7th lineup of that same 150.
    # Nov 21: the pool respected. On 5+ games Stokastic's file is first cut to
    # lineups made only of pool players (option poolOff rebuilds a night built
    # before this). "letIn": off-pool names let in tonight, no count set.
    spread = None if o.get("spreadOff") else NB.spread_spec(n_games, pool=not o.get("poolOff"))
    let_names = {normalize_name(str(x)) for x in (o.get("letIn") or [])} if n_games >= 5 else set()
    tk_k = None if o.get("takeoverK") is None else float(o.get("takeoverK"))
    t3_k = None if o.get("top3K") is None else float(o.get("top3K"))
    if spread and (n_big or (n_small and from150)):
        say("info", f"The 150 tonight: no two lineups share more than {spread['limit']} players"
            + (f"; Stokastic's file is cut to the top-10 shape first, and no player is in "
               f"more than {spread['cap']:.0%} of the 150" if spread.get("shape") else "")
            + ". The lean, the easy-matchup floor, the leverage block, the live piece, the "
              "part-time-starter floor and the leave-outs are OFF (Nov 20).")
    top_owned = max(act_now, key=lambda p: p.ownership) if act_now else None
    nb_shadow = {}            # the Nov 19 shadow sets: {name: {kind: [[names]]}}

    def names_of(chunks_):
        return [[[p.name for p in r] for r in ros] for ros, _s in chunks_]

    # The chalk sheet (Chalk Sheet handover, Nov 20). A ticked line becomes a
    # cap (a percent of the set) or a minimum (lineups), added to what is typed
    # in the two boxes; a typed line for the same player wins.
    import chalk_sheet as CS
    typed_caps, typed_floors = o.get("capPlayers") or "", o.get("floorPlayers") or ""
    try:
        sheet = sheet_night(players, R["active"], R["logs"], history, n_games, ls_map,
                            pool_names, R["date"], proj_text, inj)
    except Exception as e:                    # the sheet is never worth losing the build over
        sheet = None
        say("warn", f"The chalk sheet could not be made ({type(e).__name__}: {e}); the "
                    f"build is unchanged and no tick is applied.")
    ticked = sheet_ticks(o) if sheet else {}
    plan, tick_small, sheet_effect = None, {}, None
    caps_text, floors_text = typed_caps, typed_floors    # what the build reads: typed + ticks
    if sheet:
        plan = CS.tick_plan(sheet, ticked, n_games)
        by_nm_ = {normalize_name(p.name): p for p in players}
        has_cap = set(_player_caps(typed_caps, players)[0])
        has_floor = set(_player_floors(typed_floors, players)[0])
        add_c, add_f, skipped = [], [], []
        for nm_, pct_ in plan["caps_percent"].items():
            q = by_nm_.get(normalize_name(nm_))
            if q is None or q.dk_id in has_cap:
                skipped.append(nm_)
            else:
                add_c.append(f"{q.name} {pct_:g}%")
        if add_c:
            caps_text = "\n".join([typed_caps] + add_c).strip()
        if add_f:
            floors_text = "\n".join([typed_floors] + add_f).strip()
        if ticked:
            say("info", "Chalk sheet ticks: " + "; ".join(f"{k} ({v})" for k, v in ticked.items())
                + ". " + plan["text"]
                + (" A typed cap or minimum for the same player wins, so the tick was "
                   "skipped for: " + ", ".join(skipped) + "." if skipped else "")
                + (" Not understood: " + "; ".join(plan["not_understood"]) + "."
                   if plan["not_understood"] else ""))
        sug_ = [f"{x['name']} ({t['tick']}, {t['cap_percent']:g}%)" for x in sheet["lines"]
                for t in x["ticks"] if t["suggested"]]
        left_ = [x for x in sug_ if x.split(" (")[0] not in ticked]
        if left_:
            say("warn", "Heavily owned and projected under what he needs, with a suggested "
                        "tick you did not take: " + "; ".join(left_) + ".")

    sets, all_notes = {}, []
    win20_applied = False     # Nov 25: the 20s taken from Stokastic's file by Win%
    base150 = None            # the 150 the 20s are drawn from (G17)
    for kind, n in (("big", n_big), ("small", n_small)):
        if not n:
            continue
        pc, pmiss, pbad, pbig = _player_caps(caps_text, players, n)
        caps = {k: int(round(v * n)) for k, v in pc.items()}
        if kind == "big" or not n_big:
            if pmiss:
                say("warn", "No player on this slate matches these caps, so they are NOT "
                            "in force: " + "; ".join(pmiss))
            if pbad:
                say("warn", "These cap lines need a name and a number of lineups (or a "
                            "percentage) — ignored: " + "; ".join(pbad))
            if pbig:
                say("warn", "These caps are more lineups than the set, so they cap "
                            "nothing: " + "; ".join(pbig))
        floors, fmiss, fbad = _floor_lineups(floors_text, players, n,
                                             n_big if kind == "small" else 0)
        if kind == "small":
            floors.update({k: min(v, n) for k, v in tick_small.items() if k in floors})
        if (kind == "big" or not n_big) and (fmiss or fbad):
            say("warn", "Minimum lines not read: " + "; ".join(fmiss + fbad))
        copies = 1
        if kind == "small" and contests:
            copies = max(1, sum(1 for _c, _n, es in contests if 1 < len(es) <= NB.SMALL_SET))
        bcaps = dict(caps)
        bcaps.update({k: 0 for k in weak_caps})
        bcaps.update(g21_caps)
        anc = lev_anchor if kind == "big" else None

        # The tick that lets an off-pool player in (no count): the names the page sends in "letIn".
        let_in = {p.dk_id for p in players if normalize_name(p.name) in let_names}

        def bset(n_=n, caps_=None, raises_=None, anchor_=anc, win_=win if kind == "big" else None,
                 copies_=copies, upper_=None, floors_=floors, spread_=spread):
            return NB.build_set(players, n_, n_games, field, inj,
                                bcaps if caps_ is None else caps_, floors_, seed, history,
                                slotting=C.best_slotting, copies=copies_,
                                file_pick=o.get("filePick") or None,
                                raises=raises if raises_ is None else raises_,
                                anchor=anchor_, win=win_, upper=upper_, spread=spread_,
                                takeover_k=tk_k, top3_k=t3_k, let_in=let_in)

        def shadow_of(name, **kw):
            sh = bset(**kw)
            nb_shadow.setdefault(name, {})[kind] = names_of(sh["chunks"])
            return sh

        if kind == "small" and from150:
            # G17: each 20-max takes 20 of the 150, every 7th lineup.
            if base150 is None:
                fl150 = _floor_lineups(floors_text, players, 150)[0]
                c150 = {k: int(round(v * 150)) for k, v in pc.items()}
                c150.update({k: 0 for k in weak_caps})
                c150.update(g21_caps)
                base150 = bset(n_=150, anchor_=lev_anchor, win_=win, copies_=1,
                               caps_=c150, floors_=fl150)
            res = {"rosters": [], "sources": [], "notes": [], "meta": dict(base150["meta"])}
            res["chunks"] = NB.twenties_from(base150["rosters"], base150["sources"], copies)
            res["notes"] += NB.twenties_min(res["chunks"], base150["rosters"],
                                            base150["sources"], floors, by_id)
            res["rosters"], res["sources"] = res["chunks"][0]
            res["meta"]["from150"] = {"step": NB.FROM150_STEP, "copies": len(res["chunks"]),
                                      "starts": [ci % NB.FROM150_STEP + 1
                                                 for ci in range(len(res["chunks"]))],
                                      "entered150": bool(n_big)}
            res["notes"].append(f"{n_games} games: each 20-max takes 20 of the 150, every "
                                f"{NB.FROM150_STEP}th lineup (contest 1 from lineup 1, contest 2 "
                                f"from lineup 2, ...)" + ("" if n_big else
                                "; the 150 was built for this and not entered"))
            # G18 (shadow, 5-7 games): the 20s skip the most-owned player.
            if win and top_owned is not None:
                nb_shadow.setdefault("g18_skipTopOwned", {})[kind] = names_of(
                    NB.twenties_from(base150["rosters"], base150["sources"], copies,
                                     skip=top_owned.dk_id))
            # Sim Chalk (shadow): the pool-built 20s picked by their upper end, the
            # Std Dev halved for players projected 24 minutes or under.
            shadow_of("narrowedSpread20", upper_=NB.upper_sd(act_now))
        else:
            res = bset()
        sets[kind] = res
        if kind == "big":
            base150 = res
        if kind == "small" and LN["levApplied"] and not from150:
            sh = bset(anchor_={"id": LN["levPick"]["id"], "k": LV.SHADOW_20})
            lev20_shadow[kind] = names_of(sh["chunks"])
        if (R["out_ids"] and not R["applied"] and R["complete"] and not o.get("weakChalkOff")
                and not (kind == "small" and from150)):
            scaps = dict(bcaps)
            scaps.update({k: 0 for k in R["out_ids"]})
            sh = bset(caps_=scaps, win_=None)
            shadow[kind] = names_of(sh["chunks"])
            # Box Score Read (shadow): G8's bench calls are dropped when a
            # box-score minutes read is 3+ over Stokastic's.
            boxed = {k for k in R["out_ids"] if not (
                by_id[k].starting is False and k in BX["reads"]
                and BR.any_over(BX["reads"][k]))}
            if boxed != R["out_ids"]:
                scaps = dict(bcaps)
                scaps.update({k: 0 for k in boxed})
                shadow_of("weakChalkBoxChecked", caps_=scaps, win_=None)
        if win and kind == "big":
            # G14's shadows: the rare pair (to 20 fires), the 150 without the rule
            # (the cash rate with and without it), and the 150 with G12's stud
            # floor (back to shadow Nov 17; build at 20 fires if ahead by 0.3+).
            # G19 (Step Back, Nov 19): no live piece in more than 5% of the 150.
            shw = [("rarepair", NB.win_spec(n_games, pair=NB.RARE_PAIR)), ("nolive", None),
                   ("g19spread", NB.win_spec(n_games, spread=NB.G19_SPREAD))]
            if not win.get("studFloor"):
                shw.append(("studfloor", NB.win_spec(n_games, stud_floor=True)))
            for nm, w_ in shw:
                sh = bset(win_=w_)
                win_shadow[nm] = [[p.name for p in r] for r in sh["rosters"]]
        if ticked and kind == "big" and (caps_text != typed_caps or floors_text != typed_floors):
            pc0 = _player_caps(typed_caps, players, n)[0]
            c0 = {k: int(round(v * n)) for k, v in pc0.items()}
            c0.update({k: 0 for k in weak_caps})
            c0.update(g21_caps)
            f0 = _floor_lineups(typed_floors, players, n)[0]
            sh = bset(caps_=c0, floors_=f0)
            nb_shadow.setdefault("sheet_noTicks", {})["big"] = names_of(sh["chunks"])
            sheet_effect = CS.tick_effect(sh["rosters"], res["rosters"])
            say("info", f"Your ticks changed {sheet_effect['lineups_changed']} of the 150's "
                        f"{sheet_effect['of']} lineups"
                + (" (on a slate drawn from your pool, a player added to the pool redraws "
                   "the set)." if plan["minimums_lineups_150"] and not (5 <= n_games <= 7) else ".")
                + (" Up: " + ", ".join(f"{g['name']} {g['before']} to {g['after']}"
                                       for g in sheet_effect["gained"][:5]) + "."
                   if sheet_effect["gained"] else "")
                + (" Down: " + ", ".join(f"{g['name']} {g['before']} to {g['after']}"
                                         for g in sheet_effect["lost"][:5]) + "."
                   if sheet_effect["lost"] else ""))
        if spread and (kind == "big" or (kind == "small" and from150 and not n_big)):
            # T1's stop rule reads these (the scoreboard): the same night's 150
            # with no spread at all (plain + G17), and with the limit and the
            # cap but no shape. On a file night there is no draw between them.
            kw150 = {} if kind == "big" else dict(
                n_=150, anchor_=lev_anchor, win_=win, copies_=1, caps_=c150, floors_=fl150)
            for nm_, sp_ in (("t1_plain", None),
                             ("t1_limitCap", NB.spread_spec(n_games, shape=False,
                                                            pool=not o.get("poolOff")))):
                if sp_ != spread:
                    sh = bset(spread_=sp_, **kw150)
                    nb_shadow.setdefault(nm_, {})["big"] = names_of(sh["chunks"])
        if kind == "big" or not from150:
            if lev_anchor and kind == "big":
                # Step Back (shadow): G11's block at 45 lineups instead of 30.
                shadow_of("g11Block45", anchor_={"id": lev_anchor["id"], "k": LV.SHADOW_BLOCK})
            if R["g20"]:
                shadow_of("noG20", raises_=dict(mu_raise))
            if R["g21Out"]:
                c_ = dict(caps)
                c_.update({k: 0 for k in weak_caps})
                shadow_of("noG21", caps_=c_)
            cap_own = lambda ps: dict(bcaps, **{p.dk_id: min(bcaps.get(p.dk_id, n),
                                                            int(round(p.ownership / 100.0 * n)))
                                                for p in ps})
            fs = [p for p, _m in BX["firstStarts"]]
            if fs:
                # Rotation Read (shadow): a first start Stokastic is guessing at,
                # held at his projected own.
                shadow_of("firstStartAtOwn", caps_=cap_own(fs))
            lmc = [p for p in BX["lowMinuteChalk"] if BR.is_center(p)
                   and p.dk_id not in R["out_ids"] and p.dk_id not in R["g21Out"]]
            if lmc:
                # Sim Chalk (shadow): the low-minute chalk center held at his own.
                shadow_of("lowMinuteCenterAtOwn", caps_=cap_own(lmc))
            for nm, ps in (("sensabaughFloor", BX["sensabaugh"]),
                           ("pointsInStartsFloor", BX["pointsInStarts"])):
                if ps:
                    # Box Score Read (shadows): floored at 1.5x own.
                    r_ = dict(raises)
                    for p in ps:
                        r_[p.dk_id] = max(r_.get(p.dk_id, 0.0), BR.SHADOW_K * p.ownership / 100.0)
                    shadow_of(nm, raises_=r_)
        # Nov 25 (Tonight note): Stokastic's file taken plainly by Win%. The 20s are
        # its first 20, the same 20 in every 20-max; the 150 is its first 150 that
        # spend the whole $50,000. NB.WIN20_ON / NB.WIN150_ON = False (or the
        # options win20Off / win150Off) give back the lineups built above.
        if kind == "small" and NB.WIN20_ON and not o.get("win20Off"):
            top = NB.file_by_win(field, players, inj, C.best_slotting, n)
            if len(top) >= n:
                n_ch = len(res.get("chunks") or []) or copies
                res["chunks"] = [([list(r) for r in top], ["vendor"] * len(top))
                                 for _ in range(n_ch)]
                res["rosters"], res["sources"] = res["chunks"][0]
                res["meta"].pop("from150", None)
                res["meta"]["win20"] = {"n": len(top), "copies": n_ch}
                res["notes"] = [f"Stokastic's first {len(top)} lineups by Win%, the same "
                                f"{len(top)} in every 20-max. Typed caps and minimums do not "
                                f"act on them; removals do."]
                win20_applied = True
            else:
                say("warn", f"Stokastic's file gave only {len(top)} lineups that can be entered, "
                            f"so the 20s are the tool's own tonight.")
        if kind == "big" and NB.WIN150_ON and not o.get("win150Off"):
            top = NB.file_by_win(field, players, inj, C.best_slotting, n, whole=True)
            n_whole = len(top)
            if n_whole < n:                     # short: fill by Win% whatever salary is left
                have = {frozenset(p.dk_id for p in r) for r in top}
                for r in NB.file_by_win(field, players, inj, C.best_slotting, 2 * n):
                    if len(top) >= n:
                        break
                    if frozenset(p.dk_id for p in r) not in have:
                        top.append(r)
            if len(top) >= n:
                res["rosters"] = [list(r) for r in top]
                res["sources"] = ["vendor"] * len(top)
                res["chunks"] = [(res["rosters"], res["sources"])]
                res["meta"]["win150"] = {"n": len(top), "whole": n_whole}
                res["notes"] = [f"Stokastic's first {len(top)} lineups by Win% that spend the "
                                f"whole $50,000" + ("" if n_whole >= n else
                                f" ({n_whole} do; the rest are the next by Win%)")
                                + ". Typed caps and minimums do not act on them; removals do."]
            else:
                say("warn", f"Stokastic's file gave only {len(top)} lineups that can be entered, "
                            f"so the 150 is the tool's own tonight.")
        # Nov 25 (After Lock handover): the 150 made from the typed pool by the
        # lineup maker. NB.MAKER_ON = False (or the option makerOff) gives back
        # the 150 chosen above. Typed removals, caps, minimums and ticks act on
        # it: removals through is_active, the rest as the caps and minimums
        # worked out above for this set.
        if kind == "big" and NB.MAKER_ON and not o.get("makerOff"):
            import maker as MK
            import role as RLm
            act = [p for p in players if NB.is_active(p, inj)]
            core, why = [], {}
            if NB.MAKER_CORE:
                mlogs = RLm.load_logs(_slate_day(o))
                mjk = RLm._joiner(mlogs["games"])
                if getattr(NB, "ROLE_READ_ON", False):
                    import roleread as RRm
                    named = MK.role_core(act, RRm.read(players, mlogs, mjk))
                else:
                    named = MK.core_players(act, mlogs, mjk)
                for p, w in named:
                    core.append(p.dk_id)
                    why[p.name] = w
            # Nov 29: a player ticked "let him in" goes to the maker as a pool player, no count set
            # (since Nov 26 the tick reached only the old build, so he was in 0 of the 150).
            mk_let = {normalize_name(str(x)) for x in (o.get("letIn") or [])}
            mk = MK.build(act, n, seed, {p.dk_id for p in act if p.in_pool or p.core
                                         or normalize_name(p.name) in mk_let},
                          core=core, own_rate=float(NB.MAKER_OWN or 0.0), whole=bool(NB.MAKER_WHOLE),
                          caps=bcaps, floors=floors, slotting=C.best_slotting,
                          core_form=str(NB.MAKER_CORE_FORM), core_line=float(NB.MAKER_CORE_LINE),
                          core_mult=float(NB.MAKER_CORE_MULT), core_lift=float(NB.MAKER_CORE_LIFT),
                          core_floor=float(NB.MAKER_CORE_FLOOR))
            if len(mk["rosters"]) >= n:
                res["rosters"] = [list(r) for r in mk["rosters"]]
                res["sources"] = ["mine"] * len(res["rosters"])
                res["chunks"] = [(res["rosters"], res["sources"])]
                res["meta"].pop("win150", None)
                res["meta"]["maker"] = dict(mk["meta"], why=why, whole_on=bool(NB.MAKER_WHOLE))
                m_ = mk["meta"]
                res["notes"] = [f"The lineup maker: {m_['n']} lineups from your pool of {m_['players']}"
                                + (f", {m_['whole']} spend the whole $50,000" if NB.MAKER_WHOLE else "")
                                + (". Core: " + "; ".join(f"{nm} ({why.get(nm, '')}) in {c_}"
                                                           for nm, c_ in m_["coreIn"].items())
                                   if m_["core"] else (". No player meets the core rule tonight"
                                                       if NB.MAKER_CORE else ""))
                                + (f". Ownership weighed at {NB.MAKER_OWN:g}" if NB.MAKER_OWN else "")
                                + "."]
                for nm, (got, need) in m_["minimums"].items():
                    if got < need:
                        say("warn", f"Minimum not met by the lineup maker: {nm} is in {got} of the "
                                    f"{need} lineups typed.")
            else:
                say("warn", f"The lineup maker made only {len(mk['rosters'])} lineups from your pool, "
                            f"so the 150 is the one chosen above tonight.")
        label = "150-max" if kind == "big" else "20-max"
        for t in res["notes"]:
            all_notes.append(f"{label}: {t}")
        if not res["rosters"]:
            return {"error": f"Built no legal lineups for the {label}. Check the pool, "
                             f"salaries and positions.", "notes": notes}
        if len(res["rosters"]) < n:
            say("warn", f"{label}: only {len(res['rosters'])} distinct lineups for {n} "
                        f"entries.")
        if caps:
            say("info", f"{label}: per-player caps — " + ", ".join(
                f"{by_id[k].name} {v} of {n}" for k, v in caps.items() if k in by_id))
    for t in all_notes:
        say("info", t, "check", t)
    lmc_lines = []
    for p in R["box"]["lowMinuteChalk"]:
        r = BXr.get(p.dk_id) or {}
        lmc_lines.append({
            "id": p.dk_id, "name": p.name, "salary": p.salary, "own": round(p.ownership, 1),
            "proj": round(p.proj, 1), "mins": round(p.minutes or 0, 1),
            "ppm": round(p.proj / p.minutes, 2) if p.minutes else 0.0,
            "center": BR.is_center(p), "starting": p.starting,
            "calledBy": ("G21" if p.dk_id in R["g21Out"] else
                         "G7" if p.dk_id in weak_caps else ""),
            "avg10": r.get("avg10"), "best10": r.get("best10")})

    # The stud load (Contest Review 11-17): studs ($9,000+) a lineup in
    # Stokastic's best 150, the field as projected (the studs' own summed) and
    # each built set. Logged and shown only; nothing in the build reads it.
    _sfc = NB.file_candidates(field or [], {p.dk_id for p in act_now}, C.best_slotting)
    _sfc = sorted(_sfc, key=lambda c: -c["proj"])[:150]
    stud_load = {
        "file150": NB.stud_load(c["ps"] for c in _sfc),
        "field": round(sum(p.ownership for p in act_now if p.salary >= NB.STUD) / 100.0, 2),
        "big": NB.stud_load((sets.get("big") or {}).get("rosters") or []),
        "small": [NB.stud_load(ros) for ros, _s in (sets.get("small") or {}).get("chunks") or []]}
    _parts = []
    if stud_load["file150"] is not None:
        _parts.append(f"Stokastic's best 150 {stud_load['file150']:.2f}")
    _parts.append(f"the field (projected) {stud_load['field']:.2f}")
    if stud_load["big"] is not None:
        _parts.append(f"our 150 {stud_load['big']:.2f}")
    for i, v in enumerate(stud_load["small"]):
        if v is not None:
            _parts.append(f"our 20{' #' + str(i + 1) if len(stud_load['small']) > 1 else ''} {v:.2f}")
    _heavy = (stud_load["big"] is not None and stud_load["file150"]
              and stud_load["big"] >= 2 * stud_load["file150"])
    say("warn" if _heavy else "info",
        "Studs ($9,000+) a lineup: " + ", ".join(_parts)
        + (". The 150 holds twice the studs of Stokastic's best lineups or more. Check it "
           "before entering" if _heavy else "") + ". Shown only; it does not change the build.")

    active = [p for p in players if NB.is_active(p, inj)]
    NM = NB.normals(history, players)
    hits = NB.takeover(players, active, NM, inj)
    for w in NB.before_build(players, active, NM, hits, removed_names, inj):
        say("warn", w)
    # G23, the pool warning (Box Score Read, Nov 19): every player at 5%+ projected
    # own not in your pool, with his box-score line. Shown only: nothing is added.
    pool_warn = []
    if pool_names:
        pool_warn = sorted((p for p in active if not p.in_pool and p.ownership >= BR.G23_OWN),
                           key=lambda p: -p.ownership)
        if pool_warn:
            def _mark(p):
                r = BXr.get(p.dk_id)
                return bool(r and p.starting is True and r["rD"] is not None
                            and r["rD"] - r["mins"] >= BR.OVER)
            say("info", "Not in your pool at 5%+ projected own (shown only; add one to the "
                        "pool to use him): " + " | ".join(
                            f"{'★ ' if _mark(p) else ''}{p.name} (${p.salary:,}, "
                            f"{p.ownership:.0f}%, {p.proj:.0f} proj) — "
                            + BR.line(p, BXr.get(p.dk_id)) for p in pool_warn)
                + (". ★ = he's starting and his minutes in his starts are 3+ over "
                   "Stokastic's." if any(_mark(p) for p in pool_warn) else ""))
    # The off-pool list, from the chalk sheet (the rules as tested: A and B take
    # players projected 10+; C is one of the three highest-projected off-pool
    # studs under 10% own, shown when he is under 5%). On 5+ games the pool is
    # respected, so these players are out of the 150 unless let in; on 2-4 games
    # no way of letting one in held up, so the list is not shown there.
    off_pool = (sheet or {}).get("off_pool", {}).get("rows", []) if (pool_names and n_games >= 5) else []
    if off_pool and spread and spread.get("pool"):
        say("info", "Not in your pool, so not in your lineups unless you let one in: " + ", ".join(
            f"{r['name']} ({r['own']:.0f}% own)" for r in off_pool))
    if let_names and spread and spread.get("pool"):
        src_ = sets.get("big") or base150
        let_ps = [p for p in players if normalize_name(p.name) in let_names]
        if src_ and let_ps:
            say("info", "Let in tonight (the build decides how many): " + "; ".join(
                f"{p.name} — {sum(1 for r in src_['rosters'] if any(q.dk_id == p.dk_id for q in r))}"
                f" of {len(src_['rosters'])}" for p in let_ps))
        gone = sorted(let_names - {normalize_name(p.name) for p in players})
        if gone:
            say("warn", "Let in, but not on this slate: " + ", ".join(gone))
    studs_off = NB.off_pool_studs(players, active) if pool_names else []
    if studs_off:
        say("info", "Studs off your pool under 12% projected owned (shown, not used): "
                    + ", ".join(f"{p.name} (${p.salary:,}, {p.proj:.0f} proj, "
                                f"{p.ownership:.0f}%)" for p in studs_off[:6]))
    if hits:
        say("info", "Taken over a role tonight (projection 1.3x his normal with a "
                    "teammate out): " + ", ".join(
                        f"{by_id[k].name} ({by_id[k].proj:.0f} vs {v:.0f})"
                        for k, v in hits.items() if k in by_id))

    # Lineup objects, the upload file, the log.
    def lineups_of(rosters, sources):
        out = []
        for r, src in zip(rosters, sources):
            lu = C.Lineup(r, slotting=r, source=src)
            lu.metrics = {"via": src}
            out.append(lu)
        return out

    # Each set as lineups; a 20-max build can hold several different 20s, one
    # per 20-max contest in the DK file (the first gets the top 20, the next the
    # next 20 in the pick order).
    chunks = {k: [lineups_of(r, src) for r, src in v.get("chunks") or
                  [(v["rosters"], v["sources"])]] for k, v in sets.items()}
    chosen = {k: v[0] for k, v in chunks.items()}
    show = chosen.get("big") or chosen.get("small") or []
    for k, lus in chosen.items():
        for w in NB.after_build([lu.players for lu in lus], players):
            say("info", ("150-max" if k == "big" else "20-max") + " heavy: " + w)
        keys = [lu.key() for lu in lus]
        if len(keys) != len(set(keys)):
            say("warn", f"{len(keys) - len(set(keys))} entries duplicate another exactly — "
                        f"do not upload until that is looked at.")
        else:
            say("good", f"All {len(lus)} lineups distinct.", "check",
                f"{len(lus)} distinct ({'150' if k == 'big' else '20'})")
    slots = list(dk["slots"]) if dk and dk.get("entries") else list(CLASSIC_SLOTS)
    start_of = (lambda p: p.start or "") if dk else None
    rostered = {k: [_roster(lu, "classic", start_of) for lu in v] for k, v in chosen.items()}
    would_adds = {}
    if pool_names:
        cheap, mid = _pool_adds(players)
        would_adds = {"cheap": [p.name for p in cheap], "mid": [p.name for p in mid],
                      "stud": [p.name for p, _k in _stud_adds(players, n_big or n_small)]}
    settings = {"build": "nov7", "seed": seed, "format": "classic",
                "games": n_games, "slateGroup": NB.slate_group(n_games),
                "pool": sorted(pool_names), "cores": [],
                "capPlayers": o.get("capPlayers") or "",
                "floorPlayers": o.get("floorPlayers") or "",
                "remove": sorted(removed_names),
                "sets": {k: v["meta"] for k, v in sets.items()},
                "wouldBeAdds": would_adds,
                "takeover": [by_id[k].name for k in hits if k in by_id],
                "fieldFiles": len(fields),
                # Nov 13 logs (Weak Chalk Rebuild and Shark Edge reports): the
                # weak chalk calls and every chalk player's role marks, the
                # Bones type, the sharp's typed calls, the slate traits.
                "weakChalk": {"calls": [p.name for p in R["calls"]],
                              "kept": [p.name for p in R["kept"]],
                              "applied": bool(R["applied"] and R["out_ids"]),
                              "complete": R["complete"], "espnDays": R["days"],
                              "missing": R["sync"]["missing"], "day": R["day"]},
                "roleMarks": [m for m in R["marks"].values()
                              if m["own"] >= 20 or m["bones"] or m["weak"]],
                "bonesType": [p.name for p in R["bones"]],
                "badChalk": bad,
                "slateTraits": R["traits"],
                "chalkWithNoGames": R["noGames"],
                "pull": NB.pull_of(proj_text),
                "field": None if not FD else {
                    "model": FD["model"], "lineStar": FD["lineStar"],
                    "over": [r["name"] for r in od_calls],
                    "under": [r["name"] for r in FD["under"]] if FD["lineStar"] else [],
                    "players": FD["players"]},
                # Nov 14 (Matchup and Leverage reports): G10's figures, line and
                # calls; G11's named studs with every reason, the pick and the
                # block; the sharp's leverage box.
                "matchup": None if o.get("matchupOff") or not LN["mu"] else {
                    "line": LN["mu"]["line"], "linePlayers": LN["mu"]["linePlayers"],
                    "figures": LN["mu"]["figures"], "list": LN["muList"][:12],
                    "calls": [c["name"] for c in LN["muCalls"]],
                    "skipped": LN.get("muSkipped") or [], "floorK": MU.FLOOR_K},
                "leverage": None if o.get("leverOff") or not LN["lev"] else {
                    "named": LN["lev"]["named"], "studs": LN["lev"]["studs"],
                    "pick": (LN["levPick"] or {}).get("name"),
                    "byHand": (o.get("leverPick") or "").strip(),
                    "applied": LN["levApplied"], "why": LN["levWhy"],
                    "block": (sets.get("big") or {}).get("meta", {}).get("leverage")},
                "leverageCalls": lever}
    # The Nov 19 logs: every box-score read for players at 10%+ own (and every
    # player any rule touched), G20 / G21 and the shadow lists, the tip waves,
    # DK's calls, the center split, the pool warning, the low-minute chalk line,
    # and the sim against the real night (Stokastic's Optimal % when dropped).
    def _shares(lus):
        n_ = max(1, len(lus))
        c_ = collections.Counter(p.dk_id for lu in lus for p in lu.players)
        return lambda p: round(100.0 * c_.get(p.dk_id, 0) / n_, 1)
    share_big = _shares(chosen.get("big") or [])
    share_small = _shares((chunks.get("small") or [[]])[0])
    touched = ({p.dk_id for p in R["box"]["g20"]} | {p.dk_id for p in R["box"]["g21"]}
               | {p.dk_id for p in R["box"]["sensabaugh"]}
               | {p.dk_id for p in R["box"]["pointsInStarts"]}
               | {p.dk_id for p, _m in R["box"]["firstStarts"]}
               | {r["id"] for r in lmc_lines} | {p.dk_id for p in pool_warn})
    opt = _optimal(proj_text, players)        # the Data Hub export carries it
    settings["boxRead"] = {
        "complete": R["complete"],
        "outs": R["box"]["outs"],
        "reads": [dict(BXr[k], ours150=share_big(by_id[k]), ours20=share_small(by_id[k]))
                  for k in BXr if k in by_id and (by_id[k].ownership >= 10 or k in touched)],
        "g20": [dict(name=p.name, own=round(p.ownership, 1), mins=round(p.minutes or 0, 1),
                     floor=round(BR.G20_K * p.ownership, 1), ours150=share_big(p),
                     ours20=share_small(p)) for p in R["g20"]],
        "g20Off": bool(o.get("g20Off")),
        "g21": [p.name for p in R["box"]["g21"]],
        "g21Out": [by_id[k].name for k in R["g21Out"] if k in by_id],
        "g21Kept": [p.name for p in R["g21Kept"]],
        "g21Off": bool(o.get("g21Off")),
        "sensabaugh": [p.name for p in R["box"]["sensabaugh"]],
        "pointsInStarts": [p.name for p in R["box"]["pointsInStarts"]],
        "firstStarts": [{"name": p.name, "tipsIn": m, "ours150": share_big(p),
                         "own": round(p.ownership, 1)} for p, m in R["box"]["firstStarts"]],
        "centerSplits": splits,
        "poolWarning": [p.name for p in pool_warn],
        "offPool": off_pool,
        "lowMinuteChalk": [dict(r, ours150=share_big(by_id[r["id"]]),
                                ours20=share_small(by_id[r["id"]])) for r in lmc_lines]}
    left_off_names = [str(x) for x in (o.get("leftOff") or []) if str(x).strip()]
    if sheet:
        left_off_save(R["date"], left_off_names)
        rec_ = CS.saved_record(sheet, ticked, left_off_names, plan)
        settings["chalkSheet"] = {
            "file": NB.save_shadow("chalkSheet", rec_),
            "ticked": ticked, "leftOff": sorted(left_off_names),
            "typedCaps": typed_caps, "typedMinimums": typed_floors,
            "caps": plan["caps_percent"], "minimums150": plan["minimums_lineups_150"],
            "minimums20": plan["minimums_lineups_20"], "moved": plan["lineup_spots_moved"],
            "suggested": rec_["suggested"], "marks": rec_["marks"],
            "effect": sheet_effect,
            "night": sheet["top"]["night"], "slate": sheet["top"]["slate"],
            "needsTable": sheet["top"]["needs_table"]}
    settings["t1"] = {
        "options": {k_: bool(o.get(k_)) for k_ in T1_OFF + ("from150Off", "spreadOff", "studFloor",
                                                            "poolOff")},
        "letIn": sorted(p.name for p in players if normalize_name(p.name) in let_names),
        "filePick": o.get("filePick"),
        "takeoverK": NB.TAKEOVER_K if tk_k is None else tk_k,
        "top3K": NB.TOP3_K if t3_k is None else t3_k,
        "spread": spread,
        "shape": ((sets.get("big") or {}).get("meta", {}).get("spread") or {}).get("shapeInfo")
                 or (((base150 or {}).get("meta", {}).get("spread") or {}).get("shapeInfo")),
        "starts20": ((sets.get("small") or {}).get("meta", {}).get("from150") or {}).get("starts")}
    settings["from150"] = {"applied": bool(from150 and n_small and not win20_applied),
                           "step": NB.FROM150_STEP,
                           "games": n_games, "off": bool(o.get("from150Off")),
                           "note": "the 20s of any 150 shadow are its every 7th lineup, "
                                   "contest i from lineup i"}
    settings["tipWaves"] = waves
    settings["dkCalls"] = dk_calls
    settings["simVsReal"] = {
        "optimalDropped": bool(opt),
        "players": [{"name": p.name, "own": round(p.ownership, 1), "proj": round(p.proj, 1),
                     "salary": p.salary, "mins": round(p.minutes or 0, 1),
                     "optimal": opt.get(normalize_name(p.name)),
                     "ours150": share_big(p), "ours20": share_small(p)}
                    for p in active if p.ownership >= 15]}
    if nb_shadow:
        settings["nov19Shadows"] = NB.save_shadow("nov19", {
            "games": n_games, "sets": nb_shadow,
            "note": "big = the 150, small = the 20s (one list per copy); a shadow with no "
                    "'small' on 5+ games: its 20s are every 7th lineup of its 150"})
    if lev20_shadow:
        settings["leverage"]["shadow20"] = NB.save_shadow("leverage20", {
            "pick": LN["levPick"]["name"], "k": LV.SHADOW_20, "games": n_games,
            "sets": lev20_shadow})
    # G14's nightly log (for the slate-by-slate question at 20 nights): the five
    # highest ownerships summed, the live candidates, the set's live share, and
    # the two shadow sets.
    settings["studLoad"] = stud_load
    settings["win"] = {
        "applied": bool(win and n_big and not o.get("liveOff")),
        "off": bool(o.get("liveOff")),
        "studFloor": bool(win and win.get("studFloor")),
        "top5Own": NB.top5_own(act_now),
        "liveCandidates": [{"name": p.name, "own": round(p.ownership, 1),
                            "proj": round(p.proj, 1), "salary": p.salary}
                           for p in NB.live_candidates(act_now)],
        "big": (sets.get("big") or {}).get("meta", {}).get("win")}
    if win_shadow:
        settings["win"]["shadow"] = NB.save_shadow("live", {
            "games": n_games, "rarePair": NB.RARE_PAIR, "sets": win_shadow,
            # G12's shadow is read split by whether G11 named a stud (Nov 17)
            "g11Stud": (LN.get("levPick") or {}).get("name") if LN.get("levApplied") else None})
    if shadow:
        settings["weakChalk"]["shadow"] = NB.save_shadow("weakchalk", {
            "calls": [p.name for p in R["calls"] if p.dk_id in R["out_ids"]],
            "games": n_games, "sets": shadow})
    meta = {"slate": datetime.now().astimezone().date().isoformat(), "games": games,
            "files": files, "format": "classic", "slots": slots, "settings": settings,
            "removed": [r["name"] for r in removed],
            "projection": {"source": "stokastic", "columns": rep["matched"]},
            "contest_state": {}}
    inputs = {"proj.csv": proj_text, "dk.csv": dk_text, "linestar.csv": linestar_text}
    for i, t in enumerate(fields):
        inputs[f"lineups_{i + 1}.csv"] = t
    NB.save_inputs(inputs, {"options": {k: v for k, v in o.items() if k != "fieldMore"},
                            "settings": settings})
    dk_csv, log_lus, log_ros = None, [], []
    if contests:
        ents, pairs = [], []
        next_chunk = 0
        per_contest = []
        for cid, nm, es in contests:
            kind = "big" if len(es) > NB.SMALL_SET else "small"
            lus = chosen[kind]
            if kind == "small" and len(es) > 1 and len(chunks["small"]) > 1:
                lus = chunks["small"][min(next_chunk, len(chunks["small"]) - 1)]
                next_chunk += 1
            ros = [_roster(lu, "classic", start_of) for lu in lus]
            if len(es) > len(lus):
                say("warn", f"{nm or cid} has {len(es)} entries but only {len(lus)} "
                            f"lineups were built.")
            per_contest.append((nm or cid, lus[:len(es)]))
            for e, lu, r in zip(es, lus, ros):
                ents.append(e)
                pairs.append((lu, r))
        if len(contests) > 1:
            say("info", f"{len(contests)} contests: " + "; ".join(
                f"{len(es)} entries in {nm or cid} ({'150 build' if len(es) > NB.SMALL_SET else '20-max build'})"
                for cid, nm, es in contests), "check", f"{len(contests)} contests")
        log_lus = [lu for lu, _r in pairs]
        log_ros = [r for _lu, r in pairs]
        problems = _check_upload(ents, log_ros, slots, "classic", dk)
        if problems:
            say("warn", f"NOT writing an upload file — {len(problems)} problem(s) "
                        f"DraftKings would reject:")
            for line in problems[:12]:
                say("warn", "    " + line)
        else:
            dk_csv = _dk_rows(ents, log_ros, "Entry ID,Contest Name,Contest ID,Entry Fee,"
                              + ",".join(slots), "classic")
            say("good", f"Upload file checked: {len(ents)} rows, every player ID valid for "
                        f"its slot, no repeats, none over the cap.", "check",
                "upload file valid")
            meta["entry_ids"] = [e["entry_id"] for e in ents]
            meta["contest_ids"] = [e["contest_id"] for e in ents]
    else:
        say("warn", "No DK entries file, so there is no uploadable CSV — that export is "
                    "the only source of your Entry IDs and DK's player IDs.")
        for k in chosen:
            log_lus += chosen[k]
            log_ros += rostered[k]
    err = _log(log_lus, log_ros, meta)
    if err:
        say("warn", err + " Grading reads that log, so this night will not be gradable.")

    exposure_views = []
    if contests and log_lus:
        exposure_views.append({"label": f"All entries ({len(log_lus)})",
                               "n": len(log_lus), "exposure": _exposure(log_lus, "classic")})
        for nm, lus in per_contest:
            exposure_views.append({"label": f"{nm} ({len(lus)})", "n": len(lus),
                                   "exposure": _exposure(lus, "classic")})
    else:
        for k, lus in chosen.items():
            exposure_views.append({"label": f"{'150-max' if k == 'big' else '20-max'} "
                                            f"({len(lus)})", "n": len(lus),
                                   "exposure": _exposure(lus, "classic")})
    used = collections.Counter(p.dk_id for lu in show for p in lu.players)
    pct = lambda p: round(100.0 * used.get(p.dk_id, 0) / max(1, len(show)))
    # G24, the low-minute chalk line (Sim Chalk report, Nov 19). Shown only.
    if lmc_lines:
        say("info", "Low-minute chalk (the sim overrates the owned ones; the top 1% hold "
                    "them at the field's level; shown only): " + " | ".join(
                        f"{r['name']} (${r['salary']:,}, {r['mins']:.0f} min at "
                        f"{r['ppm']:.2f} a minute, {'C, ' if r['center'] else ''}"
                        f"{'starting' if r['starting'] else 'bench'}"
                        f"{', ' + r['calledBy'] + ' leaves him out' if r['calledBy'] else ''}; "
                        f"last 10: {r['avg10'] if r['avg10'] is not None else '?'} min, best "
                        f"{r['best10'] if r['best10'] is not None else '?'}; ours "
                        f"{pct(by_id[r['id']])}% vs {r['own']:.0f}% own)" for r in lmc_lines))
    zero_chalk = [p for p in active if p.ownership >= 15 and not used.get(p.dk_id)]
    info = {
        "checks": [x["label"] for x in notes if x.get("tag") == "check"],
        "problems": [x["text"].strip() for x in notes if x["type"] == "warn"],
        "shown": [x for x in notes if x["type"] != "warn" and not x.get("tag")],
        "zeroes": [{"name": p.name, "salary": p.salary, "proj": round(p.proj, 1),
                    "own": p.ownership, "from": "chalk"} for p in zero_chalk],
        "overweights": [], "cores": [], "coreGame": None,
        "adds": {"cheap": [], "mid": [], "stud": []},
        "mostUsed": [{"name": p.name, "n": used[p.dk_id], "pct": pct(p),
                      "field": round(p.ownership)}
                     for p in sorted((q for q in players if used.get(q.dk_id)),
                                     key=lambda q: -used[q.dk_id])[:6]],
    }
    arms = collections.Counter(lu.source for lu in show)
    show_ros = rostered.get("big") or rostered.get("small") or []
    shapes = collections.Counter(lu.shape_label() for lu in show)
    return {
        "info": info, "notes": notes, "coach": [], "format": "classic", "teams": teams0,
        "games": games,
        "summary": {"n": len(show), "arms": dict(arms),
                    "shapeLabel": "biggest game / team block",
                    "splits": dict(shapes.most_common(8)), "captains": 0, "topCaptains": [],
                    "salaryLo": min(lu.salary for lu in show),
                    "salaryHi": max(lu.salary for lu in show),
                    "projAvg": round(sum(lu.proj for lu in show) / len(show), 1),
                    "ownAvg": round(sum(lu.own_sum for lu in show) / len(show), 1),
                    "distinct": len(used),
                    "dupeAvg": 0.0,
                    "small": ({"n": len(chosen["small"]),
                               "exposure": _exposure(chosen["small"], "classic")}
                              if "small" in chosen and "big" in chosen else None)},
        "exposure": _exposure(show, "classic"),
        # The exposure table's choices (Nov 7: "is that my total exposure, or one
        # contest?"): every entry being submitted, then each contest on its own.
        "exposures": exposure_views,
        "lineups": [_lineup_payload(lu, r, "classic", slots) for lu, r in zip(show, show_ros)],
        "dkCsv": dk_csv,
        "logPath": LOG_PATH,
    }


def run_build_old(proj_text, field_text="", dk_text="", options=None, linestar_text=""):
    """The OLD build (simulation, bar, win-rate score, neutral rules, adds), up to
    Nov 7. Kept for showdown and for the after-the-fact replays that grade the
    new build against what this one would have made; the page runs run_build."""
    o = options or {}
    notes = []

    # Every message is kept (the page's "details"), but the info section shows
    # them three ways (Oct 23, the user's call — "too much info"): a confirmation
    # is tagged "check" and collapses into one ✓ line by its short label; any
    # "warn" is a problem and goes in one red line; "hide" is detail only.
    # Untagged info stays as its own line.
    def say(kind, text, tag=None, label=None):
        notes.append({"type": kind, "text": text, "tag": tag, "label": label})

    players, rep = read_projections(proj_text or "")
    if rep.get("error"):
        return {"error": f"Projections file: {rep['error']}"}
    # The projections slot takes Stokastic's export and nothing else. On Oct 20
    # ETR's file ran in its place, unnoticed, because the only signal was a
    # note. A wrong file stops the build.
    why_not = stokastic_problem(rep)
    if why_not and not o.get("allowNonStokastic"):
        return {"error": f"Not building: the projections file in slot 1 is not "
                         f"Stokastic's — {why_not}. Drop Stokastic's projections "
                         f"export (DK_NBA_…_Pre_Contest_Projections.csv) there.",
                "notes": notes}
    old_day = None if o.get("allowOldSlate") else _old_slate(players)
    if old_day:
        return {"error": "Not building: " + _old_slate_msg(old_day, players),
                "notes": notes}
    names = o.get("fileNames") or {}
    files = {k: {"name": names.get(k), "sha1": _fingerprint(t)}
             for k, t in (("proj", proj_text), ("field", field_text), ("dk", dk_text),
                          ("linestar", linestar_text))
             if (t or "").strip()}
    say("info", f"Projections: {rep['players']} players. Columns — "
                + ", ".join(f"{k} from “{v}”" for k, v in rep["matched"].items()),
        "check", f"Stokastic projections ({rep['players']} players)")
    if rep.get("loose"):
        say("warn", "Columns matched by GUESS, not exact name — check these: "
                    + ", ".join(f"{k} <- “{h}”" for k, h in rep["loose"]))
    if "sd" not in rep["matched"]:
        say("warn", "No Std Dev column, so every player's spread is a stand-in "
                    f"(the larger of {E.SD_FLOOR:g} and {E.SD_SHARE:.0%} of "
                    "projection, WNBA's measured residual). The build runs; its "
                    "ceilings are guesses.")
    for key, what in (("duplicate_rows", "duplicate row(s), kept once"),
                      ("bad_proj", "non-numeric projection(s), read as 0"),
                      ("unknown_pos", "blank or unknown position(s), cannot be rostered")):
        if rep.get(key):
            say("warn", f"{len(rep[key])} {what}: " + ", ".join(rep[key][:6]))

    teams = sorted({p.team for p in players if p.team})
    if len(teams) == 2:
        for p in players:
            if not p.opponent and p.team:
                p.opponent = teams[1] if p.team == teams[0] else teams[0]

    dk = read_dk_entries(dk_text) if (dk_text or "").strip() else None

    fmt = o.get("format") or ""
    why = "you chose it"
    if fmt not in ("showdown", "classic"):
        if dk and dk.get("entries"):
            fmt = "showdown" if dk["slots"][0] == "CPT" else "classic"
            why = f"the DK file's slots are {', '.join(dk['slots'])}"
        else:
            fmt = "showdown" if len(teams) <= 2 else "classic"
            why = f"the projections cover {len(teams)} teams"
    say("info", f"Reading this as {'SHOWDOWN' if fmt == 'showdown' else 'CLASSIC'} "
                f"— {why}.", "check", fmt)
    if fmt == "classic" and dk and dk.get("entries") and tuple(dk["slots"]) != CLASSIC_SLOTS:
        say("warn", f"The DK file's slots are {', '.join(dk['slots'])}, not DK's NBA "
                    f"classic {', '.join(CLASSIC_SLOTS)}. Is this the right export?")

    if dk:
        if not dk.get("pool"):
            return {"error": f"The DK file has {len(dk['entries'])} entry rows but no "
                             f"player pool, so it is an upload file, not DK's export. "
                             f"Download the entries file again — the one with the "
                             f"player list to the right of the entries.", "notes": notes}
        hit, miss, no_cpt = _attach_dk(players, dk)
        say("good", f"DK entries: {len(dk['entries'])} entries, {hit} player IDs matched.",
            "check", f"DK entries ({len(dk['entries'])}, {hit} player IDs matched)")
        if miss:
            live_miss = [n for n in miss if next((p for p in players if p.name == n)).proj > 0]
            if live_miss:
                say("warn", f"{len(live_miss)} projected player(s) have no DK match by "
                            f"name and cannot be used: " + ", ".join(live_miss[:10]))
        if hit < 0.8 * (hit + len(miss)):
            return {"error": f"Only {hit} of {hit + len(miss)} players matched the DK "
                             f"entries file — almost certainly the wrong slate's export.",
                    "notes": notes}
        if fmt == "showdown" and no_cpt:
            say("info", f"{len(no_cpt)} player(s) have no CAPTAIN id and will not be "
                        f"captained: " + ", ".join(no_cpt[:6]))
        players = [p for p in players if str(p.dk_id).isdigit()]
    if fmt == "classic":
        no_elig = [p.name for p in players if p.proj > 0 and not p.eligible]
        if no_elig:
            say("warn", f"{len(no_elig)} player(s) have no slot they can fill: "
                        + ", ".join(no_elig[:6]))

    games = sorted({p.game for p in players if "@" in (p.game or "") and p.proj > 0})

    # LineStar, if given: Vegas, its projection and its starting status, all
    # LOGGED and none of it used — see sources.read_linestar for why, and for
    # what NFL found when it measured LineStar's projection against Stokastic's.
    vegas = None
    if (linestar_text or "").strip():
        ls, lrep = read_linestar(linestar_text)
        if lrep.get("error"):
            say("warn", f"LineStar file: {lrep['error']}")
        elif lrep.get("is_results"):
            say("warn", "That LineStar file already has scores in it — it is a "
                        "post-game export. Nothing from it was logged.")
        else:
            vegas = lrep.get("teams") or None
            both, zeroed = [], []
            for p in players:
                rec = ls.get(normalize_name(p.name))
                if not rec:
                    continue
                p.ls_proj = rec.get("proj")
                p.ls_status = rec.get("status") or ""
                if p.proj > 0 and p.ls_proj is not None:
                    both.append((p.proj, p.ls_proj))
                    if p.ls_proj <= 0 or p.ls_status == "4":
                        zeroed.append(p)
            msg = (f"LineStar: Vegas for {len(vegas or {})} teams, and its projection "
                   f"for {len(both)} players, logged beside Stokastic's. Not used in "
                   f"the build.")
            if len(both) >= 10:
                mx = sum(a for a, _ in both) / len(both)
                my = sum(b for _, b in both) / len(both)
                cov = sum((a - mx) * (b - my) for a, b in both)
                va = sum((a - mx) ** 2 for a, _ in both) ** 0.5
                vb = sum((b - my) ** 2 for _, b in both) ** 0.5
                far = sum(1 for a, b in both if abs(a - b) >= 6)
                msg += (f" The two agree at r = {cov / (va * vb or 1):.2f}; "
                        f"{far} player(s) differ by 6+ points.")
            say("info", msg, "check", "LineStar (logged only)")
            if zeroed:
                # The one thing in the file worth saying before lock. Advisory:
                # the removal box is yours to use, the tool never removes anyone.
                say("warn", "LineStar has these at 0 or out while Stokastic still "
                            "projects them: " + ", ".join(
                                f"{p.name} ({p.proj:.1f})" for p in zeroed[:10])
                            + ". If one is a real scratch, put him in Late scratch.")

    # Neutral by default on classic (user's call, Oct 24): see engine.neutral_plan.
    # The sharp's "cores" are the plays he expects the field on in cash games, not
    # build-arounds, so in neutral mode they are ordinary pool players — no floor,
    # no construction weight. With no pool typed the whole slate is the pool and
    # they carry nothing.
    # Since Oct 27 the slate decides (engine.slate_rules, Thorough Review 10-27):
    # neutral only on 5-7 games, the round-out adds only on 5+. "on"/"off" in the
    # options still override. Cores stay plain pool players either way (your
    # call); only a hand-set "off" brings back the old core floor.
    rules = E.slate_rules(len(games))
    use_neutral = fmt == "classic" and E.resolve(o.get("neutral"), rules["neutral"])
    use_adds = fmt == "classic" and E.resolve(o.get("poolAdds"), rules["adds"])
    plan = E.neutral_plan(len(games)) if use_neutral else None
    if fmt == "classic":
        say("info", f"Slate: {len(games)} games, so neutral "
                    f"{'on' if plan else 'off'} and pool round-out "
                    f"{'on' if use_adds else 'off'}"
                    + ("" if (bool(plan), use_adds) == (rules["neutral"], rules["adds"])
                       else " (set by hand)") + ".", "check",
            f"{len(games)} games: neutral {'on' if plan else 'off'}, "
            f"round-out {'on' if use_adds else 'off'}")

    # Pool and cores. Marked before removal, so a removed core is a known name.
    pool_names = read_sharp(o.get("pool") or "")
    core_names = read_sharp(o.get("cores") or "")
    typed = pool_names | core_names
    typed_cores = set(core_names)
    if fmt == "classic" and str(o.get("neutral") or "auto").lower() != "off":
        if pool_names:
            pool_names |= core_names
        core_names = set()
    known = {normalize_name(p.name) for p in players}
    for p in players:
        n = normalize_name(p.name)
        p.core = n in core_names
        p.in_pool = p.core or (n in pool_names)
        p._sheet = bool(pool_names)
    missed = sorted(typed - known)
    if missed:
        say("warn", f"{len(missed)} name(s) on your sheet match no player on this slate "
                    f"and were ignored: " + ", ".join(missed[:12]))
    if pool_names or core_names or typed_cores:
        as_pool = len(typed_cores & known) if typed_cores and not core_names else 0
        say("info", f"Sharp's sheet: "
                    + (f"{as_pool} cores read, treated as pool players"
                       if as_pool else f"{sum(1 for p in players if p.core)} cores")
                    + f", {sum(1 for p in players if p.in_pool)} in pool.", "hide")

    # Late scratches — the WNBA removal.
    removed, rem_missing = apply_removals(players, read_sharp(o.get("remove") or ""),
                                          redistribute=True)
    if rem_missing:
        say("warn", "Not on this slate, so NOT removed: " + ", ".join(rem_missing))
    for r in removed:
        say("info", f"Removed {r['name']} (was {r['proj']} at ${r['salary']:,}); about "
                    f"{REMOVE_SHARE:.0%} of that production went to his teammates. "
                    f"A fresh Stokastic pull is the better fix when there is time.")

    by_id = {p.dk_id: p for p in players}
    by_name = {normalize_name(p.name): p for p in players}
    field, frep, bad_rows = [], {}, 0
    if (field_text or "").strip():
        raw, frep = read_field(field_text, by_id=by_id, by_name=by_name)
        if frep.get("error"):
            say("warn", f"Stokastic lineups file: {frep['error']}")
        elif frep.get("format") != fmt:
            say("warn", f"That lineups file is a {frep['format']} pool but this is a "
                        f"{fmt} build — ignoring it. Download the right slate's lineups.")
        else:
            field, bad_rows = _field_lineups(raw, fmt)
            say("good", f"Stokastic lineups: {len(field):,} of {frep['rows']:,} read as "
                        f"the opponent field (roster columns: "
                        f"{', '.join(frep.get('roster_columns') or [])}).", "check",
                f"Stokastic lineups ({len(field):,})")
            if frep.get("unresolved_rosters"):
                say("warn", f"{frep['unresolved_rosters']:,} of their lineups hold a player "
                            f"the projections do not list, so they were skipped.")

    # Ownership sanity: the column must sum to the slot count, or the wrong
    # column was read and every duplication figure downstream is wrong.
    live = [p for p in players if p.salary > 0]
    tot_own = sum(p.ownership for p in live)
    if fmt == "classic":
        ok_own = 700 <= tot_own <= 900
        say("good" if ok_own else "warn",
            f"Ownership: {tot_own:.0f}% across the slate — expected about 800 for "
            f"eight roster slots." + ("" if ok_own else " Check which column was read."),
            "check" if ok_own else None, f"ownership {tot_own:.0f}%")
    else:
        cpt_tot = sum(p.cpt_own for p in live)
        say("info", f"Ownership: {tot_own:.0f}% UTIL + {cpt_tot:.0f}% captain. Expected "
                    f"about 500 + 100; NBA showdown's Stokastic columns are not yet "
                    f"confirmed from a real file, so check this against it.", "check",
            f"ownership {tot_own:.0f}% + {cpt_tot:.0f}% captain")

    sims = _i(o.get("sims"), SIMS)
    seed = _i(o.get("seed"), 0)
    auto_n = str(o.get("n") or "").lower() == "auto"
    auto_split = str(o.get("split") or "").lower() == "auto"
    n = 150 if auto_n else max(1, _i(o.get("n"), 150))
    split = o.get("split")
    split = None if split in (None, "") or auto_split else _i(split, 0)
    contest = None
    if dk and dk.get("entries"):
        per = {}
        for e in dk["entries"]:
            per[e["contest_id"]] = per.get(e["contest_id"], 0) + 1
        biggest = max(per.values())
        contest = max((c for c in dk["entries"] if per[c["contest_id"]] == biggest),
                      key=lambda c: contest_size(c.get("contest"), c.get("fee")))
        if auto_n:
            n = biggest
        elif biggest < n:
            say("warn", f"The biggest contest in the DK file holds {biggest} entries, so "
                        f"building {biggest} lineups, not {n}.")
            if split:
                split = max(1, round(split * biggest / n))
            n = biggest
            if split is not None:
                split = min(split, n)
    if auto_split:
        split = auto_ours(n)

    mat = E.simulate(players, sims=sims, seed=seed)
    bar_w = None
    if field:
        shares = E.field_shares(field)
        for p in players:
            p.file_share = round(shares.get(p.dk_id, 0.0), 1)
        if fmt == "classic":
            bar_w, raked = E.field_weights(field, players)
            if raked:
                moved = sorted(raked, key=lambda r: -abs(r[2] - r[1]))
                say("info", f"Bar field: {len(raked)} player(s) whose share of Stokastic's "
                            f"lineups file was {E.BAR_OWN_GAP:.0f}+ points off its projected "
                            f"ownership, moved to it: " + ", ".join(
                                f"{p.name} {f:.0f}→{g:.0f}%" for p, f, _t, g in moved[:8])
                            + (f" and {len(moved) - 8} more" if len(moved) > 8 else "") + ".",
                    "hide")
    bar, sampled = E.field_bar(field, mat, sims, seed=seed, weights=bar_w) \
        if field else (None, 0)
    idx = E.dupe_index(field) if field else {}
    modelled = E.field_size(field) if field else 0
    size_auto = str(o.get("fieldCap") or "").lower() == "auto"
    field_cap = contest_size(contest.get("contest"), contest.get("fee")) \
        if size_auto and contest else _i(o.get("fieldCap"), 0)
    if auto_n or auto_split or size_auto:
        said = [f"{n} lineups"]
        if size_auto:
            said.append(f"about {field_cap:,} entries in the contest" if field_cap else
                        "contest size not readable from its name — type it in Settings")
        say("good" if (field_cap or not size_auto) else "warn",
            ((contest.get("contest") or "").strip() + ": " if contest else "")
            + ", ".join(said) + " (from the DK file).", "check",
            f"{n} lineups" + (f", ~{field_cap:,} entries" if field_cap else ""))
    fill_pct = min(max(_f(o.get("fillPct"), 100.0), 1.0), 100.0)
    expect = _i(o.get("expectEntries"), 0) or int(round(field_cap * fill_pct / 100.0))
    dupe_scale = max(1.0, expect / modelled) if (modelled and expect) else 1.0
    if bar:
        srt = sorted(bar)
        say("info", f"Score to beat (the field's 99th percentile, {sampled:,} sampled "
                    f"opponents): {srt[len(srt) // 2]:.0f} median across simulations.",
            "hide")
        say("info", f"Stokastic's pool models {modelled:,.0f} opponent entries in "
                    f"{len(idx):,} distinct lineups.", "hide")
        if expect:
            say("info", f"Scaling duplication ×{dupe_scale:.2f} for a {expect:,}-entry "
                        f"field.", "hide")
        else:
            say("warn", "No contest size given, so duplication is measured against the "
                        "field Stokastic models, which is smaller than a real contest. "
                        "The $0.50 150-max main slate has run 47,000-71,000 entries.")
    else:
        say("warn", "No Stokastic lineups file, so there is no opponent field: lineups "
                    "are ranked on simulated mean, with no win rate and no real "
                    "duplication estimate. That is a much weaker build.")

    min_proj = _f(o.get("minProj"), E.MIN_PROJ)
    adds = {"cheap": [], "mid": [], "stud": [], "studFloors": {}}
    studs = []
    if pool_names and use_adds:
        zero = {pid for pid, c in _player_caps(o.get("capPlayers"), players)[0].items()
                if c <= 0}
        studs = _stud_adds(players, n, zero)
        cheap, mid = _pool_adds(players)
        for tag, lst in (("cheap", cheap), ("mid", mid)):
            for p in lst:
                p.in_pool, p.added = True, tag
            adds[tag] = [p.name for p in lst]
        if cheap or mid:
            show = lambda ps: ", ".join(f"{p.name} (${p.salary:,}, {p.proj:.1f} proj, "
                                        f"{p.proj / p.salary * 1000:.2f}x)" for p in ps)
            say("info", "Rounded out your pool (best points per $1,000 off your sheet, "
                        f"projected {ADD_MIN_PROJ:.0f}+)"
                        + (f" — ${ADD_CHEAP_MAX:,} or less: {show(cheap)}" if cheap else "")
                        + (f"; ${ADD_MID_MIN:,}-${ADD_MID_MAX:,}: {show(mid)}" if mid else "")
                        + ". They are legal now, not forced; cap one at 0 to drop him.",
                "hide")
        for p, k in studs:
            p.in_pool, p.added = True, "stud"
        adds["stud"] = [p.name for p, _k in studs]
        adds["studFloors"] = {p.name: k for p, k in studs}
        if studs:
            say("info", f"Stud adds (off your sheet, above ${STUD_MIN_SALARY:,}, under "
                        f"{STUD_MAX_OWN:.0f}% projected owned, top {STUD_N} by "
                        f"projection), each with a minimum of {STUD_FLOOR_X:g}x his "
                        f"projected ownership: "
                        + ", ".join(f"{p.name} (${p.salary:,}, {p.proj:.1f} proj, "
                                    f"{p.ownership:.1f}% owned) in {k}+" for p, k in studs)
                        + ". Cap one at 0 to drop him; a minimum you type wins.", "hide")
    raw_off = o.get("maxOffPool")
    if not pool_names:
        off_pool = None
    elif raw_off is None or raw_off == "":
        off_pool = 0
    elif isinstance(raw_off, str) and raw_off.lower() in ("none", "off", "nolimit"):
        off_pool = None
    else:
        off_pool = _i(raw_off, 0)
    if pool_names and off_pool == 0 and fmt == "classic":
        short = _pool_short(players, min_proj)
        if short:
            off_pool = None
            say("warn", f"Your pool cannot fill {', '.join(short)}, so it is treated "
                        f"as a shortlist rather than a hard filter. Cores still get "
                        f"their guaranteed share.")
    if pool_names and off_pool == 0 and fmt == "showdown":
        if sum(1 for p in players if p.in_pool and p.proj >= min_proj) < SD_ROSTER_SIZE:
            off_pool = None
            say("warn", "Your pool holds fewer than six playable names — treating it "
                        "as a shortlist.")
    if pool_names and off_pool is not None:
        say("info", "Pool is a build constraint: " + ("every player must come from it."
                    if not off_pool else f"up to {off_pool} off-pool player(s) per lineup."),
            "hide")
    if pool_names and fmt == "showdown":
        gaps = _pool_gaps_note(players, mat, sims, min_proj)
        if gaps:
            shown = gaps[:GAP_SHOW]
            say("good", f"Pool gaps — {len(gaps)} play(s) with real upside for the "
                        f"position and ownership that lags it, NOT on your sheet: "
                        + "; ".join(f"{p.name} ({up:.0f} ceiling, {p.ownership:.0f}% "
                                    f"owned, ${p.salary:,})" for p, up in shown)
                        + ". Adding to the POOL only makes him legal; make him a CORE "
                          "to guarantee he is used.")

    caps = {"player_cap": _share(o.get("playerCap"), E.PLAYER_CAP)}
    pcaps, cap_missing, cap_bad, cap_big = _player_caps(o.get("capPlayers"), players, n)
    if pcaps:
        caps["player_caps"] = pcaps
        say("info", "Per-player caps in force — " + ", ".join(
            f"{p.name} {round(pcaps[p.dk_id] * n)} of {n}" for p in players
            if p.dk_id in pcaps))
    if cap_big:
        say("warn", f"These caps are more lineups than the {n} being built, so they cap "
                    f"nothing: " + "; ".join(cap_big) + ". Add % for a percentage.")
    # 20-max (Follow-up Report 10-25, 11 contests x 5 seeds): on 3+ games, a pool
    # player with 10+ tier-mates (within $600, projected at least half his) is
    # held to half the set; the freed lineups go to his tier. On 5-7 games the
    # median best rank went from 3.1% of the field to 0.3%. Nothing paid in the
    # 150-max, so it is the small sets only. Your typed caps win. Low confidence:
    # five contests drove it.
    tier_capped = []
    if plan and n <= SMALL_SET and plan["games"] >= 3:
        live = [p for p in players if p.proj > 0 and p.salary > 0]
        for p in live:
            if p.dk_id in (pcaps or {}) or (pool_names and not p.in_pool):
                continue
            mates = sum(1 for q in live if q is not p
                        and abs(q.salary - p.salary) <= TIER_SALARY
                        and q.proj >= 0.5 * p.proj)
            if mates >= TIER_MATES:
                tier_capped.append(p)
        if tier_capped:
            caps["player_caps"] = dict(caps.get("player_caps") or {})
            for p in tier_capped:
                caps["player_caps"][p.dk_id] = SMALL_TIER_CAP
    if cap_missing:
        say("warn", "No player on this slate matches these caps, so they are NOT in "
                    "force: " + "; ".join(cap_missing))
    if cap_bad:
        say("warn", "These cap lines need a name and a number of lineups (or a "
                    "percentage up to 100%) — ignored: " + "; ".join(cap_bad))
    pfloors, floor_missing, floor_bad = _player_floors(o.get("floorPlayers"), players)
    if floor_missing:
        say("warn", "No player on this slate matches these minimums, so they are NOT "
                    "in force: " + "; ".join(floor_missing))
    if floor_bad:
        say("warn", "These minimum lines need a name and a number of lineups, e.g. "
                    "\"Andre Drummond 2\" — ignored: " + "; ".join(floor_bad))
    for p, k in studs:
        pfloors.setdefault(p.dk_id, k)        # a typed minimum wins
    for p in players:
        if p.dk_id in pfloors:
            if p.proj <= 0:
                say("warn", f"{p.name} has a minimum but is projected 0 (out or "
                            f"removed), so the minimum is dropped.")
                pfloors.pop(p.dk_id)
                continue
            p.in_pool = True      # your instruction licenses him past the pool
            p.boost = True        # and weights construction so the floor is reachable
    if pfloors:
        say("info", "Minimum lineups in force — " + ", ".join(
            f"{p.name} {pfloors[p.dk_id]}" for p in players if p.dk_id in pfloors), "hide")
    if fmt == "showdown":
        caps["captain_cap"] = _share(o.get("captainCap"), E.CAPTAIN_CAP)
    max_leftover = _i(o.get("maxLeftover"),
                      E.SD_MAX_LEFTOVER if fmt == "showdown" else C.MAX_LEFTOVER)

    n_mine = n if split is None or (plan and not plan["vendor"]) else max(0, min(split, n))
    # 20-max on 5+ games: 15 ours / 5 Stokastic (Follow-up Report 10-25: 15/5 with
    # the tier cap kept the cap's gain and added a top-0.1% finish; 11/9 trailed).
    if plan and plan["vendor"] and n <= SMALL_SET:
        n_mine = max(0, min(n, round(SMALL_SPLIT * n)))
    n_vendor = n - n_mine
    # 20-max: nothing from past the 1,000th candidate (Thorough Review 10-27; it
    # is what removes Oct 26's O'Neale lineup, and moved no score in tests).
    if plan and n <= SMALL_SET:
        plan["depth"] = SMALL_DEPTH
    chosen, cands = [], []
    core_ids = [p.dk_id for p in players if p.core and p.proj > 0]
    floors = {cid: max(1, -(-n_mine // (len(core_ids) + 1))) for cid in core_ids} \
        if core_ids and n_mine else None
    floors_total = {cid: max(1, -(-n // (len(core_ids) + 1))) for cid in core_ids} \
        if core_ids else None
    # Typed minimums ride the same machinery as the core floors, in lineup
    # counts, filled first in our own arm and held across both arms.
    if pfloors:
        floors = dict(floors or {})
        floors_total = dict(floors_total or {})
        for pid, k in pfloors.items():
            floors[pid] = max(floors.get(pid, 0), min(k, n_mine)) if n_mine else 0
            floors_total[pid] = max(floors_total.get(pid, 0), min(k, n))
        floors = {k: v for k, v in floors.items() if v > 0} or None

    def build(off, leftover):
        rng = __import__("random").Random(seed)
        count = max(4000, n_mine * 30)
        if fmt == "showdown":
            cpt_pool = [p for p in players if p.proj >= min_proj and p.salary > 0
                        and (p.cpt_dk_id or not dk)]
            return E.build_showdown(players, count, rng=rng, max_off_pool=off,
                                    cpt_pool=cpt_pool or None, max_leftover=leftover,
                                    min_proj=min_proj)
        if plan and plan["quota"] and plan["railShare"]:
            return C.build_candidates_quota(players, count, plan["railShare"], rng=rng,
                                            max_off_pool=off, min_proj=min_proj,
                                            max_leftover=leftover)
        return C.build_candidates(players, count, rng=rng, max_off_pool=off,
                                  min_proj=min_proj, max_leftover=leftover)

    if n_mine or n_vendor:
        cands = build(off_pool, max_leftover)
        if not cands and off_pool is not None:
            cands = build(None, max_leftover)
            if cands:
                say("warn", "Your pool could not produce a single legal roster, so it "
                            "was treated as a shortlist.")
        if not cands and max_leftover is not None:
            cands = build(off_pool, None)
            if cands:
                say("warn", f"No roster could spend within ${max_leftover:,} of the cap, "
                            f"so the leftover filter was dropped for this slate.")
        if not cands:
            return {"error": "Built no legal lineups. Check salaries, positions and "
                             "teams in the projections file.", "notes": notes}
        E.rank(cands, mat, bar, sims, idx, own_lean=_f(o.get("ownLean"), E.OWN_LEAN),
               dupe_scale=dupe_scale, field_n=modelled)
        if n_mine:
            if floors:
                say("info", f"Each of your {len(core_ids)} core(s) is guaranteed at least "
                            f"{next(iter(floors.values()))} of {n_mine} lineups.", "hide")
            chosen += E.select(cands, n_mine, core_floors=floors, neutral=plan, **caps)
            say("info", f"Built {len(chosen)} lineups from {len(cands):,} candidates.", "hide")

    if n_vendor:
        vfield = [lu for lu in field if _enterable(lu, fmt)]
        if fmt == "showdown" and dk:
            vfield = [lu for lu in vfield if lu.cpt.cpt_dk_id]
        if off_pool is not None:
            vfield = [lu for lu in vfield
                      if sum(1 for p in lu.players if not p.in_pool and not p.core) <= off_pool]
        if vfield:
            chosen += E.vendor_arm(vfield, n_vendor, dupe_scale=dupe_scale,
                                   core_floors=floors_total, prior=chosen, neutral=plan,
                                   **caps)
        else:
            say("warn", "No usable vendor lineups for their half of the split "
                        + ("(no lineups file)" if not field else
                           "(none fit your pool and today's scratches)")
                        + f", so all {n} come from our own builder.")
    if len(chosen) < n and cands:
        need = n - len(chosen)
        chosen += E.select(cands, need, core_floors=floors_total, prior=chosen,
                           neutral=plan, **caps)
    if not chosen:
        return {"error": "No lineups produced.", "notes": notes}
    if plan and chosen:
        tct = {}
        for lu in chosen:
            for t in {p.team for p in lu.players}:
                tct[t] = tct.get(t, 0) + 1
        top_t, top_c = max(tct.items(), key=lambda kv: kv[1])
        lim = ""
        if plan["railShare"]:
            lim = f" · team limit {round(100 * plan['railShare'])}%"
            if top_c / len(chosen) > plan["railShare"] + 0.005:
                # Stokastic's half is fixed rosters, and on big slates our own
                # candidates run short of room: say how close the set got.
                lim += f" (reached {top_t} {round(100 * top_c / len(chosen))}%)"
        got_v = sum(1 for lu in chosen if lu.source == "vendor")
        label = (f"neutral: {plan['games']} games · main game rotated, sides 50/50{lim} · "
                 + (f"{len(chosen) - got_v}/{got_v} ours/Stokastic" if n_vendor
                    else "ours only")
                 + (f" · tier cap 50% on {len(tier_capped)}" if tier_capped else "")
                 + (" · cores in pool" if read_sharp(o.get("cores") or "")
                    and read_sharp(o.get("pool") or "") else ""))
        say("info", f"Built neutral — {label}. Most-held team: {top_t} in {top_c} of "
                    f"{len(chosen)}. {plan['short']} lineup(s) could not fit the rotation "
                    f"and limit and were filled by score.", "check", label)
        if plan["short"] > len(chosen) / 3:
            say("warn", f"Neutral: {plan['short']} of {len(chosen)} lineups could not fit the "
                        f"game rotation and team limit and were filled by score instead.")
    if len(chosen) < n:
        say("warn", f"Only {len(chosen)} distinct lineups for {n} entries — the rest "
                    f"will have no lineup and score zero.")

    # Checked on the finished set, never assumed: caps (yours and the tier cap),
    # core floors, duplicates.
    all_caps = caps.get("player_caps") or {}
    tier_over = []
    if all_caps:
        real = {}
        for lu in chosen:
            for p in lu.players:
                real[p.dk_id] = real.get(p.dk_id, 0) + 1
        over = [(p, real.get(p.dk_id, 0), int(round(all_caps[p.dk_id] * len(chosen))))
                for p in players if p.dk_id in all_caps
                and real.get(p.dk_id, 0) > int(round(all_caps[p.dk_id] * len(chosen)))]
        tier_over = [f"{p.name} {g} of {len(chosen)}" for p, g, w in over
                     if p.dk_id not in (pcaps or {})]
        if over:
            say("warn", "The board could not fill the set under the caps, so these ran "
                        "over: " + ", ".join(
                            f"{p.name} {g} of {len(chosen)} against {w}"
                            + ("" if p.dk_id in (pcaps or {}) else " (tier cap)")
                            for p, g, w in over))
    if pfloors:
        short = []
        for p in players:
            if p.dk_id in pfloors:
                got = sum(1 for lu in chosen if p.dk_id in lu.ids())
                want = min(pfloors[p.dk_id], len(chosen))
                if got < want:
                    short.append(f"{p.name} is in {got}, not {want}")
        say("warn" if short else "good",
            ("A minimum could not be met — " + "; ".join(short)
             + ". Usually the salary cap or his projection is below the floor "
               "for a roster spot.") if short else
            "Every minimum is met: " + ", ".join(
                f"{p.name} in {sum(1 for lu in chosen if p.dk_id in lu.ids())}"
                for p in players if p.dk_id in pfloors) + ".",
            None if short else "check", "minimums met")
    coach = _coach(players, chosen, mat, sims, removed, pool_names, off_pool,
                   floors_total)
    zeroes = _zeroes(players, chosen, adds, pfloors, pool_names)
    overweights = _overweights(players, chosen, mat, bar, sims)
    if core_ids:
        want = max(1, -(-len(chosen) // (len(core_ids) + 1)))
        short = [f"{p.name} is in {sum(1 for lu in chosen if p.dk_id in lu.ids())} of "
                 f"{len(chosen)}, not {want}" for p in players
                 if p.core and p.proj > 0
                 and sum(1 for lu in chosen if p.dk_id in lu.ids()) < want]
        say("warn" if short else "good",
            ("A core could not be given its full share — " + "; ".join(short))
            if short else f"Every core is in at least {want} of {len(chosen)} entries.",
            None if short else "check", "cores met")
    keys = [lu.key() for lu in chosen]
    if len(keys) != len(set(keys)):
        say("warn", f"{len(keys) - len(set(keys))} entries duplicate another exactly — do "
                    f"not upload until that is looked at.")
    else:
        say("good", f"All {len(chosen)} entries are distinct rosters.", "check",
            f"{len(chosen)} distinct lineups")
    heavy = sorted(((sum(1 for lu in chosen if p.dk_id in lu.ids()), p.name)
                    for p in players if p.proj > 0), reverse=True)
    heavy = [(c, nm) for c, nm in heavy if c >= 0.7 * len(chosen)][:3]
    if heavy:
        say("info", "Heavy exposure: " + ", ".join(f"{nm} {c} of {len(chosen)}"
                                                   for c, nm in heavy)
                    + ". That is the build following the projections, not a bug — "
                      "type a per-player cap if you want it reined in.", "hide")
    if field:
        f_own = sorted(lu.own_sum for lu in field)
        mine_own = sum(lu.own_sum for lu in chosen) / len(chosen)
        pct = 100.0 * sum(1 for v in f_own if v < mine_own) / len(f_own)
        say("info", f"Ownership: your lineups average {mine_own:.0f}% against the field's "
                    f"{f_own[len(f_own) // 2]:.0f}% median — higher than {pct:.0f}% of "
                    f"the field.", "hide")

    # ---- the upload file ----
    slots = list(dk["slots"]) if dk and dk.get("entries") else (
        ["CPT"] + ["UTIL"] * 5 if fmt == "showdown" else list(CLASSIC_SLOTS))
    start_of = (lambda p: p.start or "") if dk else None
    rostered_all = [_roster(lu, fmt, start_of) for lu in chosen]
    settings = {"n": n, "split": split, "sims": sims, "seed": seed, "format": fmt,
                "fieldCap": field_cap, "expectEntries": expect,
                "auto": {"n": auto_n, "split": auto_split, "size": size_auto},
                "ownLean": _f(o.get("ownLean"), E.OWN_LEAN),
                "playerCap": caps["player_cap"], "captainCap": caps.get("captain_cap"),
                "minProj": min_proj, "maxLeftover": max_leftover,
                "maxOffPool": off_pool, "cores": sorted(core_names),
                "coresTyped": sorted(typed_cores), "neutral": plan,
                "slateRules": {"games": len(games), "neutral": bool(plan),
                               "adds": use_adds, "auto": rules},
                "arms": {"ours": sum(1 for lu in chosen if lu.source != "vendor"),
                         "vendor": sum(1 for lu in chosen if lu.source == "vendor")},
                "filledBy": {v: sum(1 for lu in chosen if lu.metrics.get("via") == v)
                             for v in {lu.metrics.get("via") for lu in chosen}},
                "tierOver": tier_over,
                "capLines": {"typed": o.get("capPlayers") or "",
                             "tooBig": cap_big},
                "pool": sorted(pool_names), "capPlayers": o.get("capPlayers") or "",
                "poolAdds": adds,
                "floorPlayers": {p.name: pfloors[p.dk_id] for p in players
                                 if p.dk_id in pfloors}}
    meta = {"slate": datetime.now().astimezone().date().isoformat(), "games": games,
            "files": files,
            "format": fmt, "slots": slots, "settings": settings,
            "removed": [r["name"] for r in removed],
            "projection": {"source": "stokastic", "columns": rep["matched"],
                           "sd_from_file": "sd" in rep["matched"],
                           "game_sd": E.GAME_SD, "dupe_exp": E.DUPE_EXP,
                           "fill_exp": E.FILL_EXP},
            "contest_state": {"field_cap": field_cap or None, "fill_pct": fill_pct,
                              "expect_entries": expect or None,
                              "vendor_field_modelled": modelled,
                              "dupe_scale": round(dupe_scale, 3),
                              "vegas": vegas,
                              "bar": _bar_summary(bar)}}
    dk_csv, log_lus, log_rosters = None, chosen, rostered_all
    if dk and dk.get("entries"):
        if len(slots) != len(rostered_all[0]):
            say("warn", f"The DK file has {len(slots)} roster slots but a {fmt} lineup "
                        f"has {len(rostered_all[0])} — no upload file written.")
        else:
            contests = _contests(dk["entries"])
            if len(contests) > 1:
                say("info", f"{len(contests)} contests in this DK file; each gets the top "
                            f"of the same ranked list: "
                            + "; ".join(f"{len(es)} entries in {nm or cid}"
                                        for cid, nm, es in contests),
                    "check", f"{len(contests)} contests")
            for cid, nm, es in contests:
                if len(es) > len(chosen):
                    say("warn", f"{nm or cid} has {len(es)} entries but only "
                                f"{len(chosen)} lineups were built.")
            pairs = _assign(contests, list(zip(chosen, rostered_all)))
            ents = [e for e, _ in pairs]
            log_lus = [lr[0] for _, lr in pairs]
            log_rosters = [lr[1] for _, lr in pairs]
            problems = _check_upload(ents, log_rosters, slots, fmt, dk)
            if problems:
                say("warn", f"NOT writing an upload file — {len(problems)} problem(s) "
                            f"DraftKings would reject:")
                for line in problems[:12]:
                    say("warn", "    " + line)
            else:
                dk_csv = _dk_rows(ents, log_rosters,
                                  "Entry ID,Contest Name,Contest ID,Entry Fee,"
                                  + ",".join(slots), fmt)
                say("good", f"Upload file checked: {len(ents)} rows, every player ID "
                            f"valid for its slot, no repeats, none over the cap.", "check",
                    "upload file valid")
                meta["entry_ids"] = [e["entry_id"] for e in ents]
                meta["contest_ids"] = [e["contest_id"] for e in ents]
    else:
        say("warn", "No DK entries file, so there is no uploadable CSV — that export is "
                    "the only source of your Entry IDs and DK's player IDs.")
    # Logged so 10-15 slates can say whether a floor night costs what the
    # simulation says it does (Range Of Outcomes Report 10-23, item 4).
    meta["overweights"] = overweights
    meta["zeroes"] = [z["name"] for z in zeroes]
    err = _log(log_lus, log_rosters, meta)
    _log_slate(players, meta, mat, sims, vegas)
    if err:
        say("warn", err + " Grading reads that log, so this night will not be gradable.")

    shapes, heads = {}, {}
    for lu in chosen:
        k = lu.shape_label()
        shapes[k] = shapes.get(k, 0) + 1
        if fmt == "showdown":
            heads[lu.cpt.name] = heads.get(lu.cpt.name, 0) + 1
    arms = {}
    for lu in chosen:
        arms[lu.source] = arms.get(lu.source, 0) + 1
    used = {}
    for lu in chosen:
        for p in lu.players:
            used[p.dk_id] = used.get(p.dk_id, 0) + 1
    by_name = {p.name: p for p in players}
    pct = lambda p: round(100.0 * used.get(p.dk_id, 0) / len(chosen))
    info = {
        "checks": [x["label"] for x in notes if x.get("tag") == "check"],
        "problems": [x["text"].strip() for x in notes if x["type"] == "warn"],
        "shown": [x for x in notes if x["type"] != "warn" and not x.get("tag")]
                 + [x for x in coach if not x.get("tag")],
        "zeroes": zeroes,
        "overweights": overweights,
        "adds": {k: [{"name": nm, "n": used.get(by_name[nm].dk_id, 0),
                      "min": adds["studFloors"].get(nm)} for nm in adds[k] if nm in by_name]
                 for k in ("cheap", "mid", "stud")},
        "cores": [x for x in coach if x.get("tag") == "core"],
        "coreGame": next((x["text"] for x in coach if x.get("tag") == "coregame"), None),
        "mostUsed": [{"name": p.name, "n": used[p.dk_id], "pct": pct(p),
                      "field": round(p.ownership)}
                     for p in sorted((q for q in players if used.get(q.dk_id)),
                                     key=lambda q: -used[q.dk_id])[:6]],
    }
    return {
        "info": info,
        "notes": notes, "coach": coach, "format": fmt, "teams": teams, "games": games,
        "summary": {
            "n": len(chosen), "arms": arms,
            "shapeLabel": "team split" if fmt == "showdown" else "biggest game / team block",
            "splits": dict(sorted(shapes.items(), key=lambda kv: -kv[1])[:8]),
            "captains": len(heads),
            "topCaptains": sorted(heads.items(), key=lambda kv: -kv[1])[:6],
            "salaryLo": min(lu.salary for lu in chosen),
            "salaryHi": max(lu.salary for lu in chosen),
            "projAvg": round(sum(lu.proj for lu in chosen) / len(chosen), 1),
            "ownAvg": round(sum(lu.own_sum for lu in chosen) / len(chosen), 1),
            "dupeAvg": round(sum(lu.metrics.get("dupes", 0) for lu in chosen)
                             / len(chosen), 2),
        },
        "exposure": _exposure(chosen, fmt),
        "lineups": [_lineup_payload(lu, r, fmt, slots) for lu, r in zip(chosen, rostered_all)],
        "dkCsv": dk_csv,
        "logPath": LOG_PATH,
    }


def _lineup_payload(lu, roster, fmt, slots):
    return {
        "source": lu.source, "shape": lu.shape_label(),
        "salary": lu.salary, "leftover": SALARY_CAP - lu.salary,
        "proj": lu.proj, "ownSum": lu.own_sum,
        "win": round(lu.metrics.get("win", 0.0), 5),
        "dupes": round(lu.metrics.get("dupes", 0.0), 2),
        "depth": lu.metrics.get("depth"), "via": lu.metrics.get("via"),
        "players": [{"slot": s, "name": p.name, "team": p.team, "pos": p.pos,
                     "salary": p.cpt_salary() if s == "CPT" else p.salary,
                     "proj": round(p.proj * (1.5 if s == "CPT" else 1.0), 1),
                     "own": round(p.cpt_own if s == "CPT" else p.ownership, 1),
                     "core": p.core, "pool": p.in_pool, "off": _off_sheet(p)}
                    for s, p in zip(slots, roster)],
    }


# ---------------- grading ----------------
# ---------------- team residual tracking ----------------
# Follow-up Report 10-25: no team carries a projection bias we can use yet (it
# needs ~12 games a team), but PHI, HOU and BKN all showed starters running high
# and benches low. Tracked, not acted on: every build logs the slate's projected
# players, and grading writes each team's starter and bench mean residual (z,
# actual minus projection over the tool's spread) to nba_team_residuals.jsonl.
def _side_log(name, log_path=None):
    return os.path.join(os.path.dirname(log_path or LOG_PATH), name)


def _bar_summary(bar):
    if not bar:
        return None
    b = sorted(bar)
    q = lambda f: round(b[min(len(b) - 1, int(f * len(b)))], 1)
    return {"p10": q(0.10), "median": q(0.50), "p90": q(0.90)}


def _range(row):
    """-> (p10, median, p90) of one player's simulated points."""
    s = sorted(row)
    q = lambda f: round(s[min(len(s) - 1, int(f * len(s)))], 1)
    return q(0.10), q(0.50), q(0.90)


def _log_slate(players, meta, mat=None, sims=0, vegas=None):
    """The slate's projected players, each with the simulated range the build
    used and the game's spread. Grading sets these against what happened
    (Review Report 10-28: cheap chalk lands under its simulated p10 31% of the
    time against 10%; this is the record that settles it)."""
    try:
        rows = []
        for p in players:
            if p.proj <= 0:
                continue
            r = {"name": p.name, "team": p.team, "proj": round(p.proj, 2),
                 "sd": round(E.player_sd(p), 2), "starting": p.starting,
                 "salary": p.salary, "own": round(p.ownership, 1),
                 "file_share": p.file_share, "minutes": p.minutes,
                 "spread": ((vegas or {}).get(p.team) or {}).get("spread")}
            if mat and p.dk_id in mat:
                r["p10"], r["p50"], r["p90"] = _range(mat[p.dk_id])
            rows.append(r)
        rec = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
               "slate": meta.get("slate"), "games": meta.get("games"),
               "sims": sims, "players": rows}
        with open(_side_log("nba_slates.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def _team_residuals(slate, games, actual, log_path=None):
    """-> [{team, starters_z, bench_z, starters, bench}] for the graded slate, and
    appended once per slate and team to the tracking log."""
    rec = None
    try:
        with open(_side_log("nba_slates.jsonl", log_path), encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("slate") == slate and sorted(r.get("games") or []) == sorted(games or []):
                    rec = r
    except (OSError, ValueError):
        return []
    if not rec:
        return []
    acc = {}
    for p in rec["players"]:
        k = normalize_name(p["name"])
        if p["proj"] < 10 or k not in actual or not p.get("sd"):
            continue
        z = (actual[k] - p["proj"]) / p["sd"]
        a = acc.setdefault(p["team"], {"s": [], "b": []})
        a["s" if p.get("starting") else "b"].append(z)
    mean = lambda v: round(sum(v) / len(v), 2) if v else None
    out = [{"team": t, "starters_z": mean(a["s"]), "bench_z": mean(a["b"]),
            "starters": len(a["s"]), "bench": len(a["b"])} for t, a in sorted(acc.items())]
    path = _side_log("nba_team_residuals.jsonl", log_path)
    try:
        seen = set()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    r = json.loads(line)
                    seen.add((r.get("slate"), tuple(r.get("games") or []), r.get("team")))
        with open(path, "a", encoding="utf-8") as fh:
            for row in out:
                key = (slate, tuple(sorted(games or [])), row["team"])
                if key not in seen:
                    fh.write(json.dumps({"slate": slate, "games": sorted(games or []),
                                         **row}) + "\n")
    except (OSError, ValueError):
        pass
    return out


def _append_once(name, key_of, rows, log_path=None):
    path = _side_log(name, log_path)
    try:
        seen = set()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                seen = {key_of(json.loads(l)) for l in fh if l.strip()}
        with open(path, "a", encoding="utf-8") as fh:
            for r in rows:
                if key_of(r) not in seen:
                    fh.write(json.dumps(r) + "\n")
    except (OSError, ValueError):
        pass


def _range_record(slate, games, actual, real_own, log_path=None):
    """Every projected player on the graded slate: the simulated range the build
    used against what he scored, with salary, ownership (projected and real),
    spread, favorite or underdog, starter and minutes. Appended once per slate
    to nba_player_ranges.jsonl. -> {"players", "under_p10", "over_p90"}"""
    rec = None
    try:
        with open(_side_log("nba_slates.jsonl", log_path), encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("slate") == slate and sorted(r.get("games") or []) == sorted(games or []):
                    rec = r
    except (OSError, ValueError):
        return None
    if not rec:
        return None
    out = []
    for p in rec["players"]:
        k = normalize_name(p["name"])
        if k not in actual or p.get("p10") is None:
            continue
        sp = p.get("spread")
        out.append({"slate": slate, "games": sorted(games or []), "name": p["name"],
                    "team": p["team"], "salary": p.get("salary"), "proj": p["proj"],
                    "p10": p["p10"], "p50": p["p50"], "p90": p["p90"],
                    "actual": actual[k], "under_p10": actual[k] < p["p10"],
                    "over_p90": actual[k] > p["p90"],
                    "own_proj": p.get("own"),
                    "own_real": round(real_own[k], 1) if k in real_own else None,
                    "spread": sp, "side": (None if sp is None else
                                           "favorite" if sp < 0 else
                                           "underdog" if sp > 0 else "even"),
                    "starting": p.get("starting"), "minutes": p.get("minutes")})
    _append_once("nba_player_ranges.jsonl",
                 lambda r: (r.get("slate"), tuple(r.get("games") or []), r.get("name")),
                 out, log_path)
    n = len(out) or 1
    return {"players": len(out),
            "under_p10": round(100.0 * sum(r["under_p10"] for r in out) / n, 1),
            "over_p90": round(100.0 * sum(r["over_p90"] for r in out) / n, 1)}


def _line_record(pick, spts, log_path=None):
    """The bar the build used against the contest's real top-1% and top-0.1%
    lines (Review Report 10-28: the bar ran about +21 over the real top-1% line
    on 2-4 games and -22 under it on 11). Appended to nba_bar_lines.jsonl."""
    q = lambda f: spts[min(len(spts) - 1, int(f * len(spts)))]
    r0 = pick[0]
    bar = (r0.get("contest_state") or {}).get("bar")
    row = {"slate": r0.get("slate"), "games": sorted(r0.get("games") or []),
           "build_id": r0.get("build_id"), "entries": len(pick), "field": len(spts),
           "bar": bar, "top1": q(0.99), "top01": q(0.999), "first": spts[-1]}
    if bar:
        row["bar_minus_top1"] = round(bar["median"] - row["top1"], 1)
    _append_once("nba_bar_lines.jsonl",
                 lambda r: (r.get("build_id"), r.get("field"), r.get("first")),
                 [row], log_path)
    return row


def grade(standings_text, slate=None, ladder=None, log_path=None):
    """Score logged entries against DK's contest standings. -> report dict

    The standings file is the whole answer on NBA: it holds every entry's rank
    and points, every player's actual FPTS and real %Drafted, and how many
    entries held each roster — the only measurement of duplication that is not
    a model of itself. The parse is checked by rebuilding each entry's Points
    from its players' FPTS; if those do not agree, nothing below is trusted.

    Also produces the one table the old NBA chats said they never had: for every
    player we used, projected vs actual points and projected vs actual
    ownership, next to our exposure.
    """
    stand, srep = read_standings(standings_text or "")
    if srep.get("error"):
        return {"error": f"Standings file: {srep['error']}"}
    actual = srep["actual"]
    spts = srep["points_sorted"]
    try:
        with open(log_path or LOG_PATH, encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
    except OSError:
        return {"error": "No build log yet — nothing to grade."}
    by_entry = {e["entry_id"]: e for e in stand if e.get("entry_id")}
    if slate:
        rows = [r for r in rows if r.get("slate") == slate]
    # WHICH build was entered. Rebuilding during the day logs several builds
    # against the same Entry IDs, and the latest is not necessarily the one
    # uploaded. The standings say what DK actually holds for each entry, so pick
    # the build whose rosters match it most often (ties -> latest). Grading a
    # build that was not entered measures the log, not the tool.
    bid = lambda r: r.get("build_id") or r.get("ts")
    stamps = sorted({bid(r) for r in rows if bid(r)}, reverse=True)
    pick, best_match, roster_match = None, -1, 0
    for ts in stamps:
        grp = [r for r in rows if bid(r) == ts
               and str(r.get("entry_id") or "") in by_entry]
        if not grp:
            continue
        same = sum(1 for r in grp
                   if set(by_entry[str(r["entry_id"])]["names"])
                   == {normalize_name(p["name"]) for p in r.get("players") or []})
        if same > best_match:
            pick, best_match, roster_match = grp, same, same
    if pick is None:
        for ts in stamps:
            grp = [r for r in rows if bid(r) == ts]
            names = {normalize_name(p["name"]) for r in grp for p in r.get("players") or []}
            if names and len(names & set(actual)) / len(names) >= 0.9:
                pick = grp
                break
    if pick is None:
        return {"error": "No logged build matches that standings file."}
    fmt = pick[0].get("format", "classic")
    graded, unknown = [], set()
    for r in pick:
        ps = r.get("players") or []
        total, ok = 0.0, True
        for p in ps:
            k = normalize_name(p["name"])
            if k not in actual:
                unknown.add(p["name"])
                ok = False
                break
            total += actual[k] * (1.5 if p.get("slot") == "CPT" else 1.0)
        if not ok:
            continue
        g = {"score": round(total, 2), "source": r.get("source"),
             "shape": r.get("shape"), "entry_id": r.get("entry_id"),
             "head": r.get("captain"), "proj": r.get("proj"), "own": r.get("own_sum")}
        hit = by_entry.get(str(r.get("entry_id") or ""))
        g["rank"] = hit["rank"] if hit else max(1, len(spts) - bisect.bisect_left(spts, total))
        g["pct"] = round(100.0 * g["rank"] / len(spts), 2)
        if ladder:
            g["paid"] = round(ladder(g["rank"]), 2)
            g["cashed"] = g["paid"] > 0
        labels = ["CPT"] + ["UTIL"] * 5 if fmt == "showdown" else None
        g["copies"] = srep["copies"].get(
            _roster_key([normalize_name(p["name"]) for p in ps], labels), 0)
        graded.append(g)
    if not graded:
        return {"error": "Could not score any logged entry from that file."}
    graded.sort(key=lambda g: -g["score"])

    def stat(rs):
        sc = sorted((g["score"] for g in rs), reverse=True)
        rk = sorted(g["rank"] for g in rs)
        out = {"n": len(sc), "best": sc[0], "median": sc[len(sc) // 2],
               "mean": round(sum(sc) / len(sc), 2), "best_rank": rk[0],
               "median_pct": round(100.0 * rk[len(rk) // 2] / len(spts), 1)}
        cash = [g for g in rs if g.get("cashed") is not None]
        if cash:
            out["cashed"] = sum(1 for g in cash if g["cashed"])
            out["paid"] = round(sum(g.get("paid") or 0.0 for g in cash), 2)
        cp = sorted(g["copies"] for g in rs)
        out["copies_median"], out["copies_max"] = cp[len(cp) // 2], cp[-1]
        return out

    arms, shapes = {}, {}
    for g in graded:
        arms.setdefault(g["source"] or "?", []).append(g)
        shapes.setdefault(g["shape"] or "?", []).append(g)
    # Player table: projected vs actual, projected vs real ownership, exposure.
    expo, info = {}, {}
    for r in pick:
        for p in r.get("players") or []:
            k = normalize_name(p["name"])
            expo[k] = expo.get(k, 0) + 1
            info[k] = p
    players = []
    for k, c in sorted(expo.items(), key=lambda kv: -kv[1]):
        p = info[k]
        real_own = srep["ownership"].get(k)
        players.append({"name": p["name"], "exposure": round(100.0 * c / len(pick), 1),
                        "proj": p.get("proj"), "actual": actual.get(k),
                        "gap": (round(actual[k] - p["proj"], 1)
                                if k in actual and p.get("proj") is not None else None),
                        "own_proj": p.get("own"),
                        "own_real": round(real_own, 1) if real_own is not None else None})
    return {
        "slate": pick[0].get("slate"), "format": fmt, "entries": len(graded),
        "parse_check": {"checked": srep["points_checked"], "agree": srep["points_agree"],
                        "unreadable_rosters": srep["unreadable"]},
        "contest": {"field": len(spts), "winning_score": spts[-1],
                    "median_score": spts[len(spts) // 2],
                    "matched_by_entry_id": sum(1 for r in pick
                                               if str(r.get("entry_id") or "") in by_entry),
                    # Entries whose logged roster IS what DK holds. Short of
                    # the matched count means rosters changed after the build
                    # (a hand edit or a swap), and those rows grade a lineup
                    # that was never played.
                    "roster_match": roster_match},
        "overall": stat(graded),
        "by_arm": {k: stat(v) for k, v in sorted(arms.items())},
        "by_shape": {k: stat(v) for k, v in sorted(shapes.items())},
        "players": players,
        "teams": _team_residuals(pick[0].get("slate"), pick[0].get("games"), actual, log_path),
        "ranges": _range_record(pick[0].get("slate"), pick[0].get("games"), actual,
                                srep["ownership"], log_path),
        "lines": _line_record(pick, spts, log_path),
        "top": graded[:5],
        "unscored": sorted(unknown)[:8],
    }


# ---------------- file checks for the page ----------------
def _rules_note(games):
    r = E.slate_rules(games)
    return (f" → neutral {'on' if r['neutral'] else 'off'}, "
            f"round-out {'on' if r['adds'] else 'off'}")


def _describe(kind, text):
    """Read a dropped file just far enough to say what it is."""
    if not (text or "").strip():
        return {"ok": False, "msg": "that file is empty"}
    try:
        if kind == "proj":
            players, rep = read_projections(text)
            if rep.get("error"):
                return {"ok": False, "msg": f"not a projections export ({rep['error']})"}
            why_not = stokastic_problem(rep)
            if why_not:
                return {"ok": False, "msg": f"NOT Stokastic's projections — {why_not}"}
            live = [p for p in players if p.proj > 0]
            teams = sorted({p.team for p in live if p.team})
            if not live:
                return {"ok": False, "msg": "no projected players in that file"}
            old_day = _old_slate(players)
            if old_day:
                return {"ok": False, "msg": _old_slate_msg(old_day, players)}
            # Name the games, not just count them: "11 games" looked the same
            # whichever night's file it was.
            return {"ok": True, "format": "showdown" if len(teams) <= 2 else "classic",
                    "teams": teams,
                    "msg": f"Stokastic ✓ (Std Dev{', Optimal %' if _optimal(text, []) else ''})"
                           f" — {len(live)} players, "
                           + (" @ ".join(teams) if len(teams) <= 2
                              else f"{len(teams) // 2} games: "
                                   + ", ".join(sorted({p.game for p in live
                                                       if "@" in (p.game or "")}))
                                   + _rules_note(len({p.game for p in live
                                                      if "@" in (p.game or "")})))}
        if kind == "field":
            _e, rep = read_field(text)
            if rep.get("error"):
                return {"ok": False, "msg": f"not a lineups export ({rep['error']})"}
            return {"ok": True, "format": rep.get("format"),
                    "msg": f"{rep['rows']:,} opponent lineups ({rep.get('format')})"}
        if kind == "dk":
            dk = read_dk_entries(text)
            if not dk["pool"]:
                return {"ok": False, "msg": "no player pool — is this DK's entries export?"}
            if not dk["entries"]:
                return {"ok": False, "msg": f"{len(dk['pool'])} players but no entries — "
                                            f"enter the contest on DK first"}
            sd = dk["slots"][0] == "CPT"
            per = {}
            for e in dk["entries"]:
                per[e["contest_id"]] = per.get(e["contest_id"], 0) + 1
            big = max(per.values())
            c = max((e for e in dk["entries"] if per[e["contest_id"]] == big),
                    key=lambda e: contest_size(e.get("contest"), e.get("fee")))
            size = contest_size(c.get("contest"), c.get("fee"))
            return {"ok": True, "format": "showdown" if sd else "classic",
                    "teams": sorted({r["team"] for r in dk["pool"].values() if r.get("team")}),
                    "n": big, "ours": auto_ours(big), "size": size,
                    "contests": [{"id": cid, "name": nm, "entries": len(es),
                                  "auto": bool(_stack_kind(nm))}
                                 for cid, nm, es in _contests(dk["entries"])],
                    "msg": f"{(c.get('contest') or '').strip()} — {big} lineups"
                           + (f", ~{size:,} entries" if size else "")
                           + (f" · {len(per)} contests" if len(per) > 1 else "")
                           + f" ({'showdown' if sd else 'classic'})"}
        if kind == "linestar":
            _ls, rep = read_linestar(text)
            if rep.get("error"):
                return {"ok": False, "msg": f"not a LineStar export ({rep['error']})"}
            if rep.get("is_results"):
                return {"ok": False, "msg": "that is a post-game LineStar file — grade "
                                            "with the DK standings instead"}
            return {"ok": True, "msg": f"{rep['players']} players, Vegas for "
                                       f"{len(rep['teams'])} teams (logged only)"}
        if kind == "standings":
            rows, rep = read_standings(text)
            if rep.get("error"):
                return {"ok": False, "msg": rep["error"]}
            return {"ok": True, "msg": f"{rep['entries']:,} entries, parse check "
                                       f"{rep['points_agree']}/{rep['points_checked']}"}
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
        # Never a cached page or answer: a restarted tool must serve its new code.
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            if STACK_BUILD:
                from gui_stack import INDEX_HTML as page     # the short page; /old = as it was
            else:
                page = INDEX_HTML
            self._send(200, page, "text/html; charset=utf-8")
        elif self.path == "/old":
            self._send(200, INDEX_HTML, "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path not in ("/api/build", "/api/players", "/api/check", "/api/grade",
                             "/api/lateswap", "/api/weak", "/api/sheet"):
            return self._send(404, json.dumps({"error": "not found"}))
        try:
            length = int(self.headers.get("Content-Length", "0"))
            p = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/api/players":
                players, rep = read_projections(p.get("proj") or "")
                if rep.get("error"):
                    return self._send(400, json.dumps({"error": rep["error"]}))
                teams = sorted({q.team for q in players if q.team})
                return self._send(200, json.dumps({
                    "teams": teams, "format": "showdown" if len(teams) <= 2 else "classic",
                    "players": [{"name": q.name, "team": q.team, "pos": q.pos,
                                 "salary": q.salary, "proj": round(q.proj, 1),
                                 "own": round(q.ownership, 1)}
                                for q in sorted(players, key=lambda x: -x.proj) if q.proj > 0]}))
            if self.path == "/api/weak":
                r = weak_preview(p.get("proj") or "", p.get("options") or {})
                return self._send(400 if r.get("error") else 200, json.dumps(r))
            if self.path == "/api/sheet":
                r = sheet_preview(p.get("proj") or "", p.get("linestar") or "",
                                  p.get("options") or {})
                return self._send(400 if r.get("error") else 200, json.dumps(r))
            if self.path == "/api/grade":
                lad = payout_ladder(p.get("prizePool"), p.get("firstPrize"),
                                    p.get("paidFrom"), p.get("paidTo"))
                g = grade(p.get("standings") or "", p.get("slate"), lad)
                refit_needs()                 # the morning refit of the break-even table
                return self._send(400 if g.get("error") else 200, json.dumps(g))
            if self.path == "/api/lateswap":
                import lateswap
                # One run for the whole export: every standings file dropped goes to
                # its own contest, and only the contests the tool built are swapped.
                st = [p.get("standings") or ""] + list(p.get("standingsMore") or [])
                if STACK_BUILD:
                    # A slate the stack built: a ruled-out player is replaced and
                    # nothing else moves. None = not a stack build, the old swap runs.
                    import stackbuild
                    r = stackbuild.swap(p.get("proj") or "", p.get("dk") or "",
                                        p.get("options") or {})
                    if r is not None:
                        return self._send(400 if r.get("error") else 200, json.dumps(r))
                r = lateswap.run_late_swap_all(p.get("proj") or "", p.get("dk") or "",
                                               st, p.get("options") or {})
                return self._send(400 if r.get("error") else 200, json.dumps(r))
            if self.path == "/api/check":
                d = _describe(p.get("kind") or "", p.get("text") or "")
                if p.get("kind") == "proj" and d.get("ok"):
                    import newbuild
                    newbuild.save_pull(p.get("text") or "", "drop")   # timestamped pull
                return self._send(200, json.dumps(d))
            if not (p.get("proj") or "").strip():
                return self._send(400, json.dumps({"error": "Drop the Stokastic "
                                                            "projections CSV first."}))
            opts = p.get("options") or {}
            if STACK_BUILD and not opts.get("oldBuild") and not _showdown_ask(p):
                import stackbuild
                fields = [p.get("field") or ""] + list(opts.get("fieldMore") or [])
                result = stackbuild.run(p.get("proj") or "", fields, p.get("dk") or "",
                                        opts, linestar_text=p.get("linestar") or "")
            else:
                result = run_build(p.get("proj") or "", p.get("field") or "",
                                   p.get("dk") or "", opts,
                                   linestar_text=p.get("linestar") or "")
            self._send(400 if result.get("error") else 200, json.dumps(result))
        except Exception as exc:                             # noqa: BLE001
            self._send(500, json.dumps({"error": str(exc)}))


def serve():
    refit_needs()                 # the break-even table, in the background
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"NBA optimizer (classic and showdown) — {url}")
    print("Drop your files in the browser. Ctrl-C here to stop.")
    import rotation
    # last night's box scores, then each day's substitutions (the rotation
    # record) and the weekly ESPN rosters, all in the background (Nov 19)
    rotation.warm()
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
    ap = argparse.ArgumentParser(description="DK NBA lineup builder — classic and showdown")
    ap.add_argument("--proj", help="Stokastic projections CSV")
    ap.add_argument("--field", help="Stokastic lineups CSV (the opponent field)")
    ap.add_argument("--dk", help="DK entries export (needed for an upload file)")
    ap.add_argument("--linestar", help="LineStar export — Vegas, projection and "
                                       "starting status, logged only")
    ap.add_argument("--lateswap", action="store_true",
                    help="mid-slate: --proj (fresh Stokastic), --dk (current entries "
                         "export), --standings (current contest standings)")
    ap.add_argument("--standings", help="current DK contest standings, for --lateswap")
    ap.add_argument("--grade", help="DK contest standings (.csv or .zip): score the "
                                    "logged build against it")
    ap.add_argument("--grade-slate", help="which logged slate to grade (YYYY-MM-DD)")
    ap.add_argument("--prize-pool", type=float)
    ap.add_argument("--first-prize", type=float)
    ap.add_argument("--paid-from", type=int, help="first rank paying the minimum")
    ap.add_argument("--paid-to", type=int, help="last paid rank")
    ap.add_argument("--pool", help="sharp's pool file")
    ap.add_argument("--cores", help="sharp's cores file")
    ap.add_argument("--remove", help="late scratches, comma-separated names")
    ap.add_argument("--caps", help="per-player caps, 'Name 20; Name 40'")
    ap.add_argument("--floors", help="minimum lineups per player, 'Name 2; Name 3'")
    ap.add_argument("--pool-adds", choices=("auto", "on", "off"), default="auto",
                    help="round out the pool: auto = on at 5+ games")
    ap.add_argument("--no-pool-adds", action="store_true", help="same as --pool-adds off")
    ap.add_argument("--neutral", choices=("auto", "on", "off"), default="auto",
                    help="neutral build: auto = on at 5-7 games; off = the old build, "
                         "cores keep their floor")
    ap.add_argument("--no-neutral", action="store_true", help="same as --neutral off")
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--split", type=int, default=None,
                    help="entries from OUR builder; the rest come from Stokastic's "
                         "re-ranked pool. Omitted = all ours, 0 = all theirs.")
    ap.add_argument("--sims", type=int, default=SIMS)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--format", choices=("showdown", "classic"), default=None)
    ap.add_argument("--own-lean", type=float, default=None)
    ap.add_argument("--player-cap", type=float, default=None)
    ap.add_argument("--captain-cap", type=float, default=None)
    ap.add_argument("--max-leftover", type=int, default=None)
    ap.add_argument("--min-proj", type=float, default=None)
    ap.add_argument("--max-off-pool", default=None)
    ap.add_argument("--field-cap", type=int, default=None, help="contest max entries")
    ap.add_argument("--fill-pct", type=float, default=100.0)
    ap.add_argument("--out", default="nba_upload.csv")
    a = ap.parse_args(argv)

    if a.grade:
        lad = payout_ladder(a.prize_pool, a.first_prize, a.paid_from, a.paid_to)
        g = grade(_read(a.grade), a.grade_slate, lad)
        if g.get("error"):
            print(f"ERROR: {g['error']}")
            return 2
        pc = g["parse_check"]
        print(f"\n== {g['entries']} entries graded — {g['slate']} ({g['format']}) ==")
        print(f"  parse check: {pc['agree']} of {pc['checked']} entries' Points rebuilt "
              f"from player FPTS; {pc['unreadable_rosters']} rosters unreadable")
        c = g["contest"]
        print(f"  contest {c['field']:,} entries, winner {c['winning_score']:.1f}, "
              f"median {c['median_score']:.1f}")
        print(f"  entries: {c['matched_by_entry_id']} found by Entry ID, "
              f"{c['roster_match']} of them exactly as built"
              + ("" if c["roster_match"] == c["matched_by_entry_id"] else
                 " — the rest changed after the build, so they grade a lineup "
                 "that was not played"))
        for label, block in (("overall", {"all": g["overall"]}), ("by arm", g["by_arm"]),
                             ("by shape", g["by_shape"])):
            print(f"  {label}:")
            for k, v in sorted(block.items(), key=lambda kv: kv[1]["best_rank"]):
                money = (f"  cashed {v['cashed']}  ${v['paid']:,.2f}"
                         if "cashed" in v else "")
                print(f"    {str(k):<18} n={v['n']:<4} best #{v['best_rank']:,}  "
                      f"median {v['median_pct']:.0f}%  copies {v['copies_median']}/"
                      f"{v['copies_max']}{money}")
        ln = g.get("lines") or {}
        if ln:
            print(f"  lines: top 1% {ln['top1']}, top 0.1% {ln['top01']}, first {ln['first']}"
                  + (f"; the build's bar {ln['bar']['median']} "
                     f"({ln['bar_minus_top1']:+} against the top 1%)" if ln.get("bar") else ""))
        rg = g.get("ranges") or {}
        if rg:
            print(f"  ranges: {rg['players']} players, {rg['under_p10']}% under their "
                  f"simulated p10 (10% expected), {rg['over_p90']}% over their p90")
        print("  players (exposure · proj → actual · proj own → real own):")
        for p in g["players"][:20]:
            print(f"    {p['name'][:22]:<23}{p['exposure']:>5.0f}%  "
                  f"{p['proj']!s:>6} → {p['actual']!s:<6} {p['own_proj']!s:>5}% → "
                  f"{p['own_real']!s}%")
        return 0

    if a.lateswap:
        import lateswap
        r = lateswap.run_late_swap(_read(a.proj), _read(a.dk), _read(a.standings),
                                   {"pool": _read(a.pool), "cores": _read(a.cores),
                                    "remove": a.remove or ""})
        if r.get("error"):
            print(f"ERROR: {r['error']}")
            return 2
        for n in r["notes"]:
            print(f"  [{n['type']}] {n['text']}")
        for s in r["swaps"]:
            if not s.get("keep"):
                print(f"  {s['entryId']}  +{s['gain']}  OUT {', '.join(s['out'])}  "
                      f"IN {', '.join(s['in'])}" + ("  (news)" if s.get("forced") else ""))
        out = a.out if a.out != "nba_upload.csv" else "nba_lateswap.csv"
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(r["dkCsv"])
        print(f"\n  wrote {out}  ({r['changed']} of {r['entries']} changed)")
        return 0

    if not a.proj:
        return serve()
    res = run_build(_read(a.proj), _read(a.field), _read(a.dk), {
        "pool": _read(a.pool), "cores": _read(a.cores), "remove": a.remove or "",
        "capPlayers": a.caps or "", "floorPlayers": a.floors or "",
        "poolAdds": "off" if a.no_pool_adds else a.pool_adds,
        "neutral": "off" if a.no_neutral else a.neutral,
        "fileNames": {k: os.path.basename(v) for k, v in (
            ("proj", a.proj), ("field", a.field), ("dk", a.dk),
            ("linestar", a.linestar)) if v},
        "n": a.n, "split": a.split, "sims": a.sims,
        "seed": a.seed, "format": a.format, "ownLean": a.own_lean,
        "playerCap": a.player_cap, "captainCap": a.captain_cap,
        "maxLeftover": a.max_leftover, "minProj": a.min_proj,
        "maxOffPool": a.max_off_pool, "fieldCap": a.field_cap, "fillPct": a.fill_pct},
        linestar_text=_read(a.linestar))
    for note in res.get("notes", []):
        print(f"  [{note['type']}] {note['text']}")
    if res.get("error"):
        print(f"\nERROR: {res['error']}")
        return 2
    if res.get("coach"):
        print("\n  -- the read on this build --")
        for note in res["coach"]:
            print(f"  [{note['type']}] {note['text']}")
    s = res["summary"]
    print(f"\n== {s['n']} lineups ({res['format']}) ==  arms {s['arms']}")
    print(f"  salary {s['salaryLo']}-{s['salaryHi']}   proj avg {s['projAvg']}   "
          f"own avg {s['ownAvg']}   dupes avg {s['dupeAvg']}")
    for p in (res.get("exposure") or {}).get("players", [])[:20]:
        print(f"    {p['name'][:22]:<23}{p['team']:<5}{p['pct']:>6.1f}%  field "
              f"{p['own']:>5.1f}%  edge {p['edge']:+.1f}")
    if res.get("dkCsv"):
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(res["dkCsv"])
        print(f"\n  wrote {a.out}")
    print(f"  logged to {res['logPath']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
