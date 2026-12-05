# NFL The Open Seat In The Pile Build Prompt (12-05)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). If something holds, hand it over as one switch on the 12-05 pile build, with check lineups.**

Main slates. The same bar as the last rounds: density at each line, the middle slate and "without its two biggest" beside every mean, a plain 150 in a season, the same thing at random, held out, 2025 apart.

## 0. Why this prompt

The pile build is live in the tool (the 12-05 handover, proved pick for pick). One gap is left that I know of: **a player outside my typed pool cannot be in any lineup.**

- On 11-29 Rhamondre Stevenson broke the slate: 96% of the top 50, a clear lead back, 5.6% projected, the 33rd most used player in Stokastic's file, not in my pool. My set had him in 0 lineups and could not have had him.
- Your own count: 36% of real top-50 lineups were wholly inside my pool; one open seat reaches 79%. On 11-22 and 11-29, 1 of 50 was wholly inside.
- The builder's steadiness came from its open seat (under the field on 3 slates; 7 with the seat closed).
- But the open seat has only been tested on the builder, and as "any of the file's 100 most used". **It has never been tested inside the pile build** (the live draw as drawn, the eight-step list, a random 150).

The question is not "how do we get Stevenson". It is: **does letting one seat leave the pool raise the pile's density and the set's odds, and which players should that seat be allowed to hold?**

## 1. What the pool misses

On every slate:
1. The players in real top-50 lineups who were outside my pool: who they were, position, price, projected ownership, projection, role (clear lead back or not), rank in the file's most used, their game's rank. One row each.
2. How many of them a rule could have named before lock, and how many players each rule lets in a slate. Rules to try:
   - any of the file's 20 / 30 / 40 / 60 most used;
   - any clear lead back;
   - any player projected 5%+ owned; 10%+;
   - lead backs and first or second catchers of the QBs my pool does hold;
   - the best few by points per $1,000 at each position;
   - a player whose teammate at his position is out;
   - combinations (a lead back in the file's 40).
3. The other side: of the players each rule lets in, how many were in no top-50 lineup and how did they score? An open seat that lets in thirty players to catch one is a different thing from one that lets in three.
4. Is it mostly RBs? Your Breakers report had the outside players as a lone WR (28%), the bring-back (18%), a catcher (17%). Say which seat the outside player sits in.

## 2. The open seat in the pile build

Add it to the live draw the way the builder does it (one seat at most from outside the pool), then the eight-step list, then score the pile and a random 150.

For each rule from section 1 that names real misses without letting in a crowd:
1. The pile's density before and after, at each line; the middle slate; without its two biggest; slates under the field.
2. A plain 150 in a season: a top 50, a top 5, the return, a losing season.
3. How much of the pile and of a 150 ends up holding an outside player, and how many different ones.
4. The same seat filled at random from outside the pool (same number of players let in), so I can see whether the rule is doing the work.
5. **What it costs.** My pool is an edge on most slates (lineups wholly inside it beat the field). How much of that is given up on the slates where the pool was right?
6. Which seat: any seat, the lone RB only, a lone seat only (never the stack), the flex only.
7. How the list should treat an outside player: can he count as a could-be-breaker (step 5 and step 8 need pool players today)? Test both.
8. How often: the open seat on every lineup, on half, on a quarter of the draw.

## 3. Other ways to cover the same miss

1. **Tell me before lock.** A list on the page of "players the rule names who are not in your pool", so I can add them by hand. If I had typed the named players in on each past slate (all of them; only the lead backs), what would the pile have been? This costs nothing to build and keeps the pool mine.
2. **A second, small set.** Keep the 150 inside the pool and build a few lineups (10, 20, 30 of the 150) with the open seat. Against the open seat spread across the whole set.
3. **A wider pool rule.** My pool plus every clear lead back; my pool plus the file's 40. As a pool, not as one seat.

## 4. What I want back

1. `NFL Open Seat Report.md`, short and plain. **Start with one page:** who the pool missed and whether anything named them; the open seat in the pile build, yes or no, with the numbers and what it costs; the cheapest way to cover the miss.
2. An appendix with every table, and one row for every outside player in a top-50 lineup.
3. If it holds: a handover as one switch on the 12-05 pile build (off by default), the exact lineups on the usual check slates with it on, and `check.py`. If only the "tell me before lock" list holds, say exactly what the page should show.
4. What you need from me (at most 5 files at a time).
5. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
