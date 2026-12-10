"""The stack build behind the tool's page (NBA Stack Handover Report 12-02).

The method is the data chat's and is NOT written here: `stack_lib.py` and
`stack.py` are its files, copied in unchanged, and this module only feeds them
the page's uploads and turns their lineups into the tool's own objects, so the
upload file, the checks and the build log are the tool's as before.

Before lock (`run`): the player list, Stokastic's whole lineup file through the
conditions, chop 4 on every passing lineup, then the mini-MAX's entries spread
apart and each 20-entry contest drawn with no spread. Nothing is typed: the
contests, their entry counts and the seed (the slate date) come from the DK
entries file.

After lock (`swap`): a ruled-out player is replaced. Nothing else moves.

One thing the tool adds, and only when it is needed: a pile lineup that cannot
be entered on DraftKings (a player with no DK id, or DK's own positions will
not seat the eight) is left out of the pile before the picks, and said. On the
six check nights of the handover none is, so the picks match pick for pick.
"""

from __future__ import annotations

import collections
import glob
import itertools
import json
import os
import random
import tempfile
from datetime import datetime

import classic as C
import stack as ST
import stack_lib as SL
from dk import CLASSIC_SLOTS, SALARY_CAP

SOURCE = "stack"
RECORD = "stack.json"
# After lock: if more than this share of the players still open read as ruled
# out, the newer projections file is the wrong file, not a wave of news.
MAX_OUT_SHARE = 0.25
MAX_OUT_FLOOR = 8


def _write(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write((text or "").lstrip("﻿"))
    return path


# ------------------------------------------------------------------ before lock
# The fifth handover (NBA Check Our Work Report 12-04: the third handover plus the
# name match, switch 7) as the tool runs it: the
# handover's own switches, with "no player beyond the 40 most-used" turned ON
# (the user's choice, Dec 3), and the one-core line at 1.25 times the season
# average instead of 1.5 (the user's choice, Dec 3, NBA Back Half Report 12-03;
# check nights in handover4/expected_one_core_125). The handover files are not
# edited; this dict is the one place the tool's settings differ from them.
# SL.RULES = as handed over; SL.SECOND = the second handover (every switch off).
# Dec 5 (ninth handover, NBA Dead Players Report 12-05): the handover's own
# switches now carry all of that (none beyond the 40, the 1.25 line) and add the
# core off the chalk at 65% (switch 10), the 45th when the 40th leaves under 150
# lineups (12), no more than two players projected under 24 minutes (13) and
# the bench hold at the pick (15).
# Dec 5 (tenth handover, NBA LineStar By Slate Size Report 12-05): the LineStar
# cuts as handed over. The Consistency cut (9) on every slate size, the gap cut
# (8) on 5 games or more only (16). Both read the page's optional LineStar file;
# no file = no cut, and the build is the ninth handover with the cuts off
# (check nights in handover10/expected and handover10/expected_no_file).
STACK_RULES = dict(SL.RULES)
# Dec 10 (Cam; plan CT, NBA Rules Ledger): the mini-MAX's 150 are a plain random
# draw from the pool, in place of the spread pick. A setting the library already
# has; nothing in stack_lib.py is changed. With it the bench hold at the pick
# (switch 15) is not made. Remove this line to run the nineteenth as handed over.
STACK_RULES.update(pick="random")
# Dec 10 (twenty-first handover, switch 31, on in SL.RULES): on 8 games or more a
# $8,000+ player in a low-total game never counts as beyond the 40. The totals
# come from the LineStar file's VegasTotals; no file = the switch does nothing.
# To turn it off: STACK_RULES.update(sw_big_stud=False).


def slate_date(day):
    """The DraftKings file's slate date (20261202) as a date, or None."""
    try:
        return datetime.strptime(str(int(day)), "%Y%m%d").date()
    except (TypeError, ValueError):
        return None


def build_sets(proj_path, lineups_path, dk_path, enterable=None, seed=None, chosen=None,
               box=None, rules=None, linestar_path=None):
    """The method, start to finish, from three paths.

    -> (night, pile, left_out, fill, skip, by, sets, seed, nums)
    fill = [(contest name, contest id, entries, kind)] in seed order; sets =
    {(name, id): [lineup]}. `enterable(night)` -> a test of one lineup: "" or why
    DK would refuse it.

    `chosen` = the contest ids to fill (the page's ticks). None = the mini-MAX
    and the 20-entry contests, as the handover has it. Any other contest that
    is ticked is drawn like a 20-entry contest (no spread). nums = {(name, id):
    contest number}: the handover's numbers first, then the other contests by
    contest id, so a contest's seed is the same whatever else is ticked.

    `linestar_path` = LineStar's projections file, optional. Only the two
    LineStar cuts read it; without it neither is made.
    """
    ents, _ids, _tip, _team_tip, _dkpos, day = ST.read_dk([dk_path])
    # `box(slate date, [(name, team, projection)])` -> (regulars_out, record): the
    # two box-score inputs of the last-man and one-core switches. Without them
    # those two switches do nothing and the rest of the build is unchanged.
    # Sixteenth handover: box may also return the form ({player: (last-10 minutes,
    # starts in his last 5)}) and the names of the regulars out ({team: [names]}).
    # Without the form, two under 20 is not made and the notes say so.
    regulars_out = record = form = out_names = None
    if box is not None and slate_date(day) is not None:
        P = SL.read_proj(proj_path)
        got = tuple(box(slate_date(day),
                        [(v["name"], v["team"], v["proj"]) for v in P.values()]))
        regulars_out, record = got[0], got[1]
        form = got[2] if len(got) > 2 else None
        out_names = got[3] if len(got) > 3 else None
    night = SL.Night(proj_path, lineups_path, rules=STACK_RULES if rules is None else rules,
                     regulars_out=regulars_out, record=record, form=form, out_names=out_names,
                     linestar=SL.read_linestar(linestar_path) if linestar_path else None)
    seed = day if seed is None else seed
    fill, skip, by = ST.contests_of(ents)
    skip = sorted(skip, key=lambda r: (int(r[1]) if str(r[1]).isdigit() else 0, r[0]))
    nums = {(r[0], r[1]): j for j, r in enumerate(list(fill) + skip, 1)}
    if chosen is not None:
        want = {str(c) for c in chosen}
        rows = list(fill) + [(nm, cid, n, "other") for nm, cid, n, _k in skip]
        fill = [r for r in rows if str(r[1]) in want]
        skip = [r for r in rows if str(r[1]) not in want]
    pile = night.pile()
    left_out = []
    if enterable is not None:
        check = enterable(night)
        keep = []
        for lu in pile:
            why = check(lu)
            if why:
                left_out.append((lu, why))
            else:
                keep.append(lu)
        pile = keep
    sets = {}
    if seed is not None:
        for nm, cid, n, kd in fill:
            rng = random.Random(SL.contest_seed(seed, nums[(nm, cid)]))
            sets[(nm, cid)] = (SL.pick150(night, pile, rng, n) if kd == "mini"
                               else SL.draw20(night, pile, rng, n))   # fourteenth handover: the 20s from the pile less its lowest fifth by Win%
    return night, pile, left_out, fill, skip, by, sets, seed, nums


def run(proj_text, fields, dk_text, options=None, linestar_text=""):
    """The page's Build button. Same answer shape as app.run_build."""
    import app as A
    import newbuild as NB
    from sources import read_dk_entries, read_projections, stokastic_problem

    o = dict(options or {})
    notes = []

    def say(kind, text, tag=None, label=None):
        notes.append({"type": kind, "text": text, "tag": tag, "label": label})

    fields = [t for t in (fields if isinstance(fields, list) else [fields]) if (t or "").strip()]
    players, rep = read_projections(proj_text or "")
    if rep.get("error"):
        return {"error": f"Projections file: {rep['error']}"}
    why_not = stokastic_problem(rep)
    if why_not and not o.get("allowNonStokastic"):
        return {"error": f"Not building: the projections file in slot 1 is not "
                         f"Stokastic's — {why_not}.", "notes": notes}
    old_day = None if o.get("allowOldSlate") else A._old_slate(players)
    if old_day:
        return {"error": "Not building: " + A._old_slate_msg(old_day, players), "notes": notes}
    if not fields:
        return {"error": "Drop Stokastic's lineup file (the whole file). The build is "
                         "made from its lineups.", "notes": notes}
    if not (dk_text or "").strip():
        return {"error": "Drop the DraftKings entries file. The contests, how many "
                         "lineups each gets and the slate date come from it.", "notes": notes}
    dk = read_dk_entries(dk_text)
    if not dk.get("entries"):
        return {"error": "The DraftKings file has no entry rows.", "notes": notes}
    if not dk.get("pool"):
        return {"error": "The DK file has entry rows but no player pool, so it is an "
                         "upload file, not DK's export. Download the entries file again.",
                "notes": notes}
    if tuple(dk["slots"]) != CLASSIC_SLOTS:
        return {"error": f"The DK file's slots are {', '.join(dk['slots'])}, not DK's NBA "
                         f"classic slots.", "notes": notes}
    NB.save_pull(proj_text, "build")
    say("info", f"Projections: {rep['players']} players.", "check",
        f"Stokastic projections ({rep['players']} players)")
    hit, miss, _no_cpt = A._attach_dk(players, dk, fields)
    if hit < 0.8 * (hit + len(miss)):
        return {"error": f"Only {hit} of {hit + len(miss)} players matched the DK entries "
                         f"file — almost certainly the wrong slate's export.", "notes": notes}
    say("good", f"DK entries: {len(dk['entries'])} entries, {hit} player IDs matched.",
        "check", f"DK entries ({len(dk['entries'])}, {hit} player IDs matched)")
    if len(fields) > 1:
        say("info", f"{len(fields)} lineup files were dropped; the first one is used.")

    by_key = {}
    for p in players:
        by_key.setdefault(SL.key(p.name), p)
    games = sorted({p.game for p in players if "@" in (p.game or "") and p.proj > 0
                    and str(p.dk_id).isdigit()})

    tmp = tempfile.mkdtemp(prefix="nba_stack_")
    proj_path = _write(tmp, "proj.csv", proj_text)
    lineups_path = _write(tmp, "lineups.csv", fields[0])
    dk_path = _write(tmp, "dk.csv", dk_text)
    linestar_path = (_write(tmp, "linestar.csv", linestar_text)
                     if (linestar_text or "").strip() else None)

    no_id = collections.Counter()

    def enterable(night_):
        def check(lu):
            ps = [by_key.get(night_.keys[i]) for i in lu]
            gone = [night_.NAME[i] for i, p in zip(lu, ps)
                    if p is None or not str(p.dk_id).isdigit()]
            if gone:
                no_id.update(gone)
                return "no DK id: " + ", ".join(gone)
            return C.legal(ps)
        return check

    box_info = {}

    def box(today, file_players):
        import stackbox
        if not o.get("noBoxSync"):
            try:
                import role as RL
                box_info["sync"] = RL.sync(today)
            except Exception as exc:                         # noqa: BLE001
                box_info["sync"] = {"error": str(exc), "missing": []}
        ro, rec, det = stackbox.inputs(file_players, today)
        form, out_names = det.pop("form", None), det.pop("out_names", None)
        box_info.update(det)
        return ro, rec, form, out_names

    try:
        night, pile, left_out, fill, skip, _by, sets, seed, nums = build_sets(
            proj_path, lineups_path, dk_path, enterable,
            chosen=o.get("contests") if isinstance(o.get("contests"), list) else None,
            box=box, linestar_path=linestar_path)
    except Exception as exc:                                 # noqa: BLE001
        return {"error": f"The stack could not read the files: {exc}", "notes": notes}
    if seed is None:
        return {"error": "The DraftKings file has no game date in it, so the slate "
                         "date cannot be read.", "notes": notes}
    if not fill:
        return {"error": "No contest is ticked." if isinstance(o.get("contests"), list)
                else "No mini-MAX and no 20-entry contest in the DraftKings file. "
                     "Tick the contests to fill. Contests in it: " + "; ".join(f"{nm} ({n})" for nm, _c, n, _k in skip),
                "notes": notes}
    if not pile:
        return {"error": "No lineup of the file passes the conditions.",
                "notes": notes}

    steps = dict(night.steps)
    say("info", f"{len(games)} games.", "check", f"{len(games)} games")
    nm_of = lambda ks: [night.P[k]["name"] for k in ks if k]
    core_now, core_file = nm_of(night.core_keys), nm_of(night.file_core)
    if night.chalk:
        moved = " and ".join(f"{night.P[k]['name']} ({night.OWN[night.ix[k]]:.0f}% owned)"
                             for k in night.chalk)
        say("info", "Core: " + " and ".join(core_now) + ". The file's pair is "
            + " and ".join(core_file) + f"; {moved} is at or over {night.chalk_line:g}%, "
            "so the core moved off the chalk.", "check",
            "core " + " + ".join(core_now) + " (moved off the chalk)")
    elif core_now != core_file:
        say("info", "Core: " + " and ".join(core_now) + ". The file's pair is "
            + " and ".join(core_file) + "; " + " and ".join(nm_of(night.boosted))
            + (" is" if len(night.boosted) == 1 else " are")
            + " projected at %g times the season average or more, so " % night.R0["star_proj"]
            + ("the other one is the core alone." if len(core_now) == 1
               else "the core is the next pair."), "check",
            "core " + " + ".join(core_now) + " (file's pair: " + " + ".join(core_file) + ")")
    else:
        say("info", "Core: " + " and ".join(core_now)
            + f" (together in {night.core_together:,} of the file's lineups).", "check",
            "core " + " + ".join(core_now))
    if night.last_man is not None:
        lm = night.last_man
        out_names = ", ".join(n for n, _m in (box_info.get("teams") or {}).get(
            (night.TEAM[lm] or "").upper(), []))
        say("info", f"Last man: {night.NAME[lm]} ({night.OWN[lm]:.0f}% owned) is in every "
                    f"lineup. Out for {night.TEAM[lm]}: {out_names}.", "check",
            f"last man: {night.NAME[lm]}")
    sync = box_info.get("sync") or {}
    if not box_info.get("days"):
        say("warn", "No box scores are saved, so the last-man and one-core rules did "
                    "nothing in this build.")
    elif sync.get("error") or sync.get("missing"):
        say("warn", f"The box scores are not up to date (newest saved: {box_info.get('last')}"
                    + (f"; {sync['error']}" if sync.get("error") else "")
                    + "). The last-man and one-core rules read what is saved.")
    for name, left in night.not_applied:
        say("info", f"Not applied tonight ({name.replace('_', ' ')}): it would leave "
                    f"{left} lineups, under {night.R['min_pile']}.")
    dl, ll, bl = night.depth_log or {}, night.low_log or {}, night.bench_log
    if dl.get("stepped"):
        say("info", f"Depth: none beyond the {dl['depth']} most-used tonight (the "
                    f"{night.R0['depth']} would leave {dl['lineups_at_depth']} lineups).")
    if ll.get("applied"):
        say("info", f"Low minutes: {ll['passing_fail']:,} lineups with more than "
                    f"{ll['allowed']} players projected under {ll['line']:g} minutes are out.",
            "check", f"low minutes: {ll['passing_fail']:,} lineups out")
    elif night.R0.get("sw_low_minutes") and not ll.get("column_in_the_file"):
        say("warn", "The projections file has no Mins column, so the low-minutes rule "
                    "did nothing in this build.")
    if bl and bl.get("applied"):
        say("info", f"Bench hold: the mini-MAX holds {bl['in_the_set']} lineups with two or "
                    f"more bench players, the pile's own share ({100 * bl['share']:.0f}%).")
    if night.ls_asked and not night.ls_on:
        say("warn", "No LineStar file was dropped" if not linestar_path else
            "The LineStar file could not be read (no Name and ProjOwn columns, or "
            "none of its names matched)")
        notes[-1]["text"] += ", so no LineStar cut was made in this build."
    else:
        made = {c[0]: c for c in night.cuts if c[0] in ("ls_cut", "ls_cons")
                and not str(c[3]).startswith("not made")}
        for k, cut, word in (("sw_ls_cut", "ls_cut", "gap"),
                             ("sw_ls_cons", "ls_cons", "Consistency")):
            if k not in night.ls_on:
                continue
            why = night.ls_size_why(k)
            if cut in made:
                say("info", f"LineStar {word} cut: the pile goes from {made[cut][1]:,} "
                            f"lineups to {made[cut][2]:,}.", "check",
                    f"LineStar {word} cut: {made[cut][1]:,} to {made[cut][2]:,}")
            elif why:
                say("info", f"LineStar {word} cut: not made tonight ({why}).")
    say("info", f"Player list: {len(night.allowed)} of the file's {len(night.used)} players. "
                f"Lineups: {night.file_rows:,} in the file, {len(night.passing):,} pass the "
                f"conditions, {len(pile) + len(left_out):,} in the pile.", "check",
        f"{len(pile):,} lineups to pick from")
    plain = night.plain()                    # the chop decision is read with every switch off
    top = plain.most_removed()
    no_chop = night.chop_off()
    short = bool(night.R0.get("sw_short"))   # nineteenth handover: no chop and no cut
    if short:
        say("info", SL.short_note(night), "check", "short build: no chop, no cuts")
    elif top is not None:
        who = f"{plain.NAME[top]} ({plain.OWN[top]:.0f}% owned)"
        say("info", (f"No chop tonight: the chop's most-removed player is {who}, 50% or more. "
                     f"The lineups are the file's own." if no_chop else
                     f"Chop 4, replacement within {night.R['chop_within']} points. "
                     f"Most-removed player: {who}."),
            "check", ("no chop: " if no_chop else "chop 4: ") + who)
    say("info", SL.kind_note(night))         # twelfth handover: tonight's kind and its build
    say("info", SL.seats3_note(night))
    say("info", SL.cap_note(night))          # thirteenth handover: the Ceiling cap
    say("info", SL.stand_note(night))        # fourteenth handover: the stand, protect both, the 20-entry sets
    say("info", SL.minfloor_note(night))     # fifteenth handover: the minutes floor on 2-game slates
    say("info", SL.two_low_note(night))      # sixteenth handover: two under 20, and the night sheet
    if night.R.get("pick") == "random":
        say("info", "THE 150: drawn at random from the pool (no spread pick, no bench hold at "
                    "the pick). The same files give the same 150.")
    say("info", SL.big_stud_note(night, pile))   # twenty-first handover (switch 31): low-total studs past the 40 on 8+ games
    say("info", SL.left_note(night))         # nineteenth handover: salary left, the last man, the sheet seat
    say("info", SL.last_note(night))
    say("info", SL.seat_note(night))
    say("info", SL.every_note(night, pile))  # who tonight's build puts in every lineup, and why
    say("info", SL.sheet_note(night, pile))
    say("info", SL.keep_note(night))
    say("info", SL.win20_note(night, pile))
    for n, c in sorted(night.rule_rows.items()):
        say("info", f"Name matched: the lineup file writes {n}, the projections file "
                    f"{night.P[night.name_rule[SL.key(n)]]['name']}. {c} lineups kept.")
    for n, c in sorted(night.not_found.items(), key=lambda x: -x[1]):
        say("warn", f"NAME NOT FOUND: {n} is in {c} of the file's lineups and no player in "
                    f"the projections file matches. Those lineups are dropped.",
            "warn", f"NAME NOT FOUND: {n} ({c} lineups dropped)")
    if left_out:
        who = ", ".join(f"{nm} ({n})" for nm, n in no_id.most_common(6))
        say("warn" if len(left_out) > 0.05 * (len(pile) + len(left_out)) else "info",
            f"{len(left_out)} lineups left out of the pile: DraftKings would not take them"
            + (f" (no DK id for {who})" if who else
               " (" + "; ".join(sorted({w for _lu, w in left_out})) + ")")
            + ".")

    # The tool's own objects, entry by entry.
    def lineup_of(lu):
        return C.Lineup([by_key[night.keys[i]] for i in lu], source=SOURCE)

    start_of = lambda p: p.start or ""
    ents, lus, ros, per_contest = [], [], [], []
    by_c = collections.OrderedDict()
    for e in dk["entries"]:
        by_c.setdefault((e["contest"], e["contest_id"]), []).append(e)
    for nm, cid, n, kd in fill:
        es = by_c.get((nm, cid)) or []
        picks = [lineup_of(lu) for lu in sets[(nm, cid)]]
        if len(picks) < len(es):
            say("warn", f"{nm}: only {len(picks)} lineups for {len(es)} entries; the rest "
                        f"are not filled.")
        say("info", f"{nm}: {min(len(picks), len(es))} entries, "
                    f"{'spread apart' if kd == 'mini' and night.R.get('pick') != 'random' else 'drawn at random'}.", "check",
            f"{nm[:28]} ({min(len(picks), len(es))})")
        per_contest.append((nm, picks[:len(es)]))
        for e, lu in zip(es, picks):
            ents.append(e)
            lus.append(lu)
            ros.append(A._roster(lu, "classic", start_of))
    for nm, _cid, n, _kd in skip:
        say("info", f"Not filled: {nm} "
                    f"({n} entr{'y' if n == 1 else 'ies'}). Not in the upload file.")

    slots = list(CLASSIC_SLOTS)
    names = o.get("fileNames") or {}
    files = {k: {"name": names.get(k), "sha1": A._fingerprint(t)}
             for k, t in (("proj", proj_text), ("field", fields[0]), ("dk", dk_text),
                          ("linestar", linestar_text)) if (t or "").strip()}
    settings = {"build": "stack", "rules": dict(night.R0), "seed": seed,
                "fileCore": core_file, "boosted": nm_of(night.boosted),
                "lastMan": night.NAME[night.last_man] if night.last_man is not None else None,
                "regularsOut": box_info.get("teams") or {},
                "boxDays": box_info.get("days"), "boxLast": box_info.get("last"),
                "notApplied": [list(x) for x in night.not_applied],
                "core": [night.P[k]["name"] for k in night.core_keys if k],
                "list": len(night.allowed), "passing": len(night.passing),
                "pile": len(pile), "leftOut": len(left_out), "steps": night.steps,
                "contests": [{"name": nm, "id": cid, "entries": n, "kind": kd,
                              "seed": SL.contest_seed(seed, j)}
                             for nm, cid, n, kd in fill for j in [nums[(nm, cid)]]]}
    meta = {"slate": datetime.now().astimezone().date().isoformat(), "games": games,
            "files": files, "format": "classic", "slots": slots, "settings": settings,
            "removed": [], "projection": {"source": "stokastic", "columns": rep["matched"]},
            "contest_state": {}}
    dk_csv = None
    problems = A._check_upload(ents, ros, slots, "classic", dk)
    if problems:
        say("warn", f"NOT writing an upload file — {len(problems)} problem(s) DraftKings "
                    f"would reject:")
        for line in problems[:12]:
            say("warn", "    " + line)
    else:
        dk_csv = A._dk_rows(ents, ros, "Entry ID,Contest Name,Contest ID,Entry Fee,"
                            + ",".join(slots), "classic")
        say("good", f"Upload file checked: {len(ents)} rows, every player ID valid for its "
                    f"slot, no repeats, none over the cap.", "check", "upload file valid")
        meta["entry_ids"] = [e["entry_id"] for e in ents]
        meta["contest_ids"] = [e["contest_id"] for e in ents]
    folder = NB.save_inputs({"proj.csv": proj_text, "dk.csv": dk_text,
                             "linestar.csv": linestar_text, "lineups_1.csv": fields[0]},
                            {"options": {k: v for k, v in o.items() if k != "fieldMore"},
                             "settings": settings})
    if folder:
        try:                                  # the night sheet, kept with the night's inputs
            SL.write_sheet(night, pile, os.path.join(folder, "sheet.csv"))
        except Exception:                                    # noqa: BLE001
            pass
    if folder and dk_csv:
        try:
            with open(os.path.join(folder, RECORD), "w", encoding="utf-8") as fh:
                json.dump({"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                           "seed": seed, "entry_ids": meta["entry_ids"],
                           "contest_ids": sorted({e["contest_id"] for e in ents}),
                           "ids": {str(by_key[k].dk_id): k for k in night.keys
                                   if k in by_key and str(by_key[k].dk_id).isdigit()}}, fh)
        except OSError:
            say("warn", "The record for late swap was not saved; late swap will not find "
                        "this build.")
    err = A._log(lus, ros, meta)
    if err:
        say("warn", err + " Grading reads that log, so this night will not be gradable.")

    show = per_contest[0][1] if per_contest else []
    show_ros = ros[:len(show)]
    used = collections.Counter(p.dk_id for lu in show for p in lu.players)
    pct = lambda p: round(100.0 * used.get(p.dk_id, 0) / max(1, len(show)))
    views = [{"label": f"All entries ({len(lus)})", "n": len(lus),
              "exposure": A._exposure(lus, "classic")}]
    for nm, picks in per_contest:
        views.append({"label": f"{nm} ({len(picks)})", "n": len(picks),
                      "exposure": A._exposure(picks, "classic")})
    info = {
        "checks": [x["label"] for x in notes if x.get("tag") == "check"],
        "problems": [x["text"].strip() for x in notes if x["type"] == "warn"],
        "shown": [x for x in notes if x["type"] != "warn" and not x.get("tag")],
        "zeroes": [], "overweights": [], "cores": [], "coreGame": None,
        "adds": {"cheap": [], "mid": [], "stud": []},
        "mostUsed": [{"name": p.name, "n": used[p.dk_id], "pct": pct(p),
                      "field": round(p.ownership)}
                     for p in sorted((q for q in players if used.get(q.dk_id)),
                                     key=lambda q: -used[q.dk_id])[:6]],
    }
    shapes = collections.Counter(lu.shape_label() for lu in show)
    return {
        "info": info, "notes": notes, "coach": [], "format": "classic",
        "teams": sorted({p.team for p in players if p.team}), "games": games,
        "summary": {"n": len(show), "arms": {SOURCE: len(show)},
                    "shapeLabel": "biggest game / team block",
                    "splits": dict(shapes.most_common(8)), "captains": 0, "topCaptains": [],
                    "salaryLo": min(lu.salary for lu in show),
                    "salaryHi": max(lu.salary for lu in show),
                    "projAvg": round(sum(lu.proj for lu in show) / len(show), 1),
                    "ownAvg": round(sum(lu.own_sum for lu in show) / len(show), 1),
                    "distinct": len(used), "dupeAvg": 0.0, "small": None},
        "exposure": A._exposure(show, "classic"),
        "exposures": views,
        "lineups": [A._lineup_payload(lu, r, "classic", slots) for lu, r in zip(show, show_ros)],
        "dkCsv": dk_csv,
        "logPath": A.LOG_PATH,
    }


# ------------------------------------------------------------------- after lock
def outs_pass(night, lu, pj, out, is_open, fits_after):
    """stack_lib.outs_pass, with DraftKings' own test of the changed lineup.

    The same order and the same choice: each open player of the lineup who is
    ruled out (highest lock projection first, then by name) is replaced by the
    open list player with the highest projection in the newer file (ties: the
    cheaper, then the name) who is not in the lineup, is not ruled out, and
    leaves a lineup DraftKings takes. `fits_after(before, after)` is that last
    test: $50,000 or less and the eight seat, with every locked player staying
    in his seat. Nobody fits: he stays. -> (lineup, [(out, in)])"""
    cands = [i for i in night.allowed if is_open(i) and i not in out and pj[i] > 0]
    cands.sort(key=lambda i: (-pj[i], night.SAL[i], night.NAME[i]))
    lu = list(lu)
    log = []
    for a in sorted((i for i in lu if is_open(i) and i in out),
                    key=lambda i: (-night.PJ[i], night.NAME[i])):
        room = night.R["cap"] - sum(night.SAL[i] for i in lu) + night.SAL[a]
        for b in cands:
            if b in lu or night.SAL[b] > room:
                continue
            new = [b if x == a else x for x in lu]
            if fits_after(lu, new):
                lu = new
                log.append((a, b))
                break
    return tuple(lu), log


def find_build(entry_ids, log_dir=None):
    """The newest stack build whose entries are in this DK export. -> (folder, record)"""
    import newbuild as NB
    want = {str(x) for x in entry_ids}
    paths = sorted(glob.glob(os.path.join(log_dir or NB.LOG_DIR, "inputs", "*", "*", RECORD)),
                   reverse=True)
    for path in paths:
        try:
            with open(path, encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        if want & {str(x) for x in rec.get("entry_ids") or []}:
            return os.path.dirname(path), rec
    return None, None


def _seat(before, after, locked, eligible, start_of):
    """The changed lineup in DK slot order, every locked player in his seat.

    before/after: players in slot order (after = before with players replaced
    in place). -> the seated list, or None if DraftKings would not take it."""
    if all(s in eligible(p) for s, p in zip(CLASSIC_SLOTS, after)):
        return list(after)
    fixed = {q: p for q, p in enumerate(after) if locked(p)}
    free_seats = [q for q in range(len(after)) if q not in fixed]
    free = [after[q] for q in free_seats]
    best, best_worth = None, None
    for perm in itertools.permutations(free):
        if not all(CLASSIC_SLOTS[q] in eligible(p) for q, p in zip(free_seats, perm)):
            continue
        seated = list(after)
        for q, p in zip(free_seats, perm):
            seated[q] = p
        at = dict(zip(CLASSIC_SLOTS, seated))
        gf = sorted((start_of(at["G"]), start_of(at["F"])), reverse=True)
        worth = (start_of(at["UTIL"]), gf[0], gf[1])
        if best is None or worth > best_worth:
            best, best_worth = seated, worth
    return best


def swap(proj_text, dk_text, options=None, log_dir=None):
    """The page's Late swap button, for a slate the stack built.

    -> the answer the page shows, or None when no stack build holds these
    entries (the caller then runs the old late swap)."""
    import lateswap as LS
    import newbuild as NB
    from sources import read_dk_entries, read_projections

    dk = read_dk_entries(dk_text) if (dk_text or "").strip() else None
    if not dk or not dk.get("entries"):
        return None
    folder, rec = find_build([e["entry_id"] for e in dk["entries"]], log_dir)
    if not rec:
        return None
    notes = []

    def say(kind, text):
        notes.append({"type": kind, "text": text})

    lock_proj = os.path.join(folder, "proj.csv")
    lock_lineups = os.path.join(folder, "lineups_1.csv")
    if not (os.path.exists(lock_proj) and os.path.exists(lock_lineups)):
        return {"error": "The build's saved files are missing, so the list it was built "
                         "from cannot be read again.", "notes": notes}
    if not (proj_text or "").strip():
        return {"error": "Drop the newest Stokastic projections file.", "notes": notes}
    newer, nrep = read_projections(proj_text)
    if nrep.get("error"):
        return {"error": f"Projections file: {nrep['error']}", "notes": notes}
    NB.save_pull(proj_text, "lateswap")
    night = SL.Night(lock_proj, lock_lineups, rules=STACK_RULES)
    tmp = tempfile.mkdtemp(prefix="nba_stack_swap_")
    pj, ruled = SL.newer_table(night, _write(tmp, "newer.csv", proj_text))

    key_of = {str(k): v for k, v in (rec.get("ids") or {}).items()}       # dk id -> key
    idx_of = {pid: night.ix[k] for pid, k in key_of.items() if k in night.ix}
    pid_of = {i: pid for pid, i in idx_of.items()}
    pool_by_id = {str(r["dk_id"]): r for r in dk["pool"].values() if r.get("dk_id")}
    lock_players, _rep = read_projections(open(lock_proj, encoding="utf-8").read())
    obj = {}
    for p in lock_players:
        obj.setdefault(SL.key(p.name), p)

    def player(i):
        """The tool's player for a night index, with DK's id, positions and tip."""
        p = obj.get(night.keys[i])
        r = pool_by_id.get(pid_of.get(i, ""))
        if p is not None and r and not getattr(p, "_dk_set", False):
            p.dk_id = r["dk_id"]
            if r.get("eligible"):
                p.eligible = set(r["eligible"])
            p.start = r.get("start") or ""
            p._dk_set = True
        return p

    def is_open(i):
        r = pool_by_id.get(pid_of.get(i, ""))
        return bool(r) and not r.get("locked")

    open_list = [i for i in night.allowed if is_open(i)]
    out_open = [i for i in open_list if i in ruled]
    if len(out_open) > max(MAX_OUT_FLOOR, MAX_OUT_SHARE * len(open_list)):
        return {"error": f"Not swapping: {len(out_open)} of the {len(open_list)} players "
                         f"still open read as ruled out in that projections file. That is "
                         f"the wrong file, not news. Drop the newest Stokastic projections "
                         f"file for this slate.", "notes": notes}
    if not open_list:
        say("info", "Every game has tipped. Nothing can move.")
    say("info", "Ruled out and still open: "
        + (", ".join(sorted(night.NAME[i] for i in out_open)) if out_open else "nobody") + ".")

    built = {str(c) for c in rec.get("contest_ids") or []}
    header = "Entry ID,Contest Name,Contest ID,Entry Fee," + ",".join(CLASSIC_SLOTS)
    eligible = lambda p: p.eligible
    start_of = lambda p: p.start or ""
    swaps, left = [], collections.Counter()
    stand = collections.OrderedDict()          # contest -> [(players before, players after)]

    def view(ps, locked_ids):
        return [{"slot": s, "name": p.name, "team": p.team, "salary": p.salary,
                 "proj": round(p.proj, 1), "own": round(p.ownership, 1),
                 "locked": str(p.dk_id) in locked_ids, "core": False, "offPool": False}
                for s, p in zip(CLASSIC_SLOTS, ps)]

    for e in dk["entries"]:
        cells = e.get("cells") or []
        if str(e["contest_id"]) not in built:
            left[e["contest"]] += 1
            continue
        if len(cells) != len(CLASSIC_SLOTS) or not all(cells):
            continue
        row = {"entryId": e["entry_id"], "contest": e["contest"], "banked": None,
               "timeLeft": None, "projFinal": None, "pct": None, "gain": None,
               "keep": True, "forced": True, "news": [], "out": [], "in": [],
               "rowBefore": LS._dk_line(e, [{"name": c["name"], "dk_id": c["dk_id"]}
                                           for c in cells])}
        row["rowAfter"] = row["rowBefore"]
        unknown = [c["name"] for c in cells if str(c["dk_id"]) not in idx_of]
        if unknown:
            row["hold"] = "not the build's lineup (" + ", ".join(unknown) + "): left alone"
            swaps.append(row)
            continue
        lu = tuple(idx_of[str(c["dk_id"])] for c in cells)
        locked_ids = {str(c["dk_id"]) for c in cells if c.get("locked")} | {
            pid_of[i] for i in lu if not is_open(i)}
        before = [player(i) for i in lu]
        row["before"] = view(before, locked_ids)
        row["after"] = row["before"]
        pair = [before, before]
        stand.setdefault(e["contest"], []).append(pair)

        def fits_after(old, new, _before=before, _lu=lu):
            if sum(night.SAL[i] for i in new) > SALARY_CAP:
                return False
            ps = [player(i) for i in new]
            if any(p is None or not str(p.dk_id).isdigit() for p in ps) or C.legal(ps):
                return False
            return _seat(None, ps, lambda p: str(p.dk_id) in locked_ids, eligible,
                         start_of) is not None

        new_lu, log = outs_pass(night, lu, pj, ruled, is_open, fits_after)
        stuck = [night.NAME[i] for i in new_lu if i in ruled and is_open(i)]
        if not log:
            row["hold"] = ("ruled out, and nobody on the list fits in his place: "
                           + ", ".join(stuck)) if stuck else "nobody in this lineup is ruled out"
            swaps.append(row)
            continue
        after = _seat(before, [player(i) for i in new_lu],
                      lambda p: str(p.dk_id) in locked_ids, eligible, start_of)
        moved = [b.name for q, (b, a) in enumerate(zip(before, after))
                 if str(b.dk_id) in locked_ids and a is not b]
        if after is None or moved:
            row["error"] = "the changed lineup would not seat on DraftKings; left as entered"
            swaps.append(row)
            continue
        pair[1] = after
        row.update(keep=False, out=[night.NAME[a] for a, _b in log],
                   **{"in": [night.NAME[b] for _a, b in log]},
                   news=[f"{night.NAME[a]} ruled out" for a, _b in log]
                        + ([f"{', '.join(stuck)} ruled out too, nobody fits"] if stuck else []),
                   after=view(after, locked_ids),
                   rowAfter=LS._dk_line(e, [{"name": getattr(p, "dk_name", "") or p.name,
                                             "dk_id": p.dk_id} for p in after]))
        swaps.append(row)
    for nm, n in left.items():
        say("info", f"Left alone, not built by the stack: {nm} ({n} "
                    f"entr{'y' if n == 1 else 'ies'}). Not in the upload file.")
    changed = sum(1 for s in swaps if not s["keep"])
    lines = [header] + [s["rowAfter"] for s in swaps]

    def views(k):
        """Exposure as the lineups stand (k = 0 as entered, 1 with the swaps)."""
        import app as A
        sets = [(nm, [C.Lineup(list(pr[k]), source=SOURCE) for pr in prs])
                for nm, prs in stand.items()]
        every = [lu for _nm, lus in sets for lu in lus]
        out_ = [{"label": f"All entries ({len(every)})", "n": len(every),
                 "exposure": A._exposure(every, "classic")}]
        return out_ + [{"label": f"{nm} ({len(lus)})", "n": len(lus),
                        "exposure": A._exposure(lus, "classic")} for nm, lus in sets]

    moves = collections.Counter((o_, i_) for s in swaps if not s["keep"]
                                for o_, i_ in zip(s["out"], s["in"]))
    stuck_rows = [s for s in swaps if s.get("error") or "nobody on the list fits"
                  in (s.get("hold") or "")]
    out = {"notes": notes, "entries": len(swaps), "changed": changed, "swaps": swaps,
           "outsOnly": True, "policy": "ruled-out players only",
           "policyText": "policy: a ruled-out player is replaced; nothing else moves",
           "winLine": None, "csvHeader": header, "dkCsv": "\n".join(lines) + "\n",
           "contests": [], "leftAlone": [], "stack": True,
           "exposures": views(1) if stand else [],
           "exposuresBefore": views(0) if stand else [],
           "ruledOut": sorted(night.NAME[i] for i in out_open),
           "moves": [{"out": o_, "in": i_, "n": n} for (o_, i_), n in moves.most_common()],
           "stuck": [{"entryId": s["entryId"], "contest": s["contest"],
                      "why": s.get("error") or s.get("hold")} for s in stuck_rows]}
    try:
        now = datetime.now().astimezone()
        dest = os.path.join(log_dir or NB.LOG_DIR, "stack_swaps", now.strftime("%Y-%m-%d"),
                            now.strftime("%H%M%S"))
        os.makedirs(dest, exist_ok=True)
        _write(dest, "proj.csv", proj_text)
        _write(dest, "dk.csv", dk_text)
        with open(os.path.join(dest, "swap.json"), "w", encoding="utf-8") as fh:
            json.dump({"build": folder, "ruledOutOpen": sorted(night.NAME[i] for i in out_open),
                       "entries": len(swaps), "changed": changed,
                       "changes": [{"entry": s["entryId"], "out": s["out"], "in": s["in"]}
                                   for s in swaps if not s["keep"]]}, fh, indent=1)
    except OSError:
        pass
    return out
