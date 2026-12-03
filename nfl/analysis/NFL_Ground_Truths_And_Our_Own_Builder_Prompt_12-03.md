# NFL Ground Truths And Our Own Builder Prompt (12-03)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). You work in your own folder and hand over a script (section 7).**

## 0. Why this prompt

The From Zero report answered "does the NBA build carry over to NFL?" The answer is no, and that is settled: do not re-test picking from Stokastic's file.

But that round tested NBA's **answer**, not NBA's **method**. The method is: find the ground truths about real winners, then make the simplest builder that reaches them. We never got the NFL ground truths, and we never built from them. This prompt is that.

**The live build has lost. It is not the thing to beat or to protect.** It is one row in the tables, beside the field.

Three things in your own report point at a builder nobody tested:

1. **Winners are made of the file's pieces, but the file does not hold them.** Every winning player was in the file, almost every winning pair is a pair the file uses, and the closest file lineup had 5 or 6 of the 9. You called it "a size problem" and stopped. You only tested changing one or two seats of a file lineup. **Nobody tested building new lineups out of the file's common pairs and stacks.**
2. **Winners have a shape the field and the file do not.** 1.60 pass catchers with the QB (field 1.29), 0.78 bring-backs (0.57), 0.91 of the file's five most common pairs (0.58), 0.9 players outside my pool (1.1), almost never the QB's own RB. These were tested only as filters on file lineups. **They were not tested as the recipe for a builder.**
3. **The pile is good and the pick may be wasting it.** The live draw's candidates had 27 lineups at 20th place or better against 9.9 expected. A random 150 from that pile beat the live build at 20th place (0.46 against 0.12) and on return (+17% against −9%). The pick by projection wins the top 0.1% and gives up the place lines. I was never shown that as a choice.

Do not let these three steer the answer. They are where to look first. If the standings say something else, say that.

## 1. Working rules

The same as the From Zero prompt (the standings are the yardstick; describe the winners first; every result beside the plain baselines; LIVE and BACKTEST marked; the two biggest slates named and removed; the plan written before any count; a build always comes back; each change its own switch; a table of every bullet at the end).

Changes for this round:
- **The lines:** 1st, 5th, 10th, 20th, **50th**, top 0.1%, top 1%. NFL fields are big, so the top 50 is the group to describe.
- **Three goals, shown side by side, never one in front:** a chance at first; cashing high (the top 50 and the top 0.1%); and being in profit over the slates (return by the payout ladders).
- **Because every place line reads near zero on twelve slates, count rates on piles.** For any builder, draw a big pile (10,000+ lineups) and count how many reach each line, against the same number of random field entries. Then say what a 150 and a 20 drawn from it can expect.
- **Nothing is scored on a slate it was fitted on.** Every range and every setting comes from the other slates. 11-29 is kept apart as the one unseen slate, and every slate from now on is LIVE.

## 2. The ground truths

From the standings: the real top 50 of every contest, every main slate (the 150-max and the 20-maxes; the three-game slate apart). Only what is known before lock. For each item give the top 50, the top 1%, the field, and the bottom half, so it shows what separates the top from a lineup that merely cashed.

**The skeleton**
- the QB: his price, ownership, rank among the slate's QBs by projection and by the file's usage;
- his pass catchers: how many, and which (his 1st, 2nd, 3rd most used in the file; WR or TE);
- the bring-back: how many, which player on the other side;
- the game: its total, the spread, how the field and the file rank it;
- a second small stack elsewhere in the lineup (two players from another game, RB with his DST, and so on).

**The other seats**
- the RBs: price, ownership, projection rank, whether they are their team's clear lead back;
- the flex: which position;
- the DST: price, ownership, whether it faces a QB the field is on;
- how the salary is spread: a few stars and cheap players, or balanced.

**Ownership, seat by seat**
- how many players over 25% owned, 10–25%, 5–10%, under 5%;
- **the low-owned player:** which seat he is in, his price, his team, and whether he belongs to the stack or sits alone. The 11-22 winner had one. What was he, structurally?
- the most popular player on the slate: what share of the top 50 hold him.

**The file's pieces**
- for each top-50 lineup, how many of its pairs are among the file's 20, 50, 100 most common pairs;
- its stack: the file's 1st, 2nd, 5th most common stack for that QB, or one the file rarely uses;
- how many of its nine players are in the closest file lineup, and which seat is the one that differs;
- three-player combinations the file never puts together.

**My pool**
- players outside it, and which seat they are in.

**For each one, say:**
1. the range the top 50 sit in;
2. how many of the twelve slates it held on;
3. how many times more often the top 50 have it than the field (this is what makes it a ground truth and not a description of every lineup);
4. whether it is a truth about **winning** or only about **cashing**.

Then one page: **the ground truths**, in plain words, strongest first, with the ones that did not hold listed as not true.

## 3. How big is the target?

1. On each slate, how many different lineups meet the ground truths (using my pool, the slate's salaries and the file's pieces)? Hundreds, thousands, millions?
2. Of a big pile drawn to meet them, what share reaches each line? Against the field's share.
3. So with 150 entries and with 20: the chance of a lineup at each line on one slate, and over a season of main slates. Say it plainly. If the honest answer is "about the field's chance, times 1.3", say that.
4. Which truths narrow the target the most for the least lost?

## 4. Builders made from the truths

Build each of these in your folder, draw a big pile from each, and score the piles and the 150s and 20s drawn from them.

**A. The pieces builder (new).** A lineup assembled from the file's pieces:
- pick a QB (from my pool);
- take one of the file's most common stacks for him, with a bring-back at the top 50's rate;
- fill the other seats from the file's most common pairs with the players already in, inside my pool, with one seat open;
- keep it only if it meets the ground truths.

Try the pieces weighted by how often the file uses them, by ownership, and evenly.

**B. The shape builder.** The live draw, with every setting replaced by the top 50's own numbers from section 2 (stack size, bring-back rate, salary spread, ownership by seat), and nothing else.

**C. The live draw, picked at random** (no pick by projection, no cap).

**D. The live build as it is.**

**E. The pick-from-the-file build** you handed over.

**F. The baselines:** a random draw from the real field; the field's own lineups that meet the truths (not knowable before lock: it shows the ceiling).

For A and B, each ground truth is its own switch: show the builder with it and without it.

## 5. The pick, shown as a choice

From each builder's pile, for the 150 and the 20s:
- random;
- highest projected first;
- half and half;
- by how many ground truths the lineup meets, or how well.

Give the full row of lines for each, so I can choose between the place lines and the top 0.1% with the numbers in front of me.

## 6. Profit

By the payout ladders, for each builder and pick:
1. the return over the twelve slates, and without its two biggest;
2. how many slates it was in profit;
3. the 150-max against the 20-maxes: which contest does the builder suit, and should the entry fees move toward one of them?

## 7. What I want back

1. **First, a short note: section 2's one page of ground truths.** I want to read those before anything is built from them.
2. `NFL Ground Truths Report.md`: short, plain words, answers first. An appendix with every table.
3. **A builder comes back, with a handover:** one script that takes the projections file, the lineups file, the DK entries file and my typed pool and returns the lineups; the exact lineups on a set of check slates; a check script. The tool chat copies it unedited and proves the tool makes the same lineups pick for pick.
4. What you are missing and what I can send (at most 5 files at a time). If last season's files would settle this, say exactly which ones.
5. The table of every bullet in this prompt, done or not, with where.

Say up front how sure any of it can be on twelve slates. I know it is thin. I still want the best builder the standings point to, not "the tool stays".

**Review only: never build, edit or commit anything in the tool.**
