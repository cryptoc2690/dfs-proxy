"""The stack, from a night's files, second handover (NBA First Place Back Report 12-02).  It is the first handover's file with settings added for
the chop, the pile and the pick; with those settings at their first values it makes the first handover's lineups (checked on all 40 nights).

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
             pick='spread')      # the 150: 'spread' | 'random' | 'twin' (the spread, with a lineup and its chopped copy treated as the same lineup)
# What the Ground Truths stack ran with (kept so the report's lineups can be made again and compared).
FIRST = dict(RULES, chop_within=None, skip_night50=False)     # the first handover (NBA Stack Handover Report 12-02)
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
def read_lineups(path):
    """Stokastic's lineup file -> every row as 8 names (cells PG SG SF PF C G F UTIL, a trailing '(id)' dropped); a row with an empty cell or a player twice is skipped"""
    L = []
    for r in csv.DictReader(rd(path)):
        names = [re.sub(r'\s*\(\d+\)\s*$', '', (r.get(s) or '')).strip() for s in SEATS]
        if all(names) and len(set(names)) == 8: L.append(names)
    return L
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
    def __init__(self, proj_path, lineup_path, rules=None, pool_names=None):
        R = dict(RULES if rules is None else rules); self.R = R; P = read_proj(proj_path); self.P = P; raw = read_lineups(lineup_path)
        def pk(k):                                     # a lineup-file name to the projections file's player: as written, then the three known other spellings
            if k in P: return k
            a = ALIAS.get(k, k)
            if a in P: return a
            for x, y in ALIAS.items():
                if y == k and x in P: return x
            return None
        ck, self.core_together = core_pair([[key(n) for n in lu] for lu in raw]); self.core_keys = [pk(k) for k in ck]
        L = [[pk(key(n)) for n in lu] for lu in raw]; self.skipped = sum(1 for lu in L if not all(lu)); L = [lu for lu in L if all(lu)]; self.file_rows = len(raw)
        fc = collections.Counter(k for lu in L for k in lu); used = sorted(fc, key=lambda k: (-fc[k], P[k]['name'])); self.place = {k: i + 1 for i, k in enumerate(used)}; self.count = dict(fc); self.used = used
        keys = sorted(k for k, p in P.items() if p['sal'] > 0 and p['pos']); self.keys = keys; ix = {k: i for i, k in enumerate(keys)}; self.ix = ix; N = len(keys)
        self.SAL = [int(round(P[k]['sal'])) for k in keys]; self.PM = [P[k]['pos'] for k in keys]; self.OWN = [P[k]['own'] for k in keys]; self.PJ = [P[k]['proj'] or 0.0 for k in keys]; self.NAME = [P[k]['name'] for k in keys]; self.TEAM = [P[k]['team'] for k in keys]
        self.FR = [self.place.get(k) or 9999 for k in keys]; self.U5 = [1 if self.OWN[i] < R['under'] else 0 for i in range(N)]; self.STAR = [1 if P[k]['sal'] >= R['star'] else 0 for k in keys]; self.B40 = [1 if self.FR[i] > R['depth'] else 0 for i in range(N)]
        bit = lambda sel: sum(1 << i for i in range(N) if sel(i)); pool = {key(n) for n in (pool_names or [])} if R['pool'] else set(); self.pool = pool
        on_list = lambda i: (keys[i] in pool) or (self.FR[i] < 9999 and not (self.OWN[i] < R['own_floor'] and self.FR[i] > R['list_depth']))
        self.ALLOWM = bit(on_list); self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix); self.TOP8M = bit(lambda i: self.FR[i] <= 8); self.TOP20M = bit(lambda i: self.FR[i] <= 20); self.STARM = bit(lambda i: self.STAR[i]); self.B40M = bit(lambda i: self.B40[i])
        self.allowed = [i for i in range(N) if (self.ALLOWM >> i) & 1]; self.order = sorted(self.allowed, key=lambda i: (self.FR[i], self.NAME[i])); self.opos = {i: j for j, i in enumerate(self.order)}
        self.FL = [tuple(ix[k] for k in lu) for lu in L if all(k in ix for k in lu)]; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]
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
        if R['top8']: step('one of the 8 most-used', lambda lu: self.mask(lu) & self.TOP8M)
        if R['top20']: step('two of the 20 most-used', lambda lu: (self.mask(lu) & self.TOP20M).bit_count() >= 2)
        if R['max_beyond'] is not None: step('no more than 1 beyond the 40 most-used', lambda lu: sum(self.B40[i] for i in lu) <= R['max_beyond'])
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
        """The pile, in the order of RULES['piles']: for each part in turn, every passing lineup in file order ('file' as it is, 'one' with one seat
        changed, 'chop' with two); a lineup that cannot be changed is left out of that part; the same eight players are kept once (the first).
        self.twin[k] = for pile lineup k, the passing lineup it came from (its number among the passing lineups)."""
        R = self.R; parts = list(R['piles'])
        if R['skip_night50']:
            t = self.most_removed()
            if t is not None and self.OWN[t] >= R['high_own']: parts = ['file']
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
