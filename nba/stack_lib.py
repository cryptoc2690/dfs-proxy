"""The stack, from a night's files, fifth handover folder (NBA Check Our Work Report 12-04): the fourth handover's file with ONE change to the code
and one setting written the way the tool already runs it.

  CHANGE (switch 7, sw_names, ON).  The lineup file was read by its seat cells, which are DraftKings' spelling.  A player the projections file spells another
  way (Cam Thomas / Cameron Thomas on Dec 3: 395 lineups) was not found and every lineup holding him was dropped.  Now the name is matched (match_names): by
  the file's own 'Lineups' column, which writes the same eight players in Stokastic's spelling, and failing that by the last name, the start of the first name
  and the price.  The DraftKings id, tip and seats, and the box-score record, are found the same way (dk_key, Night.rec).  With sw_names False the file makes
  the fourth handover's lineups.
  SETTING.  star_proj = 1.25 (the fourth handover's file said 1.5; the tool has run 1.25 since Dec 3).
  NEW, EMPTY.  small = {}: settings for a small slate only (small_games or fewer games).  Handed over empty: no version won on the 13 small nights.

It is the second handover's file with seven switches (RULES, 'sw_...').  Each is turned off by itself (True / False).  Six are ON (1, 2, 3, 4, 6, 7); one is OFF (5).

  1. sw_floor        ON.   the list drops a file player projected under 0.75% (was 0.5%) who is placed beyond 70 on the most-used list.
  2. sw_last_man     ON.   on a team with 3 or more regulars out, the player priced $5,500 or less and projected 60% owned or more is in every lineup.
                     Needs one input the files do not hold: how many regulars each team has out tonight (Night(..., regulars_out={team: count})).
  3. sw_threes       ON.   on a chop night the pile keeps only lineups with threes_max (5) or fewer sets of three players that no file lineup puts
                     together (threes_max = 0 is the strict cut: every three already together in some lineup of the file).
  4. sw_none_beyond  ON.   no player beyond the 40 most-used in the file's lineup (the second handover allows one).  It is read BEFORE the chop: the chop can
                     still bring in a player beyond the 40 (recheck_beyond = True would test it again after the chop; off, see the report).
  5. sw_top_half     OFF.  the pile keeps its top half by summed projection.
  6. sw_star_core    ON.   when one of the file's two core players is projected 1.25 times his season average or more (a role player stepping up), every
                     lineup must hold the OTHER core player; the stepped-up one no longer counts as the core by himself.  Needs each file player's
                     games and season average from the box scores (Night(..., record={player: (games, average, points a minute)})).
  7. sw_names        ON.   the name match, above.
The chop decision (chop tonight, or leave the file's lineups alone) is read the second handover's way whatever the switches say: see Night.chop_off.
Switches 3, 4 and 5 make the pile smaller.  One that would leave fewer than min_pile (150) lineups is not applied that night (Night.not_applied says so).

Everything the method does is in this one file and reads nothing else.  The logic of `passes`, `chop4`, `spread` and `outs_pass` is the logic that made
the report's numbers (Prototype/fill3/f2_build.py Night.valid and Night.chop, Prototype/truth/p5_stack.py spread, Prototype/truth/p4_swap.py _outs_at);
Prototype/truth/h_same.py proves that with the settings REPORT this file makes the report's pile lineup for lineup on all 40 nights.

  night = Night(projections_csv, lineups_csv)          the list, the most-used places, the core, the file's lineups, the passing lineups
  pile  = night.pile()                                 chop 4 on every passing lineup, same lineups kept once, in file order
  spread(night, pile, rng, 150)                        the 150, picked far apart
  draw(pile, rng, 20)                                  a 20, no spread
  outs_pass(night, lineup, new_projection, out, s)     after lock: ruled-out players replaced, nothing else moved
A lineup is a tuple of player numbers (indexes into night.keys); night.names(lineup) gives the names."""
import csv, re, os, sys, random, unicodedata, itertools, collections, functools
SEATS = ['PG', 'SG', 'SF', 'PF', 'C', 'G', 'F', 'UTIL']; PB = {'PG': 1, 'SG': 2, 'SF': 4, 'PF': 8, 'C': 16}; SLOTS = [1, 2, 4, 8, 16, 3, 12, 31]
ALIAS = {'alex sarr': 'alexandre sarr', 'gg jackson': 'gregory jackson', 'nic claxton': 'nicolas claxton'}
# The method as handed over.  Every number of the method is here.
RULES = dict(own_floor=0.5,      # the list: a file player projected UNDER this ...
             list_depth=70,      # ... AND placed BEYOND this on the most-used list is dropped
             under=5.0,          # "under 5% owned" = projected ownership strictly under this
             max_under=2,        # no more than this many of them
             max_left=300,       # salary left: this or less (so $49,700 to $50,000 used)
             cap=50000,
             depth=40,           # "beyond the 40 most-used" = place over this
             max_beyond=1,       # no more than this many of them (None = the condition is off)
             star=9000,          # a "$9,000 player" = price at or over this
             max_star=None,      # no more than this many of them (None = the condition is off; chop 4 then allows as many as the lineup had, or one)
             top8=False,         # old condition 4 (one of the 8 most-used): dropped
             top20=False,        # old condition 5 (two of the 20 most-used): dropped
             recheck_beyond=False,  # the 40 rule is tested on the file's lineup, before the chop, and not again after it (as counted in the report)
             pool=False,         # the sharp's sheet is not read
             # ---- the chop and the pile (added Dec 2 for First Place Back).  FIRST below = chop 4 as first handed over.
             piles=('chop',),    # what goes in the pile, in this order: 'file' = the passing lineups as the file has them; 'one' = one seat changed; 'chop' = two seats changed
             chop_within=8,      # a replacement must project no more than this many points under the player he replaces (None = no limit; the first handover had None)
             chop_protect=None,  # players the chop never takes out: None | 'core' (both core players) | 'own50' (anyone 50% owned or more) | 'night50' (the night's most-removed player, if he is 50% owned or more)
             skip_night50=True,  # True = no chop at all on a night whose most-removed player is 50% owned or more (the first handover had False)
             high_own=50.0,      # the "50% owned" of the two settings above
             pick='spread',      # the 150: 'spread' | 'random' | 'twin' (the spread, with a lineup and its chopped copy treated as the same lineup)
             # ---- the third handover's switches (Dec 3, Beyond The File).  Each is True / False by itself; all False = the second handover.
             sw_floor=True,      # 1. ON.  the list floor is floor_on in place of own_floor
             floor_on=0.75,
             sw_last_man=True,   # 2. ON.  the last man is in every lineup (nothing happens on a night when nobody meets the three numbers below)
             last_out=3,         #    his team has this many regulars out, or more
             last_price=5500,    #    he is priced this or less
             last_own=60.0,      #    he is projected this % owned or more (50 gives the same counts on the 41 nights; 40 is worse)
             sw_threes=True,     # 3. ON.  the threes cut on a chop night
             threes_max=5,       #    a lineup may hold this many threes the file never puts together (5 = the mild cut, handed over; 0 = every three already together, the strict cut; 10 does nothing)
             sw_none_beyond=True,   # 4. ON (as the tool runs it).  max_beyond becomes 0
             sw_top_half=False,  # 5. OFF.  the pile's top half by summed projection
             top_half_keep=0.5,
             min_pile=150,       # switches 3, 4 and 5: one that would leave the pile with fewer lineups than this is not applied that night
             sw_star_core=True,  # 6. ON.  the star-alone core: when one of the two core players reads "boosted", the core is the other one alone (needs the player record; without it nothing happens)
             star_line='proj',   #    'proj' = boosted is a projection of star_proj times his season average or more; 'rate' = under star_rate points a minute this season
             star_proj=1.25,     #    1.25 is how the tool runs it since Dec 3 (the fourth handover's file had 1.5; 1.5 is behind at every line on the 42 nights)
             star_rate=0.9,      #    the other line, its neighbour in the report (9 nights at 0.9, 24 at 1.0)
             star_games=3,       #    a player with fewer games this season than this has no record and never reads boosted
             # ---- the fifth handover (Dec 4, Check Our Work)
             sw_names=True,      # 7. ON.  the name match: a lineup-file name the projections file spells another way is matched (match_names); the DraftKings id, tip and seats are found the same way
             # ---- small slates.  Handed over EMPTY: a small slate runs like every other night (no version won on the 13 small nights).
             small_games=4,      #    a small slate = this many games or fewer (read from the projections file: its teams with a priced player, halved)
             small={})           #    settings that replace the ones above on a small slate only, for example dict(depth=30).  Empty = no difference
SWITCHES = ('sw_floor', 'sw_last_man', 'sw_threes', 'sw_none_beyond', 'sw_top_half', 'sw_star_core', 'sw_names')
SECOND = dict(RULES, **{k: False for k in SWITCHES})            # the second handover (NBA First Place Back Report 12-02): every switch off
# What the Ground Truths stack ran with (kept so the report's lineups can be made again and compared).
FIRST = dict(SECOND, chop_within=None, skip_night50=False)     # the first handover (NBA Stack Handover Report 12-02)
REPORT = dict(FIRST, top8=True, top20=True, pool=True)
def key(name):
    """a player's name as matched between files: lower case, accents dropped, full stops, apostrophes and hyphens dropped, spaces squeezed"""
    s = unicodedata.normalize('NFKD', name or '').encode('ascii', 'ignore').decode().lower(); s = re.sub(r"[.'’-]", '', s); return re.sub(r'\s+', ' ', s).strip()
def num(x):
    try: return float(str(x).replace('%', '').replace('$', '').replace(',', '').strip())
    except Exception: return 0.0
def rd(p): return open(p, encoding='utf-8-sig', errors='replace', newline='')
def read_proj(path):
    """the Stokastic projections file -> {key: name, team, opp, sal, pos (seat bits), proj, own}.  Columns read: Player, Team, Opponent, Salary, Position,
    Projection (or 'Projected FP'), Ownership %."""
    P = {}
    for r in csv.DictReader(rd(path)):
        nm = (r.get('Player') or '').strip()
        if not nm: continue
        pos = sum(PB.get(x.strip(), 0) for x in (r.get('Position') or '').replace(',', '/').split('/'))
        P[key(nm)] = dict(name=nm, team=(r.get('Team') or '').strip(), opp=(r.get('Opponent') or '').strip(), sal=num(r.get('Salary')), pos=pos, proj=num(r.get('Projection') if 'Projection' in r else r.get('Projected FP')), own=num(r.get('Ownership %')))
    return P
def read_rows(path):
    """Stokastic's lineup file -> every row as (8 names as the seat cells write them, the Salary the row gives (0 if none), the same 8 players as the
    row's own 'Lineups' column writes them, or None if the file has no such column).  The seat cells (PG SG SF PF C G F UTIL) are DraftKings' spelling with a
    trailing '(id)', dropped here; the 'Lineups' column is Stokastic's own spelling, the projections file's, in the same order.  A row with an empty cell
    or a player twice is skipped."""
    L = []
    for r in csv.DictReader(rd(path)):
        names = [re.sub(r'\s*\(\d+\)\s*$', '', (r.get(s) or '')).strip() for s in SEATS]
        if not (all(names) and len(set(names)) == 8): continue
        own = [x.strip() for x in (r.get('Lineups') or '').split(',')]; L.append((names, int(round(num(r.get('Salary')))), own if (len(own) == 8 and all(own)) else None))
    return L
def read_lineups(path): return [row[0] for row in read_rows(path)]
SUFFIX = ('jr', 'sr', 'ii', 'iii', 'iv')
def first_last(k):
    """a name's key -> (first name, last name), a trailing jr / sr / ii / iii / iv dropped"""
    w = k.split()
    while len(w) > 2 and w[-1] in SUFFIX: w.pop()
    return (w[0], w[-1]) if len(w) >= 2 else (k, '')
def known(k, P):
    """a name's key -> the key P holds the player under: as written, then the three known other spellings (ALIAS, either way round); None if neither"""
    if k in P: return k
    a = ALIAS.get(k, k)
    if a in P: return a
    for x, y in ALIAS.items():
        if y == k and x in P: return x
    return None
def match_names(P, rows):
    """The name match (switch sw_names).  -> ({lineup-file key: projections key}, {lineup-file key it could not match: why}, {lineup-file key: how it was matched}).
    A seat-cell name that the projections file does not hold as written, and that the three known spellings do not cover, is matched:
      A. BY THE SEAT (exact, nothing guessed).  The lineup file writes every lineup twice: the seat cells in DraftKings' spelling and the 'Lineups' column in
         Stokastic's own spelling, same order.  The name in the same place of the 'Lineups' column is the player, when the projections file holds that name
         and it is the same player in every row that holds the cell name.
      B. BY THE NAME AND THE PRICE (only when A finds nothing: a file with no 'Lineups' column).  The ONE projections player
         1. with the same last name (a trailing jr, sr, ii, iii, iv dropped) whose first name starts the same way: one first name begins the other
            (cam / cameron, nic / nicolas, alex / alexandre); if there is none, the same last name and first letter (gg / gregory); if there is none and the
            row salaries can be tested, the same last name whatever the first name (a nickname);
         2. that the lineup file does not already name (as written or by a known spelling);
         3. who has a price and a seat, and whose price makes the row's own Salary come out right in EVERY row that holds the name and gives a Salary
            (rows where another name is also not found are left out of this test).
    No such player, or two of them, or two file names landing on one player: no match; those rows are dropped as before and counts.json names them."""
    written = collections.Counter(key(n) for row in rows for n in row[0]); taken = {known(k, P) for k in written} - {None}; miss = [k for k in written if known(k, P) is None]; out = {}; why = {}; how = {}
    for k in sorted(miss):
        seat = collections.Counter()
        for names, sal, own in rows:
            if own is None: continue
            for n, o in zip(names, own):
                if key(n) == k: seat[known(key(o), P)] += 1
        if len(seat) == 1 and None not in seat and next(iter(seat)) not in taken: out[k] = next(iter(seat)); how[k] = "the seat (the file's own 'Lineups' column)"; continue
        f, l = first_last(k); cands = [c for c, p in P.items() if c not in taken and p['sal'] > 0 and p['pos'] and first_last(c)[1] == l and l]
        tested = any(sal > 0 and [key(n) for n in names].count(k) == 1 and all(known(key(n), P) for n in names if key(n) != k) for names, sal, own in rows)
        a = [c for c in cands if first_last(c)[0].startswith(f) or f.startswith(first_last(c)[0])] or [c for c in cands if first_last(c)[0][:1] == f[:1]] or (cands if tested else [])
        if not a: why[k] = 'no projections player with that last name and a first name that starts the same way'; continue
        ok = []
        for c in a:
            good = True
            for names, sal, own in rows:
                ks = [key(n) for n in names]
                if sal <= 0 or ks.count(k) != 1: continue
                oth = [known(x, P) for x in ks if x != k]
                if not all(oth): continue
                if int(round(sum(P[x]['sal'] for x in oth) + P[c]['sal'])) != sal: good = False; break
            if good: ok.append(c)
        if len(ok) == 1: out[k] = ok[0]; how[k] = 'the name and the price'
        else: why[k] = ('more than one player fits: ' + ', '.join(P[c]['name'] for c in ok)) if ok else ('the price does not fit the row salaries: ' + ', '.join(P[c]['name'] for c in a))
    dup = [c for c, n in collections.Counter(out.values()).items() if n > 1]
    for k in [k for k, c in out.items() if c in dup]: why[k] = 'two file names land on ' + P[out[k]]['name']; del out[k]; how.pop(k, None)
    return out, why, how
def dk_key(night, k, table):
    """the key a DraftKings table (ids, tips, seats) holds a projections player under: his projections name; with sw_names on, else the lineup file's own
    spelling of him (the lineup file writes DraftKings' names), else a known other spelling.  None if the table does not hold him."""
    if k in table or not night.R0.get('sw_names'): return k if k in table else None
    for s in night.spelled.get(k, ()):
        if s in table: return s
    return known(k, table)
def read_template(path):
    """the DraftKings entries file -> entries [(entry id, contest name, contest id, fee)], ids {key: 'Name (ID)'}, tip {key: minute of the day, Eastern},
    team_tip {team: minute}, dkpos {key: seat bits DraftKings lists}"""
    rows = list(csv.reader(rd(path))); ents = []; ids = {}; tip = {}; team_tip = {}; dkpos = {}; col = None
    for r in rows[1:]:
        if len(r) >= 4 and r[0].strip().isdigit(): ents.append((r[0].strip(), r[1].strip(), r[2].strip(), r[3].strip()))
        if col is None and 'Name + ID' in r: col = r.index('Name + ID'); continue
        if col is not None and len(r) > col + 6 and r[col].strip():
            k = key(r[col + 1]); ids.setdefault(k, r[col].strip()); dkpos.setdefault(k, sum(PB.get(x.strip(), 0) for x in (r[col + 3] or '').split('/')))
            m = re.search(r'(\w+)@(\w+) (\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d)(AM|PM)', r[col + 5] or '')
            if m:
                t = (int(m.group(6)) % 12 + (12 if m.group(8) == 'PM' else 0)) * 60 + int(m.group(7)); tip.setdefault(k, t)
                for tm in (m.group(1), m.group(2)): team_tip.setdefault(tm, t)
    return ents, ids, tip, team_tip, dkpos
@functools.lru_cache(maxsize=None)
def fits(ms):
    """can eight players with these seat bits fill PG SG SF PF C G F UTIL (one each)"""
    used = [False] * 8
    def rec(i):
        if i == 8: return True
        for s in range(8):
            if not used[s] and (ms[i] & SLOTS[s]):
                used[s] = True
                if rec(i + 1): return True
                used[s] = False
        return False
    return rec(0)
def core_pair(rows):
    """the two players together in the most lineups of the file.  A tie goes to the pair whose first lineup sits higher in the file, then to the pair
    first by name (the two keys sorted, compared as text).  rows = every lineup of the file as 8 keys."""
    cnt = collections.Counter(); first = {}
    for i, ks in enumerate(rows):
        for g in itertools.combinations(sorted(ks), 2):
            cnt[g] += 1
            if g not in first: first[g] = i
    top = max(cnt.values()); tied = [g for g, v in cnt.items() if v == top]; g = min(tied, key=lambda x: (first[x], x)); return list(g), top
class Night:
    def __init__(self, proj_path, lineup_path, rules=None, pool_names=None, regulars_out=None, record=None):
        """regulars_out = {team as the projections file writes it: how many of its regulars are out tonight} (only the last-man switch reads it)
        record = {player name: (games played this season before tonight, his average DraftKings points in them, his points a minute in them)} (only the star-alone switch reads it)"""
        R0 = dict(RULES if rules is None else rules); P = read_proj(proj_path); self.games = len({p['team'] for p in P.values() if p['sal'] > 0 and p['team']}) // 2
        self.small = bool(R0.get('small')) and self.games <= R0.get('small_games', 4)       # a small slate with its own settings
        if self.small: R0 = dict(R0, **R0['small'])
        self.R0 = R0; R = dict(R0); self.paths = (proj_path, lineup_path); self.pool_names = pool_names; self.regulars_out = dict(regulars_out or {}); self.record = {key(n): tuple(v) for n, v in (record or {}).items()}
        if R['sw_floor']: R['own_floor'] = R['floor_on']                 # switch 1
        if R['sw_none_beyond']: R['max_beyond'] = 0                      # switch 4
        self.R = R; self.P = P; rows = read_rows(lineup_path); raw = [row[0] for row in rows]
        self.name_rule, self.name_why, self.name_how = match_names(P, rows) if R0.get('sw_names') else ({}, {}, {})          # switch 7: {lineup-file key: projections key} found by the name match
        def pk(k):                                     # a lineup-file name to the projections file's player: as written, then the three known other spellings, then the name rule
            return known(k, P) or self.name_rule.get(k)
        ck, self.core_together = core_pair([[key(n) for n in lu] for lu in raw]); self.core_keys = [pk(k) for k in ck]
        L = [[pk(key(n)) for n in lu] for lu in raw]; self.skipped = sum(1 for lu in L if not all(lu)); self.file_rows = len(raw)
        self.spelled = {}; self.not_found = collections.Counter(); self.rule_rows = collections.Counter()     # how the lineup file spells each projections player when it is not his projections name; names not found (rows lost); rows the name rule kept
        for lu, ks in zip(raw, L):
            for n, k in zip(lu, ks):
                kn = key(n)
                if k is None: self.not_found[n] += 1
                elif kn != k:
                    if kn not in self.spelled.setdefault(k, []): self.spelled[k].append(kn)
                    if kn in self.name_rule: self.rule_rows[n] += 1
        L = [lu for lu in L if all(lu)]
        fc = collections.Counter(k for lu in L for k in lu); used = sorted(fc, key=lambda k: (-fc[k], P[k]['name'])); self.place = {k: i + 1 for i, k in enumerate(used)}; self.count = dict(fc); self.used = used
        keys = sorted(k for k, p in P.items() if p['sal'] > 0 and p['pos']); self.keys = keys; ix = {k: i for i, k in enumerate(keys)}; self.ix = ix; N = len(keys)
        self.SAL = [int(round(P[k]['sal'])) for k in keys]; self.PM = [P[k]['pos'] for k in keys]; self.OWN = [P[k]['own'] for k in keys]; self.PJ = [P[k]['proj'] or 0.0 for k in keys]; self.NAME = [P[k]['name'] for k in keys]; self.TEAM = [P[k]['team'] for k in keys]
        self.FR = [self.place.get(k) or 9999 for k in keys]; self.U5 = [1 if self.OWN[i] < R['under'] else 0 for i in range(N)]; self.STAR = [1 if P[k]['sal'] >= R['star'] else 0 for k in keys]; self.B40 = [1 if self.FR[i] > R['depth'] else 0 for i in range(N)]
        bit = lambda sel: sum(1 << i for i in range(N) if sel(i)); pool = {key(n) for n in (pool_names or [])} if R['pool'] else set(); self.pool = pool
        on_list = lambda i: (keys[i] in pool) or (self.FR[i] < 9999 and not (self.OWN[i] < R['own_floor'] and self.FR[i] > R['list_depth']))
        self.ALLOWM = bit(on_list); self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix); self.TOP8M = bit(lambda i: self.FR[i] <= 8); self.TOP20M = bit(lambda i: self.FR[i] <= 20); self.STARM = bit(lambda i: self.STAR[i]); self.B40M = bit(lambda i: self.B40[i])
        self.allowed = [i for i in range(N) if (self.ALLOWM >> i) & 1]; self.order = sorted(self.allowed, key=lambda i: (self.FR[i], self.NAME[i])); self.opos = {i: j for j, i in enumerate(self.order)}
        self.file_core = list(self.core_keys); self.boosted = []        # switch 6: the core as the file gives it, and which of the two read boosted
        if R['sw_star_core'] and self.record:
            def bo(k):
                r = self.rec(k); i = ix.get(k)
                if not r or i is None or r[0] < R['star_games']: return False
                return bool(r[1] and self.PJ[i] >= R['star_proj'] * r[1]) if R['star_line'] == 'proj' else bool(r[2] is not None and r[2] < R['star_rate'])
            self.boosted = [k for k in self.core_keys if bo(k)]; strong = [k for k in self.core_keys if not bo(k)]
            if self.boosted and strong: self.core_keys = [strong[0]]
            elif self.boosted:                                           # both boosted: the pair of not-boosted players together in the most file lineups (ties: the pair met first in the file, then by name)
                c = collections.Counter(); first = {}
                for n_, lu in enumerate([x for x in L if all(k in ix for k in x)]):
                    for g in itertools.combinations(sorted(k for k in lu if not bo(k)), 2):
                        c[g] += 1
                        if g not in first: first[g] = n_
                top = max(c.values()); self.core_keys = list(min((g for g, q in c.items() if q == top), key=lambda g: (first[g], g)))
            self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix)
        self.last_man = None; self.MUSTM = 0                             # switch 2: the file player, $5,500 or less, 60%+ projected, on a team with 3+ regulars out; the highest projected ownership (then the name)
        if R['sw_last_man'] and self.regulars_out:
            ro = {str(t).strip().upper(): int(n) for t, n in self.regulars_out.items()}
            c = [i for i in range(N) if self.FR[i] < 9999 and self.SAL[i] <= R['last_price'] and self.OWN[i] >= R['last_own'] and ro.get((self.TEAM[i] or '').strip().upper(), 0) >= R['last_out']]
            if c: self.last_man = min(c, key=lambda i: (-self.OWN[i], self.NAME[i])); self.MUSTM = 1 << self.last_man
        self.FL = [tuple(ix[k] for k in lu) for lu in L if all(k in ix for k in lu)]; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]
        self.not_applied = []                                            # (switch, the lineups it would have left)
        if R0['sw_none_beyond']:
            n = len(self._parts_pile())
            if n < R['min_pile']: self.not_applied.append(('none_beyond', n)); R['max_beyond'] = R0['max_beyond']; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]
    def rec(self, k):
        """a projections player's box-score record.  The box score may spell him another way (ESPN writes Cam Thomas for Cameron Thomas, Elijah Harkless for
        EJ Harkless): with sw_names on, his projections name, then the lineup file's spelling of him, then a known spelling, then the ONE record name no
        projections player has, with his last name and a first name that starts the same way (or the same first letter)."""
        r = self.record
        if k in r or not self.R0.get('sw_names'): return r.get(k)
        q = dk_key(self, k, r)
        if q is None:
            f, l = first_last(k); c = [x for x in r if x not in self.P and l and first_last(x)[1] == l]
            a = [x for x in c if first_last(x)[0].startswith(f) or f.startswith(first_last(x)[0])] or [x for x in c if first_last(x)[0][:1] == f[:1]]
            q = a[0] if len(a) == 1 else None
        return r.get(q) if q else None
    def mask(self, lu):
        m = 0
        for i in lu: m |= 1 << i
        return m
    def stars(self, lu): return sum(self.STAR[i] for i in lu)
    def why_not(self, lu, max_star='rule', beyond=True):
        """the conditions a lineup fails, in the order they are tested (empty = it passes)"""
        R = self.R; m = self.mask(lu); s = sum(self.SAL[i] for i in lu); f = []
        if m.bit_count() != 8: f.append('not 8 different players')
        if s > R['cap']: f.append('over the cap')
        if s < R['cap'] - R['max_left']: f.append('too much salary left')
        if sum(self.U5[i] for i in lu) > R['max_under']: f.append('too many under 5%')
        if m & ~self.ALLOWM: f.append('a player off the list')
        if not (m & self.COREM): f.append('no core player')
        if self.MUSTM and not (m & self.MUSTM): f.append('the last man is missing')
        if R['top8'] and not (m & self.TOP8M): f.append('none of the 8 most-used')
        if R['top20'] and (m & self.TOP20M).bit_count() < 2: f.append('under two of the 20 most-used')
        ms = R['max_star'] if max_star == 'rule' else max_star
        if ms is not None and (m & self.STARM).bit_count() > ms: f.append('too many $9,000 players')
        if beyond and R['max_beyond'] is not None and (m & self.B40M).bit_count() > R['max_beyond']: f.append('too many beyond the 40 most-used')
        if not f and not fits(tuple(sorted(self.PM[i] for i in lu))): f.append('the seats do not fill')
        return f
    def passes(self, lu): return not self.why_not(lu)
    def count_steps(self):
        """lineups left after each condition in turn (for finding where a difference starts)"""
        R = self.R; left = list(self.FL); out = [('lineups in the file (rows read)', self.file_rows), ('with every player found in the projections file', len(left))]
        def step(lab, fn):
            nonlocal left
            left = [lu for lu in left if fn(lu)]; out.append((lab, len(left)))
        step('a core player', lambda lu: self.mask(lu) & self.COREM); step('no more than 2 under 5%', lambda lu: sum(self.U5[i] for i in lu) <= R['max_under'])
        step('$300 or less left', lambda lu: R['cap'] - R['max_left'] <= sum(self.SAL[i] for i in lu) <= R['cap']); step('every player on the list', lambda lu: not (self.mask(lu) & ~self.ALLOWM))
        if self.MUSTM: step('the last man', lambda lu: self.mask(lu) & self.MUSTM)
        if R['top8']: step('one of the 8 most-used', lambda lu: self.mask(lu) & self.TOP8M)
        if R['top20']: step('two of the 20 most-used', lambda lu: (self.mask(lu) & self.TOP20M).bit_count() >= 2)
        if R['max_beyond'] is not None: step(f"no more than {R['max_beyond']} beyond the {R['depth']} most-used", lambda lu: sum(self.B40[i] for i in lu) <= R['max_beyond'])
        if R['max_star'] is not None: step('no more than one $9,000 player', lambda lu: self.stars(lu) <= R['max_star'])
        step('the seats fill', lambda lu: len(set(lu)) == 8 and fits(tuple(sorted(self.PM[i] for i in lu)))); return out
    def protected(self):
        """the players the chop never takes out, as a bit mask (see chop_protect)"""
        R = self.R; pr = R['chop_protect']
        if pr is None: return 0
        if pr == 'core': return self.COREM
        if pr == 'own50': return sum(1 << i for i in range(len(self.keys)) if self.OWN[i] >= R['high_own'])
        if pr == 'night50': t = self.most_removed(); return (1 << t) if (t is not None and self.OWN[t] >= R['high_own']) else 0
        raise ValueError(pr)
    def most_removed(self):
        """the player the plain chop (two seats, no limit, nobody protected) takes out of the most passing lineups; ties: the more used, then the name"""
        if not hasattr(self, '_mr'):
            c = collections.Counter()
            for lu in self.passing:
                lg = []; self.chop(lu, 2, lg, within=None, protect=0)
                for t, _ in lg: c[t] += 1
            self._mr = min(c, key=lambda i: (-c[i], self.FR[i], self.NAME[i])) if c else None
        return self._mr
    def chop(self, src, seats=2, log=None, within='rule', protect='rule'):
        """The chop: `seats` times over, the lineup's most-used player who can be changed is changed for the next player down the list who fits.
        -> the changed lineup (the new players in the old ones' places), or None if a change cannot be made (with a points limit: that change is skipped)."""
        R = self.R; ms = max(1, self.stars(src)) if R['max_star'] is None else R['max_star']; cur = list(src); new_in = set()
        within = R['chop_within'] if within == 'rule' else within; protect = self.protected() if protect == 'rule' else protect
        for _ in range(seats):
            done = False
            for t in sorted(cur, key=lambda i: (self.FR[i], self.NAME[i])):          # the lineup's players, most-used first
                if t in new_in or t not in self.opos or (protect >> t) & 1: continue   # a player just put in, or a protected player, is not changed
                for j in self.order[self.opos[t] + 1:]:                               # every list player below him, nearest first
                    if j in cur or (within is not None and self.PJ[j] < self.PJ[t] - within): continue
                    new = tuple(j if x == t else x for x in cur)
                    if not self.why_not(new, max_star=ms, beyond=R['recheck_beyond']):
                        if log is not None: log.append((t, j))
                        cur = list(new); new_in.add(j); done = True; break
                if done: break
            if not done:
                if within is not None: continue                                        # nobody inside the limit for any seat: that change is not made
                return None
        return tuple(cur)
    def chop4(self, src, log=None): return self.chop(src, 2, log)
    def pile(self):
        """The pile: the parts (see _parts_pile), then the cuts of switches 3 and 5."""
        R = self.R; out = self._parts_pile(); self.pile_before_cuts = len(out); self.cuts = []; self.not_applied = [x for x in self.not_applied if x[0] == 'none_beyond']
        if R['sw_threes'] and [p for p, _ in self.parts] != ['file']:    # switch 3 (a night with no chop holds only file lineups, which all pass)
            T3 = self.file_threes(); out = self._cut(out, [sum(1 for t in itertools.combinations(sorted(lu), 3) if t not in T3) <= R['threes_max'] for lu in out], 'threes')
        if R['sw_top_half'] and out:                                     # switch 5
            v = [sum(self.PJ[i] for i in lu) for lu in out]; sv = sorted(v, reverse=True); line = sv[max(0, min(len(sv) - 1, int(round(R['top_half_keep'] * len(sv))) - 1))]
            out = self._cut(out, [x >= line for x in v], 'top_half')
        return out
    def _parts_pile(self):
        """The pile before any cut, in the order of RULES['piles']: for each part in turn, every passing lineup in file order ('file' as it is, 'one' with one seat
        changed, 'chop' with two); a lineup that cannot be changed is left out of that part; the same eight players are kept once (the first).
        self.twin[k] = for pile lineup k, the passing lineup it came from (its number among the passing lineups)."""
        R = self.R; parts = list(R['piles'])
        if self.chop_off(): parts = ['file']
        seen = set(); out = []; self.twin = []; self.no_chop = 0; self.same = 0; self.parts = []
        for part in parts:
            n0 = len(out)
            for n_, lu in enumerate(self.passing):
                r = lu if part == 'file' else self.chop(lu, 1 if part == 'one' else 2)
                if r is None: self.no_chop += 1; continue
                k = frozenset(r)
                if k in seen: self.same += 1; continue
                seen.add(k); out.append(tuple(r)); self.twin.append(n_)
            self.parts.append((part, len(out) - n0))
        return out
    def _cut(self, pile, keep, name):
        """a cut of the pile: the lineups marked True stay, in order.  A cut that would leave fewer than min_pile lineups is not made (a build always comes back whole)."""
        left = sum(1 for k in keep if k)
        if left < self.R['min_pile']: self.not_applied.append((name, left)); self.cuts.append((name, len(pile), len(pile), f'not made: it would leave {left}')); return pile
        self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(pile, keep) if k]; self.cuts.append((name, len(pile), len(out), '')); return out
    def file_threes(self):
        """every three players who are together in some lineup of the file, as sorted tuples of player numbers"""
        if not hasattr(self, '_t3'): self._t3 = {t for lu in self.FL for t in itertools.combinations(sorted(lu), 3)}
        return self._t3
    def plain(self):
        """the same night built the second handover's way (every switch off): the chop decision is read there"""
        if not any(self.R0[k] for k in SWITCHES if k != 'sw_names'): return self        # the name rule is how the file is read, not part of the method: the plain build reads the file the same way
        if not hasattr(self, '_plain'): self._plain = Night(self.paths[0], self.paths[1], rules=dict(self.R0, **{k: False for k in SWITCHES if k != 'sw_names'}), pool_names=self.pool_names)   # no switch reads regulars_out or record there
        return self._plain
    def chop_off(self):
        """The chop decision.  True = no chop tonight: the pile is the passing lineups as the file has them.  It is read on the second handover's build
        (the list at 0.5%, one player beyond the 40 allowed, no last man): the player the plain chop takes out of the most passing lineups THERE is
        high_own (50%) owned or more.  The switches change the list and the lineups, never this decision (that is how they were counted)."""
        if not self.R['skip_night50']: return False
        P = self.plain(); t = P.most_removed(); return t is not None and P.OWN[t] >= self.R['high_own']
    def names(self, lu): return [self.NAME[i] for i in lu]
    def salary(self, lu): return sum(self.SAL[i] for i in lu)
    def seat(self, lu, tip=None, pm=None):
        """the eight in seat order PG SG SF PF C G F UTIL: each seat in turn takes the earliest-tipping player who can sit there and still lets the rest sit
        (so later tips fall to G, F and UTIL).  The checks compare players, not seats; the tool may seat its own way."""
        pm = pm or self.PM; tip = tip or {}; order = sorted(lu, key=lambda i: (tip.get(i, 0), self.NAME[i])); out = [None] * 8
        def rec(s, left):
            if s == 8: return True
            for i in left:
                if pm[i] & SLOTS[s] and fits_rest([pm[q] for q in left if q != i], s + 1):
                    out[s] = i
                    if rec(s + 1, [q for q in left if q != i]): return True
            return False
        return out if rec(0, order) else None
def fits_rest(ms, s):
    """can these players fill seats s..7"""
    used = [False] * 8
    def rec(i):
        if i == len(ms): return True
        for q in range(s, 8):
            if not used[q] and (ms[i] & SLOTS[q]):
                used[q] = True
                if rec(i + 1): return True
                used[q] = False
        return False
    return rec(0)
def spread(night, pile, rng, want=150, twin=None):
    """The 150, far apart.  The first is taken at random.  After that, every lineup not yet taken is scored by the most players it shares with any lineup
    already taken; one of the lineups with the lowest score is taken at random; repeat.  With `want` lineups or fewer in the pile: all of them, shuffled.
    Chance: rng.randrange(n) once, then rng.choice(candidates in pile order) for each further pick.
    twin (the 'twin' pick): twin[k] = the passing lineup pile lineup k came from; once a lineup is taken, every other lineup from the same passing lineup
    counts as sharing all 8 with it (it is taken only when nothing else is left at a lower score)."""
    n = len(pile); Pm = [night.mask(lu) for lu in pile]
    if n <= want: idx = list(range(n)); rng.shuffle(idx); return [pile[i] for i in idx]
    sib = {}
    if twin is not None:
        for k, t in enumerate(twin): sib.setdefault(t, []).append(k)
    first = rng.randrange(n); chosen = [first]; mx = [(m & Pm[first]).bit_count() for m in Pm]; mx[first] = 99
    def mark(j):
        if twin is not None:
            for k in sib[twin[j]]:
                if mx[k] < 8: mx[k] = 8
    mark(first)
    while len(chosen) < want:
        lo = min(mx); cands = [i for i, v in enumerate(mx) if v == lo]; j = rng.choice(cands); chosen.append(j); mj = Pm[j]; mx[j] = 99
        for i in range(n):
            if mx[i] < 8:
                v = (Pm[i] & mj).bit_count()
                if v > mx[i]: mx[i] = v
        mark(j)
    return [pile[i] for i in chosen]
def draw(pile, rng, want=20):
    """A set with no spread: `want` different lineups of the pile at random (rng.sample), all of them if the pile is smaller"""
    return rng.sample(pile, min(want, len(pile)))
def pick150(night, pile, rng, want=150):
    """the mini-MAX set by RULES['pick']"""
    pk = night.R['pick']
    if pk == 'random': return draw(pile, rng, want)
    return spread(night, pile, rng, want, twin=night.twin if pk == 'twin' else None)
def contest_seed(seed, j): return seed * 100 + j        # j = the contest's place in the DraftKings entries file, from 1
def build(night, contests, seed, pile=None):
    """contests = [(name, entries)] in the order of the entries file -> {name: [lineup]}: over 20 entries = the spread; 20 or fewer = no spread.
    Each contest has its own chance (contest_seed), so the same lineup may be in more than one contest."""
    pile = night.pile() if pile is None else pile; out = {}
    for j, (name, n) in enumerate(contests, 1):
        rng = random.Random(contest_seed(seed, j)); out[name] = pick150(night, pile, rng, n) if n > 20 else draw(pile, rng, n)
    return out
# ---------------------------------------------------------------- after lock
def file_minute(path, default=None):
    """the time in a file's name ('7.19pm', '10:05pm') as a minute of the day, Eastern"""
    m = re.search(r'(\d{1,2})[.:](\d\d)\s?(am|pm)', os.path.basename(path).lower())
    return ((int(m.group(1)) % 12 + (12 if m.group(3) == 'pm' else 0)) * 60 + int(m.group(2))) if m else default
def newer_table(night, new_proj_path):
    """-> (every player's projection in the newer file, 0 if it does not list him; the players it rules out).
    Ruled out = a projection over 0 in the lock file, and the newer file does not list him or gives him 0 or less."""
    Q = read_proj(new_proj_path); pj = [(Q[k]['proj'] or 0.0) if k in Q else 0.0 for k in night.keys]; out = frozenset(i for i in range(len(night.keys)) if pj[i] <= 0 and night.PJ[i] > 0); return pj, out
def outs_pass(night, lu, pj, out, tip, s):
    """One pass at time s (the next tip after the newer file was saved).  Open = his tip is s or later.  Each open player of the lineup who is ruled out,
    highest lock projection first (then by name), is replaced by the open list player who is not in the lineup, not ruled out, has a projection over 0 in
    the newer file and leaves a legal lineup ($50,000 or less, the eight seats fill), taking the highest newer-file projection (ties: the cheaper, then
    the name).  Nobody fits: he stays.  Nothing else is changed.  -> (lineup, [(out, in)])"""
    cands = [i for i in night.allowed if tip.get(i) is not None and tip[i] >= s and i not in out and pj[i] > 0]; cands.sort(key=lambda i: (-pj[i], night.SAL[i], night.NAME[i])); lu = list(lu); log = []
    for a in sorted((i for i in lu if tip.get(i) is not None and tip[i] >= s and i in out), key=lambda i: (-night.PJ[i], night.NAME[i])):
        room = night.R['cap'] - sum(night.SAL[i] for i in lu) + night.SAL[a]; rest = [night.PM[i] for i in lu if i != a]
        for b in cands:
            if b in lu or night.SAL[b] > room: continue
            if fits(tuple(sorted(rest + [night.PM[b]]))): lu[lu.index(a)] = b; log.append((a, b)); break
    return tuple(lu), log
def next_tip(tips, t):
    """the first tip time after minute t (None if every game has tipped)"""
    later = sorted({v for v in tips if v is not None and v > t}); return later[0] if later else None
