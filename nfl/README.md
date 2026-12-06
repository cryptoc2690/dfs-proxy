# NFL lineup builder — showdown and main slate

Builds up to 150 DraftKings NFL lineups from Stokastic's exports and writes a
file you can upload straight back to DK. Pure Python, no installs.

It handles **both formats** — single-game Showdown (1 CPT + 5 FLEX) and the
Sunday main slate (QB/RB/RB/WR/WR/WR/TE/FLEX/DST) — and works out which one you
are building from the files themselves: the DK entries export spells the roster
slots out in its header, and failing that, a showdown board is one game while a
main slate is a dozen. The settings panel changes to match. You can force it
with `--format showdown|classic` if you ever need to.

## Nov 9: the new main-slate build (read this first)

The main slate now runs **`nfl/newbuild.py`**, a line-for-line port of the
analysis chat's Stage 3 harness (`hbuild.py`, README_PORT). Showdown builds
exactly as before. The old main-slate builder is still here, untouched, behind
**Use the OLD main-slate build (fallback)** on the page or `--old-build`.

**What you do:** drop the Stokastic projections, the DK entries export
(downloaded *before* lock) and the LineStar pre-game export. Type your pool,
any late scratches and caps. Tick the contests. Build.

**How a main-slate lineup is made** (all of it tested in Stages 2–3):

| piece | setting |
|---|---|
| QBs | 15 for the 150 (7 for a 20-max), each QB's share ∝ projection², only QBs whose game total is inside the range |
| stack | QB+1 or QB+2 only; 55% of the set QB+2 (a quota at selection) |
| bring-back | drawn 60% of the time, never more than 2 |
| never | the QB's own RB; a DST facing a team in the lineup |
| defense | drawn right after the QB and stack, weighted by projection², never facing a team in the lineup (Nov 9, see below) |
| fill | budget-aware, weighted by projection²; the last offensive slot takes the $400 window |
| ranges (kept only if inside) | projected-ownership sum within −26.5 / +36.9 of the slate's expected sum (Nov 19, below); ≤3 under 5%; ≤1 under 2%; ≤$400 left; QB game total 41.5 or more (LineStar VegasTotals), no ceiling |
| pick | by projected points under a 55% cap on every player, the QB quotas and the QB+2 quota |
| not in it | no simulation, no Stokastic half, no cores, no value/owned adds, no lottery, no QB floor, no tier leverage, no tilt |

**The pile build, Dec 5 — main slates of 5+ games. Read before reviewing 12-06.**
From the analysis chat's handover (`analysis/handover_12-05/`: its README, the
one script `pile_build.py`, `check.py`). The functions are copied from that
script unedited (`newbuild.py`, "the pile build"), and the port was proved
against it: the same pile (size, draws, fingerprint) and every contest pick for
pick.
- **The source** is the same draw as before (`generate`, both the QB+1/QB+2
  draw and the QB+3 draw), taken **as drawn**: the keep rules (`in_ranges`: the
  own-sum window, the under-2% limit) are not applied. Draws are pooled, seed,
  seed+1, …, until the list leaves 100,000 lineups (150 draws at most).
- **The list, eight steps.** A lineup stays only if: its QB's game is one of
  the slate's first five (by the five best projections in the game added up);
  it holds a player at $7,500+; it is not "one catcher and nobody from the other
  side"; no RB of the QB's team; two or more could-be-breakers (an RB/WR/TE of
  the typed pool who is one of the 40 most used players of Stokastic's lineups
  file); at most three players under 5%; at most one of the three most owned
  RB/WR/TE at $7,500+; a could-be-breaker WR/TE from the QB's game.
- **The 150** (any contest over 20 entries): random, in fixed shares by QB. No
  score order, no 55% cap, no stack quota. **A 20-max:** the highest projected
  of 8,000 drawn at random from the pile. **Every contest gets its own draw**
  (two 150-maxes no longer share a set).
- **Why (backtest, twelve 2026 slates):** the owner chose the top 50 over
  cashes. A random 150 from the pile holds a top 50 in 8.7% of sets against
  6.5% for the old pick, which had no 1st or top 5 in 1,440 sets; the old pick
  cashes 48 of 150 against 34 and loses 17% of seasons against 44%. On 2025
  (stand-ins) the list read 1.4x where 2026 read 2x, so the size is unproven.
- **Needs Stokastic's lineups file in slot 2.** Without it, or with another
  slate's, the build stops and says so. Typed caps and minimum lines are not
  applied (the build warns); scratches work.
- **3- and 4-game slates stay on the Nov 24 build** (not measured; the draw
  runs out of lineups). **"Previous build (Nov 24)"** in Settings (`--prev-build`)
  runs the old pick on a main slate: its upload is byte-identical to before.
- A run takes 10 to 60 seconds one draw at a time (8 to 25 draws).
- **Logged:** `build` `pile-2026-12-05` and `settings.pile` (size, draws,
  fingerprint, what each step threw away, the games ranked, the QB quotas, the
  QBs the game cut took out, the could-be-breakers, the three most owned at
  $7,500+, each set's seed). Each entry row carries its set and seed.
- **A line on the page (Dec 6, display only):** "Lead backs off your sheet
  (projected 5%+)". A lead back is his team's highest projected RB with the
  next RB at 60% of his projection or less. It changes no lineup (Open Seat
  report 12-05: an open seat spread through the draw does not pass; the three
  misses a rule names were such backs).
- **The second set (Dec 6, the owner turned it on; `SECOND_SET = 20`).** From
  the Open Seat handover (`analysis/handover_12-05_open_seat/`), functions
  copied unedited and proved against its script (the same pile, the same second
  pile, every contest pick for pick; with nobody named the upload is the Dec 5
  upload byte for byte). A named back = an RB not on the sheet and not
  scratched, projected 2+ points and 5%+ owned, his team's highest projected RB
  with the next RB at 60% of him or less. The pile is built as before. Then the
  same draws run again with the named backs allowed in (one a lineup, a fill
  seat or the bring-back), the same list, and only lineups holding one are
  kept. A 150 is 130 from the pile plus 20 at random from that second pile, as
  its last 20 entries. A 20-max never changes. **A lean, not a pass** (backtest:
  a top 50 in a season 81.3% against 77.7%, a top 5 14.5% against 13.3%; it
  fails the middle-slate line; nine backs on six slates). `SECOND_SET = 0`
  turns it off. Logged: `build` `pile-2026-12-05+second20`, `pile.namedBacks`,
  `pile.secondPile`, `pile.secondPileFingerprint`.
- **Not in it:** the TE-dollars cut (shadow S84).

**Small slates and QB+3, Nov 24 — read before reviewing Thanksgiving.** From
the analysis chat's Shapes Build List 11-24. Both pieces are ported line for
line and matched on its worked examples (Thursday's early files; the saved
11-22 inputs).
- **A 3- or 4-game slate builds differently, automatically.** Every lineup
  leaves **$500–1,500** in place of "at most $400", and **QB+3 is allowed** on
  up to `round(n × share)` lineups, where the share is how many of Stokastic's
  lineups that day have exactly three WR/TE of the QB's team (9.5% on Thursday's
  early file: 14 of 150, 2 of 20). **Drop Stokastic's lineups file in slot 2**
  on these slates; without it QB+3 stays off and the build says so. Everything
  else is the main build. The QB's own RB stays banned.
- **Why:** a 3-game field is a copy field. On the modeled 3-game slates (cut
  from the 11 real main slates) only 17% of entries were the only copy of their
  lineup. The band beat today's build by +0.59 split top-1% lineups (up on all
  11 slates) and beat a ceiling alone ("up to $1,500") by +0.38 (9 up, 2 down):
  the build spends whatever it is allowed to, so only a floor moves it. QB+3 at
  the file's share was level with banning it, so it is not banned. **This
  evidence is modeled**, strong at 3 games and thin at 4 (+0.15).
- **A 2-game slate is not covered.** The live rules cannot fill a set on four
  teams; the build warns. Rules for Dec 19 are not set yet.
- **Take-out lines:** the band comes out if, on the first two small slates, the
  old build's lineups turn out to be in the real field fewer than 3 times each,
  or the band is behind it on both. QB+3 on small slates comes out if the band
  alone beats it on 3 of the first 4.
- **Main slates: QB+3 at the field's share, on since Nov 24** (the owner's
  pick; `newbuild.QB3_SHARE_MAIN`). The same rule as small slates: QB+3 is
  allowed on up to `round(n × share)` lineups through the stack quota, the share
  read from Stokastic's lineups file that day (about 4% on main: 6–7 of 150, 1
  of 20). Salary left stays "at most $400". +0.33 split top-1% lineups on eleven
  slates (4 up, 1 down). **Drop Stokastic's lineups file in slot 2 on main
  slates too.** With no file, or a file from another slate, QB+3 stays off, the
  build warns, and the set is the Nov 19 build exactly (checked on the saved
  11-22 inputs: the upload is byte-identical).
- **The heavier rule, QB+3 first, is ported but OFF** (`newbuild.QB3_FIRST_MAIN`).
  A second draw of QB+3 lineups, picked first for every QB with three typed
  catchers, every QB keeping his quota. 3.04 against 2.19 on eleven slates (7
  up, 2 down; hurts on 11-15 and 10-25); on 11-22 it made 71 of 150 lineups
  QB+3. Not chosen: it is the analysis chat's shadow. Setting it True overrides
  the share rule.
- **Logged:** `build` `stage3-2026-11-24+qb3share`, `games`, `smallSlate`,
  `left`, `qb3Share`, `qb3Rule` (`file-share`, `first` or `off`), and per set
  `qb3Allowed` and `candidatesQb3`.

**Ranges change, Nov 19 — read before reviewing week 11.** From the Contest
Lens Rework (report 11-17, build items 1 and 2), approved Nov 19:
- **The own-sum window moves with the slate.** The field's expected own sum is
  every player's projected own squared, summed, ÷ 100, over the whole
  projections file (10-4: 101; 11-15: 157). A lineup is kept when its summed
  projected own less that number is between −26.5 and +36.9 (the winners'
  10th–90th percentile on nine slates). It replaces the fixed 86.4–145.0, which
  cut 93% of the 11-15 top 1% (Emmett Johnson at 72%). On 11-15 the window is
  131–194 and the build holds Johnson at about 65% with no minimum.
- **No ceiling on the QB's game total.** The 41.5 floor stays. The 53.5 ceiling
  cut SF@DAL (55.5), where 80% of the 11-15 top 1%'s QBs came from.
- The numbers: +0.73 split top-1% lineups a contest over the old spec refit
  (up on 6 of 9 slates, down on none), no measured cost. It gives up 10-11 and
  11-1, where the field piled into a big game that failed. Decided at 8 live
  slates against the fixed-range set (rebuilt by the analysis chat from the
  saved inputs); it comes out if level then. The 20s take the same change.
- Logged in each build: `build` `stage3-2026-11-19+relsum`, `ranges` as applied
  that slate, `fieldOwnSum`, `ownSumRel`, `fixedRanges`, `topGameTotal`,
  `qbsWithLineups`. Builds before Nov 19 used the fixed ranges.

**Every build saves its inputs (Nov 19).** `logs/inputs/<date>/<HHMMSS>/` holds
the projections, Stokastic lineups, DK and LineStar files given to that build
and `typed.json` (the pool, scratches, caps, minimums, ticked contests and every
other option). The log row's `settings.inputsDir` points to it. This is what the
analysis chat rebuilds the shadow sets from, so nothing depends on the
Downloads folder. Showdown builds save theirs too.

**Defense change, Nov 9 — read before reviewing week 9.** The 11-8 main slate
(week 9) was built with the defense picked LAST, in the $400 window left after
the offense. That made the defense a salary leftover: one cheap DST fit most
lineups, so the Cardinals reached the 55% cap (82 of 150 at 8% projected
ownership) and were capped by hand to 40% before lock. The analysis chat's DST
deep dive (STAGE3-ADDENDUM-DST, 2026-11-08) found this on 5 of 7 graded slates
and recommended drawing the defense right after the stack (README_PORT 7b):
top DST 25% instead of 35%, 19 DSTs instead of 16, mean DST salary $2,721 (the
winners' $2,777); top-10% +1.29 and the worst lineups both clearly better,
top-1% +0.43 (better 4 of 7, not proven), nothing worse. It is the default from
Nov 9 (`newbuild.DST_FIRST`), checked line for line against their 10-4 example.
Builds logged from then carry `"dstRule": "first"` and `build`
`stage3-2026-11-09+dstfirst`; week 9's rows have neither. No DST cap is needed
with it; a hand cap is still possible in the caps box.

The ranges live in `newbuild.RANGES`; the analysis chat refits them as slates
arrive (README_PORT section 8). Change them there and nowhere else.

**Each 20-max contest gets its own 20** from the same builder (7 QBs, seed 0
for the first 20-max, 1 for the second), never a slice of the 150. On
**showdown**, each 20-max takes the next 20 of the one ranking (the first the
top 20, the second 21–40).

**Read from the files, not typed:**

- **Contests:** listed with tick boxes. Ticked by default: 20+ entries. An
  unticked contest is left out of the upload file, so DK keeps it as entered.
- **Lineups:** the biggest ticked contest's entry count.
- **Ours/Stokastic:** main = all ours. Showdown = half and half (the 20-max
  blocks always ours). The showdown boxes still override it.
- **Contest size:** prize pool ÷ fee ÷ 0.84 from the contest name.

**Checks before building:** a DK file with `(LOCKED)` players or started games
stops the build; DK teams with no projections (the wrong night) stop the build;
no LineStar file turns the game-total range off and says so. The **Applied**
line at the top of the results says what was used: contests and which set each
got, the split, the contest size, LineStar coverage, the pool, scratches.

**Showdown log fix (Nov 9).** Showdown (and the old main build) now log one
row per ENTRY, each with its own contest id, and the duplicate estimate in each
row uses that contest's own size (`metrics.contestSize`). Before, every row
carried the first contest's id and the rows were the 150 lineups matched to the
first 150 entry ids, so the 11-8 showdown rows need the entry ids to place them.
On showdown the duplicate estimate is logged only (the ranking ignores it), so
no lineup changed.

**Minimum lineups** (`Name 2`, optional) is not part of the tested build.
Leave it empty unless you mean it.

**The log** (`nfl/logs/nfl_builds.jsonl`) carries, per entry, the set (`150`,
`20-max 1`…), its seed, and the features it was filtered on (`pown`, `lt5p`,
`lt2p`, `left`, `npc` stack size, `nbb` bring-backs, `vt` game total). The
settings record the ranges, every QB quota, candidate counts, the files (name,
hash, time read), the ticked contests with sizes, and the names the removed
value adds would have touched, so shadows can be graded without another build.

Command line: `python3 nfl/app.py --proj p.csv --dk DKEntries.csv --linestar
ls.csv --pool sheet.txt [--remove scratches.txt] [--caps caps.txt]
[--contests 111,222] [--old-build]`.

## Run it

```
cd ~/Desktop/dfs-proxy && git pull && python3 nfl/app.py
```

That opens a page in your browser. Drop the three files in, press **Build
lineups**, then **Download DK file** and upload it to DraftKings. Same shape as
the WNBA tool, different program — `wnba/app.py` will never show NFL.

There is also a command-line path for scripted runs:

```
python3 nfl/app.py --proj proj.csv --field lineups.csv --dk DKEntries.csv \
  --n 150 --split 75 --field-cap 237812 --out upload.csv
```

## The four files

| Drop slot / flag | File | Needed? |
|---|---|---|
| `--proj` | Stokastic **projections** export (one row per player) | **Yes** |
| `--field` | Stokastic **lineups** export (~9,000 rows) | Strongly recommended |
| `--dk` | Your **DK entries export** for the contest | Yes, for an uploadable file |
| Settings panel | The sharp's pool and cores — type-ahead, click to add | Optional |

Pull the two Stokastic files **in the same session**. Their exports carry
separate ownership snapshots and the research brief measured them disagreeing by
up to 9.8 points on a single lineup when pulled hours apart.

Get the DK entries file by entering or reserving your 150 entries on DK first,
then downloading. It is the only file carrying your Entry IDs and DK's player
IDs, and without it there is nothing to upload.

Every column is matched by exact name. A column that only matched by prefix or
substring is reported as a **guess** so you can check it — a renamed vendor
column once bound both projection and ownership to the same numbers with no
warning anywhere. Non-numeric projections (“-”, “N/A”) and blank positions are
listed rather than silently becoming zero.

Each drop slot checks the file before accepting it and says what it found —
"150 entries, 68 players (showdown)" — or why it was rejected. A file in the
wrong slot is refused rather than silently taken, and a lineups export from the
wrong *slate* is ignored with a warning rather than quietly poisoning the
opponent model.

## Pool and cores

Once the projections file lands, the pool and core boxes turn into type-ahead
pickers over that slate's players: type a few letters, click or press Enter,
click a chip to remove. Cores count as in-pool automatically.

A pool becomes a real build constraint — by default every player must come from
it, and it is enforced while the lineup is being *built*, not as a filter
afterwards. On a main slate the odds of nine random picks all landing inside a
55-name sheet are effectively zero, so a post-filter returned nothing at all.

On a main slate the sheet also has to cover nine seats — a QB, two RBs, three
WRs, a TE, a flex and a defense. If it cannot, the tool says which seat is short
and treats the sheet as a shortlist rather than a filter, instead of failing.

Each core is guaranteed a share of the entries, applied *after* every other
filter, so a core can never be squeezed out by the tool's own preferences. Two
things back that up:

- A **core quarterback licences his own pass-catchers** past the pool filter. A
  main slate needs a stack, so a core QB whose receivers are not on the sheet
  could otherwise never be built at all.
- The build **checks afterwards that every floor actually held** and names the
  player and the shortfall if one did not. The top-up loop stops silently when
  no legal swap exists, and that silence is exactly how the WNBA tool once put a
  core in one entry out of ten while reporting a guarantee.

## What `--field` is actually for

Stokastic's lineup export is **not a list of recommendations**. It is a
simulated model of your opponents: the row count plus the Dupes column
reconstructs the configured field size exactly, and player exposure tracks
projected ownership at r = 0.996. It is built to reproduce the field.

So we do not play their lineups. We use the file as the opponent set to score
our own lineups against, and as the duplication model. That is the one component
that cannot be built from scratch with no results history, and it is the reason
to keep paying for the package.

Without `--field` the tool still runs, but it loses the win-rate ranking and the
duplication estimate and falls back to simulated score alone.

## `--split` runs the A/B

`--split 75` puts 75 lineups from our builder and 75 from their pool (re-ranked
on `Win% / (1 + Dupes)`, which beat their own default ordering in the brief's
measurements) into the same contest, tagged in the log.

A split inside **one** contest is the only design that removes slate luck from
the comparison. Compare the two arms on percentile finish, not on ROI — one
slate of ROI tells you nothing.

## What it does that the vendor pool does not

- **Targets lopsided team splits.** 5-1 splits win at nearly double the rate of
  a balanced 3-3 at matched projection, and the field only builds them about
  15.6% of the time. We target 45%. This is enforced as a quota rather than left
  to ranking, because forcing five players from one team costs a couple of
  projected points and a straight ranking quietly discards the shape.
- **Caps the captain much tighter than the flex.** The captain is the
  highest-dispersion decision in the format. Stokastic's own field puts 20.6% of
  its captaincies on one player and uses only 24 distinct captains across 9,061
  lineups. Default cap is 28% with a floor of 10 distinct captains.
- **Refuses a defense against an offense it is stacking.** Points allowed *is*
  the opponent's scoring, so the two cancel. Hard rule, not a penalty.
- **Leans toward the field, not away from it.** At matched projection chalk wins
  in showdown by 106%.

### ...and on a main slate (`nfl/classic.py`)

Different game, and the brief is explicit that three things point the other way:

- **Stacking is the lever**, in the place the team split occupies in showdown.
  Each extra pass-catcher rostered with your QB is worth about +31% relative win
  probability at matched projection, and per lineup QB+3 still has the highest
  top-1% lift in the real field (1.73×). But across 16 real contests QB+1 and
  QB+2 won 8 each and QB+3 none. Since 2026-10-26 the quota is **30/50/20**
  (QB+3 / +2 / +1, was 45/55/0): rebuilt on 7 slates with a 30% bring-back it
  is +$3.7 a slate (CI +0.9..+6.9), +1.6 cashes, better on 5 of 7, with top-1%
  and top-0.1% counts slightly down (intervals cover zero). Copying the field's
  or the top 1%'s mix outright lost money.
- **The QB's own RB never sits beside three of his receivers.** That shape was
  9% of our arm, built by accident (the stack took three receivers, then the
  fill added the RB on projection). The field builds it 0.4% of the time, it
  never reached the top 0.1%, and our 68 entered ones ran −43% ROI with no
  top-1% finish. With the RB in, at most two receivers (`RB_STACK_MAX_REC`).
- **Bring-backs.** A player from your QB's opponent hedges game script. It was
  kept at 15% as insurance (−12.7% win equity in the brief); the real top 10
  carry one 61% of the time, and it is **30%** since 2026-10-26 as part of the
  mix above. The QB's opponent is still closed off in the fill, so a random
  draw cannot add more.
- **Ownership lean is neutral, not negative.** Ranking on win probability
  already fades chalk hard by itself — on the real main slate these lineups land
  near the field's 12th ownership percentile with the lean at zero, and adding a
  negative lean moved that by one point. A lever that does nothing does not get
  to act on the report's least-trusted finding. The build prints where your
  lineups sit against the actual field so the size of the bet is visible.
- **A defense is refused against two or more of your own offensive players** —
  tighter than the showdown rule, because there is a whole slate of defenses to
  choose from instead of two.

Duplication is a much smaller number here: nine slots out of 700+ players, and
only 0.3% of the vendor's modelled pool carries a dupe at all against 70% in
showdown. An average of ~0 expected duplicates on a main slate is right, not
broken.

### How a lineup is ranked, and why that changed

A lineup's score is how often it clears **the field's 99th-percentile score**
in the same simulated world, divided by its expected duplicates. **On showdown
that division is now off** (`DUPE_EXP = 0`, 2026-10-08): retested on 13
showdowns against real standings, no penalty beat the old 0.25 by $5.0 per slate
with each build's best lineup removed (CI +1.3..+8.9, 13 of 13 leave-one-out
folds), and every harder penalty lost. The duplicate count is still estimated,
now ×2.9 higher to match the real field, and shown on screen, but it no longer
moves a showdown lineup. Main slates still divide by it. It used to be
"how often it beats the field's single best score", and that was too coarse a
target on a main slate: most candidates cleared it in zero simulations, the
rest in a handful, and the order among them was noise — change the random
seed and only 3–11 of the chosen 75 survived. The field sample is drawn
**weighted by Dupes**, because a roster the field holds forty times is forty
opponents, not one.

**Measured.** Build under one simulation seed, judge under a different one
the ranking never saw, three build seeds, against the vendor's own 75
re-ranked from their pool. First-place share of our arm as a multiple of
theirs:

| | judged by the old simulator | judged by the calibrated one |
|---|---|---|
| code before these changes | 1.11× | **0.77×** (behind) |
| ranking fix only | 1.25× | 0.91× |
| simulator fix only | 1.08× | 1.07× |
| both, plus stack quotas 45/55 | **1.25×** | **1.33×** |

The full set is also the most stable across seeds (0.062 / 0.062 / 0.061)
and the only one whose top-1% share clears the vendor arm's. On a second,
independent judge seed the same comparison came out 1.12× → **1.31×** (old
judge) and 1.03× → **1.62×** (calibrated judge). Bars at the 95th or 99.9th
percentile were both worse than the 99th. The judge is still a simulator —
real graded slates are what settle it — but the improvement holds under both
versions of it and both seeds, which is the check the review asked for.

### The simulator lands on the vendor's numbers now

Every player's simulated row is calibrated so its mean equals the projection
and its spread equals the stated Std Dev — exactly, not approximately. Before
this, defenses ran 6–8% high, workhorse backs 2–6% low, and every position was
17–31% wider than stated; that excess was all uncorrelated noise, which diluted
the stack correlation the whole build exists to exploit (QB→WR1 was 0.27; it is
0.46 calibrated). The Boom-mixture that caused most of the excess is gone.

### Cores and caps

A core's guaranteed share is filled **inside** the selection sweeps, under the
same exposure caps and overlap rules as everything else, rather than swapped in
afterwards past every cap. If a floor cannot be met within the rules the build
says so by name. Cores also get a construction weight, so a core the sharp
likes and the projections do not can still reach its floor.

The two arms of a split check overlap against each other, so the vendor half
cannot hand you near-copies of your own half.

## Settings worth knowing

| Flag | Default | Note |
|---|---|---|
| `--format` | auto | `showdown` or `classic`. Only needed to override. |
| `--own-lean` | `0.35` sd / `0` classic | Positive leans toward the field. Negative fades. |
| `--player-cap` | `0.65` sd / `0.55` classic | Share of entries one player may hold. |
| `--max-leftover` | `5000` sd / `2000` classic | Junk filter, not a lever. |
| `--min-proj` | `2.0` sd / `3.0` classic | Floor on a roster spot having any path to a score. |
| `--max-off-pool` | `0` with a pool | Max non-pool players per lineup. Needs `--pool`. |
| `--field-cap` | — | Contest max entries. Assumed to fill; `--fill-pct` marks it down. |
| `--sims` | `4000` | Monte-Carlo runs. |

Showdown only:

| Flag | Default | Note |
|---|---|---|
| `--captain-cap` | `0.28` | Share of entries one captain may hold. |
| `--min-captains` | `10` | Floor on distinct captains. |

Main slate only:

| Flag | Default | Note |
|---|---|---|
| `--stack-targets` | `3:30,2:50,1:20` | Share of lineups at each stack depth. |
| `--bring-back` | `0.30` | Share carrying a player from the QB's opponent. |
| `--qb-cap` | `0.35` | QB exposure *is* stack exposure, so it binds tighter. |
| `--dst-cap` | `0.30` | Share of entries one defense may hold. |

## Put the contest size in

`--field-cap` (the page's "Contest size") is the contest's max entries, and it
is assumed to fill because these do. Stokastic models only 50,000 opponents on
showdown and 10,000 on a main slate; without the real size, every duplication
figure is measured against a field several times too small. Mark it down with
`--fill-pct` only when entering days early into a contest that may stay short.

## The log

Every run appends one JSON line **per entry** to `nfl/logs/nfl_builds.jsonl`:
the format, the source arm, every player with their inputs, salary, ownership
sum, the settings in force and the contest fill — plus the shape fields for
whichever game it was. Showdown logs the captain, the team split and the major
team; a main slate logs the QB, the stack depth and the bring-back count. Those
are what let a later review test the *mechanism* rather than just the outcome.

Since the week-4 check-in each row also carries what that review had to
reconstruct by hand: `code` (the commit, `+dirty` if edited), `lottery` (true on
a ticket, whose `source` stays `mine`), and in `settings` the per-player caps
you typed, max leftover, max overlap, whether the lottery was on, and on
showdown the slate read (`both_qb`, `throwing`, `kdst_cap`). The first row of
each build carries the pre-lineup notes.

**QB floor (main slate, 150+ entries).** A QB on your sheet that the build
leaves in zero lineups gets 4% of our arm (`QB_FLOOR`; 3 of 80, 6 of 150), each
lineup built around him by the ordinary builder, so he comes stacked with his
own pass-catchers. Added 2026-10-12: 7 of 11 names added on the tool's own
advice had come back at 0 of 150, including the three that beat their ownership
by the most (Allen, Bowers, Winston); a 4% floor cost nothing measurable
(+$16/slate with each build's best lineup removed, CI −3..+37). QBs only: the
forced QB brings his receivers. The note names each floored QB and his count.

**Tier leverage (main slate, on by default).** Inside a salary tier (same
position, $5,000 and up, within $800 of the tier's top salary, 1%+ projected
ownership), the
chalk member and his tier-mates projected within 10% of him are treated as
near-equal. If the build holds the chalk above his share of that group's field
ownership, he is capped at it and the excess goes to the mates held under
theirs; the group's total exposure is unchanged. Floored mates get lineups built
around them by the ordinary builder. A note lists every move as before→after.
Option `tierLeverage` (`off` to disable). Measured 2026-10-19 (T18): neutral on
150-entry sets (−$18.7/slate, CI −48..+9), positive on 20-max contests
(+$39/contest, CI −10..+83). Wider versions (whole salary tier, 1/ownership,
QB/RB only) all lost money and stay off. Week 10 re-tests it.

**Captain caps (showdown).** In the per-player cap box, a line starting with
`CPT` caps that player in the captain seat only: `CPT Bijan Robinson 15` holds him
to 15% of entries as captain while he can still fill flex seats up to his own
player cap. It overrides the board-wide captain cap (28%) in either direction.
The exposure table shows your captain share next to the field's (the vendor's
projected CPT ownership, or the captain share of their field lineups when the
projections carry none), and lists any player the field is on at 5%+ overall
or as captain that you are not, at 0%.

**Pool additions (main slate).** Players off the sheet that go into the
ordinary pool on a main-slate build, where either arm can use them like any
name you typed. They get no dedicated lineups, no lottery ticket and no QB
floor; those stay with the sheet's own players. Cap one at 0 to drop him.

- **Most owned** (`ownedAdds`, **off** since 2026-10-26): the five highest
  projected-ownership plays off the sheet. Shipped 2026-10-12 at +$34 a slate
  (CI +7..+59), picked on the same slates it was scored on. Re-run on 7 slates
  with the code as it now stands: off beats on by $9.4 a slate (CI
  +3.1..+16.2), 2.7 cashes, better on 7 of 7. The five are now listed in the
  "Pool gaps" note as advice; `ownedAdds=on` adds them again.
- **Value** (`valueAdds`, on): $4,000 or less, projected 4+, the best five by
  points per $1,000. +5.3 cashes per contest (CI +1.1..+9.6), dollars +$15 (CI
  −6.5..+36), top-1% −0.1.

QBs off the sheet projected 16+ are listed in the "Pool gaps" note as advice,
with a pass-catcher to add for any QB the sheet cannot stack. Showdown keeps the
old leverage note and adds nobody.

**Trial switches (main slate, both off).** Two checkboxes under the QB and
defense caps. The 2026-10-26 rebuild (7 main slates, 3 seeds, real standings,
each build's best lineup removed) put them first and second of eleven ways to
build; neither is proven, and both are re-tested at week 10.

- **Rank on ceiling** (`ceilingRank`): our arm is ordered on the summed
  ceiling (projection + 0.675 sd, which is exactly Stokastic's Ceiling column)
  instead of the simulated win rate. Draws, caps and the vendor arm are
  unchanged. +$16.2 a slate (CI −4.3..+39.1), top-1% +0.43 (+0.00..+0.86),
  better on 3 of 7.
- **Game-first** (`gameFirst`): the QB draw is weighted by his game's total,
  squared, over the slate's mean. Vegas totals from the LineStar file when it
  covers every QB's team, else projected game totals. +$8.4 a slate
  (CI +0.5..+18.9), better on 4 of 7.

Both are logged in `settings` (`ceilingRank`, `gameFirst` = the totals source).
The same review found our sets chalkier than both the field and the top 1%
(ownership sum +0.87 field-sd), and every exposure cap tried against that
lost money on these slates; that question stays open (T20).

Lottery tickets replace **our arm's** lowest-scoring lineups (one holding a core
or a floored QB goes last). Until 2026-10-05 they replaced the last five rows of the set, which
were the vendor arm's, so builds before then ran 85/65 rather than the split
you set.

This file is the point of the whole exercise right now. There is no NFL results
history, so every setting in this tool is a hypothesis. The log is what lets a
later review join these entries to real standings and find out which ones were
right.

## Grading a slate — the only thing that settles any of this

```
python3 nfl/app.py --grade LineStar_post_game.csv
```

Every construction belief in this tool — the 5-1 split, QB+3, the bring-back
share, the ownership lean — was measured inside **the vendor's own simulation**,
which is a model of the field and not the field. `--grade` scores your logged
entries against real results and breaks them down by arm and by shape.

The LineStar export doubles as the results file: its `Scored` column is actual
fantasy points, and nothing in the Stokastic exports carries them after the
fact. Pull it after the games, run `--grade`, and the numbers accumulate.

**Do not act on one slate.** Six to ten is a signal.

## LineStar — tested, and it is not a projection source

Measured against actual results on NE @ SEA:

| | LineStar | Stokastic |
|---|---|---|
| correlation with actual | 0.618 | 0.630 |
| mean absolute error | 3.95 | 3.99 |
| RMSE | 5.48 | 5.48 |
| head-to-head, closer on | 13 of 30 | 17 of 30 |

Identical. And every LineStar-only column — Ceiling, Safety, Consensus, PPG,
Consistency — correlates **negatively** with what Stokastic's projection got
wrong, which is regression to the mean rather than information. Pre-game the
two projection sets agree at r = 0.974 with a median gap of 0.8 points and no
player differing by 5.

So none of it is read into the build. Two things in the file are still worth
having, and neither is a projection:

- **Vegas** — spread, total, per-team implied points. Stokastic's showdown
  export carries none of it. Pass `--linestar` and it is logged against the
  build without touching it. The team split is a bet on game script, so this is
  the natural thing to condition it on — once there is enough of it to test.
- **Scored** — actual points, which is what `--grade` runs on.

## Known limits

- The correlation strengths in `engine.py` are judgement, not measurement. They
  reproduce the direction of the lopsided-split finding but not its magnitude.
  First thing to re-fit once real results exist.
- Duplication for lineups absent from the vendor pool is an ownership-driven
  estimate, not a measurement.
- Showdown has **no late swap**. Every player locks together. The only lever is
  the inactive report about 90 minutes before kickoff, which has to be acted on
  *before* lock — so rebuild and re-upload then, rather than planning to swap.
- The main slate **does** have late swap, and the tool does not do it yet. The
  WNBA tool's news-gated swap is the model to copy across when there is time.
- The vendor's own "Stack Type" column counts running backs as stack partners.
  This tool counts pass-catchers only, which is what the +31% finding was
  measured on, so the two numbers will not match. That is deliberate.
