# NFL From Zero: Pick From The File Prompt (12-03)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). You work in your own folder and hand over a script (section 9).**

Read first: `NBA_Stack_Build_How_We_Got_Here_for_the_NFL_chat_12-03.md` (I am attaching it). It is the account of how the NBA tool was rebuilt on Dec 1–3. This prompt asks whether the NFL main-slate tool can be rebuilt the same way.

## 0. Why this prompt

The NFL main slate keeps losing. Your full audit tried 107 changes to the live build and none cleared, and then the live build lost again on 11-29. Tuning the build we have is finished. **Every main-slate rule is now open, including the build itself.** Showdown is working and is not part of this.

The NBA tool was in the same place on Dec 1: a player pool, an optimizer and a stack of rules, with a live record no better than random field lineups. It was thrown out. The new one **does not build lineups. It picks from the lineups Stokastic already made**, filtered by what real top finishers have in common before lock. Its backtest went from 1.20 to 2.11 nights with a winner-level lineup, and from 10.49 to 17.10 at the 20th-place line.

Nothing from NBA is proven for NFL. Do not carry an NBA rule or number over by name. Carry over the method.

The question is no longer "does this idea beat the tool". It is: **what do the real winners look like, and what is the simplest build that reaches them?**

## 1. Working rules (these replace the old pass line)

- **The real standings are the yardstick.** Never score an idea against the tool, my old entries or a projection. For each contest, count slates with a lineup at or over the real winner's score, the 3rd, 5th, 10th and 20th. NFL fields are large, so also give the top 0.1% and top 1% lines.
- **How a version is judged.** First place is the goal, but the top 5, 10 and 20 are not traded away for it, or the other way round. Ahead at one line or more and behind at none: it wins. Ahead at some and behind at others: a trade, shown to me to choose. Dollars and cash rate sit beside, never in front.
- **Describe the winners first, then build.** Conditions come from what real top lineups have in common, using only what is known before lock.
- **Every result beside the plain baselines:** Stokastic's file as it comes (its first 150 and a random 150), a random draw from the real field, and the live build. If the plain file beats the tool, that is the headline.
- **LIVE and BACKTEST are always marked.** A replay on the slates a rule was fitted on is not evidence.
- **Never decide off one slate.** Every result names its two biggest slates and says what is left without them.
- **Write the plan to a file before any count is read:** what is counted, how, and what would count as a yes.
- **"Not knowable before lock" is not an answer** without what is missing, why, and what data would show it.
- **A build always comes back.** "Don't build" and "the tool stays" are not answers.
- **Each change is its own switch,** on or off by itself.
- **End every report with a table of every bullet in this prompt, done or not, with where.**

## 2. What is on hand, and how sure anything can be

Say this up front, before any result:
1. Which main slates have a Stokastic lineups file saved, how many lineups each, and pulled when (before lock?). Which slates do not.
2. Which have standings, and for which contests (the 150-max, the 20-maxes).
3. How many slates that leaves. NBA has 41 nights and most results are still called a guess. With about a dozen NFL slates, say plainly how sure anything here can be, and what would make it surer (more slates, small slates counted separately, another season's files if I can get them).
4. Anything missing that I can still pull or send. List it once, at most 5 files at a time.

## 3. Is the top inside the file?

For every slate with a file, each contest:
1. The best score of any file lineup, beside the real winner's score, the 3rd, 5th, 10th, 20th, the top 0.1% and the top 1%.
2. How many file lineups are at or over each line.
3. The same for: the live build's candidates, my real entries, and a random draw from the real field of the same size as the file.
4. When the winner is outside the file, how far (points), and what the winning lineup had that no file lineup had.

## 4. What do real top lineups have in common, before lock?

From the standings, the real top 20 (and top 0.1%) of every slate. Let the standings say what the NFL conditions are. Things to look at, and add your own:
- the QB and his pass catchers: how many, which ones (by the file's own usage), the bring-back, the QB's own RB;
- the game it is built around, and its total;
- **the file's most-used ranking:** rank every player by how often the file uses him. How deep do top lineups go? How many players beyond the 20th, 40th, 60th most-used?
- **the file's most common pairs and stacks:** how many top lineups hold the file's most common pair, or its most common QB stack?
- low-owned players: how many under 5% and under 2%;
- salary left;
- ownership sum;
- the DST: its price, its rank in the file;
- three-player combinations the file never puts together.

For each: the range the top finishers sit in, how many slates it held on, and what share of the file's lineups pass it.

## 5. Pick against build

The turning point in NBA. Under the same conditions from section 4, compare:
1. **Picking:** the file's own lineups that pass the conditions.
2. **Building:** new lineups drawn to meet the same conditions (the live build's draw, with the conditions as its filter).
3. **The live build** as it is.
4. **The plain file** and **a random field draw.**

Also test the typed pool, which NBA dropped:
- file lineups with no pool at all;
- file lineups made only of typed-pool players;
- file lineups with at most one or two players outside the pool.

Your audit found 57 of 58 slate-breakers were in my pool. Does the pool help the pick, or does the file not need it?

## 6. Stepping off the most popular builds

NBA has the "chop": swap a lineup's two most-used players for the next ones down the ranking, and skip it on nights when that would remove a very popular player.

1. How copied are the file's lineups in the real field? For each slate: how many times each file lineup, and each file lineup that passes section 4, appears in the standings.
2. Is there an NFL version of the chop: a small swap that stays close to the file and moves the lineup off the copies? Test it against leaving the lineups alone, at every line.
3. Is there a way to tell before lock which slates it should be left off?
4. Test adding lineups the file does not hold (one or two seats changed, two file lineups crossed). In NBA every one of these was worse.

## 7. The pick

From the pile that passes:
- a random draw;
- spread far apart (each next lineup shares the fewest players with those already taken);
- highest projected first;
- the file's own order.

For the 150-max and the 20-maxes separately. NBA landed on spread for the 150 and random for the small ones. Also: with two contests of the same kind, the same draw or separate draws.

## 8. Slate size, and what is out of scope

- Report 3–4 game slates separately from main slates. Dec 19 is a 2-game slate and Dec 25 is a 3-game slate: say what the pick-from-the-file build does on those, and whether the file holds enough lineups to fill a set.
- **No late swap in NFL.** Leave it out.
- **Showdown is out of scope.** Give its numbers only as a baseline where useful.

## 9. What I want back

1. **First, a short note:** section 2 and section 3. If the top is not in the file on NFL, say so before anything else.
2. `NFL From Zero Report.md`: short, plain words, answers first. An appendix with every table.
3. **If a pick-from-the-file build wins or is a trade worth choosing, a handover,** the way NBA did it:
   - one script, in your own folder, that takes the projections file, the lineups file and the DK entries file and returns the lineups;
   - the exact lineups it makes on a set of check slates;
   - a check script.

   The tool chat copies the script unedited and proves the tool makes the same lineups, pick for pick, before anything is entered.
4. The table of every bullet in this prompt, done or not, with where.

**Review only: never build, edit or commit anything in the tool.**
