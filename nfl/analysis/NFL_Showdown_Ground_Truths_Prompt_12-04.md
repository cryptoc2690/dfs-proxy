# NFL Showdown Ground Truths Prompt (12-04)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). You work in your own folder and hand over a script only if something clears.**

## 0. Why this prompt

Every review since November has been about the main slate. Showdown has not been looked at. It has been doing all right, so it was left alone: the tool still runs the old build there (a simulation ranks the lineups, 75 of the 150 are ours and 75 are Stokastic's, and the 20-maxes take lineups 1–20 and 21–40 of our ranking).

"Doing all right" is not the same as checked. I want the same method used on the main slate: **what do the real winners look like, and is the build reaching them?** Do not start from the tool's rules. Do not protect them either. If showdown is fine as it is, say so with the numbers.

Working rules as in the Ground Truths prompt:
- the real standings are the yardstick;
- the lines 1st, 5th, 10th, 20th, 50th, top 0.1%, top 1%;
- three goals side by side: a chance at first, cashing high, and profit by the payout ladders;
- every result beside the plain baselines (a random draw from the real field; Stokastic's file as it comes);
- rates counted on piles where the place lines read near zero;
- nothing scored on a game it was fitted on;
- LIVE and BACKTEST marked;
- the two biggest games named and removed;
- the plan written before any count;
- a table of every bullet at the end.

**Showdown is different from main in one big way: copies.** A winning showdown lineup is often shared many times. Every count has to be split: a finish on a lineup entered k times in the contest counts 1/k, and money is what the split pays.

## 1. What is on hand, and the record so far

1. Every showdown game you have: the date, the teams, which contests have standings (the 150-max, the 20-maxes), and which have Stokastic's projections and lineups files, and my entries.
2. **My real record, LIVE:** by contest type, the lines reached, the return, the games in profit, and what is left without the two biggest. Beside the field's.
3. The same record split into our half and Stokastic's half of the 150. Which half has been doing the work?
4. How sure anything can be on this many games.

## 2. The ground truths

The real top 50 of every contest, beside the top 1%, the field and the bottom half. Only what is known before lock. For each: the range, how many games it held on, how many times more often than the field, and whether it is about winning or only cashing.

**The captain**
- position, price, ownership, projection rank;
- favourite or underdog side;
- how often the captain is the most owned captain, the second, a low-owned one;
- a QB captain against a pass catcher, an RB, a kicker or a DST.

**The split and the shape**
- 5-1, 4-2, 3-3 between the two teams, and which side has more;
- the captain with his QB, the QB with his catchers, how many from one passing game;
- kickers and DSTs: how many, and when (by the game's total and spread);
- the cheap seats: how many players under $2,000, under $1,000, and who they are (a backup, a third receiver, a kicker).

**Salary and ownership**
- salary left: the range, and whether leaving more is a winning shape here (it is where copies are avoided);
- ownership sum, and players under 5% and under 2%;
- the game's total and spread: does the shape of the winners change with them (a blowout, a low total, a shootout)?

**Copies**
- how many times each top-50 lineup was entered;
- what the most copied lineups have in common, before lock;
- does Stokastic's Dupes column find them?
- the winners that were entered once: what made them unique (a cheap seat, salary left, the captain)?

**Stokastic's file and my pool**
- is the top inside the file? The best file lineup beside each line, and file lineups at or over each line against the same number of field entries;
- players outside my pool in the top 50.

Then one page: **the showdown ground truths**, strongest first, with the ones that did not hold listed as not true.

## 3. Is the build reaching them?

For each game, score piles and then the 150 and the 20s:
1. The tool's build as it is (LIVE where it was entered, BACKTEST otherwise).
2. Our half alone, and Stokastic's half alone.
3. The split: 150 / 0, 75 / 75 (today), 0 / 150, and in between.
4. The simulation ranking against a random pick from the same candidates, and against highest projected first.
5. A builder made only from the ground truths in section 2, each truth its own switch.
6. The baselines.

Answer directly:
1. Is today's showdown build ahead of the field, and by how much?
2. Is any part of it doing nothing, or hurting?
3. Does anything beat it by my rule (ahead at one line or more and behind at none)?

## 4. The 20-maxes and two contests of one kind

1. The 20-maxes take lineups 1–20 and 21–40 of our ranking. Test that against: the same 20 in both; a random 20 each; the top 20 by the truths; 20 from Stokastic's file.
2. Is showdown better in the 150-max or the 20-maxes, by the money? Should fees move?

## 5. By kind of game

Split everything in sections 2 and 3 by:
- the total (high, middle, low) and the spread (close, lopsided);
- prime-time single games against a showdown cut from a bigger day;
- the contest's size.

Does one build suit every game, or should the tool read the game and switch?

## 6. What I want back

1. **First, a short note:** section 1 (the record) and section 2's one page of truths.
2. `NFL Showdown Ground Truths Report.md`: short, plain words, answers first. An appendix with every table.
3. A build list, or "showdown stays as it is" with the numbers that say so. If something clears: a handover with one script, the exact lineups on check games, and a check script.
4. What you are missing that I can send (at most 5 files at a time).
5. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
