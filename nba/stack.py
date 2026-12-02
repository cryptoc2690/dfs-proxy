"""Build the stack from a night's files, before lock.  Nothing is typed.

  python3 stack.py --proj <Stokastic projections.csv> --lineups <Stokastic lineup file.csv> --dk <DraftKings entries file.csv> [more DK files] --out <folder> [--seed N]

Writes into <folder>:
  lineups.csv   every entry: contest, pick number, the eight players (seat order), salary, how it was picked
  upload.csv    the DraftKings upload (Entry ID, Contest Name, Contest ID, Entry Fee, PG ... UTIL as 'Name (ID)')
  counts.json   the counts along the way: players, the list, the core, lineups left after each condition, after chop 4, each contest's seed
  list.csv      every file player: place on the most-used list, lineups, projected ownership, price, on the list or not
  steps.csv     every lineup of the file: what happened to it (the first condition it fails, or the pile lineups that come from it)
  pile.csv      the pile after chop 4, in order
The method is stack_lib.py; this file only reads the paths and writes the results."""
import os, sys, csv, json, argparse, random, re
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import stack_lib as SL
def kind_of(name):
    """which contests are filled, by name: the mini-MAX (the 150, spread) and the 20-entry contests (no spread); any other contest is left alone"""
    s = name.lower()
    if 'mini-max' in s or 'mini max' in s: return 'mini'
    if 'and-one' in s or 'and one' in s or 'four point' in s or 'sharpshooter' in s or 'jukebox' in s or '20 entry max' in s or '20-max' in s: return '20'
    return None
def read_dk(paths):
    ents = []; ids = {}; tip = {}; team_tip = {}; dkpos = {}; day = None
    for p in paths:
        e, i, t, tt, dp = SL.read_template(p); ents += [x for x in e if x not in ents]
        for k, v in i.items(): ids.setdefault(k, v)
        for k, v in t.items(): tip.setdefault(k, v)
        for k, v in tt.items(): team_tip.setdefault(k, v)
        for k, v in dp.items(): dkpos.setdefault(k, v)
        m = re.search(r'\w+@\w+ (\d\d)/(\d\d)/(\d{4}) ', open(p, encoding='utf-8-sig', errors='replace').read())
        if m and day is None: day = int(m.group(3) + m.group(1) + m.group(2))
    return ents, ids, tip, team_tip, dkpos, day
def contests_of(ents):
    """-> [(contest name, contest id, entries, kind)] in the order the seeds use: the mini-MAX first, then the 20-entry contests by contest id"""
    by = {}
    for e in ents: by.setdefault((e[1], e[2]), []).append(e)
    rows = [(nm, cid, len(es), kind_of(nm)) for (nm, cid), es in by.items()]; fill = [r for r in rows if r[3]]; fill.sort(key=lambda r: (0 if r[3] == 'mini' else 1, int(r[1]) if r[1].isdigit() else 0, r[0]))
    return fill, [r for r in rows if not r[3]], by
def player_tips(night, tip, team_tip):
    """a player's tip (minute of the day): his own line in the DraftKings file, else his team's"""
    return {i: (tip.get(k) if tip.get(k) is not None else team_tip.get(night.TEAM[i])) for i, k in enumerate(night.keys)}
def run(proj, lineups, dk, out, seed=None, rules=None):
    os.makedirs(out, exist_ok=True); N = SL.Night(proj, lineups, rules=rules); ents, ids, tip, team_tip, dkpos, day = read_dk(dk); seed = day if seed is None else seed; fill, skip, by = contests_of(ents); pt = player_tips(N, tip, team_tip)
    # the pile, and what happened to every file lineup
    pile = N.pile(); twin = list(N.twin); from_ = {}; nochop, same = N.no_chop, N.same
    for k, t in enumerate(twin, 1): from_.setdefault(t, []).append(k)
    pidx = {}; steps = []
    for i, lu in enumerate(N.passing): pidx.setdefault(lu, i)
    for r, lu in enumerate(N.FL, 1):
        why = N.why_not(lu)
        if why: steps.append((r, lu, 'fails: ' + why[0], '')); continue
        ks = from_.get(pidx[lu], []); steps.append((r, lu, ('passes; pile lineup ' + ', '.join(map(str, ks))) if ks else 'passes; not in the pile (no change fits, or the same eight as an earlier lineup)', ' || '.join(' | '.join(N.names(pile[k - 1])) for k in ks)))
    sets = {}; meta = []; pk = N.R['pick']; how = {'spread': 'the spread', 'random': 'at random', 'twin': 'the spread, twins as one'}[pk]
    for j, (nm, cid, n, kd) in enumerate(fill, 1):
        rng = random.Random(SL.contest_seed(seed, j)); L = SL.pick150(N, pile, rng, n) if kd == 'mini' else SL.draw(pile, rng, n); sets[(nm, cid)] = L
        meta.append(dict(contest=nm, contest_id=cid, entries=n, kind=how if kd == 'mini' else 'no spread', seed=SL.contest_seed(seed, j), filled=len(L), short=n - len(L)))
    pos_no = {frozenset(lu): i + 1 for i, lu in enumerate(pile)}
    with open(os.path.join(out, 'lineups.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['contest', 'contest_id', 'pick'] + SL.SEATS + ['salary', 'pile_lineup', 'picked_by'])
        for (nm, cid), L in sets.items():
            for i, lu in enumerate(L, 1): st = N.seat(lu, pt) or list(lu); w.writerow([nm, cid, i] + N.names(st) + [N.salary(lu), pos_no[frozenset(lu)], how if kind_of(nm) == 'mini' else 'no spread'])
    notes = [f'not filled (not the mini-MAX or a 20-entry contest): {nm} ({n} entries)' for nm, cid, n, kd in skip]
    with open(os.path.join(out, 'upload.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Entry ID', 'Contest Name', 'Contest ID', 'Entry Fee'] + SL.SEATS)
        for (nm, cid), L in sets.items():
            es = by[(nm, cid)]
            for e, lu in zip(es, L):
                dp = {i: (dkpos.get(N.keys[i]) or N.PM[i]) for i in lu}; st = N.seat(lu, pt, pm={**{i: N.PM[i] for i in range(len(N.keys))}, **dp}) or N.seat(lu, pt); miss = [N.NAME[i] for i in lu if N.keys[i] not in ids]
                if miss: notes.append(f'no DraftKings ID for {", ".join(miss)}: entry {e[0]} not written'); continue
                w.writerow(list(e) + [ids[N.keys[i]] for i in st])
            if len(L) < len(es): notes.append(f'{nm}: {len(es) - len(L)} entries NOT filled (the pile has {len(pile)} lineups)')
    with open(os.path.join(out, 'list.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['place', 'player', 'file_lineups', 'projected_owned', 'price', 'on_the_list', 'core', 'under_5', 'beyond_40', '9000_player'])
        for k in N.used:
            i = N.ix.get(k)
            if i is None: w.writerow([N.place[k], N.P[k]['name'], N.count[k], N.P[k]['own'], N.P[k]['sal'], 'no (no price or seat in the projections file)', '', '', '', '']); continue
            w.writerow([N.FR[i], N.NAME[i], N.count[k], N.OWN[i], N.SAL[i], 'yes' if (N.ALLOWM >> i) & 1 else 'no', 'core' if (N.COREM >> i) & 1 else '', 'yes' if N.U5[i] else '', 'yes' if N.B40[i] else '', 'yes' if N.STAR[i] else ''])
    with open(os.path.join(out, 'steps.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['file_lineup', 'players', 'what_happened', 'after_chop_4'])
        for r, lu, what, ch in steps: w.writerow([r, ' | '.join(N.names(lu)), what, ch])
    with open(os.path.join(out, 'pile.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['pile_lineup', 'players', 'salary'])
        for i, lu in enumerate(pile, 1): w.writerow([i, ' | '.join(N.names(lu)), N.salary(lu)])
    C = dict(files=dict(projections=os.path.basename(proj), lineups=os.path.basename(lineups), draftkings=[os.path.basename(p) for p in dk]), seed=seed, rules=N.R, players_in_projections=len(N.P), players_with_price_and_seat=len(N.keys), file_players=len(N.used), on_the_list=len(N.allowed),
             core=[N.P[k]['name'] for k in N.core_keys], core_together_in=N.core_together, lineup_rows_skipped_for_a_name=N.skipped, steps=N.steps, passing=len(N.passing), pile_parts=[list(x) for x in N.parts], most_removed=(N.NAME[N.most_removed()] if N.most_removed() is not None else None), no_change_fits=nochop, same_eight_as_an_earlier_one=same, pile=len(pile), contests=meta, notes=notes)
    json.dump(C, open(os.path.join(out, 'counts.json'), 'w'), indent=1); return N, pile, sets, C
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--lineups', required=True); ap.add_argument('--dk', required=True, nargs='+'); ap.add_argument('--out', required=True); ap.add_argument('--seed', type=int, default=None)
    a = ap.parse_args(); N, pile, sets, C = run(a.proj, a.lineups, a.dk, a.out, a.seed)
    print('list', C['on_the_list'], 'players | core', ' + '.join(C['core']), '| passing', C['passing'], '| pile', C['pile'])
    for m in C['contests']: print(f"  {m['contest']}: {m['filled']} of {m['entries']} entries, {m['kind']}, seed {m['seed']}")
    for n in C['notes']: print('  NOTE:', n)
