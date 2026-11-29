"""The role read (Role First review, Nov 29 2026): who on tonight's slate has a bigger role than his usual one, read from the box scores of the games
before tonight and tonight's projections file. No salary, no projected points per $1,000 and no ownership is read anywhere in this file.

    R = read(players, logs, jk)

players   every row of tonight's projections file, the tool's own `sources.read_projections` list (a player ruled out has proj 0)
logs      `role.load_logs(today)`: {"games": {key: [game, ...]}, "team_dates": {team: [date, ...]}}; a game is
          {date, team, mins, starter, fga, pts, ast, dk}, played games only, oldest first
jk        `role._joiner(logs["games"])`: a file player -> his key in the logs

-> {"teams": {team: {"out": [regular who is out tonight ...], "back": [regular back tonight ...]}},
    "players": {normalised file name: {..., "kinds": [...], "role": bool, "why": str}}}

A REGULAR is a player whose last game was for this team, with 3+ games on record, who averaged REG_MIN minutes or more over his last five games
played, and whose last game is no further back than LOOKBACK of the team's games (further back he is gone: hurt for the season or traded, and what
he left was taken up long ago). He is OUT tonight when the file does not project him. What he leaves open is his last-five minutes and shots.

A player has a ROLE REASON tonight when one of these holds (KINDS):
  "new starter"   the file flags him starting and he started no more than NEW_START_SHARE of his last five games
  "minutes up"    a regular of his team is out, the file gives him ROLE_MIN minutes or more tonight, and that is MIN_LIFT or more over his minutes in
                  the games those regulars played
  "shots up"      a regular who is out was one of his team's top SHOT_TOP regulars by shots a game, and he is one of the top SHOT_TAKERS of the
                  players left by shots a game (in the games those regulars played)
The read also says how long each absence has lasted (team games missed in a row before tonight) and what the player did in earlier games with the
same regular out. Every number above is a setting the review tested; none is a price."""

from __future__ import annotations

import collections

REG_GAMES = 3            # games on record before a player can be called a regular (the tool's own line)
REG_MIN = 20.0           # minutes a game over his last five played
LOOKBACK = 15            # team games back that an absent regular still counts as "out" (beyond it he is gone)
NEW_START_SHARE = 0.2    # started no more than this share of his last five (the tool's own line)
MIN_LIFT = 4.0           # file minutes over his minutes in the games the out regulars played
SHOT_TOP = 2             # an out regular in the team's top this-many by shots a game
SHOT_TAKERS = 3          # the players left who take the shots: the top this-many by shots a game
ROLE_MIN = 20.0          # "minutes up" needs the file to give him a regular's minutes tonight (the same line as REG_MIN)
BACK_GAMES = 2           # a regular is "back" tonight when he missed this many or more of the team's last five games and is projected tonight


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _norm(name):
    try:
        from dk import normalize_name
        return normalize_name(name)
    except Exception:                      # read outside the tool (the review's harness)
        import re
        return re.sub(r"[^a-z ]", "", (name or "").lower().replace("-", " ")).strip()


def read(players, logs, jk=None, settings=None):
    S = dict(reg_min=REG_MIN, lookback=LOOKBACK, min_lift=MIN_LIFT, shot_top=SHOT_TOP, shot_takers=SHOT_TAKERS, back_games=BACK_GAMES, role_min=ROLE_MIN)
    S.update(settings or {})
    G = logs.get("games") or {}
    TD = {t: list(v) for t, v in (logs.get("team_dates") or {}).items()}
    jk = jk or (lambda p: _norm(p.name))
    file_key = {}                                  # log key -> file player
    for p in players:
        file_key.setdefault(jk(p), p)
    active = {k for k, p in file_key.items() if (p.proj or 0) > 0}
    # every team's regulars as the box scores stood before tonight
    regs = collections.defaultdict(dict)
    for k, H in G.items():
        if len(H) < REG_GAMES:
            continue
        t = H[-1]["team"]
        dates = TD.get(t) or []
        missed = sum(1 for d in dates if d > H[-1]["date"])            # team games since his last game
        L5 = H[-5:]
        regs[t][k] = {"key": k, "name": H[-1].get("name") or k, "team": t, "games": len(H), "missed": missed,
                      "mins": _mean(x["mins"] for x in L5), "fga": _mean((x.get("fga") or 0.0) for x in L5),
                      "ast": _mean((x.get("ast") or 0.0) for x in L5), "pts": _mean((x.get("pts") or 0.0) for x in L5),
                      "startShare": sum(1 for x in L5 if x["starter"]) / len(L5),
                      "regular": _mean(x["mins"] for x in L5) >= S["reg_min"], "dates": {x["date"] for x in H if x["team"] == t}}
    teams, out_players = {}, {}
    slate_teams = {p.team for p in players if (p.proj or 0) > 0}
    for t in sorted(slate_teams):
        R = [r for r in regs.get(t, {}).values() if r["regular"]]
        by_shots = sorted(R, key=lambda r: (-(r["fga"] or 0.0), r["key"]))
        shot_rank = {r["key"]: i + 1 for i, r in enumerate(by_shots)}
        last5 = (TD.get(t) or [])[-5:]
        outs, back, gone = [], [], []
        for r in R:
            row = {k: r[k] for k in ("key", "name", "games", "missed", "mins", "fga", "ast", "pts", "startShare")}
            row["shotRank"] = shot_rank[r["key"]]
            if r["key"] not in active:
                if r["missed"] <= S["lookback"]:
                    row["game"] = r["missed"] + 1                      # tonight is his 1st, 2nd ... game out in a row
                    outs.append(row)
                else:
                    row["game"] = r["missed"] + 1
                    gone.append(row)
            else:
                miss5 = sum(1 for d in last5 if d not in r["dates"])
                if miss5 >= S["back_games"] and r["missed"] >= 1:
                    row["missedOfLast5"] = miss5
                    back.append(row)
        outs.sort(key=lambda r: -(r["mins"] or 0.0))
        teams[t] = {"out": outs, "back": back, "gone": gone, "regulars": len(R)}
    for p in players:
        if (p.proj or 0) <= 0:
            continue
        t = p.team
        T = teams.get(t) or {"out": [], "back": []}
        k = jk(p)
        H = [x for x in G.get(k, []) if x["team"] == t] or G.get(k, [])
        L5 = H[-5:]
        outs = T["out"]
        out_dates = [regs[t][o["key"]]["dates"] for o in outs]
        whole = [x for x in H if all(x["date"] in ds for ds in out_dates)] if outs else list(H)
        if outs and len(whole) < 3:                                    # too few games with all of them in: the biggest one in
            whole = [x for x in H if x["date"] in out_dates[0]]
        base_n = len(whole)
        if len(whole) < 3:
            whole = list(H)
        same = [x for x in H if outs and x["date"] not in out_dates[0]]      # earlier games with the biggest out regular out
        base_min = _mean(x["mins"] for x in whole)
        base_fga = _mean((x.get("fga") or 0.0) for x in whole)
        tot = lambda xs, f: sum((x.get(f) or 0.0) for x in xs)
        row = {"name": p.name, "team": t, "key": k, "games": len(H), "allGames": len(G.get(k, [])), "starting": p.starting, "fileMinutes": p.minutes,
               "last5Minutes": _mean(x["mins"] for x in L5), "last5Starts": (sum(1 for x in L5 if x["starter"]) if L5 else None),
               "baseGames": base_n, "baseMinutes": base_min, "baseShots": base_fga,
               "basePerMinute": (tot(whole, "dk") / tot(whole, "mins")) if whole and tot(whole, "mins") > 0 else None,
               "sameOutGames": len(same), "sameOutMinutes": _mean(x["mins"] for x in same),
               "sameOutShots": _mean((x.get("fga") or 0.0) for x in same),
               "sameOutPerMinute": (tot(same, "dk") / tot(same, "mins")) if same and tot(same, "mins") > 0 else None,
               "sameOutPoints": _mean(x["dk"] for x in same),
               "last5Points": [x["dk"] for x in L5], "last5Mins": [x["mins"] for x in L5],
               "out": [o["name"] for o in outs], "outGame": [o["game"] for o in outs]}
        row["minutesLift"] = (p.minutes - base_min) if (p.minutes and base_min is not None) else None
        out_players[_norm(p.name)] = row
    # the kinds, team by team (shots need the team's own order)
    by_team = collections.defaultdict(list)
    for nk, row in out_players.items():
        by_team[row["team"]].append(row)
    for t, rows in by_team.items():
        T = teams.get(t) or {"out": [], "back": []}
        outs = T["out"]
        top_out = [o for o in outs if o["shotRank"] <= S["shot_top"]]
        takers = sorted((r for r in rows if r["games"] >= REG_GAMES and (r["baseShots"] or 0) > 0),
                        key=lambda r: (-(r["baseShots"] or 0.0), r["key"]))[:S["shot_takers"]]
        taker_keys = {r["key"] for r in takers}
        for r in rows:
            kinds, why = [], []
            new = (r["starting"] is True and r["games"] >= REG_GAMES and r["last5Starts"] is not None
                   and r["last5Starts"] / max(1, min(5, r["games"])) <= NEW_START_SHARE)
            if new:
                kinds.append("new starter")
                why.append("a new starter (%d of his last %d started)" % (r["last5Starts"], min(5, r["games"])))
            if (outs and r["minutesLift"] is not None and r["minutesLift"] >= S["min_lift"] and r["games"] >= REG_GAMES
                    and (r["fileMinutes"] or 0) >= S["role_min"]):
                kinds.append("minutes up")
                why.append("file minutes %.0f against %.0f with them in" % (r["fileMinutes"], r["baseMinutes"]))
            if top_out and r["key"] in taker_keys:
                kinds.append("shots up")
                why.append("takes the shots: %.1f a game, top %d left" % (r["baseShots"], S["shot_takers"]))
            r["kinds"] = kinds
            r["role"] = bool(kinds)
            r["why"] = "; ".join(why) + ((" | out: " + ", ".join("%s (game %d, %.0f min, %.0f shots)" % (o["name"], o["game"], o["mins"] or 0, o["fga"] or 0)
                                                                 for o in outs)) if outs and kinds else "")
            r["absence"] = (min(o["game"] for o in (top_out or outs)) if outs else None)      # the freshest absence behind his role
    return {"teams": teams, "players": out_players, "settings": S}


def names(R):
    """The file names of every player with a role reason, for the build."""
    return [r["name"] for r in R["players"].values() if r["role"]]
