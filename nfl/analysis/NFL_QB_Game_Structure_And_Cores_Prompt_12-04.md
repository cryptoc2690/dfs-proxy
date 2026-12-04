# NFL QB Game Structure And Cores Prompt (12-04)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). You work in your own folder.**

Main slates only. Showdown has its own prompt (`NFL_Showdown_Ground_Truths_Prompt_12-04.md`).

## 0. Why this prompt

Your Ground Truths note ended on one shape: **a QB from a game with a real total, his first and second catchers, a bring-back, three or four players from that game.** It is the nearest thing to a core that NFL has. But the report then tested it mixed in with fifteen other truths, as switches on one builder. It was never taken apart on its own.

If that statement is true, I want it tested every way before anything is built on it. Same working rules as the Ground Truths prompt (the standings are the yardstick; the lines 1st, 5th, 10th, 20th, 50th, top 0.1%, top 1%; rates counted on piles against random field entries; nothing scored on a slate it was fitted on; 11-29 apart; the two biggest slates named and removed; LIVE and BACKTEST marked; a table of every bullet at the end).

## 1. How well does the structure hold, slate by slate?

Define "the QB-game block" as the QB plus every player in the lineup from his game (his catchers, his RB, the bring-backs).

For every main slate and the three-game slate, one row per slate:
1. The top 50's share with each block: QB+1, QB+2, QB+3, each with 0, 1 and 2 bring-backs. Beside the top 1%, the field, Stokastic's file and the live draw.
2. The block's size (2, 3, 4, 5+ players) the same way.
3. **Is it one shape every slate, or does it move?** Name the slates where the top 50 did not have it, and what they had instead.
4. Which catchers: first and second (by the file's usage, by projection, by price), first and third, WR-WR, WR-TE. Which bring-back: the other side's first, second, third catcher, or its RB.
5. Hold everything else level: does a lineup with the block beat a lineup without it **at the same projected points and the same ownership sum**? I want to know the block is the cause and not just a sign of a better lineup.

## 2. Which game, and how many games?

1. On each slate, how many different QB games are in the top 50? Is the top 50 one or two games, or spread across the slate?
2. Rank the slate's games before lock by total, by the field's ownership, by the file's usage, by my pool (how many typed players are in it). Which ranking, if any, finds the games the top 50 came from? Your note said the highest total does not. Does anything?
3. How should a set of 150 spread its blocks across games: even, by the field's share, by the file's share, by my pool's weight? Test each.
4. Within the winning game, did the top 50 stack the favourite, the underdog, or both sides?

## 3. The block, tested each way

Take the block as the only rule and leave the other five seats alone. Score piles, then 150s and 20s.

**Our own lineups**
- the live draw, as it is;
- the live draw, keeping only lineups with the block (QB + first and second catcher + one bring-back);
- the live draw, block forced on every lineup, other seats drawn as now;
- the same with the block at the top 50's own mix (the rates from section 1) instead of forced.

**Stokastic's lineups**
- the file, plain;
- the file's lineups that hold the block;
- the file's lineups that hold the block and have at most one player outside my pool.

**The field** (not knowable before lock, as the ceiling)
- field lineups with the block against field lineups without.

**The block as the core, the rest swapped**
- take each block the file or the draw uses often, and build the other five seats many ways around it (from my pool, from the file's most used players, at random within salary). How much does the rest of the lineup matter once the block is right?
- when a block hit (its QB game was in the top 50), what share of lineups holding that block reached each line? What killed the ones that did not: one seat, or several?

Answer directly:
1. Does the block by itself lift a pile over the field? By how much, on how many slates, and what is left without the two biggest?
2. Is it better drawn by us or taken from Stokastic's file?
3. Forced, at the top 50's mix, or left alone?
4. On 11-29, alone.

## 4. Player cores

A separate, shorter question. A "core" here is a fixed group of players put in a large share of the set, whatever the QB.

1. **My own cores.** I mark core players with an X on my sheet each week. For every slate where you have my sheet or my typed cores: how often was each core player in the top 50, the top 1% and the field? Were my cores better than the rest of my pool? Tell me which weeks you are missing and I will send the sheets (at most 5 files at a time).
2. **Core size.** Test a core of 1, 2, 3 and 4 players, held in 40%, 60%, 80% and 100% of the set. Choose the core each way: my marked cores; the file's most common pair, three and four; the most owned players; the best projected value.
3. For each: the lines, the return, the slates it helped and the slates it sank. A core is all or nothing by slate, so show the spread, not only the mean.
4. Is any core setup ahead of no core at all, held out?

## 5. What I want back

- `NFL QB Game Structure Report.md`: short, plain words, answers first, with the slate-by-slate table from section 1 near the top. An appendix with every table.
- If the block clears, say exactly how it should go into the builder you handed over (which switch, what setting), and update the handover with new check lineups.
- The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
