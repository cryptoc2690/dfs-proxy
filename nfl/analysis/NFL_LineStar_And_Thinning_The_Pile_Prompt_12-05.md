# NFL LineStar, And Every Way To Thin The Pile Prompt (12-05)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). No build named. If a cut holds, add it to the plain steps; the handover of the 12-05 steps is a separate ask.**

Main slates. The same bar as the Winners' Pile round: a cut is judged by the share of the pile it removes against the share of the pile's top-50 lineups it removes, the density before and after, the middle slate and "without its two biggest" beside every mean, the same cut made at random, and held out. 2025 apart, in stand-in form.

## 0. Why this prompt

I am fine with the eight-step list and a random draw. My last question before building is: **have we looked at every way to get the drawn lineups down?**

One place has not been looked at this way: **the LineStar file.** It has been tested for naming the breaker (nothing) and as a replacement projection (lost or tied). It has never been tested as **a cut on the pile**: lineups to throw away because of what LineStar says about them, or because of where LineStar and Stokastic agree or disagree.

The NBA chat did exactly this last week and found two cuts (read `NBA LineStar By Slate Size Report 12-05.md` and the Dead Players report in `NBA Results 1` for how they are written):
- **a Consistency cut:** the quarter of the pile it removes held 0 of the 18 pile lineups at or over the 5th-place line, and it won on every slate size;
- **a gap cut** between the two sources, which won on larger slates and lost on small ones.

Nothing from NBA carries over by name. Carry over the question: **is there a part of the pile that LineStar marks and that almost never wins?** Either direction: a mark that says throw away, or a mark that says keep.

## 1. What the LineStar file holds, and how it compares

1. Which slates have a LineStar file saved before lock (2026 and 2025).
2. Column by column (Projected, Ceiling, Floor, Consistency, ProjOwn, Consensus, Leverage, Safety, AlertScore, SIC, OppRank, StartingStatus, Depth, the Vegas columns): what it is, its range, and how closely it follows something in Stokastic's projections file. Which columns are new information and which are Stokastic's numbers again?
3. Where the two sources agree and disagree, player by player: projection, ownership, ceiling, floor. How big the gaps run, at which positions and prices, and how the players in each kind of gap actually scored (points over projection, breaker-sized games, busts). Both directions: LineStar higher, and Stokastic higher.
4. When the two sources agree a player is good, is he better than when only one says so? When they agree he is bad?

## 2. LineStar as a cut on the pile

On the live draw as drawn, the builder's pile, the real field and Stokastic's file, before and after the eight-step list.

For each LineStar column and each gap, turn it into something about the **lineup**:
- the lineup's sum or average;
- its worst player (lowest Consistency, lowest Safety, lowest Floor);
- how many of its players are under a line (two or more players with Consistency under some number; any player LineStar projects well under Stokastic);
- how many of its players the two sources disagree on by a lot, and in which direction;
- whether its QB, its stack or its lone seats are the ones marked.

Then cut the pile each way, **both directions** (throw away the low end, throw away the high end), at a few plain cut-offs (the bottom quarter, the bottom tenth; a count of 1, 2, 3 players).

In particular:
1. **The NBA Consistency cut, as NFL would write it.** The quarter of the pile LineStar's Consistency marks lowest: how many of the pile's top-50 lineups were in it?
2. **The gap cut.** Lineups leaning on players where LineStar's projection is well under Stokastic's; and the reverse.
3. **Agreement.** Lineups made only of players both sources like, against lineups with one, two, three players only one source likes.
4. **Ownership gaps.** Lineups whose players LineStar expects to be much more owned, or much less owned, than Stokastic does. If the two ownership numbers bracket the real one, does the lineup's real ownership sit where the top 50 sits?
5. **Floor and Safety.** A lineup with a seat that has almost no floor: is that a dead lineup, or is it where the cheap breakers come from?
6. **OppRank and matchup,** as a lineup count (how many players face a soft or a stingy defence).
7. **Starting status and depth,** as a check: any lineup holding a player LineStar does not list as a starter.

For every cut: pile removed, winners removed, lift, the middle slate, without its two biggest, the same cut at random, held out, and the 2025 reading where a LineStar file exists (say if none does).

Answer directly:
1. Is there a LineStar cut that removes a real share of the pile and almost none of its winners?
2. Does it still do anything after the eight-step list, or does the list already cover it?
3. Does it depend on slate size, as NBA's did?
4. Which direction: does disagreement between the sources mark a lineup as dead, or as live?

## 3. Every other way to thin the pile: what is left untried?

You have now tested a long list of cuts. Make the full inventory so I can see it in one place.

1. **One table of every cut ever tested on a pile,** across all the reports: what it is, the verdict (real, not told apart, loses), its lift, where it is written up.
2. **What has not been tried.** Go through what is knowable before lock and list anything never tested as a cut. To start the list:
   - LineStar (this prompt);
   - Stokastic's own lineup-level columns for lineups we draw (can our lineups be scored the way the file's are: its simulated return, its top-finish figures, its Dupes)? On 2025 its simulated return sorted the field into tenths from 1.84x down to 0.10x. That is the strongest single sort in any report. Can it be worked out before lock for a lineup we draw, and does it then thin our pile?
   - the lineup against the file: how many of its pairs and three-player groups the file uses, how close the nearest file lineup is;
   - how copied the lineup is likely to be (small slates most of all);
   - salary shape, by position (where the money sits);
   - the correlations from your box-score work: lineups that hold two WRs of one team, a DST against their own QB's opponent, an RB with his own DST, and so on. The box scores gave the real numbers; were they ever used as cuts?
   - late news: players whose status or projection moved in the last hour;
   - anything else.
3. Test the untried ones the same way as section 2.
4. **Then the stack again, with nothing fitted:** the eight steps, plus any new cut that is real against random on at least two piles. What does the pile look like, and what does a random 150 from it get in a season? Do not tune cut-offs. If nothing new is real, say the list is finished.

## 4. What I want back

1. `NFL LineStar And Thinning The Pile Report.md`, short and plain. **Start with one page:**
   - what LineStar adds that Stokastic does not have, if anything;
   - any LineStar cut that holds, with its numbers;
   - the inventory: what has been tried, what had not, and what the new tests showed;
   - the final list of cuts, or "the list is finished at eight".
2. An appendix with every table.
3. No build. If the plain steps change, write them out again in full so the handover can use them.
4. What you need from me (at most 5 files at a time).
5. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
