# NFL Winners' Pile Prompt (12-05)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). No handover and no build named this round. I am still getting the ground truth.**

Main slates. Season odds are the bar. No single slate decides anything. Only held-out rows count.

## 0. The idea, said plainly

**I am not trying to recreate the lineup that won.** There are billions of lineups and nobody can name the one. That is settled, and every "name the breaker" test has said so.

The idea is this: **get the pile of lineups we pick from down to a state of winners.** Start with everything that could be entered. Take away, step by step, the lineups that almost never finish 1st to 50th. What is left should be a pile where a top-50 lineup is far more common than in the field. Then 150 picks from that pile have a real chance, without anyone naming the winner.

So the thing to measure is **the pile**, and one number for it: **how dense is it with winners?** Of the lineups in the pile, how many reach the 1st, 5th, 10th, 20th and 50th-place scores, beside the same number of field entries. Every step in this prompt is judged by what it does to that density and by how many winners it throws away to get it.

Your Breakers report found what the top 50 has that we do not. Use it here as steps on the pile, not as a way to name players:
- the top 50 hold two breakers together (71%); my real 150 held that pair in 0 to 14 lineups;
- a lineup with the breaker and without the day's sinker is 12.5 times the field; with both, 0.47 times;
- WR and TE breakers are held with their own QB, RB breakers as one-offs;
- the right QB game is worth 3.5 times once the breaker is held;
- "all three right" is 17% of the lineups holding the breaker and 11.9 times the rate.

## 1. Where is the pile now?

For each of these piles, on every slate: its size, and its density at each line (1st, 5th, 10th, 20th, 50th, top 0.1%, top 1%), times the field.

1. Every valid lineup from my pool (your count: 19 to 235 billion a slate). Sample it.
2. The real field.
3. Stokastic's file.
4. The live draw's kept pile.
5. The builder's pile, switches off and as written.
6. The pile after the three Sunday rules (game cut, a star, no lone catcher).
7. **The ceiling:** the densest pile anyone could have made with what was known before lock, if you can bound it. And the cheat ceiling: the pile of lineups that got "all three right". This shows how far there is to go.

One table, one row a pile. This is the starting line.

## 2. The funnel: one step at a time

Take each condition below as a step on the pile. For each: **the share of the pile it removes, the share of the pile's top-50 lineups it removes, the density before and after, and the same step made at random.** A good step removes a lot of pile and few winners.

**Steps already measured (put them in the same table):** the QB game cut; a star; no lone catcher; QB with his own RB; any others from the Odds report that held.

**New steps, from the Breakers report:**
- **Pairs.** Keep a lineup only if it holds two (or three) players from a candidate group together. Try the group as: my pool x the file's 40; projected 5%+; lead backs plus the file's most used WRs and TEs. This does not name the pair. It asks that the lineup be built from players who could be breakers, more than one of them.
- **How many could-be-breakers a lineup holds** in its other seats: 0, 1, 2, 3, 4+. Where do top-50 lineups sit?
- **Never a punt.** No breaker was under 2% owned, and 0.6% of players at 2 to 5% broke a slate. How many seats under 5% can a lineup carry before its density falls? (The live build allows 3.)
- **The sinker hedge.** The sinker is the popular expensive player who fails. He cannot be named either, but his kind can: the most owned players at $7,500+. Steps to try: a lineup may hold at most one of the slate's two or three most owned expensive players; or none; or exactly one. Does any of these raise density, given that a star at $7,500+ is itself a rule that held?
- **WR and TE with their own QB.** Among the could-be-breakers a lineup holds, the WRs and TEs sit with their own game's QB (as catcher or bring-back) and the RBs sit alone. Count how far each pile is from that, and what requiring it does.
- **All three kinds of right, before lock.** A lineup that (a) holds two or more could-be-breakers, (b) has its QB in a first-five game, (c) holds at most one of the most owned expensive players. How dense is that pile?
- **Points needed.** No breaker scored under 25 points or 3.5 times salary. For each seat, the chance the player reaches that, from his projection and its spread in the projections file (Ceiling, Boom, Std Dev). Keep lineups where enough seats have a real chance of a breaker-sized game. Try a few cut-offs.
- **The lineup's own ceiling.** The same numbers added up for the lineup: its chance of reaching last season's 50th-place scores. As a step, and against plain projected points.
- **Anything else the standings show** removes pile without removing winners.

Then:
1. **Order the steps** by winners kept per lineup removed.
2. **Stack them**, strongest first. After each: pile size, density at each line, winners lost. **Mark where the stack starts throwing winners away faster than it thins the pile.** That point is the pile I am after.
3. Do it with the order and the cut-offs chosen on eleven slates and scored on the twelfth.
4. Do it on each starting pile from section 1 (the live draw, the builder, the file, every valid lineup from my pool). Does the funnel end in the same place whichever pile it starts from? If it does, the starting builder does not matter and the funnel is the tool.

## 3. How small, how dense?

1. The curve: pile size against density at the 50th line and at the 5th, as the funnel tightens. Is there a size where density stops rising?
2. **What a 150 gets from the pile at each point:** the chance of a 1st, a top 5, a top 50 in a slate and in a season; the return; the chance of a losing season.
3. How dense does the pile have to be for a 150 to have an even chance of a top 50 in a season? One in three of a top 5? Say whether the funnel gets there, and if not, how far short.
4. The thin end: your Breakers report showed that a pile squeezed to a few hundred lineups is all or nothing. Where does that start? I want the dense pile, not the pocket.

## 4. Picking 150 from a dense pile

Once the pile is dense, the pick should spread the 150 over the different ways of being right, not over players.

1. **Count pairs.** For a set of 150: how many different pairs of could-be-breakers it holds, and how many lineups on each. Show it for my real 150s (LIVE), the live build, a plain random 150 from the dense pile, and the top 50 itself.
2. Picks to try from the dense pile:
   - plain random;
   - spread over pairs (each next lineup adds the pair the set holds least);
   - spread over QB games first, then pairs;
   - blocks of 10 or 15 anchored on a pair or on a player (your one lean, S61), the rest as drawn;
   - highest projected first, and highest ceiling first.
3. **The sinker across the set.** Whatever the most owned expensive players are, how much of the 150 should hold each: none, the field's share, half the set? The set should not die on one player's bad day. Test caps on that kind of player only.
4. For each pick: the season odds, and how often the set held the first two breakers together in at least 5, 10 and 15 lineups.

## 5. How sure, and what would make it surer

1. Every step and the stack, held out, with the range from resampling the slates and the two biggest slates named.
2. Which steps are real against a random step of the same size, and which are not told apart.
3. The 20-maxes separately where there are standings.
4. Say plainly whether twelve slates can support a funnel at all, and how many new slates it would take to trust it.

## 6. What I want back

1. `NFL Winners Pile Report.md`, short and plain. **Start with one page:**
   - the density of each pile today (section 1's table);
   - the funnel, step by step, with the point where it should stop;
   - what a 150 picked from that pile can expect in a season, beside the field and what I really entered;
   - what is not known.
2. An appendix with every table.
3. **No build and no handover.** At the end, the funnel written as a plain list of steps in order, for later.
4. What you are missing that I can send (at most 5 files at a time).
5. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
