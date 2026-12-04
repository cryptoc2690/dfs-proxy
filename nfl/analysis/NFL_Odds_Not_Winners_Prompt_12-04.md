# NFL Odds, Not Winners Prompt (12-04)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). You work in your own folder and hand over a script.**

Main slates. Showdown has its own prompt.

## 0. Why this prompt

The QB Game Structure report got to the right yardstick in its last follow-up: **the tool does not have to name the winner. It has to raise the odds that the set holds a 1st, a top 5, a top 50, by not spending lineups where those almost never come from, and by covering the places they do come from.** That direction is now the whole job. This prompt finishes what that follow-up started and fixes six gaps.

It ends with **one build to run this Sunday.** Not two candidates and a list of switches.

## 1. Two changes to how things are judged

**1. Season odds, not "ahead on 8 of 11 slates".** That rule marks down anything that is all or nothing by slate. But a first place is an all-or-nothing event. My three marked cores in every lineup averaged 3.7 top-1% lineups per 150 against 2.1, and were marked down because 7 slates sank. Judge every build, cut and core by:
- the chance, over a season of 17 main slates, of at least one 1st, one top 5, one top 50, and how many top-0.1% lineups;
- the expected return, and the chance of a losing season;
- the worst five-slate run.

Get these by resampling the slates. Show the ranges. "Ahead / behind by slate" stays in the tables as information, not as the bar.

**2. 11-29 is not a veto.** It is one slate, and an odd one. It counts as one slate of twelve, the same weight as any other. Nothing passes or fails because of it alone. The same goes for any single slate from here on. Re-read the block, the four switches and the game cut with 11-29 as an ordinary twelfth slate and say what changes.

Everything else stays: the standings are the yardstick, rates counted on piles, LIVE and BACKTEST marked, the plan written first, every result beside the field, a table of every bullet.

## 2. Who broke the slate? (you may be reading the wrong player)

Your reports centre on the QB: "one QB holds 62% of the top 50". I think that may be the wrong read. On 11-29 the player who broke the slate, to my eye, was **Rhamondre Stevenson: an RB, 6% owned, not in my pool, 45 points.** The QB in those lineups may have been along for the ride. The data may still point to the QB as the place to start, but check it from this angle.

For every slate:
1. **Name the breakers from the standings, any position.** The players whose points made the top 50: held by the top 50 far more than by the field, and scoring far over what their salary pays for. Rank them by how much of the top 50's lead over the field each one explains.
2. **Was the breaker the QB, one of his catchers, the bring-back, or a player outside the QB's game** (a lone RB, WR, TE, DST)? Count it by slate.
3. Redo the "one game holds 68% of the top 50" count for the breaker instead of the QB. Is the top 50 gathered around a QB game, or around one player with different QBs behind him?
4. **Take the breaker away:** among field lineups that all held the breaker, does the QB game still separate the top 50? And among lineups in the right QB game, does holding the breaker?
5. For each breaker, before lock: position, price, ownership, projection, points per $1,000, role (lead back, a teammate out, a new starter), his game's rank, in my pool or not, in Stokastic's file and how often.
6. **Where do breakers almost never come from?** That is a cut. Where do they come from more than the field expects? That is where to spread. Positions, price bands, ownership bands, roles, games.
7. How many breakers on each slate were outside my pool, and what would one open seat have had to be to hold them?

## 3. Every cut on the odds yardstick

You measured one cut this way (the weaker games). Do it for all of them, the same table for each: **the share of lineups thrown away, how often those lineups reached each line, how often the kept ones did, and what a 150 and a 20 gain.**

Cuts to measure:
- the QB from the slate's weaker games (done: keep it in the table);
- the QB with his own RB;
- one catcher and no bring-back;
- no player at $7,500 or more;
- a jumble (16+ three-player combinations the file never uses);
- three or more players outside my pool, and two or more;
- a QB whose game total is under 44;
- an RB who is not his team's clear lead;
- four or more players beyond the file's 40 most used;
- none under 5%, and four or more under 5%;
- the first third of QBs by points per $1,000 (your value lean);
- anything section 2 turns up about where breakers never come from.

Then:
1. **Stack the cuts.** Add them one at a time, strongest first, and show the odds after each. Where does adding another stop helping, or start throwing away winners?
2. For each cut, the slate it cost the most on, and what it cost.
3. The same cut made at random, as you did for the game cut, so I can see which are real.

## 4. Coverage: how many, and how deep

If the breaker and the QB cannot be named, the lever is coverage.

1. After the cuts, how should 150 lineups be spread: how many QBs, how many lineups on each? Test 6, 8, 10, 12 and 15 QBs, spread evenly and by the builder's own weights.
2. The same for the players section 2 says breakers come from: how many different RBs, WRs and TEs should a 150 reach, and at what least share, so that a breaker is in enough lineups to matter?
3. **The floor.** A breaker in 3 of 150 lineups is not covered. What is the least share of the set a player needs for the set to have a real chance at a top 50 when he hits? Use that to set a floor for every pool player the cuts leave in.
4. The other side: the ceiling. Is there a share past which more lineups on one player stop adding odds?
5. My marked cores, on the season yardstick from section 1: 1, 2 and 3 of them, at 40%, 60%, 80% and 100%. Not "ahead on how many slates": the season odds, the return, and the chance of a losing season.

## 5. Which contests

For the same total entry fees on a slate:
1. The 150-max mini-MAX, the 20-maxes I enter now, and any other DraftKings GPP whose standings you have or I can send (smaller fields, single entry, 3-max, higher fees).
2. For each: the field's softness (a random mini-MAX entry scored there), the build's odds at each line, and the return.
3. The mix of contests that gives the best season odds of a first or a top 5, and the mix that gives the best chance of a winning season. They may be different. Show both.
4. Tell me which contest standings to save from now on to answer this better (at most 5 files a slate).

## 6. One build for Sunday

Put it together: the builder, the cuts that held, the spread and floors from section 4, and the pick.

1. **Name one build.** Say what it is in ten lines or fewer.
2. Its season odds, return and chance of a losing season, beside the field, the live build as it is, and what I really entered.
3. What it gives up, and the kind of slate it loses on.
4. What I should watch for on Sunday that would mean it is off.
5. **The handover:** one script (projections file, lineups file, DK entries file, my typed pool, the LineStar file), the exact lineups on check slates, a check script. If it is the live draw with cuts and a different pick, say exactly which settings, so the tool chat can match it pick for pick.

## 7. What I want back

1. **First, a short note: section 2.** Who broke each slate, and whether the QB is the right centre.
2. `NFL Odds Not Winners Report.md`: short, plain words, answers first, the Sunday build near the top. An appendix with every table.
3. The handover.
4. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
