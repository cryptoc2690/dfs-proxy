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

## Found in the tool, not tested as changes

- The most-used player goes past the 55% cap in 74% of sets, because the select's second pass allows 65% (97 of 150 on 11-22 and 11-29).
- About 12 of 150 lineups are not on the QB their quota gave them.

## Open questions being worked (no build until answered)

- **Breakers.** The first breaker is in 87% of the top 50, rarely the QB, 27 of 28 in the pool, and held in 8% or less of the real 150 on 8 of 12 slates. Prompt: `NFL_Breakers_Ground_Truth_Prompt_12-04.md` (short list, depth, blocks).
- **Showdown from the ground up.** Prompt: `NFL_Showdown_Ground_Truths_Prompt_12-04.md`. No report yet.
- **Marked cores:** the three together cleared on the season yardstick but all of it was September (shadow S47: three marks in 40% of the set).

## Not covered

- 2-game slates (Dec 19): the tool only warns. Nothing tested.
- Contests other than the mini-MAX and the two 20-maxes: no standings saved. The data chat asked for one single-entry or 3-max GPP and one mid-fee contest a slate.
- Money: 20-max fields are softer; First Down is the best return, Play-Action the worst for the tool's 20.
