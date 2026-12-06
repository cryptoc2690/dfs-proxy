#!/usr/bin/env python3
"""NFL Where The Pile Comes From (12-05): the plain steps as one build, stand-alone.  Standard library only.
Review only: this file reads the five files and writes into --out.  It does not touch the tool.

THE BUILD
  1. THE SOURCE.  The live draw exactly as the tool draws it today (newbuild.generate: the 150's QB quotas over 15 QBs, QB+1 / QB+2 at 35 / 65, a bring-back
     60% of the time, never the QB's own RB, the DST first and never facing the lineup, players by projection squared, $0-400 left), taken AS DRAWN: the keep
     rules (in_ranges: the own-sum window, under-2%, the stack sizes, two opponents at most) are not applied.  The QB+3 draw is added the way the tool adds it
     (its own generator, "<seed>|qb3", lineups with exactly three catchers that the first draw did not make).  Draws are made for seed, seed + 1, seed + 2 ...
     and pooled (each different lineup once) until the list below leaves PILE_TARGET lineups (100,000) or MAX_DRAWS draws are made.
  2. THE LIST, eight steps, unchanged.  A drawn lineup stays only if all eight hold:
       G    its QB's game is one of the slate's first five (games ranked by the five best projections of the two teams added up; five games or fewer: all)
       ST   one of its eight offensive players costs $7,500 or more
       B1   not "exactly one WR/TE of the QB's team and nobody (RB/WR/TE) from the other side"
       R    no RB of the QB's team
       P    two or more could-be-breakers.  A could-be-breaker = an RB/WR/TE of the typed pool who is one of the 40 most used players of Stokastic's lineups
            file (every row of the file counted; DSTs not ranked; ties by name)
       U5   at most three of its nine players are under 5% projected ownership
       S    at most one of the slate's three most owned RB/WR/TE at $7,500 or more (by projected ownership; ties by projection, then name)
       WR1  a could-be-breaker WR or TE from the QB's game (either team)
  3. THE 150 (any contest of more than 20 entries): random, in fixed shares by QB.  The pile after the list is sorted by QB, then by the lineup's nine names;
     with n lineups and m entries, step = n / m, a random start u in [0, step), and the lineups at positions int(u + j x step), j = 0 .. m - 1.
     Each QB gets his share of the pile, to the lineup.  No cap, no quota, no score.
  4. A 20-MAX (any contest of 20 entries or fewer): SEED_WORTH (8,000) lineups of the pile after the list drawn at random, and the highest projected of those.
     NOT the highest projected of the whole pile: that was graded on 12-05 after this build was asked for, and it had no top 50 on any of twelve slates
     (README, "The 20").  --top20 pile gives the whole-pile form for comparison; it is not the build.
  5. TWO CONTESTS OF ONE KIND: separate draws.  The j-th contest of more than 20 entries uses random.Random(f"{seed}|150|{j}"), the k-th of 20 or fewer
     random.Random(f"{seed}|20|{k}") (j, k from 0, in the DraftKings file's order).  Today the tool gives every big contest the same set.
  Nothing else changes: the pool, the scratches, the DraftKings matching, the LineStar game totals and the 41.5 floor on the QB list, the small-slate salary
  band and the seed box are the tool's own.  The tool's select, its 55% cap, its QB+2 and QB+3 quotas and its own-sum window are not used by this build.

THE SWITCH (12-05, the open seat): SECOND_SET, OFF by default (0).  --second-set 20 turns it on for one run.  A lean, not a pass: NFL Open Seat Report.md.
  A NAMED BACK = an RB who is not in the typed pool and not scratched, projected 2+ points and 5%+ owned (SECOND_OWN), and his team's clear lead back: the
  team's highest projected RB, with the team's next RB projecting 60% of him or less (LEAD_GAP), or no other RB of the team projected.  About one a slate;
  on half the slates nobody.  The run always prints them (the "tell me before lock" line), whether the switch is on or off.
  With the switch on, a contest of more than 20 entries gets m - k lineups from the pile exactly as in step 3 (with m - k in place of m) and k from a second,
  small pile: for every seed the pile used, the same two draws with the named backs allowed in (generate's new open_set argument: one named back a lineup
  at most, in any seat the draw can put an RB: a fill seat or the bring-back, never the QB's own team), the same eight-step list, and only the lineups that
  hold a named back.  k = SECOND_SET x m / 150, rounded (20 of 150), and never more than the second pile holds.  The k are drawn at random from the second
  pile sorted by QB then names: random.Random(f"{seed}|150|{j}|second").sample(second pile, k), and they are the last k entries of the contest.
  No named back on the slate: the build is the build above, lineup for lineup.  A 20-max never changes.  The list does not count a named back as a
  could-be-breaker (he is not in the pool); counting him was measured and made no difference.

USAGE
  python3 pile_build.py --proj <Stokastic projections.csv> --lineups <Stokastic lineups file.csv> --dk <DraftKings entries file.csv> --pool <pool.txt>
                        --linestar <linestar.csv> --out <folder> [--seed 0] [--jobs N] [--remove "name, name"] [--second-set 20]
  ... --got <the tool's upload.csv or lineups.csv> [--expected expected/<slate>]     check a build instead of making one (no --out needed)
  Writes into --out: lineups.csv (every entry), upload.csv (the DraftKings upload), counts.json (every count along the way and the pile's fingerprint),
  lineups_150.csv, lineups_150_second.csv, lineups_20.csv, lineups_20_second.csv (the standard sets: 150 and 20 entries, first and second contest of a kind).
  --jobs: the draws are independent, so they run side by side; the result is the same for any --jobs."""
import argparse, collections, csv, hashlib, io, json, os, random, re, sys, time, unicodedata
SALARY_CAP = 50000
# ---- the tool's own settings (newbuild.py), unchanged
FLEX_W = {"RB": 0.34, "WR": 0.25, "TE": 0.41}; STACK_PROBS = {1: 0.35, 2: 0.65}; P_BB = 0.60; ALPHA = 2; NQB_BIG = 15; SMALL_SET = 20; MIN_PROJ = 2.0
LEFT = (0, 400); SMALL_LEFT = (500, 1500); SMALL_SLATE_GAMES = (3, 4); VT = (41.5, float("inf"))
def per_qb(q): return max(1400, 160 * q)
# ---- this build's own numbers
PILE_QUOTA_N = 150          # the draw always uses the 150's QB quotas, whatever the contests are
PILE_TARGET = 100000        # lineups the list must leave
MAX_DRAWS = 150             # stop adding draws here even if the target is not reached (a small slate runs out of different lineups)
GAMES_FIRST = 5; STAR_PRICE = 7500; FILE_TOP = 40; BREAKERS_MIN = 2; LT5_MAX = 3; EXP_TOP = 3; EXP_MAX = 1
SEED_WORTH = 8000           # the 20: the highest projected of this many drawn at random from the pile after the list
# ---- the switch (12-05, the open seat): a second, small set inside a 150.  OFF by default
SECOND_SET = 0              # lineups of a 150 that hold a named back (0 = off: the build above, lineup for lineup).  Measured at 20
SECOND_OWN = 5.0            # a named back is projected this % owned or more
LEAD_GAP = 0.60             # a clear lead back: the next RB of his team projects this share of him or less
STEPS = ("G", "ST", "B1", "R", "P", "U5", "S", "WR1")
STEP_TEXT = {"G": "QB outside the first five games", "ST": "no player at $7,500+", "B1": "one catcher and nobody from the other side", "R": "an RB of the QB's team", "P": "fewer than two could-be-breakers",
             "U5": "four or more under 5% projected", "S": "two or more of the three most owned at $7,500+", "WR1": "no could-be-breaker WR/TE in the QB's game"}
SKILL = ("RB", "WR", "TE"); SEATS = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]
# ================================================================ reading the five files (the tool's own folds)
def key(name):
    """the tool's name fold (dk.normalize_name): accents, punctuation, case, suffixes; a trailing DraftKings id is dropped first"""
    n = unicodedata.normalize("NFKD", name or ""); n = "".join(c for c in n if not unicodedata.combining(c)); n = re.sub(r"\s*\(\d{5,}\)\s*$", "", n.strip().strip('"'))
    n = re.sub(r"[.'\-,]", "", n.lower()); n = re.sub(r"\s+", " ", n).strip(); return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n).strip()
def fnum(x, d=None):
    try: return float(str(x).replace("%", "").replace("$", "").replace(",", ""))
    except (TypeError, ValueError): return d
def _text(path): return open(path, encoding="utf-8-sig", errors="replace").read()
def read_proj(path):
    """Stokastic projections -> ({player key: dict(name, pos, team, opp, sal, proj, pown, total)}, games in the file); a name twice keeps the higher projection"""
    P = {}; games = set()
    for r in csv.DictReader(io.StringIO(_text(path))):
        k = key(r.get("Player", "")); pos = (r.get("Position") or "").strip().upper(); pj = fnum(r.get("Projected FP"), 0.0); t = (r.get("Team") or "").strip(); o = (r.get("Opponent") or "").strip()
        if t and o: games.add(frozenset((t, o)))
        if not k or not pos or (k in P and P[k]["proj"] >= pj): continue
        P[k] = dict(name=(r.get("Player") or "").strip(), pos=("DST" if pos in ("DST", "D", "DEF") else pos), team=t, opp=o, sal=fnum(r.get("Salary"), 0.0), proj=pj, pown=fnum(r.get("Ownership %"), 0.0), total=None)
    return P, len(games)
def add_totals(P, path):
    """LineStar's VegasTotals, the tool's way (newbuild.player_table): the player's own row, else the total most LineStar players of his team carry"""
    own = {}
    for r in csv.DictReader(io.StringIO(_text(path))):
        v = fnum(r.get("VegasTotals"))
        if v: own[key(r.get("Name", ""))] = v
    tt = collections.defaultdict(collections.Counter)
    for k, a in P.items():
        if k in own: tt[a["team"]][own[k]] += 1
    tmap = {t: c.most_common(1)[0][0] for t, c in tt.items()}
    for k, a in P.items(): a["total"] = own.get(k) or tmap.get(a["team"])
    return tmap
def names_of(text):
    """names from a pasted list: one a line or separated by commas, tabs or semicolons -> set of player keys"""
    return {key(x) for x in re.split(r"[\t,;\r\n]", text or "") if len(x.strip()) >= 2 and any(c.isalpha() for c in x) and not (len(x.strip()) <= 3 and x.strip().isupper())}
def read_pool(path):
    """the typed pool: a .txt with one name a line, a .csv with a 'player' column, or a .json list (or the tool's typed.json) -> set of player keys"""
    if path.lower().endswith(".json"):
        d = json.load(open(path))
        if isinstance(d, dict): d = d.get("pool") or d.get("typed") or d.get("players") or [x for v in d.values() if isinstance(v, list) for x in v]
        return {key(x if isinstance(x, str) else str(x.get("name", ""))) for x in d if x}
    t = _text(path)
    if path.lower().endswith(".csv"): return {key(r.get("player") or r.get("Player") or "") for r in csv.DictReader(io.StringIO(t)) if (r.get("player") or r.get("Player") or "").strip()}
    return {key(x) for x in t.splitlines() if x.strip()}
def read_file_lineups(path):
    """Stokastic's lineups file -> [tuple of nine player keys], every row with nine names (a lineup the file lists twice counts twice).
    Read the tool's way (app._file_lineups): the 'Lineups' column, which carries Stokastic's own names as the projections file does; the roster columns
    (DraftKings' names and ids) only when that column is missing.  The two differ for a player the two sites name differently (11-8: Eli / Elijah Mitchell)."""
    rows = list(csv.reader(io.StringIO(_text(path)))); hdr = [h.strip() for h in rows[0]]; idx = [i for i, h in enumerate(hdr) if h.upper() in ("QB", "RB", "WR", "TE", "FLEX", "DST")]; out = []
    li = hdr.index("Lineups") if "Lineups" in hdr else None
    for r in rows[1:]:
        if li is not None and len(r) > li and r[li].strip(): ks = tuple(key(x) for x in r[li].split(",") if x.strip())
        elif li is None and idx and len(r) > max(idx): ks = tuple(key(r[i]) for i in idx if r[i].strip())
        else: continue
        if len(ks) == 9: out.append(ks)
    return out
def read_dk(path):
    """DraftKings entries file -> (contests [(contest name, contest id, [(entry id, fee)])] in file order, {player key: (the 'Name (ID)' cell, id)}, the slate's teams)"""
    by = collections.OrderedDict(); ids = {}; seen = set(); teams = set(); gi = ti = None
    for r in csv.reader(io.StringIO(_text(path))):
        cells = [(c or "").strip() for c in r]
        if len(cells) >= 4 and cells[0].isdigit() and cells[2].isdigit() and cells[0] not in seen: seen.add(cells[0]); by.setdefault((cells[1], cells[2]), []).append((cells[0], cells[3]))
        if gi is None and "Name + ID" in cells and "Game Info" in cells: gi = cells.index("Game Info"); ti = cells.index("TeamAbbrev") if "TeamAbbrev" in cells else None; continue
        if gi is not None and ti is not None and len(cells) > ti and cells[ti]: teams.add(cells[ti].upper())
        for c in cells:
            m = re.match(r"^(.+?)\s+\((\d{5,})\)(?:\s*\(LOCKED\))?$", c)
            if m: ids.setdefault(key(m.group(1)), (f"{m.group(1)} ({m.group(2)})", m.group(2)))
    return [(nm_, cid, es) for (nm_, cid), es in by.items()], ids, teams
# ================================================================ the tool's draw (newbuild.py), with one switch
def eligible(P, pool=None, removed=()):
    """newbuild.eligible: typed names projected 2 or more, plus every DST.  No pool: the whole board."""
    removed = set(removed); return {n for n, a in P.items() if n not in removed and (a["pos"] == "DST" or ((not pool or n in pool) and a["proj"] >= MIN_PROJ))}
def lineup_feats(names, P):
    """newbuild.lineup_feats, the fields this build reads"""
    ps = [P[n] for n in names]; qb = next((n for n in names if P[n]["pos"] == "QB"), None); T = P[qb]["team"] if qb else None; O = P[qb]["opp"] if qb else None; sal = sum(p["sal"] for p in ps)
    return dict(lt5p=sum(1 for p in ps if p["pown"] < 5), sal=sal, left=SALARY_CAP - sal, npc=sum(1 for p in ps if p["team"] == T and p["pos"] in ("WR", "TE")), nbb=sum(1 for p in ps if p["team"] == O and p["pos"] in SKILL),
                qbrb=int(any(p["team"] == T and p["pos"] == "RB" for p in ps)), proj=sum(p["proj"] for p in ps), qb=qb)
def qb_quotas(P, elig, n, nqb, alpha=ALPHA, vt_range=None):
    """newbuild.qb_quotas, unchanged (two QBs on the same projection: the name decides, where the tool leaves it to the order of a set)"""
    ok = lambda q: vt_range is None or P[q]["total"] is None or vt_range[0] <= P[q]["total"] <= vt_range[1]
    qbs = sorted([q for q in elig if P[q]["pos"] == "QB" and ok(q)], key=lambda q: (-P[q]["proj"], q))[:nqb]
    if not qbs: return {}
    w = [P[q]["proj"] ** alpha for q in qbs]; s = sum(w); quota = {q: max(1, round(n * x / s)) for q, x in zip(qbs, w)}
    while sum(quota.values()) > n: quota[max(quota, key=quota.get)] -= 1
    while sum(quota.values()) < n: quota[max(quota, key=quota.get)] += 1
    return {q: v for q, v in quota.items() if v > 0}
def generate(P, elig, quota, rng, R, p_bb=P_BB, stack_probs=None, min_proj=MIN_PROJ, dst_first=None, npc_ok=(1, 2), as_drawn=False, open_set=None):
    """newbuild.generate, the same arguments, in its DST-first, as_drawn=True form only: the same random calls in the same order, and the in_ranges test
    replaced by 'the salary left is inside R["left"]' and, when npc_ok is given, 'the catchers are one of npc_ok'.  The tool keeps its own generate and
    gains the as_drawn argument (README).  -> {sorted name tuple: (projection, QB, catchers)}, tries
    open_set (12-05, the switch): RB/WR/TE outside elig that may be drawn, one a lineup at most.  None or empty: every pool below is the pool it was and
    no random call moves, so the draw is the 12-05 draw lineup for lineup."""
    if not as_drawn or dst_first is False: raise SystemExit("this copy of generate is the as-drawn, DST-first form only: the keep rules live in the tool's own generate")
    stack_probs = stack_probs or STACK_PROBS; W = {n: P[n]["proj"] ** 2 for n in P}; by_pos = collections.defaultdict(list)
    OUTS = frozenset(x for x in (open_set or ()) if x in P and x not in elig and P[x]["pos"] in SKILL and P[x]["proj"] >= min_proj)
    for n in sorted(set(elig) | OUTS):
        if n in P and P[n]["proj"] >= min_proj: by_pos[P[n]["pos"]].append(n)
    minsal = {pos: min(P[n]["sal"] for n in v) for pos, v in by_pos.items()}; sizes = sorted(stack_probs); sw = [stack_probs[s] for s in sizes]; left_lo = R["left"][0]; last_lo = SALARY_CAP - R["left"][1]
    def wsample(pool, k, nout=0):
        out, pool = [], list(pool)
        while pool and len(out) < k:
            pick = rng.choices(pool, [W[n] for n in pool])[0]; out.append(pick); pool.remove(pick)
            if OUTS and pick in OUTS: nout += 1; pool = [n for n in pool if n not in OUTS]            # one outside player a lineup
        return out, nout
    cands, tries = {}, 0
    for qb, q in sorted(quota.items()):
        T, O = P[qb]["team"], P[qb]["opp"]; pcs_pool = [n for n in by_pos["WR"] + by_pos["TE"] if P[n]["team"] == T]; bb_pool = [n for n in by_pos["RB"] + by_pos["WR"] + by_pos["TE"] if P[n]["team"] == O]
        bb_in = [n for n in bb_pool if n not in OUTS] if OUTS else bb_pool
        for _ in range(per_qb(q)):
            tries += 1; s = rng.choices(sizes, sw)[0]; s = min(s, len(pcs_pool))
            picked, nout = wsample(pcs_pool, s); bbp = bb_pool if not nout else bb_in
            if bbp and rng.random() < p_bb: b_, nout = wsample(bbp, 1, nout); picked = picked + b_
            need = {"RB": 2, "WR": 3, "TE": 1}; flex = rng.choices(list(FLEX_W), list(FLEX_W.values()))[0]; need[flex] += 1
            for n in picked: need[P[n]["pos"]] -= 1
            if min(need.values()) < 0: continue
            lineup = [qb] + picked; used = sum(P[n]["sal"] for n in lineup); chosen = set(lineup); slots = [pos for pos, k in need.items() for _ in range(k)]; rng.shuffle(slots); ok = True
            # the DST before the fill: never facing a team already in the lineup, and leaving the minimum salary for every open slot
            floor_rem = sum(minsal.get(p, 2000) for p in slots); off_teams = {P[n]["team"] for n in lineup}
            pool = [n for n in by_pos["DST"] if P[n]["opp"] not in off_teams and P[n]["sal"] <= SALARY_CAP - left_lo - used - floor_rem]
            if not pool: continue
            pick = rng.choices(pool, [W[n] for n in pool])[0]; lineup.append(pick); chosen.add(pick); used += P[pick]["sal"]; dst_opp = P[pick]["opp"]
            for i, pos in enumerate(slots):
                rem = slots[i + 1:]; floor_rem = sum(minsal.get(p, 2000) for p in rem); hi = SALARY_CAP - left_lo - used - floor_rem; lo = (last_lo - used) if not rem else 0
                pool = [n for n in by_pos[pos] if n not in chosen and lo <= P[n]["sal"] <= hi and not (pos == "RB" and P[n]["team"] == T) and P[n]["team"] != dst_opp]
                if OUTS and nout: pool = [n for n in pool if n not in OUTS]
                if not pool: ok = False; break
                pick = rng.choices(pool, [W[n] for n in pool])[0]; lineup.append(pick); chosen.add(pick); used += P[pick]["sal"]
                if OUTS and pick in OUTS: nout = 1
            if not ok: continue
            key_ = tuple(sorted(lineup)); ft = lineup_feats(key_, P)
            if not (R["left"][0] <= ft["left"] <= R["left"][1]) or (npc_ok is not None and ft["npc"] not in npc_ok): continue      # as drawn: in_ranges is NOT applied
            cands[key_] = (ft["proj"], qb, ft["npc"])
    return cands, tries
def draw_as_drawn(P, elig, quota, seed, R, open_set=None):
    """one seed of the live draw, as drawn: the first draw whole, plus the QB+3 draw's lineups with exactly three catchers that the first did not make.
    open_set: the switch's named backs (the second pile's draw); None = the 12-05 draw"""
    a, t1 = generate(P, elig, quota, random.Random(seed), R, as_drawn=True, npc_ok=None, open_set=open_set)
    b, t2 = generate(P, elig, quota, random.Random(f"{seed}|qb3"), R, stack_probs={3: 1.0}, npc_ok=(3,), as_drawn=True, open_set=open_set); n1 = len(a); add = 0
    for k, v in b.items():
        if k not in a: a[k] = v; add += 1
    return a, n1, add, t1 + t2
# ================================================================ the list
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
# ================================================================ the pile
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
# ================================================================ the switch: the named backs and the second pile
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
# ================================================================ the picks
def pick_fixed_shares(order, m, rng):
    """the 150: `order` is the pile sorted by QB, then by the nine names; every (n / m)-th lineup from a random start, so each QB holds his share of the pile"""
    n = len(order)
    if n <= m: return list(order)
    step = n / float(m); u = rng.random() * step; return [order[min(n - 1, int(u + j * step))] for j in range(m)]
def pick_highest(order, score, m, rng, worth=SEED_WORTH):
    """a 20: `worth` lineups of the pile drawn at random, and the m highest projected of those (ties by the nine names)"""
    sub = rng.sample(order, min(worth, len(order))); sub.sort(key=lambda k: (-score[k], k)); return sub[:m]
def sets_for(order, score, contests, seed, top20="seed", order2=(), second=0):
    """-> [(contest name, contest id, kind, which of its kind, [lineups])]: every contest its own draw.  order2, second: the switch (pick_150)"""
    out = []; j = k = 0
    for nm_, cid, es in contests:
        m = len(es)
        if m > SMALL_SET: out.append((nm_, cid, "150", j, pick_150(order, order2, m, f"{seed}|150|{j}", second))); j += 1
        else:
            if top20 == "pile": ch = sorted(order, key=lambda x: (-score[x], x))[k * m:(k + 1) * m]
            else: ch = pick_highest(order, score, m, random.Random(f"{seed}|20|{k}"))
            out.append((nm_, cid, "20", k, ch)); k += 1
    return out
def seats(lineup, P):
    """the nine players in DraftKings seat order: QB, RB, RB, WR, WR, WR, TE, FLEX, DST (inside a position: dearest first, then by name; the extra one is the flex)"""
    by = collections.defaultdict(list)
    for x in sorted(lineup, key=lambda x: (-P[x]["sal"], x)): by[P[x]["pos"]].append(x)
    flex = by["RB"][2:] + by["WR"][3:] + by["TE"][1:]; return by["QB"][:1] + by["RB"][:2] + by["WR"][:3] + by["TE"][:1] + flex[:1] + by["DST"][:1]
# ================================================================ checking a lineups file
def read_sets(path, ids=None):
    """-> [(contest id, contest name, [tuple of nine keys, sorted], in pick order)] from a lineups.csv of this folder or a DraftKings upload file (names, 'Name (id)' or bare ids)"""
    rows = list(csv.reader(io.StringIO(_text(path)))); hdr = [h.strip() for h in rows[0]]; out = collections.OrderedDict(); byid = {v[1]: k for k, v in (ids or {}).items()}
    if "contest_id" in hdr: ci, ni, first = hdr.index("contest_id"), hdr.index("contest"), hdr.index("QB")
    elif "Contest ID" in hdr: ci, ni, first = hdr.index("Contest ID"), hdr.index("Contest Name"), hdr.index("QB")
    elif "QB" in hdr: ci, ni, first = None, None, hdr.index("QB")
    else: raise SystemExit("not a lineups.csv or a DraftKings upload: " + path)
    for r in rows[1:]:
        if len(r) < first + 9: continue
        cells = [c.strip() for c in r[first:first + 9]]
        if not all(cells): continue
        ks = tuple(sorted(byid.get(c, c) if c.isdigit() else key(c) for c in cells)); cid = r[ci].strip() if ci is not None else "set"
        out.setdefault(cid, (r[ni].strip() if ni is not None else os.path.basename(path), []))[1].append(ks)
    return [(cid, nm_, v) for cid, (nm_, v) in out.items()]
def legal(lineup, P):
    """what is wrong with a lineup as a DraftKings roster -> list of words"""
    miss = [x for x in lineup if x not in P]
    if miss: return ["unknown player: " + ", ".join(sorted(miss))]
    c = collections.Counter(P[x]["pos"] for x in lineup); out = []
    if len(set(lineup)) != 9: out.append("not nine different players")
    if not (c["QB"] == 1 and c["DST"] == 1 and c["RB"] >= 2 and c["WR"] >= 3 and c["TE"] >= 1 and c["RB"] + c["WR"] + c["TE"] == 7): out.append("not a legal roster (" + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + ")")
    if sum(P[x]["sal"] for x in lineup) > SALARY_CAP: out.append("over the salary cap")
    return out
def check(got, P, L, ids, expected=None, say=print, named=(), second=0, elig=None):
    """every lineup of a build against the roster rules and the eight steps (a break is a failure); with an expected folder, the sets pick for pick.
    With the switch on (second > 0): a player outside the pool must be a named back, one a lineup at most, never in a 20, and a set holds at most its k"""
    named = set(named)
    S = read_sets(got, ids); bad = 0; exp = {}; nm = lambda x: P[x]["name"] if x in P else x
    if expected and os.path.exists(os.path.join(expected, "lineups.csv")): exp = {cid: v for cid, _n, v in read_sets(os.path.join(expected, "lineups.csv"))}
    seen_kind = collections.Counter()
    for cid, cn, ls in S:
        n = len(ls); kind = "150" if n > SMALL_SET else "20"; nb = 0; cnt = collections.Counter(); qc = collections.Counter(); say(f"\n  {cn} ({cid}): {n} lineups, {len(set(ls))} different")
        for i, lu in enumerate(ls, 1):
            b = legal(lu, P)
            if not b:
                s = list_break(lu, P, L); qc[next(x for x in lu if P[x]["pos"] == "QB")] += 1
                if s: b = [f"step {s}: {STEP_TEXT[s]}"]
                elif second > 0 and elig is not None:
                    o_ = [x for x in lu if x not in elig]
                    if any(x not in named for x in o_): b = ["outside the pool: " + ", ".join(nm(x) for x in o_ if x not in named)]
                    elif len(o_) > 1: b = ["two named backs: " + ", ".join(nm(x) for x in o_)]
                    elif o_ and kind == "20": b = ["a named back in a 20: " + nm(o_[0])]
            if b:
                nb += 1; cnt[b[0].split(":")[0]] += 1
                if nb <= 10: say(f"    BREAKS pick {i}: " + "; ".join(b) + "   [" + ", ".join(nm(x) for x in lu) + "]")
        if len(set(ls)) != n: nb += 1; say(f"    {n - len(set(ls))} lineup(s) are in the set twice")
        say(f"    roster and the eight steps: {nb} problem(s)" + (": " + ", ".join(f"{k_} x{v}" for k_, v in sorted(cnt.items())) if cnt else "  OK")); bad += nb
        say("    QBs: " + ", ".join(f"{nm(q)} {v}" for q, v in sorted(qc.items(), key=lambda t: (-t[1], t[0]))))
        if second > 0:
            hc = collections.Counter(x for lu in ls for x in lu if x in named); nh = sum(1 for lu in ls if any(x in named for x in lu)); kmax = int(round(second * n / 150.0)) if kind == "150" else 0
            say(f"    lineups holding a named back: {nh} (the switch gives at most {kmax})" + (": " + ", ".join(f"{nm(x)} {v}" for x, v in sorted(hc.items(), key=lambda t: (-t[1], t[0]))) if hc else ""))
            if nh > kmax: bad += 1; say(f"    MORE than the switch gives: {nh} against {kmax}")
        if expected:
            alts = []
            if cid in exp: alts.append(("lineups.csv, the same contest", exp[cid]))
            for f in ([f"lineups_{kind}.csv", f"lineups_{kind}_second.csv"] if seen_kind[kind] == 0 else [f"lineups_{kind}_second.csv", f"lineups_{kind}.csv"]):
                fp = os.path.join(expected, f)
                if os.path.exists(fp): alts.append((f, [lu for _c, _n, v in read_sets(fp) for lu in v]))
            done = False
            for lab, el_ in alts:
                if el_ == ls: say(f"    SAME as {lab}: {n} lineups, pick for pick  OK"); done = True; break
                if sorted(el_) == sorted(ls): say(f"    the same {n} lineups as {lab}, in a different order  OK"); done = True; break
            if not done:
                bad += 1
                if alts:
                    lab, el_ = alts[0]; es, gs = set(el_), set(ls); say(f"    DIFFERENT from {lab}: expected {len(el_)}, got {n}; {len(es & gs)} in both, {len(es - gs)} expected and missing, {len(gs - es)} not expected")
                    for lu in sorted(gs - es)[:3]: say("      not expected: " + ", ".join(nm(x) for x in lu))
                    for lu in sorted(es - gs)[:3]: say("      missing:      " + ", ".join(nm(x) for x in lu))
                else: say("    no expected set to compare with")
        seen_kind[kind] += 1
    say("\n" + ("ALL CHECKS PASS." if not bad else f"{bad} CHECK(S) FAILED (see above)."))
    return bad
# ================================================================ the run
def prepare(a, say=print):
    """the five files -> the player table as the tool builds it, the eligible names, the QB quotas, the ranges, the list's lists, the contests"""
    P, ngames_file = read_proj(a.proj); contests, ids, teams = (read_dk(a.dk) if a.dk else ([], {}, set())); notes = []
    if ids:
        drop = [k for k in P if k not in ids or (teams and P[k]["team"].upper() not in teams)]; live = [P[k]["name"] for k in drop if P[k]["proj"] >= MIN_PROJ]
        for k in drop: del P[k]
        if live: notes.append(f"{len(live)} projected player(s) are not in the DraftKings file and cannot be used: " + ", ".join(live[:10]))
    else: notes.append("no DraftKings player list: every player of the projections file is used and no upload file is written")
    if a.linestar: add_totals(P, a.linestar)
    else: notes.append("no LineStar file: the 41.5 game-total floor on the QB list is not applied")
    pool = read_pool(a.pool) if a.pool else None
    if not pool: notes.append("NO POOL: the whole board is eligible and every one of the file's 40 counts as a could-be-breaker. The build was measured with the typed pool.")
    else:
        miss = sorted(x for x in pool if x not in P)
        if miss: notes.append(f"{len(miss)} pool name(s) match no player: " + ", ".join(miss[:12]))
    removed = names_of(a.remove) if a.remove else set()
    if a.remove and os.path.exists(a.remove): removed = names_of(_text(a.remove))
    small = ngames_file in SMALL_SLATE_GAMES; R = dict(left=SMALL_LEFT if small else LEFT)
    if small: notes.append(f"SMALL SLATE ({ngames_file} games): the draw leaves ${SMALL_LEFT[0]:,}-{SMALL_LEFT[1]:,} as the tool does today. This build was measured on main slates only.")
    if ngames_file == 2: notes.append("2-game slate: the draw's rules cannot fill a set on four teams")
    elig = eligible(P, pool, removed); quota = qb_quotas(P, elig, PILE_QUOTA_N, NQB_BIG, ALPHA, VT); F = read_file_lineups(a.lineups) if a.lineups else []
    if not F: raise SystemExit("no Stokastic lineups file: the list needs it (the file's 40 most used players)")
    if sum(1 for ks in F if all(x in P for x in ks)) < 0.5 * len(F): notes.append("the Stokastic lineups file does not look like this slate (under half its lineups use players of the projections)")
    L = list_setup(P, pool, F)
    for t in notes: say("  NOTE: " + t)
    return dict(P=P, ids=ids, contests=contests, pool=pool, removed=removed, small=small, ngames_file=ngames_file, R=R, elig=elig, quota=quota, F=F, L=L, notes=notes)
def main(argv=None):
    ap = argparse.ArgumentParser(description="the 12-05 plain steps as one build: the live draw as drawn, the eight-step list, a random 150 in fixed shares by QB, a 20 by projection from 8,000")
    for x in ("--proj", "--lineups", "--dk", "--pool", "--linestar", "--out", "--got", "--expected", "--remove"): ap.add_argument(x, required=(x == "--proj"))
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--jobs", type=int, default=max(1, min(8, (os.cpu_count() or 2) - 1))); ap.add_argument("--target", type=int, default=PILE_TARGET); ap.add_argument("--max-draws", type=int, default=MAX_DRAWS)
    ap.add_argument("--second-set", type=int, default=SECOND_SET, help="the switch: lineups of a 150 that hold a named back (0 = off, the 12-05 build; measured at 20)")
    ap.add_argument("--top20", default="seed", choices=("seed", "pile"), help="seed (the build): the highest projected of 8,000 drawn at random; pile: of the whole pile (graded on 12-05: not the build)")
    ap.add_argument("--pile-out", action="store_true", help="also write the whole pile after the list (pile.csv, large)")
    a = ap.parse_args(argv); t0 = time.time(); say = print; D = prepare(a, say); P, L, quota = D["P"], D["L"], D["quota"]; nm = lambda x: P[x]["name"] if x in P else x
    say(f"{L['ngames']} games, by the five best projections added up: " + ", ".join(f"{r}. {g[0]}/{g[1]} {v:.1f}" for g, v, r in L["G"]))
    say("QB quotas of the draw (the 150's, 15 QBs): " + ", ".join(f"{nm(q)} {v}" for q, v in sorted(quota.items(), key=lambda t: (-t[1], t[0]))))
    off = [q for q in quota if not (L["ngames"] <= GAMES_FIRST or L["qgame"].get(q, 99) <= GAMES_FIRST)]
    say(f"  QBs the list's first step takes out ({len(off)}): " + (", ".join(nm(q) for q in sorted(off)) or "none"))
    say(f"could-be-breakers ({len(L['A'])}): " + ", ".join(nm(x) for x in sorted(L["A"], key=lambda x: (L["rank"][x], x))))
    say("the three most owned RB/WR/TE at $7,500+: " + ", ".join(f"{nm(x)} {P[x]['pown']:.1f}%" for x in L["exp_order"]))
    named = named_backs(P, D["pool"], D["removed"]); second = max(0, a.second_set)
    say(f"clear lead backs projected {SECOND_OWN:g}%+ who are not in the pool ({len(named)}): " + (", ".join(f"{nm(x)} ({P[x]['team']}, ${int(P[x]['sal']):,}, {P[x]['proj']:.1f} pts, {P[x]['pown']:.1f}%)" for x in named) or "none")
        + (f"   [the switch is ON: {second} of a 150]" if second else "   [the switch is off]"))
    if a.got:
        bad = check(a.got, P, L, D["ids"], a.expected, say, named=named, second=second, elig=D["elig"]); return 1 if bad else 0
    if not a.out: raise SystemExit("--out <folder> is needed to build (or --got <file> to check one)")
    if not quota: raise SystemExit("no QB is eligible: check the pool has QBs and their game totals are 41.5 or more")
    say(f"drawing (seed {a.seed}, {a.jobs} at a time) until the list leaves {a.target:,} ...")
    order, pile, draws = build_pile(P, D["elig"], quota, D["R"], L, a.seed, a.target, a.max_draws, a.jobs, say); t_pile = time.time() - t0; n = len(order)
    if n < a.target: say(f"  WATCH: {len(draws)} draws left only {n:,} lineups, under the {a.target:,} asked for")
    order2, draws2 = build_second(P, D["elig"], quota, D["R"], L, named, [d["seed"] for d in draws], a.jobs) if (second and named) else ([], [])
    if second: say(f"  the second pile: {len(order2):,} lineups hold a named back after the list" + ("" if named else " (nobody is named: the build is the 12-05 build)"))
    for k in order2: pile[k] = next(x for x in k if P[x]["pos"] == "QB")
    score = {k: sum(P[x]["proj"] for x in k) for k in list(order) + list(order2)}; contests = D["contests"]; S = sets_for(order, score, contests, a.seed, a.top20, order2, second)
    std = sets_for(order, score, [("standard 150", "150a", [None] * 150), ("standard 150, second contest", "150b", [None] * 150), ("standard 20", "20a", [None] * 20), ("standard 20, second contest", "20b", [None] * 20)], a.seed, a.top20, order2, second)
    os.makedirs(a.out, exist_ok=True); w = lambda name: csv.writer(open(os.path.join(a.out, name), "w", newline="", encoding="utf-8")); ids = D["ids"]
    Lw = w("lineups.csv"); Lw.writerow(["contest", "contest_id", "pick", "entry_id"] + SEATS + ["salary", "projection"]); U = w("upload.csv"); U.writerow(["Entry ID", "Contest Name", "Contest ID", "Entry Fee"] + SEATS); noid = set()
    for (cn, cid, kind, which, ch), (_n, _c, es) in zip(S, contests):
        for i, (lu, (eid, fee)) in enumerate(zip(ch, es), 1):
            s = seats(lu, P); noid |= {x for x in s if x not in ids}; Lw.writerow([cn, cid, i, eid] + [nm(x) for x in s] + [int(sum(P[x]["sal"] for x in lu)), f"{score[lu]:.2f}"]); U.writerow([eid, cn, cid, fee] + [(ids[x][0] if x in ids else nm(x)) for x in s])
    for (cn, cid, kind, which, ch), f in zip(std, ("lineups_150.csv", "lineups_150_second.csv", "lineups_20.csv", "lineups_20_second.csv")):
        o = w(f); o.writerow(["pick"] + SEATS + ["salary", "projection"])
        for i, lu in enumerate(ch, 1): o.writerow([i] + [nm(x) for x in seats(lu, P)] + [int(sum(P[x]["sal"] for x in lu)), f"{score[lu]:.2f}"])
    if a.pile_out:
        o = w("pile.csv"); o.writerow(["place"] + SEATS + ["salary", "projection"])
        for i, lu in enumerate(order, 1): o.writerow([i] + [nm(x) for x in seats(lu, P)] + [int(sum(P[x]["sal"] for x in lu)), f"{score[lu]:.2f}"])
        if order2:
            o = w("second_pile.csv"); o.writerow(["place"] + SEATS + ["salary", "projection"])
            for i, lu in enumerate(order2, 1): o.writerow([i] + [nm(x) for x in seats(lu, P)] + [int(sum(P[x]["sal"] for x in lu)), f"{score[lu]:.2f}"])
    qshare = collections.Counter(pile[k] for k in order); thrown = collections.Counter(); drawn = sum(d["drawn"] + d["added_by_the_qb3_draw"] for d in draws)
    for d in draws: thrown.update(d["thrown"])
    def desc(ch):
        c = collections.Counter(x for lu in ch for x in lu); qc = collections.Counter(pile[lu] for lu in ch); top = max(((v, x) for x, v in c.items() if P[x]["pos"] != "QB"), default=(0, ""))
        d_ = dict(lineups=len(ch), different=len(set(ch)), qbs={nm(q): v for q, v in sorted(qc.items(), key=lambda t: (-t[1], t[0]))}, players=len(c), most_used=f"{nm(top[1])} {top[0]}", projection_mean=round(sum(score[lu] for lu in ch) / max(1, len(ch)), 2), fingerprint=fingerprint(ch))
        if second: d_["holding_a_named_back"] = {nm(x): c[x] for x in named if c[x]}
        return d_
    J = dict(build="pile-2026-12-05" + (f"+second{second}" if second else ""), second_set=second, named_backs=[nm(x) for x in named], second_pile=len(order2), second_pile_fingerprint=fingerprint(order2) if order2 else None, second_draws=draws2, seed=a.seed, top20=a.top20, games=[dict(game=list(g), top5=v, rank=r) for g, v, r in L["G"]], games_in_the_projections=D["ngames_file"], small_slate=D["small"], salary_left=list(D["R"]["left"]), players=len(P), pool_typed=len(D["pool"] or ()), eligible=len(D["elig"]),
             removed=sorted(D["removed"]), file_lineups=len(D["F"]), quota={nm(q): v for q, v in sorted(quota.items(), key=lambda t: (-t[1], t[0]))}, qbs_out_of_the_first_five=[nm(q) for q in sorted(off)], could_be_breakers=[nm(x) for x in sorted(L["A"], key=lambda x: (L["rank"][x], x))],
             three_most_owned_at_7500=[nm(x) for x in L["exp_order"]], draws=len(draws), draws_detail=draws, drawn_in_all=drawn, thrown_by_step={s: thrown.get(s, 0) for s in STEPS}, pile=n, pile_target=a.target, pile_fingerprint=fingerprint(order),
             pile_first_three=[[nm(x) for x in seats(k, P)] for k in order[:3]], pile_qb_share={nm(q): round(v / float(n), 4) for q, v in sorted(qshare.items(), key=lambda t: (-t[1], t[0]))} if n else {},
             contests=[dict(name=cn, id=cid, kind=kind, which_of_its_kind=which, seed=f"{a.seed}|{kind}|{which}", **desc(ch)) for cn, cid, kind, which, ch in S], standard_sets={f: desc(ch) for (cn, cid, kind, which, ch), f in zip(std, ("lineups_150.csv", "lineups_150_second.csv", "lineups_20.csv", "lineups_20_second.csv"))},
             players_with_no_dk_id=sorted(nm(x) for x in noid), notes=D["notes"], seconds_for_the_pile=round(t_pile, 1), seconds_in_all=round(time.time() - t0, 1), jobs=a.jobs)
    json.dump(J, open(os.path.join(a.out, "counts.json"), "w"), indent=1)
    judged = max(1, sum(d['kept_by_the_list'] + sum(d['thrown'].values()) for d in draws)); kept_all = sum(d['kept_by_the_list'] for d in draws)
    say(f"{len(draws)} draws, {drawn:,} lineups drawn, the list keeps {100.0 * kept_all / judged:.0f}% of a draw -> {n:,} different lineups left -> " + (", ".join(f"{cn} {len(ch)}" for cn, cid, kind, which, ch in S) or "no contests in the DraftKings file: the standard sets only") + f" | {time.time() - t0:.0f}s ({t_pile:.0f}s for the pile, {a.jobs} at a time)")
    return 0
if __name__ == "__main__": sys.exit(main())
