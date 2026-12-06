"""The main-slate builder (Stage 3 spec, 2026-11-09).

A line-for-line port of the analysis chat's `hbuild.py` with the final
settings from its README_PORT. Nothing here simulates, ranks on win rate or
models duplication. It:

  1. gives each QB a quota (15 QBs for the 150, 7 for a 20-max; share set by
     projection squared; only QBs whose game total is inside the range),
  2. draws random legal lineups around each QB: QB+1 or QB+2, a bring-back
     about 60% of the time, never the QB's own RB, the DST never facing a team
     in the lineup, budget-aware fill weighted by projection squared,
  3. keeps a lineup only if it sits inside the winners' ranges,
  4. picks by projected points under a 55% cap on every player, the QB quotas
     and a 55% QB+2 quota.

There is no core, no Stokastic half, no add-ons and no tilt: Stages 2-3 tested
each and none helped. Keep this file in step with the harness: the analysis
chat grades against `hbuild.py`, so a "small improvement" here is a build that
was never tested.
"""
from __future__ import annotations

import collections
import hashlib
import random

from dk import SALARY_CAP, normalize_name

SPEC = "stage3-2026-11-24+qb3share"
# DST drawn right after the stack (README_PORT 7b, DST deep dive 2026-11-08),
# not last in the $400 window. Builds logged before this change (the 11-8 main
# slate, week 9) used DST-last; that is why the Cardinals sat at the 55% cap
# there (capped by hand to 40%). False restores the graded Stage 3 rule.
DST_FIRST = True

# The winners' ranges. The analysis chat refits these as new slates arrive;
# change them here and nowhere else.
#
# Nov 19 (Contest Lens Rework 11-17, build items 1 and 2): the own sum is
# measured against the SLATE, not a fixed 86.4-145.0. A lineup is kept when its
# summed projected own less the field's expected sum (every player's projected
# own squared, summed, / 100) is between -26.5 and +36.9, the winners' 10th-90th
# percentile on nine slates. The fixed ceiling cut 93% of the top 1% on 11-15
# (Emmett Johnson 72%). The QB game total keeps its 41.5 floor and loses its
# 53.5 ceiling (it cut SF@DAL 55.5, 80% of the 11-15 top 1%'s QBs).
# "pown" is filled in per slate by slate_ranges(); the fixed values the old
# spec used are kept in FIXED_RANGES for the record and the shadow.
POWN_REL = (-26.5, 36.9)
RANGES = {
    "pown": None,            # set per slate: field expected sum + POWN_REL
    "lt5p": (0, 3),          # players under 5% projected
    "lt2p": (0, 1),          # players under 2% projected
    "left": (0, 400),        # salary left
    "vt": (41.5, float("inf")),  # the QB's game total (LineStar VegasTotals)
}
FIXED_RANGES = dict(RANGES, pown=(86.4, 145.0), vt=(41.5, 53.5))


def field_own_sum(players):
    """The field's expected own sum: sum of projected own squared / 100 over
    every player in the projections file (11-17 report, G1)."""
    return sum((p.ownership or 0.0) ** 2 for p in players) / 100.0


def slate_ranges(expected):
    """RANGES with the own-sum window placed on this slate."""
    return dict(RANGES, pown=(expected + POWN_REL[0], expected + POWN_REL[1]))
# Small slates (Shapes Build List 11-24, item 2). A 3- or 4-game slate is a
# copy field: on the modeled 3-game slates only 17% of entries were the only
# copy of their lineup, so every lineup leaves $500-1,500 (the band beat a
# ceiling alone, 9 slates up and 2 down) and QB+3 is allowed at the share of
# Stokastic's lineups file that day. Not 2 games: the live rules cannot fill a
# set on four teams. Evidence is modeled, strong at 3 games and thin at 4.
SMALL_SLATE_GAMES = (3, 4)
SMALL_LEFT = (500, 1500)            # salary left on every lineup of a small slate

# QB+3 on main slates. The owner's pick (Nov 24) is the field's share: QB+3 is
# allowed on up to round(n * share) lineups through the stack quota, the share
# read from Stokastic's lineups file that day, the same rule as small slates
# (+0.33 split top-1% lineups on eleven slates; 4 up, 1 down; about 6 of 150).
# Not banned, not forced. No file: no QB+3, and the build is the Nov 19 one.
QB3_SHARE_MAIN = True
# The heavier rule (item 1: QB+3 picked first for every QB with three typed
# catchers; 3.04 against 2.19, 7 up and 2 down, 71 of 150 on 11-22, zero on
# 11-15) is ported and matched on the saved 11-22 inputs, and stays OFF. It is
# the analysis chat's shadow. True here would override the share rule.
QB3_FIRST_MAIN = False

FLEX_W = {"RB": 0.34, "WR": 0.25, "TE": 0.41}
STACK_PROBS = {1: 0.35, 2: 0.65}   # draw mix; the quota at selection sets the set
P_BB = 0.60                        # bring-back draw probability
SHARE2 = 0.55                      # QB+2 share of the set
CAP = 0.55                         # every player, QB and DST included
ALPHA = 2                          # QB quota weight = proj ** ALPHA
NQB_BIG = 15
NQB_SMALL = 7
SMALL_SET = 20                     # a contest of 20 entries or fewer gets its own set
MIN_PROJ = 2.0


SKILL = ("RB", "WR", "TE")


def per_qb(q):
    return max(1400, 160 * q)


# ---------------- the player table ----------------
def player_table(players, linestar=None):
    """Player objects -> ({name: rec}, {name: Player}, notes).

    Keyed by normalised name, as in the harness, because the harness iterates
    in sorted-name order and the same seed must give the same lineups.
    `linestar` is read_linestar's per-name dict; the game total comes from the
    player's own row, else the total most LineStar players on his team carry.
    """
    linestar = linestar or {}
    team_tot = collections.defaultdict(collections.Counter)
    for p in players:
        rec = linestar.get(normalize_name(p.name))
        if rec and rec.get("total"):
            team_tot[p.team][rec["total"]] += 1
    tmap = {t: c.most_common(1)[0][0] for t, c in team_tot.items()}
    P, obj = {}, {}
    for p in players:
        k = normalize_name(p.name)
        if k in P and P[k]["proj"] >= p.proj:
            continue
        rec = linestar.get(k)
        tot = rec.get("total") if rec and rec.get("total") else tmap.get(p.team)
        P[k] = {"pos": p.pos, "team": p.team, "opp": p.opponent, "sal": p.salary,
                "proj": p.proj, "pown": p.ownership, "total": tot}
        obj[k] = p
    return P, obj, tmap


def eligible(P, pool=None, removed=()):
    """Typed names with proj >= 2, plus every DST. No pool: the whole board."""
    removed = set(removed)
    out = set()
    for n, a in P.items():
        if n in removed:
            continue
        if a["pos"] == "DST" or ((not pool or n in pool) and a["proj"] >= MIN_PROJ):
            out.add(n)
    return out


# ---------------- the harness, ported ----------------
def lineup_feats(names, P):
    ps = [P[n] for n in names]
    qb = next((p for p in ps if p["pos"] == "QB"), None)
    dst = next((p for p in ps if p["pos"] == "DST"), None)
    T = qb["team"] if qb else None
    O = qb["opp"] if qb else None
    npc = sum(1 for p in ps if p["team"] == T and p["pos"] in ("WR", "TE"))
    qbrb = int(any(p["team"] == T and p["pos"] == "RB" for p in ps))
    nbb = sum(1 for p in ps if p["team"] == O and p["pos"] in ("RB", "WR", "TE"))
    off_teams = {p["team"] for p in ps if p["pos"] != "DST"}
    dvo = int(bool(dst) and dst["opp"] in off_teams)
    pown = [p["pown"] for p in ps]
    sal = sum(p["sal"] for p in ps)
    return dict(pown=sum(pown), lt5p=sum(1 for x in pown if x < 5),
                lt2p=sum(1 for x in pown if x < 2), sal=sal, left=SALARY_CAP - sal,
                npc=npc, nbb=nbb, qbrb=qbrb, dvo=dvo,
                vt=qb["total"] if qb else None, proj=sum(p["proj"] for p in ps),
                qb=next((n for n in names if P[n]["pos"] == "QB"), None))


def in_ranges(ft, R, npc_ok=(1, 2)):
    if not (R["pown"][0] <= ft["pown"] <= R["pown"][1]):
        return False
    if ft["lt5p"] > R["lt5p"][1] or ft["lt2p"] > R["lt2p"][1]:
        return False
    # The salary-left floor is read from the range: 0 on a main slate.
    if ft["left"] < R["left"][0] or ft["left"] > R["left"][1]:
        return False
    if ft["vt"] is not None and not (R["vt"][0] <= ft["vt"] <= R["vt"][1]):
        return False
    if ft["npc"] not in npc_ok or ft["qbrb"] or ft["dvo"] or ft["nbb"] > 2:
        return False
    return True


def qb_quotas(P, elig, n, nqb, alpha=ALPHA, vt_range=None):
    ok = lambda q: (vt_range is None or P[q]["total"] is None
                    or vt_range[0] <= P[q]["total"] <= vt_range[1])
    qbs = sorted([q for q in elig if P[q]["pos"] == "QB" and ok(q)],
                 key=lambda q: (-P[q]["proj"], q))[:nqb]
    if not qbs:
        return {}
    w = [P[q]["proj"] ** alpha for q in qbs]
    s = sum(w)
    quota = {q: max(1, round(n * x / s)) for q, x in zip(qbs, w)}
    while sum(quota.values()) > n:
        k = max(quota, key=quota.get)
        quota[k] -= 1
    while sum(quota.values()) < n:
        k = max(quota, key=quota.get)
        quota[k] += 1
    return {q: v for q, v in quota.items() if v > 0}


def generate(P, elig, quota, rng, R, p_bb=P_BB, stack_probs=None, min_proj=MIN_PROJ,
             dst_first=None, npc_ok=(1, 2), as_drawn=False, open_set=None):
    """-> {sorted name tuple: (score, qb, npc)}, attempts made.

    `as_drawn` (Dec 5, the pile build): the draw before the keep rules. Only
    the salary left and, when `npc_ok` is given, the stack size are tested;
    in_ranges is not applied. The random calls and their order do not move.

    `open_set` (Dec 6, the second set): RB/WR/TE outside `elig` that may be
    drawn, one a lineup at most. None or empty: every pool is the pool it was
    and no random call moves.

    `npc_ok` is which stack sizes are kept ((3,) for the QB+3 draw). With
    R["left"] = (0, 400) this is the build as it has run since Nov 9."""
    stack_probs = stack_probs or STACK_PROBS
    dst_first = DST_FIRST if dst_first is None else dst_first
    W = lambda n: P[n]["proj"] ** 2
    by_pos = collections.defaultdict(list)
    OUTS = frozenset(x for x in (open_set or ()) if x in P and x not in elig
                     and P[x]["pos"] in SKILL and P[x]["proj"] >= min_proj)
    for n in sorted(set(elig) | OUTS):
        if n in P and P[n]["proj"] >= min_proj:
            by_pos[P[n]["pos"]].append(n)
    minsal = {pos: min(P[n]["sal"] for n in v) for pos, v in by_pos.items()}
    sizes = sorted(stack_probs)
    sw = [stack_probs[s] for s in sizes]
    left_lo = R["left"][0]              # every slot leaves room for the floor
    last_lo = SALARY_CAP - R["left"][1]

    def wsample(pool, k, nout=0):
        out, pool = [], list(pool)
        while pool and len(out) < k:
            pick = rng.choices(pool, [W(n) for n in pool])[0]
            out.append(pick)
            pool.remove(pick)
            if OUTS and pick in OUTS:          # one outside player a lineup
                nout += 1
                pool = [n for n in pool if n not in OUTS]
        return out, nout

    cands, tries = {}, 0
    for qb, q in sorted(quota.items()):
        T, O = P[qb]["team"], P[qb]["opp"]
        pcs_pool = [n for n in by_pos["WR"] + by_pos["TE"] if P[n]["team"] == T]
        bb_pool = [n for n in by_pos["RB"] + by_pos["WR"] + by_pos["TE"]
                   if P[n]["team"] == O]
        bb_in = [n for n in bb_pool if n not in OUTS] if OUTS else bb_pool
        for _ in range(per_qb(q)):
            tries += 1
            s = rng.choices(sizes, sw)[0]
            s = min(s, len(pcs_pool))
            picked, nout = wsample(pcs_pool, s)
            bbp = bb_pool if not nout else bb_in
            if bbp and rng.random() < p_bb:
                b_, nout = wsample(bbp, 1, nout)
                picked = picked + b_
            need = {"RB": 2, "WR": 3, "TE": 1}
            flex = rng.choices(list(FLEX_W), list(FLEX_W.values()))[0]
            need[flex] += 1
            for n in picked:
                need[P[n]["pos"]] -= 1
            if min(need.values()) < 0:
                continue
            lineup = [qb] + picked
            used = sum(P[n]["sal"] for n in lineup)
            chosen = set(lineup)
            slots = [pos for pos, k in need.items() for _ in range(k)]
            rng.shuffle(slots)
            ok = True
            dst_opp = None
            if dst_first:
                # DST before the fill: never facing a team already in the
                # lineup, and leaving the minimum salary for every open slot.
                floor_rem = sum(minsal.get(p, 2000) for p in slots)
                off_teams = {P[n]["team"] for n in lineup}
                pool = [n for n in by_pos["DST"] if P[n]["opp"] not in off_teams
                        and P[n]["sal"] <= SALARY_CAP - left_lo - used - floor_rem]
                if not pool:
                    continue
                pick = rng.choices(pool, [W(n) for n in pool])[0]
                lineup.append(pick)
                chosen.add(pick)
                used += P[pick]["sal"]
                dst_opp = P[pick]["opp"]
            else:
                slots.append("DST")
            for i, pos in enumerate(slots):
                rem = slots[i + 1:]
                floor_rem = sum(minsal.get(p, 2000) for p in rem)
                hi = SALARY_CAP - left_lo - used - floor_rem
                lo = (last_lo - used) if not rem else 0
                off_teams = {P[n]["team"] for n in lineup if P[n]["pos"] != "DST"}
                pool = [n for n in by_pos[pos] if n not in chosen
                        and lo <= P[n]["sal"] <= hi
                        and not (pos == "RB" and P[n]["team"] == T)
                        and not (pos == "DST" and P[n]["opp"] in off_teams)
                        and not (dst_opp is not None and P[n]["team"] == dst_opp)]
                if OUTS and nout:
                    pool = [n for n in pool if n not in OUTS]
                if not pool:
                    ok = False
                    break
                pick = rng.choices(pool, [W(n) for n in pool])[0]
                lineup.append(pick)
                chosen.add(pick)
                used += P[pick]["sal"]
                if OUTS and pick in OUTS:
                    nout = 1
            if not ok:
                continue
            key = tuple(sorted(lineup))
            ft = lineup_feats(key, P)
            if as_drawn:
                if not (R["left"][0] <= ft["left"] <= R["left"][1]):
                    continue
                if npc_ok is not None and ft["npc"] not in npc_ok:
                    continue
            elif not in_ranges(ft, R, npc_ok):
                continue
            if ft["left"] < 0 or ft["left"] > 2000:
                continue
            cands[key] = (ft["proj"], qb, ft["npc"])
    return cands, tries


def stack_quotas(n, share2=SHARE2):
    n2 = round(n * share2)
    return {2: n2, 1: n - n2}


def select(cands, n, cap, quota, stack_quota=None, caps=None, floors=None):
    """Greedy by score under the player cap, QB quotas and the stack quota.

    `caps` {name: most lineups} are the user's typed caps: they hold in every
    pass. `floors` {name: fewest lineups} are the optional minimums, taken
    first, inside the normal caps and quotas (the harness's core loop).
    """
    caps = caps or {}
    items = sorted(cands.items(), key=lambda kv: (-kv[1][0], kv[0]))
    chosen, taken = [], set()
    cnt, qbc, stc = collections.Counter(), collections.Counter(), collections.Counter()

    def ok(names, qb, npc, capx, use_quota, use_stack):
        if names in taken:
            return False
        if use_quota and quota is not None and qbc[qb] + 1 > quota.get(qb, 0):
            return False
        if use_stack and stack_quota is not None and stc[npc] + 1 > stack_quota.get(npc, 0):
            return False
        return all(cnt[p] + 1 <= capx * n and cnt[p] + 1 <= caps.get(p, n)
                   for p in names)

    def take(names, qb, npc):
        chosen.append(names)
        taken.add(names)
        qbc[qb] += 1
        stc[npc] += 1
        for p in names:
            cnt[p] += 1

    for k, want in (floors or {}).items():
        for names, (sc, qb, npc) in items:
            if len(chosen) >= n or cnt[k] >= want:
                break
            if k in names and ok(names, qb, npc, cap, True, True):
                take(names, qb, npc)
    for capx, use_quota, use_stack in ((cap, True, True), (cap + 0.10, True, True),
                                       (cap + 0.10, False, True), (cap, True, False),
                                       (cap, False, False), (cap + 0.15, False, False),
                                       (1.0, False, False)):
        for names, (sc, qb, npc) in items:
            if len(chosen) >= n:
                break
            if ok(names, qb, npc, capx, use_quota, use_stack):
                take(names, qb, npc)
        if len(chosen) >= n:
            break
    return chosen


def select_qb3_first(cands3, cands, n, cap, quota, caps=None, floors=None):
    """QB+3 first for every QB, every QB keeping his quota (shapes review 11-24)."""
    caps = caps or {}
    order = lambda kv: (-kv[1][0], kv[0])
    items3 = sorted(cands3.items(), key=order)
    items12 = sorted(cands.items(), key=order)
    both = sorted(list(cands3.items()) + list(cands.items()), key=order)
    chosen, taken = [], set()
    cnt, qbc = collections.Counter(), collections.Counter()

    def ok(names, qb, capx, use_quota):
        if names in taken:
            return False
        if use_quota and qbc[qb] + 1 > quota.get(qb, 0):
            return False
        return all(cnt[p] + 1 <= capx * n and cnt[p] + 1 <= caps.get(p, n) for p in names)

    def take(names, qb):
        chosen.append(names)
        taken.add(names)
        qbc[qb] += 1
        for p in names:
            cnt[p] += 1

    for k, want in (floors or {}).items():          # typed minimums first, as today
        for names, (sc, qb, npc) in both:
            if len(chosen) >= n or cnt[k] >= want:
                break
            if k in names and ok(names, qb, cap, True):
                take(names, qb)
    for items in (items3, items12):                   # pass A, then pass B
        for names, (sc, qb, npc) in items:
            if len(chosen) >= n:
                break
            if ok(names, qb, cap, True):
                take(names, qb)
    for capx, use_quota in ((cap + 0.10, True), (cap + 0.10, False), (1.0, False)):
        for names, (sc, qb, npc) in both:
            if len(chosen) >= n:
                break
            if ok(names, qb, capx, use_quota):
                take(names, qb)
        if len(chosen) >= n:
            break
    return chosen


def slate_games(players):
    """How many games the projections file covers (every row, projected or not)."""
    return len({frozenset((p.team, p.opponent)) for p in players
                if p.team and p.opponent})


def qb3_share(file_lineups, P):
    """Share of Stokastic's lineups with exactly three WR/TE of the QB's team
    (`lineup_feats` npc == 3). `file_lineups` are name tuples; a lineup holding
    a name that is not in P is left out. No file: 0."""
    seen = hit = 0
    for names in file_lineups or ():
        if not all(x in P for x in names):
            continue
        seen += 1
        hit += lineup_feats(names, P)["npc"] == 3
    return hit / seen if seen else 0.0


# ---------------- one set ----------------
def build_set(P, elig, n, seed, nqb, caps=None, floors=None, ranges=None,
              dst_first=None, small=False, qb3=0.0, qb3_first=None):
    """-> {"lineups": [name tuples], "quota", "candidates", "tries", "notes", ...}

    small: a 3- or 4-game slate: every lineup leaves SMALL_LEFT.
    qb3: the share of the set QB+3 may take (Stokastic's file share that day),
    through the stack quota, on any slate size. 0 on a main slate is the build
    as it ran from Nov 19.
    qb3_first: the heavier main-slate rule (QB3_FIRST_MAIN when None)."""
    R = ranges or RANGES
    if R.get("pown") is None:
        raise ValueError("ranges need a per-slate own-sum window: use slate_ranges()")
    if small:
        R = dict(R, left=SMALL_LEFT)
    qb3_first = QB3_FIRST_MAIN if qb3_first is None else qb3_first
    rng = random.Random(seed)
    quota = qb_quotas(P, elig, n, nqb, ALPHA, vt_range=R["vt"])
    notes = []
    if not quota:
        return {"lineups": [], "quota": {}, "candidates": 0, "tries": 0,
                "notes": ["no QB is eligible: check the pool has QBs and their "
                          "game totals sit inside the range"]}
    cands, tries = generate(P, elig, quota, rng, R, dst_first=dst_first)
    out = {"quota": quota, "candidates": len(cands), "tries": tries, "notes": notes,
           "left": list(R["left"]), "candidates3": 0, "k3": 0}
    qb3_first = qb3_first and not small
    by_share = small or (qb3 > 0 and not qb3_first)
    if by_share or qb3_first:
        # The live draw above does not move; the QB+3 draw has its own generator.
        cands3, _t3 = generate(P, elig, quota, random.Random(f"{seed}|qb3"), R,
                               stack_probs={3: 1.0}, dst_first=dst_first, npc_ok=(3,))
        out["candidates3"] = len(cands3)
    if by_share:
        k3 = round(n * qb3)
        rest = n - k3
        n2 = round(rest * SHARE2)
        merged = dict(cands)
        merged.update(cands3)
        out["k3"] = k3
        chosen = select(merged, n, CAP, quota, {1: rest - n2, 2: n2, 3: k3},
                        caps=caps, floors=floors)
    elif qb3_first:
        chosen = select_qb3_first(cands3, cands, n, CAP, quota, caps=caps, floors=floors)
    else:
        chosen = select(cands, n, CAP, quota, stack_quotas(n), caps=caps, floors=floors)
    out["lineups"] = chosen
    return out




# ---------------- the pile build (Dec 5) ----------------
# Copied unedited from the analysis chat's handover (pile_build.py, Where The
# Pile Comes From 12-05). README "Dec 5: the pile build" says what it is.
PILE_BUILD = True           # main slates of 5+ games; False = the Nov 24 build
PILE_SPEC = "pile-2026-12-05"
PILE_MIN_GAMES = 5          # 3-4 game slates stay on the Nov 24 build (not measured)
PILE_QUOTA_N = 150          # the draw always uses the 150's QB quotas
PILE_TARGET = 100000        # lineups the list must leave
MAX_DRAWS = 150
GAMES_FIRST = 5; STAR_PRICE = 7500; FILE_TOP = 40; BREAKERS_MIN = 2; LT5_MAX = 3; EXP_TOP = 3; EXP_MAX = 1
SEED_WORTH = 8000           # a 20: the highest projected of this many drawn at random
# The second set (Open Seat report 12-05; the owner turned it on, Dec 6): 20 of a
# 150 hold a clear lead back the market likes who is not on the sheet. A lean,
# not a pass. 0 = off = the Dec 5 build, lineup for lineup.
SECOND_SET = 20
SECOND_OWN = 5.0            # a named back is projected this % owned or more
LEAD_GAP = 0.60             # the next RB of his team projects this share of him or less
STEPS = ("G", "ST", "B1", "R", "P", "U5", "S", "WR1")
STEP_TEXT = {"G": "QB outside the first five games", "ST": "no player at $7,500+", "B1": "one catcher and nobody from the other side", "R": "an RB of the QB's team", "P": "fewer than two could-be-breakers",
             "U5": "four or more under 5% projected", "S": "two or more of the three most owned at $7,500+", "WR1": "no could-be-breaker WR/TE in the QB's game"}
def draw_as_drawn(P, elig, quota, seed, R, open_set=None):
    """one seed of the live draw, as drawn: the first draw whole, plus the QB+3 draw's lineups with exactly three catchers that the first did not make.
    open_set: the switch's named backs (the second pile's draw); None = the 12-05 draw"""
    a, t1 = generate(P, elig, quota, random.Random(seed), R, as_drawn=True, npc_ok=None, open_set=open_set)
    b, t2 = generate(P, elig, quota, random.Random(f"{seed}|qb3"), R, stack_probs={3: 1.0}, npc_ok=(3,), as_drawn=True, open_set=open_set); n1 = len(a); add = 0
    for k, v in b.items():
        if k not in a: a[k] = v; add += 1
    return a, n1, add, t1 + t2
def games(P):
    """-> [(game, the five best projections added up, rank)], {QB key: his game's rank}.  Ties go to the game whose two team names sort first."""
    best = collections.defaultdict(list)
    for x in P:
        if P[x]["pos"] != "DST" and P[x]["team"]: best[P[x]["team"]].append(P[x]["proj"])
    gs = sorted({tuple(sorted((P[x]["team"], P[x]["opp"]))) for x in P if P[x]["pos"] == "QB" and P[x]["team"] and P[x]["opp"]})
    top5 = {g: sum(sorted(best.get(g[0], []) + best.get(g[1], []), reverse=True)[:5]) for g in gs}; rank = {g: i + 1 for i, g in enumerate(sorted(gs, key=lambda g: (-top5[g], g)))}
    qgame = {x: rank[tuple(sorted((P[x]["team"], P[x]["opp"])))] for x in P if P[x]["pos"] == "QB" and P[x]["team"] and P[x]["opp"]}
    return [(g, round(top5[g], 2), rank[g]) for g in sorted(gs, key=lambda g: rank[g])], qgame
def list_setup(P, pool, file_lineups):
    """everything the eight steps read, from the player table, the typed pool and Stokastic's lineups file"""
    G, qgame = games(P); use = collections.Counter(x for ks in file_lineups for x in ks); order = sorted(use, key=lambda x: (-use[x], x))
    rank = {x: i + 1 for i, x in enumerate([x for x in order if not (x in P and P[x]["pos"] == "DST")])}                 # the most-used ranking; the DSTs are not ranked
    A = {x for x in P if P[x]["pos"] in SKILL and P[x]["proj"] > 0 and (not pool or x in pool) and rank.get(x, 10 ** 9) <= FILE_TOP}
    exp = sorted((x for x in P if P[x]["pos"] in SKILL and P[x]["sal"] >= STAR_PRICE and P[x]["proj"] > 0), key=lambda x: (-P[x]["pown"], -P[x]["proj"], x))[:EXP_TOP]
    return dict(G=G, qgame=qgame, ngames=len(G), A=A, Awt={x for x in A if P[x]["pos"] != "RB"}, exp=set(exp), exp_order=exp, rank=rank, use=use)
def list_break(names, P, L):
    """the first of the eight steps a lineup fails, or None if it stays"""
    Q = next(x for x in names if P[x]["pos"] == "QB"); T, O = P[Q]["team"], P[Q]["opp"]; npc = nbb = qbrb = star = lt5 = nA = nexp = wr1 = 0
    for x in names:
        a = P[x]; pos = a["pos"]
        if pos != "DST" and a["sal"] >= STAR_PRICE: star = 1
        if a["pown"] < 5: lt5 += 1
        if pos in SKILL:
            if a["team"] == T:
                if pos == "RB": qbrb = 1
                else: npc += 1
            elif a["team"] == O: nbb += 1
            if x in L["A"]:
                nA += 1
                if pos != "RB" and (a["team"] == T or a["team"] == O): wr1 = 1
            if x in L["exp"]: nexp += 1
    if not (L["ngames"] <= GAMES_FIRST or L["qgame"].get(Q, 99) <= GAMES_FIRST): return "G"
    if not star: return "ST"
    if npc == 1 and nbb == 0: return "B1"
    if qbrb: return "R"
    if nA < BREAKERS_MIN: return "P"
    if lt5 > LT5_MAX: return "U5"
    if nexp > EXP_MAX: return "S"
    if not wr1: return "WR1"
    return None
_W = {}
def _init(P, elig, quota, R, L): _W.update(P=P, elig=elig, quota=quota, R=R, L=L)
def _one(seed):
    """one draw and the list on it -> (seed, drawn by the first draw, added by the QB+3 draw, tries, [lineups the list keeps], thrown by each step, fingerprint of the draw)"""
    P, L = _W["P"], _W["L"]; a, n1, add, tries = draw_as_drawn(P, _W["elig"], _W["quota"], seed, _W["R"]); thrown = collections.Counter(); kept = []
    for k in a:
        b = list_break(k, P, L)
        if b: thrown[b] += 1
        else: kept.append(k)
    return seed, n1, add, tries, kept, dict(thrown), fingerprint(a)
def fingerprint(lineups):
    """one short string for a set of lineups: the same lineups give the same string, whatever their order"""
    h = hashlib.sha1()
    for k in sorted(lineups): h.update(("|".join(k) + "\n").encode("utf-8"))
    return h.hexdigest()[:16]
def build_pile(P, elig, quota, R, L, seed=0, target=PILE_TARGET, max_draws=MAX_DRAWS, jobs=1, say=None):
    """draws for seed, seed + 1, ... pooled until the list leaves `target` lineups -> (pile sorted by QB then names, {lineup: QB}, the counts of every draw).
    The draws are independent: run side by side or one after another, the pile is the same, because a draw past the one that reaches the target is not used."""
    pile = {}; draws = []; i = 0; pool_ = None
    if jobs > 1:
        import multiprocessing as mp; pool_ = mp.Pool(jobs, initializer=_init, initargs=(P, elig, quota, R, L))
    else: _init(P, elig, quota, R, L)
    try:
        while len(pile) < target and i < max_draws:
            batch = list(range(seed + i, seed + min(max_draws, i + max(1, jobs)))); res = pool_.map(_one, batch) if pool_ else [_one(batch[0])]
            for sd, n1, add, tries, kept, thrown, fp in sorted(res):
                if len(pile) >= target: break                                     # made beside the others, not needed: not used
                new = 0
                for k in kept:
                    if k not in pile: pile[k] = next(x for x in k if P[x]["pos"] == "QB"); new += 1
                draws.append(dict(seed=sd, drawn=n1, added_by_the_qb3_draw=add, tries=tries, kept_by_the_list=len(kept), new_to_the_pile=new, pile=len(pile), thrown=thrown, fingerprint=fp)); i += 1
            if say: say(f"  {i} draws: the list has left {len(pile):,}")
    finally:
        if pool_: pool_.close(); pool_.join()
    order = sorted(pile, key=lambda k: (pile[k], k)); return order, pile, draws
def named_backs(P, pool, removed=()):
    """the switch's players, and the 'tell me before lock' line: RBs who are not in the typed pool and not scratched, projected MIN_PROJ+ points and
    SECOND_OWN%+ owned, and their team's clear lead back (the team's highest projected RB; the team's next RB projects LEAD_GAP of him or less, or there is
    no other RB of the team projected above 0; ties by name) -> sorted names.  No pool typed: nobody (the whole board is eligible already)."""
    if not pool: return []
    removed = set(removed); by = collections.defaultdict(list)
    for x in sorted((x for x in P if P[x]["pos"] == "RB" and P[x]["proj"] > 0), key=lambda x: (-P[x]["proj"], x)): by[P[x]["team"]].append(x)
    lead = {v[0] for v in by.values() if len(v) == 1 or P[v[1]]["proj"] <= LEAD_GAP * P[v[0]]["proj"]}
    return sorted(x for x in lead if x not in pool and x not in removed and P[x]["proj"] >= MIN_PROJ and P[x]["pown"] >= SECOND_OWN)
def _init2(P, elig, quota, R, L, named): _W.update(P=P, elig=elig, quota=quota, R=R, L=L, named=frozenset(named))
def _one2(seed):
    """one seed of the second pile: the same two draws with the named backs allowed in, the list on them, and only the lineups that hold a named back
    -> (seed, lineups drawn, of them holding a named back, [those the list keeps])"""
    P, L, ns = _W["P"], _W["L"], _W["named"]; a, n1, add, tries = draw_as_drawn(P, _W["elig"], _W["quota"], seed, _W["R"], open_set=ns); hold = [k for k in a if any(x in ns for x in k)]
    return seed, len(a), len(hold), [k for k in hold if not list_break(k, P, L)]
def build_second(P, elig, quota, R, L, named, seeds, jobs=1):
    """the second pile: for every seed the pile used, _one2; each different lineup once -> (lineups sorted by QB then names, the counts of every draw).
    Nobody named: empty, and the build is the 12-05 build."""
    named = [x for x in named if x in P and x not in elig]; seeds = list(seeds)
    if not named or not seeds: return [], []
    if jobs > 1:
        import multiprocessing as mp
        with mp.Pool(jobs, initializer=_init2, initargs=(P, elig, quota, R, L, named)) as pool_: res = pool_.map(_one2, seeds)
    else: _init2(P, elig, quota, R, L, named); res = [_one2(sd) for sd in seeds]
    pile2 = {}; draws2 = []
    for sd, n, h, kept in sorted(res):
        new = 0
        for k in kept:
            if k not in pile2: pile2[k] = next(x for x in k if P[x]["pos"] == "QB"); new += 1
        draws2.append(dict(seed=sd, drawn=n, holding_a_named_back=h, kept_by_the_list=len(kept), new_to_the_second_pile=new, second_pile=len(pile2)))
    return sorted(pile2, key=lambda k: (pile2[k], k)), draws2
def pick_150(order, order2, m, sd, second=0):
    """a contest of more than 20 entries; sd = f"{seed}|150|{j}".  Switch off, or no named back on the slate: pick_fixed_shares(order, m), the 12-05 set.
    Switch on: m - k from the pile the same way, then k drawn at random from the second pile (k = second x m / 150 rounded, at most the second pile)"""
    k = min(len(order2), int(round(second * m / 150.0))) if (second > 0 and order2) else 0
    ch = pick_fixed_shares(order, m - k, random.Random(sd))
    return ch + (random.Random(f"{sd}|second").sample(list(order2), k) if k else [])
def pick_fixed_shares(order, m, rng):
    """the 150: `order` is the pile sorted by QB, then by the nine names; every (n / m)-th lineup from a random start, so each QB holds his share of the pile"""
    n = len(order)
    if n <= m: return list(order)
    step = n / float(m); u = rng.random() * step; return [order[min(n - 1, int(u + j * step))] for j in range(m)]
def pick_highest(order, score, m, rng, worth=SEED_WORTH):
    """a 20: `worth` lineups of the pile drawn at random, and the m highest projected of those (ties by the nine names)"""
    sub = rng.sample(order, min(worth, len(order))); sub.sort(key=lambda k: (-score[k], k)); return sub[:m]


def would_be_value_adds(P, pool, k=5):
    """Shadow log only: the five the old tool would have added (not used)."""
    c = [n for n in P if P[n]["sal"] <= 4000 and n not in (pool or ())
         and P[n]["pos"] in ("RB", "WR", "TE") and P[n]["proj"] >= 3]
    return sorted(c, key=lambda n: -(P[n]["proj"] / P[n]["sal"]))[:k]
