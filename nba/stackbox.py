"""The two box-score inputs of the third stack handover (NBA Beyond The File
Report 12-03), made from the tool's own saved box scores (logs/espn/day_*.json).

  regulars_out   {team: how many of its regulars are out tonight}   the last-man switch
  record         {player: (games, average DK points, points a minute)}   the one-core switch
  form           {player: (last-10 minutes, starts in his last 5)}       two under 20 (sixteenth handover)

The definitions are the handover's (Prototype/truth/handover3/README.md), not
boxread.py's:
- a REGULAR played (minutes over 0) in at least half of his team's last 10 games
  this season before tonight, averaged 20 or more minutes in the games he played,
  and is still with the team (in the team's last box score, or listed for it in
  tonight's projections file);
- he is OUT when tonight's projections file does not list him for the team with a
  projection over 0;
- a team with fewer than 4 games this season is not read (the handover reads last
  season there; the tool has no box scores from last season), so the last-man
  switch does nothing for it;
- a player's RECORD is this season's games before tonight in which he played.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os

import stack_lib as SL

ESPN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "espn")
# box-score spellings the projections file writes another way (the known ones;
# any other is found by _other_spellings)
ALIAS = {"alex sarr": "alexandre sarr", "gg jackson": "gregory jackson",
         "nic claxton": "nicolas claxton"}


def _key(name):
    k = SL.key(name)
    return ALIAS.get(k, k)


def _bare(k):
    """a key without a trailing Jr / Sr / II / III / IV (the box score and the
    projections file do not always agree on it)"""
    parts = k.split()
    return " ".join(parts[:-1]) if len(parts) > 2 and parts[-1] in ("jr", "sr", "ii", "iii", "iv") else k


def _other_spellings(listed, games):
    """{box-score key: projections key} for a player the box score writes another
    way (ESPN: Cam Thomas for Cameron Thomas, Elijah Harkless for EJ Harkless).
    The fifth handover's rule (stack_lib.Night.rec): a projections player with no
    box-score row takes the ONE box-score name no projections player has, with his
    last name and a first name that starts the same way (else the same first
    letter). Two names for one player, or one name for two players: no match."""
    seen = set()
    for _d, g in games:
        for r in g.get("rows") or []:
            seen.add(_key(r.get("name") or r.get("key") or ""))
    bare_seen = {_bare(k) for k in seen}
    bare_listed = {_bare(k) for k in listed}
    free = [k for k in seen if k and k not in listed and _bare(k) not in bare_listed]
    out = {}
    for k in listed:
        if k in seen or _bare(k) in bare_seen:
            continue
        f, l = SL.first_last(k)
        same = [e for e in free if l and SL.first_last(e)[1] == l]
        hit = ([e for e in same if SL.first_last(e)[0].startswith(f)
                or f.startswith(SL.first_last(e)[0])]
               or [e for e in same if SL.first_last(e)[0][:1] == f[:1]])
        if len(hit) == 1:
            out.setdefault(hit[0], []).append(k)
    return {e: ks[0] for e, ks in out.items() if len(ks) == 1}


def games_before(today, folder=None):
    """[(date, game)] of every saved game before `today`, oldest first."""
    folder = folder or ESPN_DIR
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        names = []
    for nm in names:
        if not (nm.startswith("day_") and nm.endswith(".json")):
            continue
        try:
            d = dt.datetime.strptime(nm[4:12], "%Y%m%d").date()
        except ValueError:
            continue
        if d >= today:
            continue
        try:
            with open(os.path.join(folder, nm), encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        for g in rec.get("games") or []:
            out.append((d, g))
    return out


def inputs(players, today, folder=None):
    """players = [(name, team, projection)] of tonight's projections file.

    -> (regulars_out, record, detail). detail = {"teams": {team: [(name, minutes)]
    of the regulars out}, "days": box-score days read, "last": the newest one}.
    """
    games = games_before(today, folder)
    listed = {}                                   # key -> (team, projection)
    for name, team, proj in players:
        listed[_key(name)] = ((team or "").strip().upper(), float(proj or 0.0))
    other = _other_spellings(listed, games)       # box-score key -> projections key
    bkey = lambda name: other.get(_key(name), _key(name))
    by_team = collections.defaultdict(list)       # team -> [its rows, game by game]
    mine = collections.defaultdict(list)          # key -> [(minutes, dk)] he played
    for _d, g in games:
        rows = collections.defaultdict(list)
        for r in g.get("rows") or []:
            rows[(r.get("team") or "").upper()].append(r)
            if not r.get("dnp") and (r.get("mins") or 0) > 0:
                k = bkey(r.get("name") or r.get("key") or "")
                game = (float(r["mins"]), float(r.get("dk") or 0.0), bool(r.get("starter")))
                mine[k].append(game)
                if _bare(k) != k:
                    mine[_bare(k)].append(game)
        for t, rs in rows.items():
            by_team[t].append(rs)

    regulars_out, who = {}, {}
    for t in sorted({tm for tm, _p in listed.values() if tm}):
        season = by_team.get(t, [])
        if len(season) < 4:
            continue
        last10 = season[-10:]
        in_last = {bkey(r.get("name") or r.get("key") or "") for r in last10[-1]}
        played = collections.defaultdict(list)
        names = {}
        for rs in last10:
            for r in rs:
                if not r.get("dnp") and (r.get("mins") or 0) > 0:
                    k = bkey(r.get("name") or r.get("key") or "")
                    played[k].append(float(r["mins"]))
                    names[k] = r.get("name") or k
        outs = []
        for k, ms in played.items():
            avg = sum(ms) / len(ms)
            if len(ms) * 2 < len(last10) or avg < 20:
                continue
            here = k in listed and listed[k][0] == t
            if not (k in in_last or here):
                continue                          # no longer with the team
            if not (here and listed[k][1] > 0):
                outs.append((names[k], round(avg, 1)))
        regulars_out[t] = len(outs)
        if outs:
            who[t] = sorted(outs, key=lambda x: -x[1])

    record, form = {}, {}
    for name, _team, _proj in players:
        gs = mine.get(_key(name)) or mine.get(_bare(_key(name)), [])
        if gs:
            mins = sum(g[0] for g in gs)
            dk = sum(g[1] for g in gs)
            record[name] = (len(gs), dk / len(gs), dk / mins if mins else None)
            # the sixteenth handover's form: his last 10 games played this season
            # (average minutes) and his last 5 (how many he started)
            form[name] = (sum(g[0] for g in gs[-10:]) / len(gs[-10:]),
                          sum(1 for g in gs[-5:] if g[2]))
        else:
            record[name] = (0, None, None)
    days = sorted({d for d, _g in games})
    return regulars_out, record, {"teams": who, "days": len(days),
                                  "last": days[-1].isoformat() if days else None,
                                  "form": form,
                                  "out_names": {t: [n for n, _m in v] for t, v in who.items()}}
