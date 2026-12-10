"""Build the stack from a night's files, before lock.  Nothing is typed.

  python3 stack.py --proj <Stokastic projections.csv> --lineups <Stokastic lineup file.csv> --dk <DraftKings entries file.csv> [more DK files] --out <folder> [--seed N]
                   [--regulars-out <regulars_out.csv>] [--record <player_record.csv>] [--linestar <LineStar projections.csv>]

--regulars-out is the one input the three files do not hold: a csv with the columns team, regulars_out (how many of the team's regulars are out
tonight; teams left out count as 0).  Only the last-man switch reads it.  Left out, the last man is never found and that switch does nothing.
The tool has the box scores before lock; README.md gives the definition the counts were made with and expected/regulars_out_41.csv every night's
answer to match.
--record is the same kind of input for the star-alone switch: a csv with the columns player, games, dk_avg, dk_per_minute (this season, games he
played, before tonight).  Left out, that switch does nothing.
--linestar is LineStar's projections file (the columns Name, ProjOwn, Salary and Consistency are read).  Only the two LineStar cuts read it (switch 8,
ON, made on 5 games or more by switch 16; switch 9, ON, made on every slate size).  Left out, missing, late or unreadable: neither cut is made, the
build is the build with the LineStar cuts off, lineup for lineup, and counts.json and the notes say so.  It never stops the build.

Writes into <folder>:
  lineups.csv   every entry: contest, pick number, the eight players (seat order), salary, how it was picked
  upload.csv    the DraftKings upload (Entry ID, Contest Name, Contest ID, Entry Fee, PG ... UTIL as 'Name (ID)')
  counts.json   the counts along the way: players, the list, the core, tonight's depth (depth_tonight), lineups left after each condition, after chop 4,
                each contest's seed; its notes say in one line what depth was used tonight and why (DEPTH: ...) and in one line which players were
                counted as low tonight and what the rule did (LOW MINUTES: ...; the same facts are in low_minutes_tonight) and in one line which
                list players the file marks as not starting and what the hold did at the pick (BENCH HOLD: ...; bench_hold_tonight) and in one line
                how many games tonight and whether each LineStar cut was made and why or why not (LINESTAR: ...; linestar.size_switch) and in one line
                whether the chop's three-seat lineups joined the pile tonight, how many, or why not (THREE SEATS: ...; three_seats_tonight) and in one line
                tonight's kind and the build that kind gets (TONIGHT: tonight is X, so the build is Y; night_kind) and in one line
                tonight's Ceiling cap and how many lineups it dropped (CEILING CAP: ...; ceiling_cap_tonight) and in one line each
                what two under 20 dropped (TWO UNDER 20: ...; two_low_tonight), the short build, salary left, the last man, the sheet seat and who is in every lineup (SHORT BUILD / SALARY LEFT / LAST MAN / SHEET SEAT / IN EVERY LINEUP: ...; short_build_tonight, salary_left_tonight, last_man_tonight, sheet_seat_tonight, in_every_lineup_tonight), the night sheet (sheet.csv; SHEET ...), what the minutes floor dropped (MINUTES FLOOR: ...; minutes_floor_tonight), what the stand dropped (THE STAND: ...; the_stand_tonight), whether lineups holding both core players were left unchopped
                (PROTECT BOTH: ...; protect_both_tonight) and what each 20-entry set is drawn from (20-ENTRY SETS: ...; win20_tonight)
  list.csv      every file player: place on the most-used list, lineups, projected ownership, price, on the list or not (the column beyond_40 marks the
                players beyond TONIGHT'S depth: the 45 most-used on a night switch 12 steps, the 40 on every other night; projected_minutes is
                Stokastic's Mins, counted_low marks the players switches 13 and 14 count tonight and not_starting the players switch 15 counts)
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
    dk = lambda k: SL.dk_key(night, k, tip); return {i: (tip.get(dk(k)) if tip.get(dk(k)) is not None else team_tip.get(night.TEAM[i])) for i, k in enumerate(night.keys)}
def read_regulars(path):
    """regulars_out.csv (team, regulars_out) or a .json {team: count} -> {team: count}"""
    if not path: return {}
    if path.lower().endswith('.json'): return {str(k): int(v) for k, v in json.load(open(path)).items()}
    return {r['team'].strip(): int(float(r['regulars_out'] or 0)) for r in csv.DictReader(open(path, encoding='utf-8-sig', newline='')) if (r.get('team') or '').strip()}
def read_record(path):
    """player_record.csv (player, games, dk_avg, dk_per_minute) -> {player: (games, average, points a minute)}"""
    if not path: return {}
    fl = lambda x: float(x) if str(x).strip() not in ('', 'None') else None
    return {r['player'].strip(): (int(float(r['games'] or 0)), fl(r['dk_avg']), fl(r['dk_per_minute'])) for r in csv.DictReader(open(path, encoding='utf-8-sig', newline='')) if (r.get('player') or '').strip()}
def read_form(path):
    """player_form.csv (player, last10_minutes, starts_last5) -> {player: (last-10 minutes, starts in his last 5)}"""
    if not path: return {}
    fl = lambda x: float(x) if str(x).strip() not in ('', 'None') else None
    return {r['player'].strip(): (fl(r['last10_minutes']), None if fl(r['starts_last5']) is None else int(fl(r['starts_last5']))) for r in csv.DictReader(open(path, encoding='utf-8-sig', newline='')) if (r.get('player') or '').strip()}
def read_out_names(path):
    """regulars_out.csv with a third column naming the regulars out ('Name (27.1 min) | Name (24 min)') -> {team: [names]}; {} when it is not there"""
    import re
    if not path or path.lower().endswith('.json'): return {}
    out = {}
    for r in csv.DictReader(open(path, encoding='utf-8-sig', newline='')):
        cell = next((v for k, v in r.items() if k and k.strip().lower().startswith('who')), '') or ''
        if (r.get('team') or '').strip() and cell.strip(): out[r['team'].strip()] = [re.sub(r'\s*\([^)]*\)\s*$', '', x).strip() for x in cell.split('|') if x.strip()]
    return out
def run(proj, lineups, dk, out, seed=None, rules=None, regulars_out=None, record=None, linestar=None, form=None, out_names=None):
    os.makedirs(out, exist_ok=True); N = SL.Night(proj, lineups, rules=rules, regulars_out=regulars_out, record=record, linestar=SL.read_linestar(linestar), form=form, out_names=out_names); ents, ids, tip, team_tip, dkpos, day = read_dk(dk); seed = day if seed is None else seed; fill, skip, by = contests_of(ents); pt = player_tips(N, tip, team_tip)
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
        rng = random.Random(SL.contest_seed(seed, j)); L = SL.pick150(N, pile, rng, n) if kd == 'mini' else SL.draw20(N, pile, rng, n); sets[(nm, cid)] = L
        meta.append(dict(contest=nm, contest_id=cid, entries=n, kind=how if kd == 'mini' else 'no spread', seed=SL.contest_seed(seed, j), filled=len(L), short=n - len(L)))
    pos_no = {frozenset(lu): i + 1 for i, lu in enumerate(pile)}
    with open(os.path.join(out, 'lineups.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['contest', 'contest_id', 'pick'] + SL.SEATS + ['salary', 'pile_lineup', 'picked_by'])
        for (nm, cid), L in sets.items():
            for i, lu in enumerate(L, 1): st = N.seat(lu, pt) or list(lu); w.writerow([nm, cid, i] + N.names(st) + [N.salary(lu), pos_no[frozenset(lu)], how if kind_of(nm) == 'mini' else 'no spread'])
    notes = [f'not filled (not the mini-MAX or a 20-entry contest): {nm} ({n} entries)' for nm, cid, n, kd in skip]
    matched = [dict(lineup_file_writes=n, projections_file_writes=N.P[N.name_rule[SL.key(n)]]['name'], how=N.name_how.get(SL.key(n)), lineups_kept=c) for n, c in sorted(N.rule_rows.items())]
    for m in matched: notes.append(f"name matched: the lineup file writes {m['lineup_file_writes']}, the projections file {m['projections_file_writes']} (by {m['how']}); {m['lineups_kept']} lineups kept")
    notes.append(SL.linestar_note(N)); notes.append(SL.seats3_note(N)); notes.append(SL.kind_note(N)); notes.append(SL.cap_note(N)); notes.append(SL.stand_note(N)); notes.append(SL.minfloor_note(N)); notes.append(SL.two_low_note(N)); notes.append(SL.short_note(N)); notes.append(SL.left_note(N)); notes.append(SL.last_note(N)); notes.append(SL.seat_note(N)); notes.append(SL.big_stud_note(N, pile)); notes.append(SL.every_note(N, pile)); notes.append(SL.sheet_note(N, pile)); notes.append(SL.keep_note(N)); notes.append(SL.win20_note(N, pile))
    pn = lambda ks: ' + '.join(f"{N.P[k]['name']} ({N.OWN[N.ix[k]]:.0f}%)" for k in ks); cn = lambda ks: ' + '.join(N.P[k]['name'] for k in ks)
    if N.chalk: notes.append(f"CORE MOVED: Stokastic projects {pn(N.chalk)} owned, at or over the {N.chalk_line:g}% line, so every lineup must hold {cn(N.core_keys)} (the core was {cn(N.core_no_chalk)})")
    if N.chalk_not_moved: notes.append(f"CORE NOT MOVED: {pn(N.chalk_not_moved[0])} is at or over the {N.chalk_line:g}% line, but a core of {cn(N.chalk_not_moved[1])} would leave fewer than {N.R['min_pile']} lineups, so the core stays {cn(N.core_keys)}")
    if N.chalk_small_off: notes.append(f"CORE NOT MOVED: {pn(N.chalk_small_off)} is at or over the {N.chalk_line:g}% line, but tonight is a {N.games}-game slate and the small-slate switch (11) is off, so the core stays {cn(N.core_keys)}")
    notes.append(SL.depth_note(N)); notes.append(SL.low_note(N)); notes.append(SL.bench_note(N))
    for n, c in sorted(N.not_found.items()): notes.append(f"NAME NOT FOUND: {n} is in {c} lineups of the file and no projections player matches ({N.name_why.get(SL.key(n)) or 'the name match is off'}): those lineups are dropped")
    with open(os.path.join(out, 'upload.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Entry ID', 'Contest Name', 'Contest ID', 'Entry Fee'] + SL.SEATS)
        for (nm, cid), L in sets.items():
            es = by[(nm, cid)]
            for e, lu in zip(es, L):
                dp = {i: (dkpos.get(SL.dk_key(N, N.keys[i], dkpos)) or N.PM[i]) for i in lu}; st = N.seat(lu, pt, pm={**{i: N.PM[i] for i in range(len(N.keys))}, **dp}) or N.seat(lu, pt); miss = [N.NAME[i] for i in lu if SL.dk_key(N, N.keys[i], ids) is None]
                if miss: notes.append(f'no DraftKings ID for {", ".join(miss)}: entry {e[0]} not written'); continue
                w.writerow(list(e) + [ids[SL.dk_key(N, N.keys[i], ids)] for i in st])
            if len(L) < len(es): notes.append(f'{nm}: {len(es) - len(L)} entries NOT filled (the pile has {len(pile)} lineups)')
    with open(os.path.join(out, 'list.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['place', 'player', 'file_lineups', 'projected_owned', 'price', 'on_the_list', 'core', 'under_5', 'beyond_40', '9000_player', 'projected_minutes', 'counted_low', 'not_starting'])
        for k in N.used:
            i = N.ix.get(k)
            if i is None: w.writerow([N.place[k], N.P[k]['name'], N.count[k], N.P[k]['own'], N.P[k]['sal'], 'no (no price or seat in the projections file)', '', '', '', '', '', '', '']); continue
            w.writerow([N.FR[i], N.NAME[i], N.count[k], N.OWN[i], N.SAL[i], 'yes' if (N.ALLOWM >> i) & 1 else 'no', 'core' if (N.COREM >> i) & 1 else '', 'yes' if N.U5[i] else '', 'yes' if N.B40[i] else '', 'yes' if N.STAR[i] else '', '' if N.MINS[i] is None else N.MINS[i], 'yes' if (N.LOWM >> i) & 1 else '', 'yes' if (N.BENCHM >> i) & 1 else ''])
    with open(os.path.join(out, 'steps.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['file_lineup', 'players', 'what_happened', 'after_chop_4'])
        for r, lu, what, ch in steps: w.writerow([r, ' | '.join(N.names(lu)), what, ch])
    with open(os.path.join(out, 'pile.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['pile_lineup', 'players', 'salary'])
        for i, lu in enumerate(pile, 1): w.writerow([i, ' | '.join(N.names(lu)), N.salary(lu)])
    C = dict(files=dict(projections=os.path.basename(proj), lineups=os.path.basename(lineups), draftkings=[os.path.basename(p) for p in dk], linestar=(os.path.basename(linestar) if linestar else None)), seed=seed, rules=N.R, players_in_projections=len(N.P), players_with_price_and_seat=len(N.keys), file_players=len(N.used), on_the_list=len(N.allowed),
             core=[N.P[k]['name'] for k in N.core_keys], core_together_in=N.core_together, lineup_rows_skipped_for_a_name=N.skipped, names_matched=matched, names_not_found=dict(N.not_found),
             other_spellings_in_the_lineup_file={N.P[k]['name']: v for k, v in sorted(N.spelled.items())}, games=N.games, small_slate_settings_applied=(N.R0.get('small') if N.small else None), steps=N.steps,
             switches={k: bool(N.R0[k]) for k in SL.SWITCHES}, file_core=[N.P[k]['name'] for k in N.file_core], core_players_boosted=[N.P[k]['name'] for k in N.boosted], core_moved_off=[N.P[k]['name'] for k in N.chalk], core_before_the_move=[N.P[k]['name'] for k in N.core_no_chalk], chalk_line=N.chalk_line, core_not_moved_small_slate=[N.P[k]['name'] for k in N.chalk_small_off], last_man=(N.NAME[N.last_man] if N.last_man is not None else None), teams_with_regulars_out={t: n for t, n in sorted(N.regulars_out.items()) if n},
             chop_decision=dict(read_on='the second handover build (every switch off)', most_removed_there=(N.plain().NAME[N.plain().most_removed()] if N.plain().most_removed() is not None else None),
                                his_projected_owned=(N.plain().OWN[N.plain().most_removed()] if N.plain().most_removed() is not None else None), chop_tonight=not N.chop_off()),
             linestar=dict(file=(os.path.basename(linestar) if linestar else None), rows=N.ls_rows, players_matched=len(N.ls), matched_another_way={k: list(v) for k, v in sorted(N.ls_how.items())}, names_not_found=len(N.ls_missing),
                           file_players_not_listed=[N.NAME[i] for i in range(len(N.keys)) if N.FR[i] < 9999 and not N.HAS[i]] if N.ls else [], switches_asked=[k[3:] for k in N.ls_asked], switches_read_tonight=[k[3:] for k in N.ls_on], note=N.ls_note,
                           size_switch=dict(on=bool(N.R0.get('sw_ls_size')), games=N.games, gap_cut_games=[N.R0.get('ls_min_games'), N.R0.get('ls_max_games')], consistency_cut_games=[N.R0.get('ls_cons_min_games'), N.R0.get('ls_cons_max_games')],
                                            not_made_for_slate_size={k[3:]: N.ls_size_why(k) for k in N.ls_on if N.ls_size_why(k)}),
                           cuts_made_tonight=[c[0] for c in N.cuts if c[0] in ('ls_cut', 'ls_cons') and not str(c[3]).startswith('not made')]),
             depth_tonight=N.depth_log, big_stud_tonight=SL.big_stud_log(N, pile), low_minutes_tonight=dict(N.low_log, at_the_pick=N.low_pick_log), bench_hold_tonight=dict(switch_on=bool(N.R0.get('sw_bench_hold')), allowed=N.R.get('bench_allowed'), column_in_the_file=any(v is not None for v in N.START), list_players_not_starting=[N.NAME[i] for i in sorted((i for i in N.allowed if (N.BENCHM >> i) & 1), key=lambda i: (N.FR[i], N.NAME[i]))], at_the_pick=N.bench_log), ceiling_cap_tonight=SL.cap_log(N), the_stand_tonight=SL.stand_log(N), minutes_floor_tonight=SL.minfloor_log(N), two_low_tonight=SL.two_low_log(N), short_build_tonight=SL.short_log(N), salary_left_tonight=N.left_log, last_man_tonight=SL.last_log(N), sheet_seat_tonight=SL.seat_log(N), in_every_lineup_tonight=SL.every_lineup(N, pile), protect_both_tonight=SL.keep_log(N), win20_tonight=SL.win20_log(N, pile), night_kind=SL.kind_log(N), three_seats_tonight=SL.seats3_log(N), pile_before_cuts=N.pile_before_cuts, cuts=[list(c) for c in N.cuts], switches_not_applied_tonight=[list(x) for x in N.not_applied], passing=len(N.passing), pile_parts=[list(x) for x in N.parts], most_removed=(N.NAME[N.most_removed()] if N.most_removed() is not None else None), no_change_fits=nochop, same_eight_as_an_earlier_one=same, pile=len(pile), contests=meta, notes=notes)
    json.dump(C, open(os.path.join(out, 'counts.json'), 'w'), indent=1); SL.write_sheet(N, pile, os.path.join(out, 'sheet.csv')); return N, pile, sets, C
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--lineups', required=True); ap.add_argument('--dk', required=True, nargs='+'); ap.add_argument('--out', required=True); ap.add_argument('--seed', type=int, default=None); ap.add_argument('--regulars-out', default=None); ap.add_argument('--record', default=None); ap.add_argument('--linestar', default=None); ap.add_argument('--form', default=None)
    a = ap.parse_args(); N, pile, sets, C = run(a.proj, a.lineups, a.dk, a.out, a.seed, regulars_out=read_regulars(a.regulars_out), record=read_record(a.record), linestar=a.linestar, form=read_form(a.form), out_names=read_out_names(a.regulars_out))
    print('switches on:', ', '.join(k[3:] for k, v in C['switches'].items() if v) or 'none', '| last man:', C['last_man'] or 'none tonight', '| chop tonight:', C['chop_decision']['chop_tonight'], '| core:', ' + '.join(C['core']), ('(the file has ' + ' + '.join(C['file_core']) + ')') if C['core'] != C['file_core'] else '')
    ls = C['linestar']; print('LineStar:', (f"{ls['file']}, {ls['players_matched']} of {ls['rows']} rows matched" if ls['file'] else 'no file'), '| LineStar switches on:', ', '.join(ls['switches_asked']) or 'none', ('| ' + ls['note']) if ls['switches_asked'] and ls['note'] != 'read' else '', '| cuts:', [c[:3] for c in C['cuts']])
    print('list', C['on_the_list'], 'players | core', ' + '.join(C['core']), '| passing', C['passing'], '| pile', C['pile'])
    for m in C['contests']: print(f"  {m['contest']}: {m['filled']} of {m['entries']} entries, {m['kind']}, seed {m['seed']}")
    for n in C['notes']: print('  NOTE:', n)
