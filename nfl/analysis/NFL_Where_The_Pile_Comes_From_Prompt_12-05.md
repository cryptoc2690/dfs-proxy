# NFL Where The Pile Comes From, And The Pick Prompt (12-05)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). No handover and no build named this round.**

Main slates. The same bar as the Winners' Pile round: density of the pile at each line, times the field; what a plain 150 gets in a season; held out; no single slate decides; the middle slate and "without its two biggest" beside every mean.

## 0. Why this prompt

The Winners' Pile report left two things open, and they are one question:

1. **The starting pile matters more than the funnel.** The same eight steps took the live draw to 4.26x, the builder to 2.69x, the field to 2.20x, the file to 1.99x. The order never changed. But the live draw's lead is one slate (11-1: half its winners; middle slate 1.2x), and the builder's is broad (middle slate 2.6x after the list). So **I do not know which pile to start from**, and nobody has asked what makes a starting pile good.
2. **The pick.** No pick beat a plain random 150. Highest projected first held no top 50 on any slate from any pile. The live build's own pick held a top 50 in 3 of 144 sets against 7.4 expected. My real entries: none in twelve slates.

You cannot pick without a pile, and a pick is only as good as the pile under it. So: **where should the list of lineups come from, and how should 150 be taken from it?**

## 1. What makes a pile good?

Before testing new sources, take apart the ones on hand. The live draw, the builder (switches off), Stokastic's file, the real field, and every valid lineup from my pool.

1. For each, what is it made of: how players are weighted (projection, ownership, the file's use), how the QB and stack are chosen, how many QBs, salary left, the ranges it keeps, how many different players and pairs it reaches.
2. **Why is every valid lineup at 0.15x and the live draw at 2.3x?** Walk from one to the other one change at a time (the cap spent, projection in the top few percent, the stack, the bring-back, the QB quotas, the ownership window, the under-5% limits). Which changes carry the density? Your report says the steps that work on every valid lineup are "the ones that make a sensible lineup". List them with their lift, in order, until you reach a built pile.
3. **Why is the live draw's lead one slate?** On 11-1 it held 124 of its 249 winners. What did it do on that slate that the builder did not, and is that a property of the draw or luck?
4. **Why is the builder steadier?** What in how it is made (the file's stacks and pairs, ownership weights, one open seat) gives it winners on every slate?
5. The live draw and the builder have their winners on different slates. How much do the two piles overlap, lineup for lineup and winner for winner?

## 2. Other places to get the list

Make each of these as a pile in your folder (10,000+ lineups a slate, from what is known before lock), and score it the same way: density at each line, the middle slate, without its two biggest slates, winners and slates with none, what a plain 150 gets in a season. Then the same after the eight-step list.

**Mixes of what we have**
- the live draw and the builder together, half and half, and joined;
- either one with Stokastic's file lineups that have at most one player outside my pool;
- the field's kind of lineup: drawn by projected ownership with the field's own shape mix.

**The same draw, weighted differently** (one change at a time on the live draw and on the builder)
- players weighted by projection squared (today), by projection, by projected ownership, by the file's use, evenly;
- by each player's chance of a breaker-sized game (25 points and 3.5 times salary: your calibrated number);
- QBs by quota (today), evenly over the first five games, by ownership.

**New sources**
- **Simulated slates.** Draw each player's points many times from his projection and spread (with teammates and opponents moving together the way real box scores show: QB with his catchers, a bring-back, a DST against the other offence). For each simulated slate take the best lineup, or the best few, under the cap from my pool. The pile is those lineups. This is a pile of "lineups that win some version of the slate", not "lineups with high projections". Try it with and without the correlations, and with the spread widened as your calibration needed (1.4 times).
- **Stokastic's file, re-ranked** by its own columns (its simulated return, its top-finish figures, its Dupes), then cut by the list.
- **The best accounts' kind of lineup.** You found the ten best real 150-max accounts run about 2x held out. What do their lineups have in common that a draw could copy (shape, depth, players reached, salary left), without copying their players?
- anything else you can think of that makes a list of lineups before lock.

Answer directly:
1. Which source gives the densest pile on the middle slate, not only the mean?
2. Which is steadiest: fewest slates with no winner?
3. Does any mix beat both of its parts?
4. After the eight-step list, does the order change?
5. Is there one source I should start from, or two to split the set between?

## 3. The pick, from each pile

From the best two or three piles in section 2, after the list. 120 sets a slate, as before.

1. **Why does picking by score lose the top 50?** You said it "piles the set onto fewer lineups' worth of players". Show it: players reached, pairs reached, the share on the most used player, for a random 150, the live pick and highest-projected-first. Is it the concentration, or is high projection itself a mark against a top-50 finish inside a pile?
2. **The trade, shown in full.** Random against the live pick against half and half: a 1st, a top 5, a top 50, top-0.1% lineups, top-1% lineups, the return, the middle season, the chance of a losing season. I want to see exactly what the score pick buys (cashes) and what it costs (the top 50).
3. **Random with guards.** A plain random draw can come out lopsided by luck. Try random with: no lineup twice; no player over 40%, 50%, 60%; every QB the pile holds given at least a few lineups; the set's players reached held near the pile's own. Do the guards cost anything?
4. **How much does one random draw differ from the next?** Across the 120 sets from one pile on one slate: the spread in top-50 chance and in return. If one draw is very different from another, say how to draw so the set is a fair sample of the pile (for example, stratified by QB, by game, by pair).
5. **Two contests of one kind,** and the 150 beside the 20s: the same draw, separate draws, or the 20 as a sample of the 150?
6. **The 20-max.** A plain 20 is a tiny sample. From the same piles: random, stratified, by score. What does a 20 need that a 150 does not?

## 4. More data: last season, and box scores

You said there are no 2025 standings on file, and twelve slates cannot choose between cut-offs.

1. **Last season from me.** I will try to get it. Tell me exactly what would help, in order of worth, for one slate: which files (the projections file, the lineups file, contest standings, which contests), and what each one unlocks. Say what can be done with standings alone if the projections are gone, and with projections alone if the standings are gone.
2. **Box scores: pull them yourself.** You already pull ESPN box scores. Pull every NFL game of last season and this one (and earlier seasons if it is cheap). No ownership or salary is needed for these, so do them now if they matter anywhere:
   - **breaker-sized games:** how often a player reaches 25+ DraftKings points, by position, role and usage; how many a slate has; how often two come from one game;
   - **what moves together:** QB with his first, second and third catcher; the bring-back; RB with his own DST; a DST against the other QB. Real correlations for the simulated-slate pile in section 2, and a check on the stack rules;
   - **the spread:** is the projection file's Std Dev right by position, and does the 1.4 widening hold on a full season?
   - **how the slate is won:** from box scores alone, the best possible lineup each main slate (with DraftKings salaries if you can find them, without if not): how many players from one game, the stack shape, how many 25+ games it holds. Two seasons of this is 35 slates of "what the perfect lineup looked like", beside our twelve.
   - anything else box scores can answer about breakers that twelve slates could not: repeats, coming off a big game, the matchup, early season against late.
3. Salaries and ownership for past seasons: say whether any public source has them (DraftKings salary history is published in places). If you can pull salaries, the "best possible lineup" and "valid lineup" counts become real for every past slate.
4. Say plainly which findings so far would be checked by more data, and which would not change whatever it shows.

## 5. What I want back

1. `NFL Where The Pile Comes From Report.md`, short and plain. **Start with one page:**
   - what makes a pile good (section 1), in a few lines;
   - every source in one table, with the middle slate beside the mean;
   - the pick trade in one table;
   - what the box scores showed;
   - what is not known.
2. An appendix with every table.
3. **No build and no handover.** At the end, in plain steps for later: where the list should come from, the list of cuts, and how to draw.
4. What you need from me (at most 5 files at a time), with last season's wish list from section 4.
5. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
