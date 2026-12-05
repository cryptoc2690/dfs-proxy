# NFL build list (waiting on the owner)

Nothing here gets built until the owner says so. He wants the ground truth on breakers first (12-04). Do not ask about the build; keep this list current.

The live tool is unchanged since commit 6dcbc43 (11-24): the Stage 3 build, small-slate rule, QB+3 at the file's share. Showdown runs the old build.

## Main slate: items with a report behind them

| # | Item | From | Status |
|---|---|---|---|
| 1 | **Game cut on the QB list:** only QBs from the slate's first five games (games ranked by their five best projections added up) get a quota. QB seat only. | Odds Not Winners 12-04 | Handover exists: `checkin-scripts/odds/handover/` (README, `odds_rules.py`, `check.py`, `expected/`). Not sent to the tool chat yet. |
| 2 | **A star:** keep a lineup only if one offensive player costs $7,500+. | same | same handover |
| 3 | **No lone catcher:** a QB with exactly one WR/TE needs an RB/WR/TE from the other team. | same | same handover |
| 4 | **The pick: half projected, half random** in place of highest projected first. | Ground Truths 12-03 | Later report found score order ahead on 7 slates, behind on 5: no case to change. Parked. |
| 5 | **The pieces builder** (lineups from the file's stacks and pairs, inside the pool, one open seat), as a second arm beside the live build. | Ground Truths 12-03 | Handover exists: `checkin-scripts/truths/handover/`. Not sent. |
| 6 | **Heavier QB+3 rule** (`QB3_FIRST_MAIN`, already in the tool, off). | Shapes 11-24 / audit 11-29 | Shadow. Off. |

Items 1–3 together are "the Sunday build" (a top 50 in 66% of seasons against 50%; held out about level with today's build).

## Showdown: items with a report behind them

From the Showdown Ground Truths report (12-04; 34 games, 77 contests).

| # | Item | Numbers | Status |
|---|---|---|---|
| S1 | **Captain cap from 28% to 15%.** `CAPTAIN_CAP = 0.28` becomes `0.15` in the showdown engine. One captain then holds at most 11 of our 75, 22 of the 150. Nothing else moves. | Backtest 150-max +42% against +28%; all three contests +81% against +56%. About 3 points of return outside two games. Cashes about 25% less shared. The lineups it removes returned -27% in the real entries. A lean. | Handover exists: `checkin-scripts/sdgt/handover/` (README, `cap_rule.py`, `check.py`, `expected/` for 12-3, 11-30, 11-23, 10-22). Not sent to the tool chat yet. |

Showdown shadows (logged by the data chat, not built; decided at 10 new games): the five lottery tickets off (a small drag, -48% live on 105 entries); cap at 10%; cutting lineups with any of six low-projection facts (21% of real entries, -40% against +11%); Stokastic's 150 alone in the 150-max; lineups 21-40 in both 20-maxes; high-total games (47.5+), where the build is at the field's return.

What the report says stays: the ranking, the kicker/DST game read, the shape mix, the 75/75 split, the 20-max blocks (lineups 1-20 and 21-40), fees.

Standings the data chat is missing: 11-27 DEN@PIT (all three contests), 11-29 LV@CLE mini-MAX, 11-5 mini-MAX.

## Found in the tool, not tested as changes

- The most-used player goes past the 55% cap in 74% of sets, because the select's second pass allows 65% (97 of 150 on 11-22 and 11-29).
- About 12 of 150 lineups are not on the QB their quota gave them.

## Open questions being worked (no build until answered)

- **Breakers: report in (Breakers Ground Truth, 12-05). Nothing to build from it.** What it settled:
  - True: a slate has 2-3 breakers and the top 50 hold them together (first two together in 71% of top-50 lineups; the real 150 held that pair in 0-14 lineups). A lineup with both is 3.5-5 times one. He is never under 2% owned, never under 25 points. The pool holds him (25 of 26). A lineup with the breaker and the day's sinker (the popular expensive player who fails) is worth 0.47 times the field; without the sinker 12.5 times. WR/TE breakers were held with their own QB; RB breakers as one-offs.
  - Not true: a short list that holds him (best held out: 30 names, 9 of 12 slates; 10 names, 4 of 12); anyone inside the list being likelier; going deep on a list (0 of 156 held-out sets clear); the open seat; role, matchup, Vegas, LineStar, coming off a big game.
  - Lean only (shadow S61): blocks of 15 lineups anchored on each of ten players, the rest as drawn.
  - For a builder, later (the report's own list): count pairs, not players; WR/TE candidate with his own QB, RB as a one-off; never filter the other seats to a list; keep the most popular expensive player out of part of each candidate's lineups; a way in for an untyped lead back in the file's 40.
  - Data chat is missing: weather, inactives (defence), DK player lists for 9-13 to 10-4, 20-max standings 9-13 to 10-4, and every slate from 12-06 on.
- **The winners' pile (in progress).** Prompt: `NFL_Winners_Pile_Prompt_12-05.md`. The aim is not to name the winner but to get the pile we pick from dense with top-50 lineups: a funnel of steps (pairs of could-be-breakers, the sinker hedge, WR/TE with their own QB, the game cut, a star), each judged by pile removed against winners removed, then a pick that spreads the 150 over pairs. No report yet.
- **Marked cores:** the three together cleared on the season yardstick but all of it was September (shadow S47: three marks in 40% of the set).

## Not covered

- 2-game slates (Dec 19): the tool only warns. Nothing tested.
- Contests other than the mini-MAX and the two 20-maxes: no standings saved. The data chat asked for one single-entry or 3-max GPP and one mid-fee contest a slate.
- Money: 20-max fields are softer; First Down is the best return, Play-Action the worst for the tool's 20.
