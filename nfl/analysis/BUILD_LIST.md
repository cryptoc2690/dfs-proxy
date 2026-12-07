# NFL build list (waiting on the owner)

Nothing here gets built until the owner says so. He wants the ground truth on breakers first (12-04). Do not ask about the build; keep this list current.

**Built 12-05 (owner sent the handover): the pile build is live for main slates of 5+ games.** Source = the draw as drawn; the eight-step list; a random 150 in fixed shares by QB; a 20-max = the highest projected of its own 8,000; every contest its own draw. Proved against the handover script (same pile fingerprint, every contest pick for pick). 3-4 game slates and the "Previous build (Nov 24)" tick box run the old build (byte-identical). Showdown unchanged. See README "The pile build, Dec 5". Main-slate items 1-3 below are inside it; items 4-6 are superseded or parked.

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
- **The winners' pile: report in (12-05). Nothing built.** The funnel as measured, a fixed list, nothing fitted:
  1. QB in one of the first five games (by the five best projections);
  2. a player at $7,500+;
  3. no QB with one catcher and no bring-back;
  4. no QB with his own RB;
  5. two or more could-be-breakers (pool x the file's 40 most used);
  6. at most three seats under 5% (do not tighten);
  7. at most one of the three most owned RB/WR/TE at $7,500+;
  8. a could-be WR or TE in the QB's game.
  Then draw the 150 **at random** from what is left.
  - Numbers (backtest, a plain 150, season top 50 / top 5): live draw's kept pile 59% / 11% -> 78% / 19% after the list; builder's pile 45% / 5% -> 67% / 10%. The field 35% / 4%. Real entries: no top 50 in twelve slates.
  - The live pile's gain rests on 11-1 and 10-4 (middle slate 1.2x the field); the builder's pile's gain is broad (middle slate 1.6x -> 2.6x).
  - **The pick:** no pick beat a plain random 150. Highest projected first held no top 50 on any slate from any pile. The live pick's own sets held a top 50 in 3 of 144 against 7.4 expected from a random draw of the same pile (shadow S70).
  - Do not add: fewer punts than three; no RB from the QB's game; none of the most owned expensive players; a projection or ceiling cut inside the pile; any cut-off fitted to these slates (every fitted funnel fell below its start held out).
  - Needs 8-9 new main slates to be sure. Send standings and the build's files for every main slate from 12-06 on.
- **Where the pile comes from, and the pick: report in (12-05). Nothing built.** In plain steps, for later:
  - **Source:** one, the live draw taken as drawn, before its own keep rules (the ownership window and under-5% limits lower the middle slate: 2.23x against 1.27x after the list). Many seeds, so the list leaves 100,000+.
  - **What carries a pile:** the cap spent (2.5x), a stack and bring-back asked for (3.4x; never a bring-back 1.44x, always 2.56x), the winners' players in the pool. Player weights do not matter (4-6% a step).
  - **The list:** the eight steps, unchanged. Nothing to add.
  - **The draw (owner's call):** random 150 in fixed shares by QB = top 50 8.7% of sets, a losing season 44%. The live pick = top 50 6.5%, no 1st or top 5 in 1,440 sets, 14 more cashes a slate, a losing season 17%. Two contests of one kind: two separate draws. A 20: its own draw, or the 20 highest projected if a floor is wanted; not the live pick's quotas scaled to 20.
  - **The open seat:** 36% of real top-50 lineups were wholly inside the pool; one open seat reaches 79%. The builder's steadiness comes from it. Second source only if the aim is fewer slates with nothing (shadow S79).
  - **2025 check (ten slates, stand-ins for pool and projected ownership):** the live draw's kind about level with the field (1.0-1.4x, middle week 0.65-0.88x); the list 1.37x on the field and no lift on made piles; the game cut 0.97x. Nothing from 2026 is confirmed there.
  - **More data:** the 2025 projections and lineups files are not available (12-05), so 2025 stays in stand-in form and is an upper reading, not a clean check. The only clean test is new slates: send standings, the build log and `typed.json` for every main slate from 12-06 on (shadows S74-S81).
- **LineStar and every way to thin the pile (in progress).** Prompt: `NFL_LineStar_And_Thinning_The_Pile_Prompt_12-05.md`. LineStar was tested for naming breakers and as a projection (nothing), never as a cut on the pile; NBA found a Consistency cut and a gap cut. Also asks for the inventory of every cut tried and untried. The owner's last question before building. Owner's choices so far (12-05): top 50 over cashes; random 150 for the 150-max; the 20 highest projected for a 20-max is the middle ground. A handover of the 12-05 plain steps still has to be asked for.
- **The open seat: report in (12-05).** The seat spread through the draw: no (0 of 18 rules pass; it pushes out lineups that were winning). Built 12-06, display only: a line on the main-slate page, "Lead backs off your sheet (projected 5%+)" (a lead back = his team's highest projected RB with the next RB at 60% of his projection or less). It changes no lineup.
  - **Built 12-06: the second set is ON (`SECOND_SET = 20`).** 130 from the pile plus 20 holding a named lead back; nobody named = the Dec 5 build byte for byte. Proved against the Open Seat handover script (pile, second pile and every contest pick for pick). A lean: grade it on new slates (the data chat's S92).
  - The data chat asks: were Stevenson (11-29), Warren (11-1) and Javonte Williams (10-4) left off the sheet on purpose, or not seen?
- **Built 12-06:** names spelled two ways by Stokastic and DraftKings are matched (team, position, salary, last name); a sheet name that matches nobody gets a did-you-mean. The page was cleaned up to match the pile build (caps and minimum boxes hidden on a main slate, one fallback tick box, the steps in plain words, the results header as a list).
- **12-06, the first live slate of the pile build (owner's read, 12-07):** the mini-MAX got the money back; the 20-maxes lost nearly all of it, each sitting on one weak QB. **The owner wants a different 20-max pick.** Prompt: `NFL_12-06_Review_And_The_20-Max_Pick_Prompt_12-07.md` (grade 12-06, then picks that keep the 20 spread over QBs). Nothing built yet. Also open: `NFL_Sheet_Or_Sheet_Plus_YouTube_Prompt_12-06.md` (do the YouTube tier adds help the pool).
- **Marked cores:** the three together cleared on the season yardstick but all of it was September (shadow S47: three marks in 40% of the set).

## Not covered

- 2-game slates (Dec 19): the tool only warns. Nothing tested.
- Contests other than the mini-MAX and the two 20-maxes: no standings saved. The data chat asked for one single-entry or 3-max GPP and one mid-fee contest a slate.
- Money: 20-max fields are softer; First Down is the best return, Play-Action the worst for the tool's 20.
