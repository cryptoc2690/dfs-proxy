# NBA optimizer — change log

Newest first. One entry per change, in plain words: what changed and why.

## Nov 29, 2026 — the role read, no hold, one read for the swap, and two fixes

From `NBA Role First, Lock And Swap Report 11-29.md` and its Send-Back Report. The data chat's five diffs and `roleread.py` are applied as handed over (`Prototype/role29/handover/`). All BACKTEST, 37 nights; nothing here has run LIVE.

- **The role read (`newbuild.ROLE_READ_ON`).** The maker's core list is every player with a role reason read from the box scores (new starter; minutes up or shots up with a regular out) who projects 5.75 points per $1,000 or more. The $5,500 line and the starting-flag line are gone. False = the rule as it was.
- **No hold (`MAKER_CORE_FORM = "free"`, it was `"line"`).** A core player is never marked down for ownership and never held in a set share of lineups.
- **The swap ranks as the build does, in the 150 (`lateswap.SWAP_WEIGH_ON`).** The same 4 points per 30% owned, so a player faded at lock is not bought back by raw projection. False = the swap as it ran to Nov 28.
- **No shared-players limit in the 20s' late-news step (`see_news.SHARED_SMALL = None`, 5 = as it was).** The 20s were never built under that limit.
- **Record:** on 24 draws the build is over first on 0.29 nights and over 10th on 2.92; the maker before it 0.29 and 2.71. Level, not ahead. It is in because a role player should not be left out for his price, not on score. Neither can be told from Stokastic's plain 150 (1.00 over 10th; the lead is Nov 9, Oct 25 and Nov 1).
- **What it does to counts:** role chalk goes well over the field (Nov 27: Jenkins 116, Hyland 114, Shannon 112 of 150; Nov 28: Rollins 133, Dybantsa 125).
- **Tested and not built:** another line (5.00 to 6.25) or a slope; role chalk held at the field; role players topped at 1.25 or 1.5 times their ownership.
- **Fix: "let him in" reaches the 150.** Since the maker went on (Nov 26) a ticked player was in 0 of 150. He now goes to the maker as a pool player, no count set. Nov 28, Trae Young ticked: 20 of 150, the same lineups as typing him into the pool.
- **Fix: tip times are read as Eastern (`boxread._tip`)** wherever the computer is. They read an hour late on Central.
- **Checked on the tool's code:** the handover's 161 checks, 161 pass. With the four switches off, Nov 28 rebuilds to the lineups entered that night, all three contests.

## Nov 24, 2026 — the 4-lineup minimum is off

From `NBA Four Lineup Minimum Report 11-24.md`. The data chat's change to `newbuild.py` is applied as handed over (`Prototype/tail4/`).

**What it was.** After the pick, any player in fewer than 4 lineups of a 150 was swapped, lineup by lineup, for the set's most-used player within $500. It was a count: a player could not be in 1, 2 or 3 lineups. It ran on every slate size. On 7 games or fewer it changed about 2 lineups a night. On 8+ games, with the wider pool and the top-five rule in, it changed 22 to 38.

**It is off on every slate size** (`TAIL_ON = False`). The 150 is the pick's own lineups. A typed minimum is still met and a typed cap still acts. On 5+ games the 20s are every 7th lineup of the 150, so they follow. `TAIL_ON = True` is the tool as it was, lineup for lineup. A night built before this is regraded with it on.
- **Record (BACKTEST, 33 saved nights, on against off):** top-10 finishes 3 with it and 3 without. 2 to 4 games 1.00x; 5 to 7 games 1.03x (0 / 1); 8+ games 0.64x (2 / 0), two lineups.
- **The three best lineups it moved were chance.** Nov 2, 54th to 6th: Joel Embiid, in 2 lineups, scored 28.0 against a need of 45.1, and every possible replacement outscored him. Nov 4, 5th to 2nd, on 2.7 points. Oct 31, 8th to 13th: a 4.8% owned pool player who hit was swapped for 43% chalk.
- **It broke the set's own limits:** 72 of 1,050 lineups over the limit of 5 shared players on 8+ games (the Nov 2 6th place was one), and a player over the 60% cap on three 5 to 7 game nights.
- **It undid part of the wider pool:** 61 of the 127 let-in players the pick used were taken out of the 150 altogether. With it off the wider pool still earns its place: 0.62x (2 / 1) for the 150 and 0.70x (6 / 1) for a random 20.
- **The cost:** those three lineups go back (6th to 54th, 2nd to 5th, 13th to 8th). On 8+ games top 10% lineups read 22.9 a night against 24.0 and a random 20 reads 1.07x (1 / 3); top 1% lineups read 26 against 24.
- **Turn it back on** if, on the next six 8+ game nights rebuilt both ways, the 150's best lineup is higher with it on two or more and lower on none.

**Not built, on the record:** the same step at 3, 5 or 8 lineups, within $300 or $1,000, or kept inside the limit and the cap (all counts); a swap by projection or by what he needs with no count (lower). **Cannot be told:** on 8+ games, the let-in players swapped back out after the pick while their lineups stay (a random 20 0.83x, the best lineup the same on six of seven nights). A build if, on the next four 8+ game nights, a random 20 is higher on three and the best lineup is lower on none.

## Nov 24, 2026 — 8+ game slates: one of tonight's top five projections in every lineup

From `NBA Raw Points On Short Slates Report 11-24.md`. The data chat's change to `newbuild.py` is applied as handed over (`Prototype/raw8/`).

**The question** was whether raw points matter more than value on short slates. They do not: on 2 to 4 games the field already holds the top projections (1.39 of the top five a lineup against 1.35 in the top 1%, LIVE), and no lean toward them finished higher in the build (26 versions, BACKTEST). It shows up on 8+ games, where the field spreads out: the lineups that placed held 1.12 of the top five projections, the field 0.80 and the tool's 150 0.94 (LIVE, seven nights).

**On 8+ games the lineups that hold one of tonight's top five projections are taken first** (`RAW_ON`). The five highest raw projections among the players who are playing and not removed, any price, in the pool or not, read from the projections file. After the pool cut and the marked rule, the file's lineups that hold one are picked first, in the file's own order, under the same limit of 5 and the same 85% cap. The rest of the file fills only if they run short, and the build says so. No count is set for anyone. The 20s follow as every 7th lineup. Settings `RAW_TOP = 5`, `RAW_GAMES = 8`.
- **Record (BACKTEST, the seven saved 8+ game nights, against the tool before it):** the 150 0.49x, higher on 3 nights, lower on none, four the same (Nov 4: 30th to 2nd; Nov 18: 169th to 20th; Nov 23: 374th to 308th). A random 20 of the 150 0.80x. Top 10% lineups rose on six nights of seven. It beat 29 of 30 random lists of five in the 150 and 30 of 30 in a random 20. The top four, six and eight give the same; the top three is too narrow (2.09x); the five highest prices are 2.36x.
- **How thin it is:** it rests on two nights. Without Nov 4 and Nov 18 the 150 is 0.96x and a random 20 is 0.95x. Nov 18 ran on a stale file: Cade Cunningham was on the list and did not play (the gain came from Franz Wagner and Giannis Antetokounmpo). It is the fourth rule fitted to the same seven nights.
- **It moves lineups onto a few players:** Wagner 20 to 53 of 150 on Nov 18, Antetokounmpo 44 to 73 on Oct 30. The five hold 1.24 a lineup with the rule.
- **It needs the marked rule beside it:** with the marked rule off it is 0.87x and a random 20 is level.
- **Turn it off** (`RAW_ON = False`) if, on the next four 8+ game nights rebuilt with the switch on and off, a random 20 of the 150 is lower on three or the 150's best lineup is lower on two.

**Not built, on the record:** on short slates, any lean toward the top projections (mild ones level, strong ones lower with a longer tail); two $9,000+ players allowed in a lineup (1.06x, lower on 4 nights of 5); the cheap players held to a line (failing lineups fall from 21% to between 8% and 13%, the best lineup does not rise); a raw-points measure in place of "what he needs" for top-priced players (the 14 who fell short on short slates were held at 6.5% by the top 1% against the field's 24.1%). **Cannot be told:** the same rule on 5 to 7 games (0.93x, level without two October nights). It becomes a build if, on the next six such nights rebuilt with `RAW_GAMES` at 5 and at 8, a random 20 is higher on four or more and the 150's best lineup is lower on no more than one.

## Nov 24, 2026 — 8+ game slates: a wider pool and a floating line; late swap: a top on a new player

From `NBA Contest Review And Big Slates Report 11-24.md` (the Nov 23 night) and `NBA Big Slates Follow-Up Report 11-24.md`. The data chat's code is applied as handed over (`Prototype/wide8/`, `Prototype/swap/r24/`).

**What happened on Nov 23 (LIVE).** 8 games. Best lineups 999th of 59,453, 291st of 14,268 and 1,288th of 7,431; no lineup in the top 1%. Fourteen players had a big game, eleven of them projected under 5% owned, and ten of those eleven were not in the pool. Only 256 of Stokastic's 4,789 lineups passed the pool cut. The marked rule was off: 3 pool players met the mark. The late swap took Allen Graves from 9 lineups to 71 of 150 and he scored 12.5.

**1. On 8+ games, low-owned players near what they need are let in** (`WIDE_ON`). Off the pool, projected 5% owned or less, with a projection within 2 points of what he needs for his price (the chalk sheet's break-even). "Let in" is what the tick does: Stokastic's lineups that hold him count as pool lineups. No count is set for anyone; the pick decides. They are not marked players, the pool draw does not use them, and they stay off-pool to the late swap.
- **Record (BACKTEST, the seven saved 8+ game nights, against the tool before it):** a random 20 of the 150 0.73x, higher on 6 nights and lower on 1; it beat 40 of 40 random lists the same size. The 150 0.81x (2 / 0, five the same), and 0.98x without Nov 23. Top 1% lineups 15 to 22. About one let-in player in nine has a big game.
- **Nov 23 with it:** 16 players let in, 256 pool-only lineups become 655, Jalen Slawson in 10 lineups and Kenrich Williams in 12. That night's best lineup reads anywhere from 172nd to 1,395th on settings half a point apart, so the case is the 20s on seven nights, not that night.
- It also puts the most expensive pool player back near his share of the file (Gilgeous-Alexander on Nov 23: 14 of 150 to 19). The pool cut had pushed the top-priced player down on 7 of 7 big nights (LIVE).

**2. On 8+ games the marked rule's ceiling line floats** (`MARK_FLOAT`). It starts at 3 points and widens half a point at a time until 70% of the file's lineups hold a marked player, so the rule runs every big night. If the list is still too narrow at 30 points the rule is off for the night and the build says so.
- **Why:** a big game is a fixed multiple of price and prices have tightened (the middle $6,000+ player was projected 5.12 points per $1,000 on Oct 21 and 4.63 on Nov 23), so a fixed 3-point line marked 16 to 23 players on the six tested nights and 3 on Nov 23.
- **Record (BACKTEST):** nothing changes on the six tested nights. On Nov 23 the line stops at 6.5 points with 14 marked players. A wider line gains nothing by itself; it goes in because the wider pool without the marked rule loses its best lineup on Oct 30 (38th to 604th) and Nov 2 (6th to 82nd).
- **Turn both off** (`WIDE_ON = False`, `MARK_FLOAT = False`) if, on the next four 8+ game nights rebuilt with them on and off, a random 20 of the 150 is lower on three or the 150's best lineup is lower on two.

**3. Late swap: a new player stops at 2 times his ownership in the fresh file** (`lateswap.NEWS_OWN_TOP`), as a share of that contest's entries and never under one lineup. Lineups that already hold him count. It is read from the file dropped for the swap; no count is typed.
- **Record (BACKTEST, the 23 nights with a file after lock):** the 150's best lineup is the same on every night (0.67x of outs only either way). It is a guard, not a gain. Nov 23 with it: Graves in 22 of 150, not 71; 14 lineups in the bottom tenth, not 22; the set 254.9 points a lineup against 250.5. Nov 21 is not touched (Derik Queen was 52% in the fresh file). The "2" rests on one night (Oct 30).
- The swap log's line for each new player gains his top and his ownership in the fresh file.

**The pair stays on.** Nov 23 was its first live night and it was behind the single swap (999th against 675th). The points were lost on the new starters (860 over the 71 pairs), not on what the pair bought (235 more than what it sold). One night of its turn-off rule is used: off if it is not ahead on the next two nights it acts, or it gives back a second top 10.

**Not built, on the record:** the pair never selling a low-owned or a marked player (0.77x and 0.73x against 0.67x); a rule that keeps the file's balance on 8+ games (23 versions, none higher in both sets); off-pool studs at 5% or less let in (they get 25 lineups of 1,050; held at their file share 1.11x); box-score minutes over the file's (the file was nearer 119 times to 48); the swap stopping at the build's cap (the same best lineup on all 23 nights). **Cannot be told:** on 5 to 7 games, no chalk player over 1.5 times his share of the file (0.74x, all of it two October nights); a cap of 70% to 80% on 8+ games; a cap on chalk after a 38+ minute night.

## Nov 23, 2026 — 8+ game slates: all 150 from the file, one marked player in every lineup

From `NBA Big Slates Tonight 11-23.md`, `NBA Big Slates One Marked Player Report 11-23.md` and `NBA Mini-MAX Tail And Big Slates Report 11-23.md`. The data chat's two changes to `newbuild.py` are applied as handed over (`Prototype/big8/`).

**1. On 8+ games the 150 takes all of its lineups from Stokastic's file, cut to the pool,** as it already does on 5 to 7 games. The half drawn from the pool is gone; the old pool draw only fills what the file cannot give. The file pick stays the file's Top 10% figure, the limit of 5 and the 85% cap stay, and the top-10 shape and the 60% cap stay 5 to 7 games only. The 20s stay every 7th lineup of the 150.
- **Record (BACKTEST, the six saved 8+ game nights):** 0.39x of half and half, higher on 5 nights, the same on 1, never lower. The lead is two nights (Oct 30: 38th against 52nd to 604th; Nov 2: 6th against 54th to 320th), both file lineups the pool half pushed out. Cash rate 28.5% against 31.1%. On the fifteen 5 to 7 game nights, putting half from the pool is 1.56x.

**2. On 8+ games every lineup taken from the file holds at least one marked player** (`MARK_ON`). Marked: in the pool, projected under 10% owned, projected 15 or more points, with a ceiling (projection + 0.6745 x Std Dev) within 3 points of the big-game score for his price. No player is given a number of lineups.
- **The guard:** when fewer than 70% of the file's lineups hold a marked player the rule is off for the night and the build says so. A narrow list shuts the night's best lineup out.
- When too few of those lineups fit, the rest of the file fills, then the pool draw, and the build says so.
- **Record (BACKTEST, against all-file, six nights):** the 150 the same on 5 nights and higher on 1 (Nov 4: 152nd to 34th); the 20s 0.82x with luck of position taken out (3 / 2). Marked players had a big game 23% of the time against 8% for the other low-owned pool players (LIVE). It is a judgment on six nights. It is touchy on the settings: an ownership line of 7.5% loses.
- **Turn it off** (`MARK_ON = False`) if the 150 is lower on two of the next four 8+ game nights, or it ever costs a top-10 lineup.

**3. The sheet's off-pool rows no longer carry the "hold at his projected own" tick or its lineup counts** (a leftover from before the no-counts decision; the page had already stopped showing it).

**Not built, on the record:** any cut of the mini-MAX's tail (six cuts ran 1.05x to 1.81x; 5.7% of our lineups finish in the bottom tenth against 5.8% for the middle 150-entry user); the pool half built around the marked players (0.92x to 1.13x).

## Nov 22, 2026 — a typed minimum that is met, the pair in the 150, the mark lists

From `NBA Contest Review And Late Swap Report 11-22.md` and `NBA Minimum Box For A Stud Report 11-22.md`. The data chat's code is applied as handed over (`Prototype/minbox/`, `Prototype/swap/pair150/`, `Prototype/out/r22/s3_patch/`).

**1. The minimum box meets what is typed, at any price.**
- **What was wrong.** A minimum was met by swapping the player in for someone near his price. Nobody is near a $12,000 player, so a minimum on the slate's top player did nothing: Wembanyama 49 on Nov 21 gave 34 of 150, the same as nothing typed. The swap also ignored the limit of 5 and the winners' ranges.
- **Now** his best lineups, in the pick's own order, take the place of the last lineups in the pick order that do not hold him. They come from the set's own draw, then (5+ games) Stokastic's file cut to the pool, then 1,500 more lineups drawn around him inside the winners' ranges, then the same draw without the ranges (the build says so). Every limit holds for a lineup that comes in. A cap on the same player wins. If it still falls short the build says so in one line.
- **A count is lineups of the 150.** Each 20 gets the same share (49 of 150 is 7 of 20), never fewer than 2, and meets it by itself. "Drummond 2" is still 2 of each. A percentage works: "Wembanyama 33%".
- With nothing typed every lineup is the same as before (4, 6 and 9 game nights checked).
- **Not built, on the record:** holding the slate's top-projected player at the field as a rule. BACKTEST, ten short nights: the 150 0.94x (3 / 2), all of it one night; level.

**2. The pair, in contests of more than 20 entries** (`lateswap.NEWS_PAIR`, `see_news.PAIR_MIN_ENTRIES = 21`). When a late-news swap frees salary, another open spot may be lifted to the best pool projection that fits, when the two together project at least as much as the two they replace. The lineup takes whichever gains more, the single swap or the pair. Every guard and limit is unchanged. Off in a 20-max.
- **Record:** BACKTEST 28 nights and LIVE 2: the 150's best lineup 0.74x of outs only against 0.90x without it, higher on 5 nights, lower on none. Nov 21's inputs: 83rd against 365th. It rests on four nights, gives back one top 10 in one draw of six, and on Nov 21 spent the freed salary on chalk.
- **Turn it off** (`NEWS_PAIR = False`) if the 150 with the pair is not ahead of the single swap on the next three nights it acts, or it gives back a second top 10.

**3. The swap log holds what grading a swap night needed.** Which rule made each move (new starter, teammate of a starter who is out, the pair) and who it was for; how many lineups each limit stopped for each news player; our count of every player the step touched, before and after; both files' projection, ownership and starting flag for each of them; the time of the run, each game's tip and the minutes to it; the names and saved times of the files dropped; whether the standings file was this contest's; what the press left alone; which saved build the entries match. None of it changes a roster.

**4. The morning refit never takes a file saved after lock** (a clock time or "late swap" in its name) when a pre-lock file is there. Nov 20 had been fitted from its 7:52pm late swap file. The cache is keyed by file name, so Nov 20 is worked out again by itself at the next refit.

**5. The lists behind each mark.** `mark_records.py` runs after the morning refit and writes `logs/mark_records.json` (a copy ships beside the code): for every mark, every earlier player-night that carried it, judged by the table fitted without that night. The sheet prints each mark's record from the list, so the count on the page is the list. On the page, hover over a record (or click it) to see the players: night, price, own, projection, what he needed, what he scored, who was out. The old printed counts came from the harness's table and did not match (the suggested cap said 7 players, 2 reached; the list is 14 players, 1 reached, none a big game).

**6. "Under his line and on the bench" shows only when no regular is out on his team.** With a regular out 6 of 10 such players reached what they needed; with nobody out 1 of 9. On Nov 21 the only line that changes is Jordan Poole, who loses the mark.

## Nov 22, 2026 — one late swap run for every contest

Asked for by the user after the Nov 21 review: one projections file, one DK entries export, every contest's standings, one press.

**What was wrong.** A late swap run takes one standings file, and the standings are a contest's own (your rank, the field's revealed ownership, the stale-file check). So each contest had to be broken out and run by itself. On Nov 21 the mini-MAX run was given the And-One's standings and nothing said so, and the two hand-built $50K Zone entries sat in the export.

**Now:**
- **Slot 5 takes every contest's standings at once.** Each file goes to the contest whose entry ids are in it, whatever order they are dropped in. A file that matches no contest of yours is named and not used.
- **Only the contests the tool built for this slate are swapped,** whatever their size (the build log holds their contest ids). A hand-built contest is left out of the run and out of the upload file, and one line says so. With no build of the slate on record, every contest is swapped as before.
- **Each contest is still its own run of the same swap** (`lateswap.run_late_swap_all` calls `run_late_swap` once a contest), so the rosters are what the one-by-one runs gave, and each contest is still its own row in the swap log. One table and one upload file come back.
- **Run by itself, the swap no longer uses another contest's standings.** If none of the entries is in the standings file it says so and judges every lineup neutrally.
- A contest with no standings file is still swapped, with a warning, as before.

**Checked.** Nov 21's 6:48pm file, the all-contests export and the three live standings, dropped out of order: 190 of 190 entries the same as that night's swap log, the Zone left alone, 190 rows in the upload file. The data chat's Nov 21 check passes against the tool. It takes about as long as the three runs did (the 150 is about 45 seconds of it).

## Nov 21, 2026 — the pool respected on 5+ game slates

From `NBA Pool On 5 To 7 Games Report 11-21.md`. The data chat's change to `newbuild.py` is applied as handed over (`Prototype/pool57/`).

**What was wrong.** On 5 to 7 game slates the 150 came from Stokastic's file and the build never read the pool. 46 of the 150 held a player who was not in the pool on an average night (BACKTEST, 15 nights); 45 on Nov 20 (LIVE). The off-pool list on the page read as if those players were out. They were not.

**Now:**
- **Wherever the 150 takes lineups from Stokastic's file** (5 to 7 games: all 150; 8+ games: the file half), the file is first cut to lineups whose eight players are all in your pool. In your pool means typed in the pool or cores box, carrying a typed minimum, or let in tonight.
- **Everything after the cut is T1 unchanged:** the shape, the limit of 5, the 60% cap, the same pick order. The shape stays on when fewer than 225 pool-only lineups pass it; the rest comes from the rest of the pool-only file. If that file cannot fill the set, the rest is drawn from the pool.
- **"Let him in"** on the off-pool list (5+ games): Stokastic's lineups that hold him count like the rest. No number of lineups is set; the build says how many he got. A player under 5% own usually gets none, because the shape allows nobody under 5%.
- **2 to 4 game slates:** nothing changes, and the off-pool list is not shown there (every way of letting one in piled).
- **The "hold at his projected own" tick is gone** from the tool.
- With no pool typed, nothing changes. The 20s follow by themselves (every 7th of the 150).

**Record (BACKTEST, 15 nights of 5 to 7 games):** the 150 0.87x of T1, higher on 3 nights, lower on 4, the same on 8: level. T1's 13th, 3rd and 28th are kept. The 20s 1.13x (7 / 6). Players used 38 against 41. A player let in by himself got a middle of 11 of 150.

**Rebuilding an older night:** option `poolOff`. `grade_night.py` sets it for any build saved before this.

**Checked against the data chat's seven cases** (`Prototype/pool57/checks/`): the 150 matches lineup for lineup in pick order, and with `poolOff` the tool makes the five sets it made before. Their 24 tests pass on the tool.

## Nov 21, 2026 — the chalk sheet, cut to what gets acted on

The user: he only touches players projected under what they need or carrying "Fails both checks", the old rules' lines are noise, and a small negative read as a flag is how Mara got capped on Nov 20.

- **The players to act on come first, under plain headings:** Cap suggested; Warning mark, no cap suggested; Under what he needs, no mark; The rest of the chalk. Each of the first three carries a badge saying which it is.
- **A player under what he needs with no mark says so:** "no warning mark fits him, so the record gives no reason to cap him", with the line where a cap is suggested (25%+ own and 1.5 or more under) and where he sits.
- **The "Old rule, shown only" lines are off the page,** and so is any player who was on the sheet only because an old rule voted on him. They are still in the saved record.
- **The "hold at his projected own" boxes are off the off-pool list** (no rule puts a player into a set number of lineups). "Left off on purpose" stays. The list now says that on 5 to 7 game slates the 150 comes from Stokastic's file, so these players can still be in your lineups.
- The sheet's numbers, marks and caps are unchanged (`chalk_sheet.py` is untouched).

## Nov 21, 2026 — late news in the late swap, by itself

From `NBA Late Swap And The Top 10 Report 11-21.md`, `NBA Which News, The Set At Lock And The 20s Report 11-21.md` and `NBA Is T1 Too Narrow Report 11-21.md`. The data chat's code is copied as handed over (`see_news.py`, `news_swap.py`); the late swap calls it.

**What was missing.** The late swap only replaced players who were out, and it compared the fresh file with the lineups you held. A player who got a start after lock and was not in your lineups never appeared and nothing moved (Wolf and Graves on Nov 20).

**What it does now, after the outs-only step, with nothing to tick or type:**
- The fresh file is compared with the whole projections file the build read (`logs/inputs/<day>/<time>/proj.csv`).
- A player on the bench in the build's file who is starting in the fresh one, and whose game has not tipped, counts as in the pool.
- So does the best remaining listed starter of a team whose listed starter is out.
- He goes into every lineup where, by the fresh file, he projects at least as high as the lowest projection within $800 above his price. No number of lineups is set.
- He never takes out a player at $7,500 or more, or one at 15%+ projected own. A player you capped is never brought in.
- The build's limits are kept: no two lineups share more than 5, and nobody goes over 60% of the set on 5 to 7 games (85% on other slates).
- The 150 and the 20s the same way.

**Record (BACKTEST, 29 nights, from the saved file alone):** the 150 0.96x (higher on 1 night, lower on none), the 20s 0.98x (5 / 3), no top finish lost. It acted on 12 nights; the middle night moved 5 of 150 onto one player, the biggest 25 of 150 and 9 of 20.

**Not built, on purpose:** the report's pile-stopper (on 5 to 7 games the changed lineup must still pass the build's shape). The record is the same with it and it all but switches the step off there. `NEWS_SHAPE_CHECK` in `lateswap.py` turns it on.

**It needs a fresh file.** A file pulled 10 to 20 minutes before a wave's tip has that wave's starters (51 of 51 saved files); earlier than 25 minutes it does not.

**The page:** one line after the swap says who went into how many lineups. The news list and every move are saved in `logs/nba_swaps.jsonl` (`lateNews`). Option `noLateNews` turns the step off.

**Checked against the data chat's three cases** (`Prototype/swap/checks/`): the news list and every move match entry for entry.

## Nov 20, 2026 — the chalk sheet

From `NBA Chalk Sheet Handover 11-20.md`. The data chat's code is copied as handed over (`chalk_sheet.py`, `fit_needs.py`, `needs.json`); the tool calls it.

**The chalk sheet shows on the page** once the projections are dropped, and again when LineStar is dropped, the pool changes or a late scratch is typed. One line per chalk player (15%+ projected own, the three most-owned under $5,000, and anyone an old rule votes on):
- what he needs at his price and ownership (the break-even), the gap to his projection, the big-game score, the chance of each, and how many of his games reached them;
- Stokastic's and LineStar's projected own;
- the marks: heavily owned and under what he needs (25%+ own, 1.5+ under); cheap and under (found after the fact); under his line and on the bench; fails both checks; cheap and clears; clears by the most;
- the old rules as votes, shown only, with whether the box score agrees;
- his role, the box-score line, and his team's notes that name him.

**Ticks.** Nothing starts ticked and nothing moves without a tick. On a chalk line: cap at half (suggested only on the heavy mark), cap at three-quarters, out. On the off-pool list: hold at his projected own, and "left off on purpose". A tick becomes a cap or a minimum, added to what is typed; a typed line for the same player wins. The typed boxes are saved as typed.

**Hold at his projected own.** A minimum of his own share of the 150 (and his own share of a 20 on a 2 to 4 game slate). On 2 to 4 and 8+ game slates, where the pool is a source, the same number is also his cap: a minimum alone put a 5% player in 17 of 150 on Nov 19, because a minimum adds him to the pool.

**The off-pool list** now uses the rules as tested: A and B take players projected 10 or more; C is one of the three highest-projected off-pool studs under 10% own, shown when he is under 5%.

**Saved for grading.** The whole sheet, every tick, every suggested tick with taken or not, the marks, the left-off names, the before and after of the 150, and the 150 without the ticks (`sheet_noTicks`).

**The break-even table is refit in the background** when the app starts and after a night is graded (`logs/needs.json`, cache in `logs/needs_cache.json`). The sheet says when the table was fitted and warns past 7 days.

**The tool's saved nights now see a night saved only as the Data Hub export** (Nov 19 on).

**Checked.** The tool's sheet against the data chat's check sheets for Nov 14, Nov 17 and Nov 19: no differences. Its ten test cases pass against the tool. With no tick, the lineups are unchanged.

## Nov 20, 2026 — T1: built to win

From `NBA Top 10 Report 11-20.md`, `NBA Chalk Check And The Pick Report 11-20.md` and `NBA The 20s, The Spread And The Pool Report 11-20.md`. Judged on where the set's best lineup finishes, not on dollars or cash rate.

**The live build is the plain Nov 7 tool with G17.** These are off: the takeover lean, the top-three raise in the 20s, G1 (the file picked by projection; it is back to the file's Top 10% figure), G7 (weak chalk left out), G10 (easy-matchup floor), G11 (leverage block), G14 (live piece), G20 (part-time-starter floor), G21 (owned bench left out). Their lists still show on the page, marked "shown only". Each still runs if a caller passes its switch, which is how the grader rebuilds a night that was built with it.

**The 150 is spread** (`newbuild.py`: `SHARE_LIMIT`, `SHAPE`, `SHAPE_MIN`, `CAP_SPREAD`).
- Every slate: a lineup that shares more than 5 players with one already taken is passed over. If that leaves the set short, a second pass fills it without the limit.
- 5 to 7 game slates: Stokastic's file is first cut to the top-10 shape, and no player is in more than 60% of the 150 (in place of 85%).
- The shape, all five lines, from Stokastic's projected ownership only: $300 or less left; 15%+ players from 1 fewer to 3 more than a field lineup carries; 2 or fewer players under 10%; nobody under 5%; summed ownership 0.8 to 1.5 times a field lineup's. "A field lineup" is the sum of own squared / 100 and the sum of own / 100 over the 15%+ players, over every player with a projection.
- The shape is used only when 225 or more of the file's lineups pass. If the shape, the limit and the cap leave the set short, the rest comes from the rest of the file under the same limit and cap. The build's notes say when either happens.
- The last step (the fix for a player in fewer than 4 lineups) still runs and is not checked against the shape, the limit or the cap, as tested.

**The 20s.** On 5+ game slates, every 7th lineup of that same 150 (G17, unchanged). On 2 to 4 game slates, built from the pool as before, without the top-three raise.

**Checked.** Built on all 12 saved nights (Nov 7 to Nov 19) and compared with the data chat's reference build: the same lineup in the same place for every entry on every night. Against the data chat's own dump of Nov 14 and Nov 17: 150 of 150 in the same place on both.

**Off-pool list** (a message, shown only): A = not in the pool at 5%+ projected own; B = under 5% by Stokastic and 10%+ by LineStar; C = an off-pool stud (over $7,500) under 5% own, the three highest by projection. Each with the number of lineups that holds him at his projected own in the 150, to paste into Minimums.

**Saved for the scoreboard.** Every switch the build ran with (`settings.t1`), the shape's pass count, the starts the 20s were given, and two shadow 150s beside the live one: plain + G17 (`t1_plain`) and the limit and cap with no shape (`t1_limitCap`). The stop rule reads these.

**Not built yet:** the chalk sheet (break-even, the Ware mark, ticks), the scoreboard on the winning measure, the other shadows.

## Nov 19, 2026 — the big build

From `NBA Step Back Report 11-19.md`, `NBA Box Score Read Report 11-19.md`, `NBA Rotation Read Report 11-19.md` and `NBA Sim Chalk Report 11-19.md` (28 nights), collected in `NBA Build List (running).md`. The three that change the build are together +$1,943 smoothed over the tool across 28 nights in the review's harness, ahead on 21 and behind on 3.

**G17: on 5+ game slates the 20s come from the 150.** Each 20-max contest takes 20 of the 150, every 7th lineup: contest 1 from lineup 1, contest 2 from lineup 2, and so on. The 150's rules (G14, G11's block, G20, G21, G10, the takeover lean) carry into them; the 20s' own top-3 raise is not applied. If no 150 is entered, one is built for the draw and not entered. Step Back: +$1,459 (ahead 17, behind 3). 2-4 game 20s are built from the pool as before. Option `from150Off` (the grader).

**G20: the part-time-starter floor** (`boxread.py`). Stokastic has him starting; a regular on his team is out (by the box scores: 3+ games, 20+ minutes a game over his last 10, in one of the team's last 8 games, and not an active player tonight); he started under 60% of his last five games; he has started at least once this season; he is at 5-20% projected own. Floored at 2x his own in the 150 and the 20s, the way G10's calls are. Rotation Read: +$227 (ahead 10, behind 5; placebo +$18); Grimes Nov 17 and Hezonja Nov 18 were this player. The tool's calls match the review's lists on Nov 16-18. Option `g20Off`.

**G21: the owned bench player whose role has not changed is left out, on every slate.** Stokastic has him on the bench, projected 10+, 10%+ own, 3+ games, Stokastic's minutes under his last-3 average + 3, and no box-score minutes read 3+ over Stokastic's (last-3 average; the trend, a last three that climbed 6+; the same-teammates-out games). Box Score Read: these 37 reached projection 7 times and were never a night-winner; +$783 (ahead 12, behind 3; placebo -$450). Shown under Weak chalk with a tick box: untick one to keep him, or give him a minimum. G7's own calls are unchanged. The tool's calls match the review's on Nov 16-18. Option `g21Off`.

**G22: the tip waves.** Before the build the tool names each later tip wave and the time to pull a fresh Stokastic file and run late swap (20 minutes before the tip). Late swap stays outs only; it now logs every lost start and new starter it sees, with how many of your entries hold him (`roleMoves` in `nba_swaps.jsonl`). Rotation Read: catching every late scratch +$79, never behind; replacing a held player who lost his start -$723, so it is not done.

**G23: the pool warning** (shown only). Every player at 5%+ projected own who is not in your pool, with his box-score line: starting or bench, his starts this season with his minutes and DK in them, his last three games, his games with the same teammates out. A star when he is starting and his minutes in his starts are 3+ over Stokastic's. Replaces the top-5-owned line.

**G24: the low-minute chalk line** (shown only). Each player under $5,500 projected 24 minutes or under who is owned (15%+, or one of the three most-owned under $5,000): minutes and points a minute, center or not, starting or bench, whether G7 or G21 leaves him out, his last ten games' minutes and best score, and our share beside his own. Sim Chalk: the sim puts him in 4.3x his share of the real best lineups; holding him down lost money, so nothing is built on it.

**First-start warning.** Stokastic has him starting, he has not started all season (5+ games), and his game tips 31+ minutes from now: the start is a guess (68% of these really started).

**Shadows** (saved each night, never entered), in `logs/shadow/<date>/<time>_nov19.json` unless noted: G18 (the 20s skip the most-owned player, 5-7 games); G19 (no live piece in more than 5% of the 150, 5-7 games, `g19spread` in the `_live.json` file); G11's block at 45; G8 with the box-score check (a bench call dropped when a minutes read is 3+ over); a first start held at his own; the low-minute chalk center held at his own; the owned bench player with a minutes read over, floored 1.5x; a starter whose DK in his starts is 5+ over tonight's projection, floored 1.5x; the narrowed-spread 20s (pool 20s picked by summed projection + 1.28 x the lineup's Std Dev, Std Dev halved at 24 minutes or under); the build without G20 and without G21. On 5+ games a shadow 150's 20s are its every 7th lineup.

**Logged** (`settings.boxRead`, `from150`, `tipWaves`, `dkCalls`, `simVsReal`): every box-score read for players at 10%+ own and everyone a rule touched; the regulars out; G20 and G21; the center split (a regular center out and his backup, with the share of minutes they shared; shown when under 10%); DK's calls; and for every player at 15%+ own, Stokastic's Optimal % (when slot 1 is the Data Hub export), our share and his own.

**New inputs.** A box for **DK's calls** (starters and if/then lines, as posted, with the time): saved and graded, no effect on the build. Slot 1 takes **Stokastic's Data Hub export** as well as the Pre-Contest one (the same numbers, plus Optimal % and Leverage); when it is the Data Hub file its Optimal % is logged, no effect on the build.

**The rotation record** (`rotation.py`): each morning, every game's substitutions from ESPN's play-by-play, who was on the floor every second, the closers' seconds (last 5:00 of the 4th) and the centers' overlap, in `logs/espn/rot_<date>.json`, backfilled to Oct 20 (29 days). ESPN's team rosters (position, height) weekly in `logs/espn/rosters_<date>.json`. Data only.

## Nov 17, 2026

From `NBA Contest Review Report 11-17.md` (Nov 15 and 16 added, 26 nights).

**G12, the low-owned stud floor, is off; G14 runs alone on 5-7 game 150s.** The floor was built Nov 15 ahead of its own pass line because it halved G14's cost. On its two live nights it lost 1.9 and 1.5 split top-1% lineups; on Nov 16 it put 71 lineups on Sengun and Davis on a night the top 1% held almost no studs. Over 13 nights G14 alone is +1.10 split top-1% lineups a contest (up 10, down 2) against +0.90 with the floor, for 0.4 of a point more cost (mean -1.67 a lineup, cash rate -3.1). The floor is saved each night as a shadow (`studfloor` in `logs/shadow/<date>/<time>_live.json`, with the stud G11 named), judged at 20 fires. `grade_night.py` rebuilds Nov 15-16 with the floor, as played.

**"Teammate back" no longer counts a teammate who was out in the same games.** A returning teammate counts only if the called player played in at least one game the teammate missed. Nov 16 is the only time it has happened (Mitchell and Harden both missed Nov 14 and each was called for the other). It feeds G7 (2-4 games) and the G8 shadow; it has changed no live build.

**The stud load is shown and logged before lock** (`settings.studLoad`): studs ($9,000+) a lineup in Stokastic's best 150, the field as projected and each built set, with a warning when the 150 holds twice the file's rate. Nov 16 was 0.32 / 0.43 / 0.75. Nothing in the build reads it.

## Nov 15, 2026

**On 5-7 game slates the 150 now takes only lineups with one live piece (G14), after floors for the low-owned studs (G12).** From `NBA Win Not Cash Report 11-15.md` and `NBA Juice The Live Piece Report 11-15.md`. Graded with shared finishes split (a finish on a lineup the field entered k times counts 1/k), the new tool's 150 was 32% under the field in the top 1% on Nov 7-14: the top of Stokastic's order, which the tool picks, is the field's own lineups (Nov 14: each of ours entered 25 times on average). Winning lineups are chalk with one live piece: the fewest-owned player near 5%, nobody under 2%.
- **G12 first:** each stud ($9,000+, projected 30+) at 5-20% projected own whom the plain pick holds under 1.5x his own gets lineups from the whole file, in its order, up to 1.5x his own. The floor also stands in for any raise on him later.
- **G14:** the rest of the 150 comes from Stokastic's lineups whose fewest-owned player is projected at 2-10%, by projected sum (G1). If fewer than 3x the lineups needed have one, the whole file is used and the build says so.
- Everything else as before: the 85% cap, the 4-lineup minimum, the takeover lean, G10, G11, late swap. The 20s, 2-4 and 8+ game slates are unchanged.
- Review, 11 nights: +0.99 split top-1% lineups a contest (up 7, down 3), top 0.1% and top 100 up, one top-10 finish where there was none; mean -1.0 a lineup, cash rate 36.2% -> 34.0%. Spending more bought nothing more at the top; tuning the band on 11 nights did worse held out, so it stays 2-10%.
- Nov 14 rebuilt from its saved inputs: as played +20.7, 2 top-1% lineups, best 232nd, split top 1% 0.07, cash 41%; with the rule +18.6, 3, best 155th, split 1.26, cash 37%. Cooper Flagg (15% own) was floored to 34 of 150.
- **Logged** (`settings.win`): the five highest ownerships summed, the players at 2-10% own projected 20+, the floors, how many file lineups had a live piece, the set's live share. **Two shadow sets** in `logs/shadow/<date>/<time>_live.json`: the rare pair (the two fewest-owned players' ownerships multiplied under 0.75% of the field, judged at 20 fires) and the 150 without the rule. `grade_night.py` rebuilds a night built before today without it.

**Dropped from the shadows:** the over-draft cap (G9; flat at the top at 15 fires). The predictor's calls are still logged. (The mid-tier starter floor, S1, was a review-only shadow; nothing in the tool to remove.)

## Nov 14, 2026

**Logged with every "teammate back" mark: who came back** (`roleMarks[].backInfo`, from `NBA Teammate Back Report 11-14.md`). His name, the share of his games he started before he sat (games of 8+ minutes), whether he is a regular starter (half or more, or starting tonight), his minutes a game before he sat, the team games he missed, and his projected minutes tonight. On record: when a regular starter came back all 6 calls busted, when a bench player came back 1 of 9 did; the review re-reads the split at 30 calls. The mark itself is unchanged: no narrower version beat it in the builds.

**Two rules from the Matchup and Leverage reports (G10, G11), and a leverage box.** Both are shown in Settings as soon as the projections are dropped, and either can be changed there before the build. Chalk is not touched by either.

**G10, the easy-matchup floor** (`matchup.py`, from `NBA Matchup Report 11-14.md`). For each team, what opposing players have scored against it over their own usual rate (DK points a minute in their other games), from the box scores before tonight, pulled toward zero for small samples. Players in the typed pool at 5-20% projected own facing a team at or over the line (the 75th percentile among 5-20% players on the earlier saved nights; +3.4% on Nov 13) are called, the five most generous at most, and each is floored at 2x his projected own in the 150 and in each 20, after the pick, the way the takeover lean is. Review: the 150 +2.58 a lineup and +0.71 top-1% lineups on 13 nights, the 20s +2.27 on 14; the same floor on players in tough matchups loses. The tool's figures match the review's to a quarter of a point and its calls on 53 of 54. Untick a call under Easy matchups to skip him; the next one in the pool takes his place.

**G11, the leverage block** (`leverage.py`, from `NBA Leverage Report 11-14.md`). A named stud is under 10% projected own, $8,500+, projected 15+, with regulars out (teammates of 15+ minutes worth 30+ minutes, 4+ assists or 12+ shots a game between them) or scoring over his projection (season average at or over it, last five 3+ over, or beat it on 60%+ of his saved slates). The pick is the one with the most of seven reasons. On 5+ game slates, 30 of the 150 are built around him from the typed pool (he is added if off it), and they replace the 30 lineups holding the most players the set has in 3 lineups or fewer. Review: +1.07 top-1% lineups a night, top-0.1% nearly doubled, the top unchanged on the nights he missed; a stud with no reason did nothing. The tool names the review's 37 named studs exactly and makes its pick on 22 of 23 nights (Nov 8: Flagg, not Sabonis, because the tool rates "owned under the usual" on earlier nights only; Sabonis did not play). Pick another named stud, or None, under Leverage stud.
- **Shadow:** the same block with the pick in 6 of each 20, saved in `logs/shadow/<date>/<time>_leverage20.json`.
- **G10 and G11 together**, run in the review's own harness on all 23 nights against the tool as built: the 150 +1.52 a lineup, +1.26 top-1% lineups (up on 10 nights, down on none), best rank better on 8 and worse on 2; the 20s +2.27. Each alone reproduces its report.

**Leverage box:** the sharp's leverage plays, one per line with a word of why, saved with the build (`settings.leverageCalls`). Nothing in the build reads it.

**Box scores** (`role.py`) now keep each player's points, assists and shots (day files version 2; every day refetched). **Logged** with each build: the matchup figures, the line, the list and the calls (`settings.matchup`); every named stud with his reasons and numbers, the pick, and the block with the lineups it replaced (`settings.leverage`). `grade_night.py` rebuilds a night built before today without either rule.

## Nov 13, 2026

**The field predictor: logged, and a shadow build. The entered lineups do not change.** From `NBA Predicting The Field Report 11-13.md` (build list 2 and 3; ledger G9). `field.py` predicts each player's real own from Stokastic's own and what was known before lock. It is the review's predictor, cut to the six inputs that carried 99% of it: LineStar's own against Stokastic's, his own against what his value rank usually draws, his last game and last five games against tonight's projection, the takeover mark, a new starting job. ETR is left out (the tool takes no ETR file). Fitted once on the 22 saved nights and frozen in `field_model.json`; leave-one-night-out it misses real own by 1.81 against Stokastic's 2.14 (chalk 4.16 against 4.85), the review's numbers, and names 24 of the review's 26 over-draft calls (the two others are on Oct 25, an ETR night).
- Every build: each player's predicted own and the night's **named over-drafts** (the field predicted to take him 3+ points over projected own, at 5%+) and under-drafts, shown in the build's notes and kept under `settings.field`.
- **Shadow:** the same set with each named over-draft capped at half his projected own, saved in `logs/shadow/<date>/<time>_overdraft.json`. In the review it was ahead in both sets on its 13 nights (150: +0.82, +0.17 top-1% lineups; the 20s: +1.03) but not proven; judged at 25 nights with a call.
- It needs the LineStar file (most of the predictor). With none there are no calls and no shadow, and the build says so.
- Also logged: which Stokastic pull the build read and when (`settings.pull`; own moves several points in the last 90 minutes), and every lineup's summed projected own (`ownSum` in `nba_builds.jsonl`).
- Nov 12 replayed: over-drafts Duncan Robinson (16% → 20%) and Bones Hyland (6% → 9%), the review's two; under-drafts Jenkins, Brown, Embiid, Maxey.

**`grade_night.py` writes the field log** to `logs/field/<date>.json`: real own joined to Stokastic's and the predictor's (with the miss table, chalk and 5-20% apart, and how the named calls went), each of our lineups' summed projected own and its copies in the field, the field's 20 most-copied lineups (with how many users hold each: one user entered the same lineup 150 times on Nov 12), and the night's failed chalk (25%+ real own, under 70% of projection) with the top 1%'s first three pivots.

**Weak chalk is left out on 2-4 game slates.** From `NBA Weak Chalk Rebuild Report 11-13.md`. Weak chalk is a player at 20%+ projected own with no role change tonight (no takeover mark, no minutes lift of 5+ over his real last five games, no new starting job) who comes off the bench, has a teammate at his position back tonight, or is projected under 22 minutes. On 22 nights those 31 calls reached projection 19% of the time against 49% for the other chalk; leaving them out of the pick put more lineups in the top 1% on all 8 short slates (150: +2.9 a lineup, +1.4 top-1% lineups a contest), and it held with the "no role change" filter chosen held-out. Capping them or forcing a salary shape on the lineups without them did not.
- 2-4 games: the calls are left out of every lineup, the 150 and the 20s; the lineups refill on their own (they come out more mid-range). Settings shows the night's calls as soon as the projections are dropped; untick one to keep him. A typed minimum also keeps him.
- 5+ games: a shadow only. The build is unchanged; the 150 and 20s it would have built are saved in `logs/shadow/<date>/` for the review (it rests on one night there, Nov 9).
- Real minutes and starts come from ESPN's public box scores: `role.py`, one small file a day in `logs/espn/` (seeded with Oct 20 - Nov 12 from the review's own files), fetched in the background when the tool starts and before each build. A name that does not join falls back to the one player on his team with the same last name and first initial (Alexandre/Alex Sarr, Gregory/GG Jackson). With box scores missing the rule is not applied, and the build says so.
- Replayed on the 22 saved nights the tool's calls match the review's on 30 of 31 (Harden on Oct 31 is 19.7% own in the tool's copy of that night's file) plus Isaiah Jackson on Nov 1 (projected 21.8 minutes). Nov 12: Morez Johnson and Kevin Huerter, the sharp's two calls.

**On 5-7 games Stokastic's lineups are picked by projected sum.** From `NBA Shark Edge And Slate Triggers Report 11-13.md` (T2): on the nine 5-7 game nights, ahead on the mean on 8 (+1.9 a lineup), top-1% lineups +0.11 a contest, best rank 404 → 359. On 8+ games the Top 10% figure stays ahead and stays. The log keeps it as `sets.big.filePick`.

**Logged with every build, no effect on it** (`typed.json` → `settings`): the weak chalk calls and every chalk player's role marks (`weakChalk`, `roleMarks`); the Bones type (`bonesType`: cheap, under 24 projected minutes, 1.1+ DK points a minute, two earlier games of 6x his salary in under 24 minutes; half went over Stokastic's ceiling, 10 of 15 were off the pool); the sharp's **bad chalk** calls, a new Settings box, one name per line with a word of why (`badChalk`); the slate traits (`slateTraits`: share of teams tipping 30+ minutes after the first game, the gap between the top two studs' projections, studs projected 40+).

**`grade_night.py`** rebuilds a night with only the box scores before it, and a night built before today without the weak chalk rule and with the old file pick, so seed 0 still reproduces the played set (Nov 12: +7.3 and +8.9, as played).

## Nov 12, 2026

**The 150's takeover lean, added: it was in the tested spec and left out of the Nov 7 port.** The prototype's final spec (`takeover_k=1.5, takeover_cap=0.95`, the 150 only) floors takeover chalk — the takeover mark (projection 1.3x his normal and +5, a regular out leaving 10%+ of the team's normal projection open) at 15%+ projected own — at 1.5x his own, capped at 95%. The Nov 7 port kept the mark as a warning and applied nothing, so every ledger row has been graded against a spec the tool did not run. Found by `NBA Contest Review Report 11-12.md` (row T13).
- Over 21 nights in the harness: +12.4 / 2.48 top-1% lineups a contest with the lean against +12.2 / 2.29 without; it acts on 10 nights (ahead on the mean on 6, behind on 2); in the 20 it costs, so the 20 stays without it.
- Applied after the pick to the whole 150 (Stokastic and own lineups), with typed caps respected, before the 4-lineup minimum — as in the prototype. The build names the player and the target; the log keeps them under `sets.big.takeoverLean`.
- Rebuilt from the saved inputs: Nov 11 Wolf to 81 of 150 (played +8.0, 1 top-1%, best 579 → +9.8, 2, 327); Nov 7 Ayton to 65 of 150 (+19.8, 10, best 13 → +16.8, 9, 41 — he lost his start); Nov 9 no takeover chalk, identical.

## Nov 10, 2026

**`grade_night.py`: the seed rebuilds no longer see the night's own winners.** The 20-max rebuilt with seeds 0–5 reads the winners' ranges from every saved night, and once a night's standings are saved that included the night being graded — its own top 1%. The live build never did (it reads only nights before today). The rebuild now reads only the nights before the graded one, and seed 0 reproduces the set played exactly on Nov 7, 8 and 9 (before, Nov 9's seeds all read above the played set by up to 8 a lineup).

## Nov 9, 2026

**The 20-max is the typed pool only again; the Nov 8 add is out.** From `NBA 20-Max And Pool Add Report 11-09.md`: on 19 nights (38 20-max contests, six seeds) every version of adding Stokastic's off-pool players lowered the 20-max — pool only +12.3 / 1.60% top-1%, the Nov 8 version +11.9 / 1.56%, the every-night Stokastic 150's +11.0 / 1.51% (2–4 games: top-1% rate halved), the 50's or 20's +11.6 / 1.21% and +11.9 / 1.23%. Into the 150's own lineups the adds cost 1.1 a lineup for nothing at the top. The pool already held 113 of the 127 slate-breakers.
- Nov 8's 20s were a normal set drawn badly: Acuff (in the pool) at 5% and 20%, Giannis and Lopez under the field, Kuzma and Klay Thompson off every shark's 20. The same pool rebuilt with six seeds ran −2.8 to +10.7; the sets played were +0.4 and −4.1.
- The top-3 raise and the two different 20s stay as they are (no raise, a 1.5x raise and a lowest-value swap all read lower over 38 contests).
- The 150 is unchanged: its Stokastic lineups still carry whoever is in them.

**`grade_night.py`: the pick's tilt.** From `NBA Off-Pool Scenarios And Pool Weight Report 11-09.md` (build list 6): every pool player at 5%+ projected own, our share in each played set against the top 1% and the sharks' median, grouped by value (projection per $1,000: under 4.8, 4.8–5.5, 5.5–6.5, 6.5+) and by value rank among the pool players in his $500 salary band, then the players one by one. The review found the pick by projected sum runs heavy on the best value in a band, 35%+ chalk and punts, and light on low-value players (Acuff's type); every floor and cap that corrects it lost on 19 nights, so it is watched, not built. The same report: no news swap, no pool-weight rule, no pool add — nothing else changes.

**`grade_night.py`: two more blocks.**
- Where each played set lost and gained against each shark's set and the contest's top 1%: (our share − theirs) × his real points, the five biggest costs and three biggest gains. The lines sum to the gap between the two sets' average lineups.
- The 20-max rebuilt with seeds 0–5 from the night's saved inputs (temporary logs), each graded against the field with its best rank, and where the played set falls among them. About 25 seconds a night.

## Nov 8, 2026

**The 20-max pool takes in the Stokastic lineups' off-pool players.** The user's call: the 150's Stokastic lineups are not pool-bound, so a player they bring in should be open to the 20-max too.
- After the 150 is built, every player in its Stokastic lineups who is not in the typed pool is added to the 20-max's pool. He may or may not make a 20-max lineup; nothing forces him in.
- Only when a pool is typed (with no pool the 20-max already draws from the whole slate) and only from Stokastic lineups actually used in the 150. On 2–4 game slates the 150 has none, so nothing changes.
- The build names the added players, and the log keeps them under `sets.small.fromFile`.
- Nov 8 rebuilt from its saved inputs: eight added (Keyonte George, Ace Bailey, PJ Washington, Zion Williamson, Morez Johnson, Kyle Kuzma, Naji Marshall, Brice Sensabaugh); seven of them made at least one of the 40 20-max lineups.
- Not tested by the data chat; grade it after the fact with the rest.

## Nov 7, 2026

**Settings: tick the contests to fill.** The user hand-builds the contests that are not the 150 or the 20-maxes, and the tool must not overwrite them.
- Dropping the DK file lists its contests as tick boxes at the top of Settings (it opens when the file holds more than one). Contests of 20 or more entries start ticked.
- Only ticked contests are built and written to the upload file. An unticked contest's rows are left out entirely, so DK keeps those lineups exactly as entered; the build names the contests it left alone.
- Each ticked 20-max gets its own set. Nothing ticked stops the build and says so.
- Late swap is unchanged: it still checks every entry in the file, and only replaces players who are out.

**Two 20-max contests get two different sets.** From `NBA Slate By Slate Calls Report 11-07.md`, section 5C: on 17 nights with two 20-max contests, the next 20 in the pick order for the second contest gave 0.61 top-1% lineups a night (both contests) against 0.56 for the same 20, with a better best rank (396 against 428) and the mean within 0.2. Inside the noise on 17 nights; on the check list for 20 more.
- One DK file with several 20-max contests: the first gets the top 20, the next the next 20 in the pick order (picked together under the 90% cap), and so on. Each set gets its own top-3 raise. A 1-entry contest takes the first lineup of the first set.
- Nov 2's file (150 + Four Point Play + And-One + a 2-entry contest) built clean: the two 20-max sets share 0 of 20 lineups.

**Late swap: the out player plus one, by projection.** From `NBA Slate By Slate Calls Report 11-07.md`, section 5B: on the 26 of our lineups that held an in-night out (Jerome Oct 31; Toppin, Z. Williams, Poeltl Nov 1), swapping the out player plus one more by the fresh pull's projection scored 282.1 real points against 269.1 one-for-one and 271.6 for the old swap.
- A lineup with an out player (ruled out, removed, or over a typed cap) takes the roster with the most projected points from the fresh pull that drops him and moves at most one more unlocked player. No pool preference, no simulation. Typed caps still hold.
- The search pairs his slot with each other open slot over the top 20 by projection and the top 20 by value, so the second move can spend the freed salary.
- Oct 31 replayed: all six lineups holding Jerome swapped him and one more for Cam Spencer (40.2 real) and an upgrade.

**The new build.** From `NBA Before The Build Report 11-07.md` (the final spec) and the three reviews before it; the code is `newbuild.py`, ported from the prototype in `~/Downloads/NBA Results 1/Prototype/`.
- **The 150 by slate size:** 2–4 games all from your pool; 5–7 games all from Stokastic's lineups (every file dropped, as one set, picked by their Top 10% figure); 8+ games 75 from Stokastic and 75 from your pool, drawn the old way (projection^3, up to $2,000 left, 4,000 candidates).
- **Pool lineups:** projection^2.5, within $300 of the cap, kept inside the ranges the top-1% lineups fell in on earlier nights of the same slate size.
- **The 20-max** is its own set from your pool (not a slice of the 150), with the night's top three owned (15%+) raised to 2x their projected ownership, at most 95%.
- **One cap:** 85% of a 150, 90% of a 20. A 150 has nobody in fewer than 4 lineups.
- **Gone:** the simulation, the bar, the win-rate score and duplicate model, neutral rules, the tier cap, core floors, pool adds and stud floors. Removals no longer shift points to teammates (build and late swap).
- **Kept:** your pool, removals, caps (a cap at 0 is a removal) and minimums; the DK readers, checks and upload writer; the build log.
- **Saved every night:** each Stokastic projections file dropped, with its time, and what moved between pulls (`logs/pulls/`); the build's input files (`logs/inputs/`); the names the old add rule would have added; the late swap's risers it did not act on.
- **Tested on 16 saved nights** with each night's pool, one seed, graded on the real standings: the 150 +12.9 a lineup against the field with 1.71% top 1%; the 20-max +15.4 with 2.81% (the prototype's six seeds: +12.1 / 1.38% and +12.2 / 1.40%; our real sets +6.9 / 1.25% and +7.5 / 1.03%).
- Showdown still runs the old build. The old classic build is `run_build_old`, kept for after-the-fact replays.

**Late swap: outs only.** From `NBA Where The Points Come From Report 11-07.md` and `NBA Full System Review And Prototype Report 11-07.md`:
- The swap now replaces a player who is out (ruled out, removed by you, or over a typed cap) and moves nothing else. No news swaps at +8, no no-news swaps at +14.
- Why: over 34 contests the old swaps added about a point a lineup and gave back top finishes, 42 top-1% lineups down to 36. Where a pre-swap export exists, our 20-max sets ran 2.27% top 1% before the swap and 1.03% after.
- A typed cap still trims, as before. Each held lineup says "outs only" and names any news player who stayed.
- The "allow no-news swaps" box is greyed out while outs only is on.

## Nov 2, 2026

**Late swap: your player caps now carry into it.** The user: a starter listed on the bench, a DNP risk, in 28% of the mini-MAX — "limit that to 10-15%, eat the risk if he does play".
- The late swap reads the "Cap individual players" box, per contest, the same way the build does ("Name 20" = 20 lineups, "Name 12%" = a share).
- A capped player over his cap is taken out with no bar, as a late scratch is, until the contest is at the cap. The lineups where he costs least to replace go first. Still at most two players moved.
- No swap brings a capped player in past his cap. A locked player can't be taken out, so the page says if he stays over.
- The notes say each capped player's count before and after.

## Oct 29, 2026

**Late swap: no swap moves more than two players.** From `NBA Late Swap Parameters Note 10-29.md`, every saved swap night replayed and graded on what the players scored:
- Two-player swaps: 19 made, 13 gained, +129. Four or more: 14 made, 4 gained, −163, including all six of Oct 28's big losses (rebuilds around Capela).
- Capping every swap at two: −64 → +118 over the saved nights. Oct 28 goes −366 → −24; Oct 26 gives back some (+249 → +104).
- Applies to news and no-news swaps. A ruled-out player is still always swapped out.
- Not changed: the +8 / +14 bars, the team limit, the aggression from rank, 1,500 sims. Watch: bench-move news (Allen +90, Holland −36, Capela −366) — decide after three more swap nights.
- Oct 28 replayed: 2 swaps (both no-news, +14), Curry kept in every lineup.


**Late swap: a news swap has to take the news player out.**
- Before, bad news on one player opened the whole lineup at the +8 bar, so the tool could keep the news player and swap anyone else. Oct 28: Capela moved to the bench, and 25 of 27 swaps kept Capela and sold Curry, the night's top scorer.
- Now a news swap must take the news player out and clear +8; the rest of the open lineup can change with him. Every other move is a no-news swap at +14, even in a lineup holding the news player.
- No-news swaps are back ON by default (the user's call). Good news (bench to starting, projection up) comes in through them at +14. A lineup projecting top 1% still never takes one.
- A ruled-out player is still always replaced.
- New news: a starter who stays a starter but loses 25% and 5+ of his minutes.
- Oct 28 replayed: 27 swaps → 9 (5 take Capela out at +8, 4 no-news at +14). Curry sold 25 times → 3.

## Oct 28, 2026

**Settings page tidied.** The settings that run themselves (lineups, ours, contest size, neutral build, round-out, ownership lean, how full, minimum projection) sit under a closed "Advanced" fold. The main settings are now just the pool, players off the pool, late scratches, caps and minimums.

**Lineups, ours and contest size fill themselves in from the DK file**
- Lineups: the biggest contest's entry count in the DK file.
- Ours: half of a 150-max, 11 of a 20-max (still 15/5 on 5–7 games).
- Contest size: prize ÷ entry fee ÷ 0.84, read from the contest name and fee in the DK file. Against the real standings, Oct 20–27, it matched within 0.5% on 22 of 23 contests (e.g. $30K mini-MAX $0.50 → 71,343 real). The one miss was opening night's And-One, which didn't fill.
- Slot 3 says it when the file is dropped, e.g. "NBA $20K mini-MAX — 150 lineups, ~47,585 entries". The boxes are still there to override. The contest size is now in the build log too.

One build from three reviews: `NBA ETR Deep Dive Report 10-28.md`, `NBA Recency Ownership Report 10-28.md` and `NBA Bar Field And Ranges Report 10-28.md`.

**Even ranges for players projected 10+**
- The simulation drew every player from a right-skewed range (big nights stretch further than bad ones). Real nights don't look like that: across 811 players who played, Oct 20–27, they reached further down and slightly less far up.
- 14% landed under their simulated 10th percentile, against 10%. With an even (normal) range it's 10.9%, and the fix held on 8 of 9 nights left out of the fit. Studs went from 21% to 15%.
- Players projected under 10 keep the skewed range.
- Rebuilds: top 0.1% finishes 34 → 39 in the 150-max (a reseed gave 32). Who the build plays didn't change.
- Not done: lowering every projection (it needed twice the measured gap and broke the top of the range) and a "short night" chance (it pushed the bar up and did nothing).
- Still true: cheap chalk and players on the losing side of a 20+ blowout land low far too often (cheap chalk 27% → 15%). Their whole range sits 4–7 points high, which a range change can't fix.

**The bar's field leans to Stokastic's projected ownership where the two differ by 5+ points** (classic)
- The bar is built from Stokastic's lineups file, which runs about 5 points light on players coming off good games. Stokastic's projected ownership is closer on them.
- Where a player's share of the file is 5+ points off his projected ownership, the file is re-weighted so his share matches it. Everyone else is left alone. Example: Achiuwa, Oct 27, 35% of the file → 48% (real 52.5%).
- The page lists who was moved, under "All build details".
- Rebuilds: top 1% finishes 266 → 296 in the 150-max, mostly on 2–4 games (reseed 264), worst-10% slightly better. Matching everyone fully or halfway cost the 2–4 game tail, so only the 5+ gap version is in.
- Together with the even ranges: top 0.1% 41 against 34, top 1% 301 against 266.

**Each player's share of Stokastic's lineups file is logged** in the build log and `nba_slates.jsonl` (`file_share`). The Recency review needed it and it existed only inside the build.

**ETR removed** (subscription ended). Its slot, reader and log fields are gone; contest standings is now slot 5. Slot 1 still refuses an ETR file by name.
- Why, over seven nights: its projections were slightly better than Stokastic's (0.2 points a player, mostly bench players), its ownership was two to three times worse at the chalk end every night, and building on it alone lost at the top end on 5+ game slates. A 50/50 blend was inside the noise.

**20,000 simulations per build** (was 4,000)
- 4,000 came over from NFL and WNBA and was never tested on NBA.
- Oct 27, same candidate lineups, two different random draws: the 75 lineups chosen matched 37 of 75 at 4,000, 46 at 10,000 and 52 at 20,000. Player exposures were stable at all three, so this sharpens which exact lineups are picked; it doesn't change who is played.
- Costs about 25 seconds a build. Late swap keeps its own count.

**Logging for the next reviews** (`NBA Review Report 10-28.md`, items 2–4)
- **Each player's range against what he scored.** Every build logs each player's simulated p10 / median / p90, with salary, ownership and the game's spread (from LineStar). Grading writes it against the actual score, real ownership, favorite or underdog, starter and minutes to `nba/logs/nba_player_ranges.jsonl`.
  - Why: cheap chalk has landed under its p10 31% of the time, against 10% expected, and blowout games are rare. This is the record that will show whether it's a pattern.
- **The bar against the real lines.** Every build logs the bar it ranked against. Grading writes it next to the contest's real top-1%, top-0.1% and first-place scores in `nba/logs/nba_bar_lines.jsonl`.
  - Why: the bar ran about +21 over the real top-1% line on 2–4 games and −22 under it on 11.
- **Cores typed under the slate rule** now read back as "3 cores read, treated as pool players", not "0 cores".
- Builds before Oct 28 have no ranges or bar logged, so they grade without them.

**Cores removed from the page.** Since Oct 24 a core has been a plain pool player, and the sheet's pool already lists them. The build and late swap still read cores from the command line (and the old core floor with neutral set Off), but the page no longer asks.

## Oct 27, 2026

From `NBA Thorough Review Report 10-27.md` (8 slates, 23 contests, about 7,000 rebuilds on the same seeds).

**The slate decides: nothing to remember**
- **Neutral build:** on at 5–7 games, off at 2–4 and at 8+.
  - 2–4 games, 150-max: top 0.1% went 3 → 19 with it off, and lineups in the field's bottom 10% went 18.5 → 7.
  - 8+ games: money went $97 → $159 with it off.
- **Pool round-out adds:** off under 5 games, on at 5+. On 2–4 games they hurt, and they were behind most "nobody would do this" exposures. On 5+ they helped.
- **Slot 1 says what the slate gets**, e.g. "7 games … → neutral on, round-out on". The check line says it again after the build.
- **Late swap follows the same rule**, so the set is only held neutral when it was built neutral.
- Both settings are now **Auto** on the page. On and Off still override, and the build says "set by hand".
- **Cores stay plain pool players either way.** Only a hand-set Off brings back the old core floor.

**20-max: no lineup from past the 1,000th candidate**
- Oct 26's near-last And-One lineup (O'Neale) was candidate 3,966 of 4,000, taken by the "filled by score" fallback.
- A short slot is now filled inside the top 1,000: inside the caps first, then anything. It goes deeper only if nothing inside fits.
- Minimums may still go deeper.
- In tests this changed no scores; it removes that kind of lineup.

**Caps are lineups now**
- "Reed Sheppard 50" means at most 50 lineups, the same as the minimum box. Add % for a percentage ("Reed Sheppard 33%").
- Three nights of caps had been typed as counts while the box read percentages; for example, Booker "2" was 2%, 3 of 150.
- A count bigger than the set caps nothing and is named back. A percentage over 100 is refused rather than quietly set to 100%.

**The check line tells the truth**
- **Arm split:** shows the ours/Stokastic split as built, not as planned.
- **Tier cap:** the finished-set check now covers the 20-max tier cap too, and names any overrun.

**Bugs fixed**
- **Late swap:** a swap DK refused stayed in the set's team and side counts. Now it's only counted once DK's rules pass.
- **Rotation, short sets:** with fewer lineups than games (a 5-lineup Stokastic arm on 7 games), the spare main games went to the first games alphabetically, and the gap was counted as "could not fit". Now the spares go to whichever games reach them first.
- **Salary-left factor:** it was missing from the Stokastic half's duplicate estimate.
- **Game count:** only counts real "A@B" games.

**Logged per build:** the slate rules; each arm's actual size; how each lineup was taken (rules, minimum, fill, any); its place in the scored list; tier-cap overruns; and cap lines too big for the set.

**Not built, per the report:** a new generator for 5+ games, and the candidate limit on the 150-max. Both were tested and neither helped. Late swap stays as built.

**What would change it:** two more 5–7 slates where neutral off beats neutral on (top 1% and the tail) moves 5–7 to off. A second 11-game slate where neutral wins reopens 8+.

## Oct 26, 2026

**Late swap: news swaps may add a team at its limit** (`NBA Review Report 10-26.md`)
- **What changed:** a swap forced by bad news no longer checks the team limit. The 50/50 sides still hold, and no-news swaps (off by default) keep the full check.
- **Why:** across the saved nights the team-limit check blocked 4 good news swaps (+85 real points) and 1 bad one. The chalk drift it was built for is already stopped by no-news swaps being off.
- **Replay of Oct 21 at 7:17:** 4 mini-MAX swaps, +79 real points, all gaining (before this change: 3, +39).
- **The rest of the review said keep:** the team limit, dropping the Stokastic half under 5 games, the 20-max tier cap (10 peers, 50%), the 8% bench line, bad news only, and no-news swaps off.
- **Watch:** neutral against the old build is 4 nights to 2 so far. The old build won Oct 21 (11 games) and Oct 25 (4 games); on Oct 25 it was through a heavy DET stack of Stokastic-file lineups that neutral can't make (#12 against #113).

## Oct 25, 2026

From `NBA Review Report 10-25.md` and `NBA Follow-up Report 10-25.md`.

**Late swap**
- **Only bad news reopens a lineup** (ruled out, projection cut, moved to the bench). Good news is listed but reopens nothing.
- **A move to or from the bench counts as news only when projection or minutes moved 8%+.** Every bench move is logged with its percentages so the number can be re-fit.
  - 8% keeps Oct 21's Grayson Allen swaps, which gained.
  - It drops Grant, Sasser and Risacher, whose swaps lost.
- **No-news swaps are off by default.** They went 4 for 15, −198 points, over five nights. A checkbox next to Late swap turns them back on.
- **Swaps respect the neutral team limit and sides across the set.** A ruled-out player is still always replaced.
- **Each run saves its input files** (projections, DK export, standings) for exact replays.
- **On the saved nights:**
  - Oct 24: 0 swaps instead of 18. The 18 had cost 278 points.
  - Oct 21 at 7:17: a handful of Allen-news swaps, all gaining in real points.
  - Oct 21 at 8:13: untouched.

**20-max (any build of 20 or fewer)**
- **On 3+ games:** a player with 10+ tier-mates (within $600, projected at least half his) is held to half the set. Typed caps win.
- **On 5+ games:** the split becomes 15 ours / 5 Stokastic.
- The check line shows both.
- On 5–7 games the median best rank went from 3.1% of the field to 0.3%. Low confidence: five contests.

**Tracking only:** grading writes each team's starter and bench residual to `nba/logs/nba_team_residuals.jsonl`, for the depth-chart pattern (PHI, HOU, BKN starters high, benches low).

**Not built:** a team limit sized by each team, or adjusting for a team's projection bias. Neither held up.

## Oct 24, 2026

**Two late-swap bugs fixed** (found on the Oct 23 night slate: 3 cores, no pool, 0 of 20 changed)
1. **Cores alone are no longer a pool.** With no pool typed, every other player had counted as "off your pool". Each swap then needed +24 to +32, and nothing moved. Now "off your pool" only applies when a pool was typed or logged.
2. **The bench rule no longer floods the news.** A bench player beaten by a cheaper starter now counts as news only if you hold him and there's no logged build of him to compare against. That night it called 27 players "news"; the same files now show the 3 real changes (Gregory Jackson starting; Gui Santos and Jerami Grant to the bench). Rerun on the same 9:55 pm files, 8 of the 20 lineups would have moved instead of 0.

**Neutral build, on by default**
- Built like NFL showdown: field ownership is shown, but it never steers the build.
- **Main game rotated:** each lineup's main game is rotated evenly across the slate.
- **Sides 50/50:** inside that game, the two teams are held even.
- **Team limit, by slate size:** none at 2 games; 1.25× the even share at 3–7 games (63% at 6); a loose 1.5× at 8+ (47% at 11).
- **Stokastic's half:** dropped at 2–4 games; kept at 5+ and held to the same rules.
- **Cores are just pool players** (your call): they're the sharp's cash-game reads, not build-arounds. With no pool, they carry nothing. Late swap treats them the same way.
- **8+ games:** a quota-aware generator, so the team limit can actually be reached.
- **One line** in the check row says what was applied, and how close the set got to the limit.
- **Untick "Neutral build"** (`--no-neutral`) for the old build.
- From `NBA Neutral Build Report 10-24.md`, against the old build on the same seeds:
  - 2 games: best rank #327 → #137.
  - 3 games: #723 → #179, top 10% 9 → 22.
  - 6 games: top 1% 0 → 6, top 10% 6 → 25.
  - 11 games: limits cost money; that's why the 8+ limit is loose.
- Rebuilt here:
  - Oct 23: CHA 100% → 65%, IND 80% → 65%, Schroder 76% → out of the top four.
  - Oct 21: LAC 90% → 58%, Jerome 79% → 55%.
  
  One slate per group on 5–7 and 8+, so grade the next few.

## Oct 23, 2026

**New info section after a build**
- **One check line.** Everything that confirms the files and the build is right collapses into one green ✓ line. If anything is wrong, it turns red and lists only what failed.
- **In 0 lineups:** everyone from your pool, cores and added players who's in no lineup, so you can give them a minimum before downloading.
- **Overweights:** every player 15+ points over the field, with:
  - how much of the set's chance at the top 1% survives his floor night, and what his ceiling night adds;
  - his same-range peers (within $600, a 40–60% coin flip to outscore him), with our exposure and the field's.
  
  It shows the bet; it doesn't change the build.
- **Short lines** for the added players, the cores, and the most-used players against the field.
- **Every original message** is still under "All build details" at the bottom.
- The overweights and the zero list are logged each night, so 10–15 slates can say whether floor nights cost what the simulation says.

**Cheap tier gets a real range**
- Anyone projected under 10 now gets a spread of at least 6 points; Stokastic's file gives them 0.3–3.
- Why, from `NBA Range Of Outcomes Report 10-23.md`: across Oct 20–22, 54% of these players beat the tool's own 90th percentile, when it should be 10%. WNBA showed the same shape.
- Players projected 10+ were measured as right, so they're unchanged.
- **Not built, per the report:** no limit on going over the field and no peer spreading. On 3 slates a limit was free on the 2-game night but cost about $45 on the 11-game night.

**Late swap: see each lineup**
- Each row of the late-swap table has a **lineup** button, like WNBA's. It opens what you entered next to the proposed lineup, slot by slot, with the changed slots lit.
- Marks: 🔒 locked, ★ core, ◇ off your pool. Each player shows salary, projection and ownership.
- The swap table's change column now wraps, so the table fits the page.

## Oct 22, 2026

**Salary left counts in the duplicate estimate** (classic)
- Based on `NBA Salary Left Report 10-22.md`, which looked at every roster in six DK standings files.
- What it found:
  - Rosters that leave salary are duplicated far less, even at the same ownership.
  - The tool's estimate ran backwards on this.
  - The effect is much stronger on small slates: 27% of full-cap rosters were duplicated on the 3-game slate vs 7% on the 11-game slate.
- The estimate is now multiplied by ×1 at $0 left, ×0.5 at $100–300, ×0.15 at $400–700, ×0.05 at $800–1,200, and ×0.03 beyond that.
- Over 10 seeds on both slates it moved no money. It changes which lineups get picked on chalky, small slates. If it keeps moving nothing after five small slates, take it back out.
- Not changed, per the report:
  - The $2,000 limit on unspent salary, because it never binds.
  - Deliberately building lineups that leave salary, because the ranking discards them.
- Separate, not fixed yet: the counts taken from Stokastic's lineups file run 2–4× too high.

**Stud adds in the pool round-out**
- Adds the 3 highest-projected players above $7,500 who are under 10% projected owned and not on your sheet.
- Each gets a minimum of 2× his projected ownership, in lineups, at least 1. Oct 21 would have been Edwards 10, Banchero 7, Sengun 4 of 150.
- Why: on Oct 21 Edwards ($8,800, 3.3% projected) scored 72 and was in 8 of the field's top 10, and we had none. In the pool alone he reached only 1–3% of lineups, because the ranker doesn't see ownership at this contest size.
- Evidence so far, from `NBA Stud Report 10-22.md`, rebuilt over 10 seeds:
  - Oct 21: median mini-MAX net went from +$105 to +$132.
  - Oct 20: the rule adds nobody.
- Two slates aren't proof. Keep the rule if, on at least 8 of the next 12 mini-MAX nights, it beats the same build without it.
- Cap a player at 0 to skip him (e.g. Booker), and the next stud takes his place. A minimum you type wins.

## Oct 21, 2026

**Old projections are refused** (commit 3f1c387)
- What happened: the morning Data Hub file still held Oct 20's games (BOS, DET, NYK, OKC, PHI, SAS). Slot 1 gave it a green tick, so tonight's pasted pool matched nobody. Lineups had to be built by hand from the command line minutes before lock.
- Slot 1 now refuses a projections file whose games match a build from an earlier day ("OLD SLATE — … built on 2026-10-20").
- Slot 1 now lists the games in the file, not just how many.
- If the projections and the DK entries are for different nights, both slots turn red and Build and Late swap stay off.
- A refused file clears the player list instead of leaving the old players in place. Picked names that aren't on the new file are dropped.
- Pasted names that don't match show in red under the pool box.
- The page is never served from the browser's cache.
- Late swap refuses an old night's projections too.

**Pool round-out** (commit 299b927)
- Classic only. Adds the 5 best points-per-dollar players at $4,500 or less, and the 5 best from $4,600 to $7,500. Every add must project 14 or more.
- The added players are named in a note and logged.
- To turn it off, untick "Round out the pool automatically" (`--no-pool-adds` on the command line).

**Late swap** (commits 2e5218b, 300d038, f31ae57)
- Classic only. WNBA's rules, run on NBA's files.
- Locked players stay in their slots.
- A player who is ruled out or removed is always swapped. No bar, no extra message.
- News on a player reopens the whole lineup. The best lineup from the open slots is used if it beats the current one by 8 points.
- With no news, the bar is 14 points.
- The projected final for every lineup counts time left on the clock (DK's TimeRemaining).
- You can untick any swap before downloading.
- Both policies, free and news-only, are logged to `nba/logs/nba_swaps.jsonl`.

**Build checks and logging** (commit 9a734a4)
- A projections file that isn't Stokastic's is refused. On Oct 20 ETR's file ran in slot 1 unnoticed.
- Every build logs each file's name and fingerprint.
- Minimum lineups per player are set as a count, not a percentage.
- ETR slot added. It is logged only and not used in the build.

## Wanted, not built yet

- **Teams that fail together (asked Oct 24).**
  - Oct 23 main: CHA was in 100% of our lineups and IND in 80%, against the field's 79% and 64%. Both got blown out, so the set was dead.
  - The simulator draws every player independently (`GAME_SD = 0`), so it can't see a blowout.
  - `NBA Team Blowout Report 10-24.md`: teammates don't correlate on average, but collapses happen far more often than the ranges allow. That's about 20 slates from being sized.
  - The neutral team limit (Oct 24) now caps the exposure.
  - **Still open:** blowout nights in the simulator, once there's data to size them.

## Tonight's lineups (Oct 21)

- Built from the command line, because the page still held this morning's file.
- Files: Stokastic Pre-Contest projections and lineups, plus the three DKEntries files.
- Pool: the 54-name sheet.
- Cores: Anthony Davis, Darius Garland, Ty Jerome.
- Outputs: `UPLOAD-NBA-1021-{miniMAX-150x050, AndOne-20x1, Sharpshooter-20x3}.csv`.
- Contest sizes were guessed: 70,000 for the mini-MAX and 30,000 for each 20-max. The real sizes were 71,343 / 29,726 / 15,854.
