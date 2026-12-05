# The pile build: the 12-05 plain steps as one build

From `NFL Where The Pile Comes From Report.md`, section 6. Review only: nothing in the tool was built, edited, run or committed. This folder is what the tool chat needs to put the build in and prove it is in. Written against `newbuild.py` as it stands today (`SPEC stage3-2026-11-24+qb3share`).

## The build, in nine lines

1. **Source.** Today's draw, exactly as `generate` makes it, taken as drawn: the `in_ranges` test is not applied. Both of today's draws are used (the QB+1/QB+2 draw, and the QB+3 draw's lineups with exactly three catchers that the first did not make).
2. The draw always uses the 150's QB quotas (15 QBs), whatever the contests are.
3. Draws are made for seed, seed + 1, seed + 2 and so on, and pooled, each different lineup once, **until the list leaves 100,000 lineups** (or 150 draws are made).
4. **The list, eight steps, unchanged.** A lineup stays only if: its QB's game is one of the slate's first five; it holds a player at $7,500+; it is not "one catcher and nobody from the other side"; no RB of the QB's team; two or more could-be-breakers; at most three players under 5% projected; at most one of the three most owned RB/WR/TE at $7,500+; a could-be-breaker WR or TE from the QB's game.
5. A could-be-breaker is an RB/WR/TE of the typed pool who is one of the 40 most used players of Stokastic's lineups file.
6. **The 150** (any contest of more than 20 entries): random, in fixed shares by QB. Sort the pile by QB, then by the nine names; take every (pile ÷ entries)-th lineup from a random start.
7. **A 20-max** (any contest of 20 entries or fewer): draw 8,000 lineups of the pile at random and take the highest projected of those. **Not the highest projected of the whole pile: see the next section.**
8. **Two contests of one kind: separate draws.** Today the tool gives every big contest the same set.
9. Nothing else changes: the pool, the scratches, the DraftKings matching, LineStar's game totals and the 41.5 floor on the QB list, the seed box. The tool's `select`, the 55% cap, the QB+2 and QB+3 quotas and the own-sum window are not used by this build.

## Two places where this is not word for word what was asked

**1. The 20.** The ask was "the 20 highest projected of the pile after the list". What the report measured was the 20 highest projected of 8,000 drawn at random from that pile, 120 draws a slate. Taken from the whole pile it had never been graded, so I graded it before writing this (`../h_top20.py`, table in `../out/h_top20.md`). BACKTEST, twelve slates, each slate's real 20-max:

| how the 20 is taken | a top 50 in its 20-max, in a season | top-1% lineups a slate | cashes (of 20) | return: mean | middle slate | QBs in the 20 |
|---|---|---|---|---|---|---|
| a plain 20 | 40.3% | 0.52 | 5.6 | +140% | -32% | 7.1 |
| the 20 highest projected of 8,000 at random (**the build**) | 45.2% | 1.26 | 9.8 | +105% | -27% | 3.0 |
| ... of 20,000 at random | 14.3% | 1.12 | 9.9 | +45% | -32% | 2.7 |
| ... of 50,000 at random | 0.0% | 1.20 | 10.3 | +40% | -25% | 2.5 |
| ... of the whole pile (one set a slate) | no top 50 on any of 12 slates | 1.17 | 10.0 | +18% | -34% | 2.1 |

The top two rows are a second set of 120 draws: the pick study read them at 44.5% and 48.4% on its own draws (40.3% and 45.2% here). That gap is the draw-to-draw spread, so read the rows against each other inside this table. The cashes hold at about 10 of 20 whatever the size. The top-50 chance does not: it is gone by 50,000 (1,440 sets, none with a top 50). The whole pile's 20 is one or two QBs with six or seven players in half the lineups. So the script takes the 20 from 8,000. `--top20 pile` makes the whole-pile form if you want to see it; it is not the build. Two 20-maxes then also come out different, which the whole-pile form could not do.

**2. Small slates.** The report measured main slates only. On the 3-game check slate (11-26) the draw runs out: 150 draws leave 57,666 different lineups and the last draw adds 41 new ones, so 100,000 cannot be reached there. The script still runs on a small slate (with the tool's own $500-1,500 band) and `expected/11-26` is here for the port check. **My recommendation, yours to decide: 3- and 4-game slates stay on today's build until this one is measured there.**

Also not carried over: typed caps and typed minimum lines. A random draw has no pass to hold them in, and the report found no cap that binds. If any are typed the tool should say they are not applied. Scratches work as today (they come out before the draw).

## What you are trading (the report's numbers, BACKTEST, twelve 2026 main slates, 120 sets a slate)

| | a top 50 in a season | top-1% lineups a slate | lineups that cash (of 150) | return: mean / middle slate | a losing season |
|---|---|---|---|---|---|
| today's pick (score order, quotas, 55% cap) | 67.9% | 3.91 | 48.4 | +19% / +19% | 17% |
| a plain random 150 from the pile after the list | 78.6% | 3.17 | 34.0 | +68% / -21% | 44% |
| random in fixed shares by QB (**the build**) | 81.7% | 3.30 | 33.8 | +69% / 0% | 40% |

- Fixed shares by QB sits inside the plain draw's own resample band: it is not told apart from a plain 150. What it does is trim the draw-to-draw spread (top-1% lineups held: 1.37 against 1.49).
- Today's pick is ahead of the plain draw on a top 50 in 29% of resamples. It buys about 14 cashes a slate and fewer losing seasons. This build gives those back.
- Two 150-maxes: a top 50 in at least one, in a season, 94.2% with separate draws against 78.6% with the same 150 in both.
- The 20 from 8,000: ahead of a plain 20 on a top 50 in 56% of resamples (not the 80% line); a losing season 9% against 48%. Today's pick scaled to 20: 19.3% a season.
- The list's size is open: about 2x on 2026, 1.4x on the 2025 field in stand-in form.

## Exactly where, in the tool's own terms

Every new function below is in `pile_build.py` under the same name, written on the tool's own player table (`P[name]` with `pos`, `team`, `opp`, `sal`, `proj`, `pown`, `total`) and calling `generate` with the tool's own arguments, so it can be lifted as it is.

**1. `newbuild.generate`: one new argument, one changed test.** The random calls and their order do not move.

```python
def generate(P, elig, quota, rng, R, p_bb=P_BB, stack_probs=None, min_proj=MIN_PROJ,
             dst_first=None, npc_ok=(1, 2), as_drawn=False):
    ...
            key = tuple(sorted(lineup))
            ft = lineup_feats(key, P)
            if as_drawn:                                   # 12-05: the draw before the keep rules
                if not (R["left"][0] <= ft["left"] <= R["left"][1]):
                    continue
                if npc_ok is not None and ft["npc"] not in npc_ok:
                    continue
            elif not in_ranges(ft, R, npc_ok):
                continue
```

**2. New in `newbuild.py`** (copy from `pile_build.py`): `draw_as_drawn`, `games`, `list_setup`, `list_break`, `build_pile` (with `_init`, `_one`, `fingerprint`), `pick_fixed_shares`, `pick_highest`, the tuple `SKILL = ("RB", "WR", "TE")`, and the numbers `PILE_QUOTA_N = 150`, `PILE_TARGET = 100000`, `MAX_DRAWS = 150`, `GAMES_FIRST = 5`, `STAR_PRICE = 7500`, `FILE_TOP = 40`, `BREAKERS_MIN = 2`, `LT5_MAX = 3`, `EXP_TOP = 3`, `EXP_MAX = 1`, `SEED_WORTH = 8000`.

```python
def draw_as_drawn(P, elig, quota, seed, R):
    a, t1 = generate(P, elig, quota, random.Random(seed), R, as_drawn=True, npc_ok=None)
    b, t2 = generate(P, elig, quota, random.Random(f"{seed}|qb3"), R,
                     stack_probs={3: 1.0}, npc_ok=(3,), as_drawn=True)
    n1 = len(a); add = 0
    for k, v in b.items():
        if k not in a:
            a[k] = v; add += 1
    return a, n1, add, t1 + t2
```

These are today's two generators and today's two seeds: draw 0 of the pile is today's draw at that seed with the keep test off. Do **not** copy the script's `generate`, `lineup_feats`, `qb_quotas` or `eligible`: the tool keeps its own (the script's `generate` is the as-drawn form only and stops if called any other way).

**3. `app._run_main`: the pile once, then one draw a contest.** In place of the `plan` loop that calls `NB.build_set`:

```python
    seed = _i(o.get("seed"), 0)
    Rd = dict(R, left=NB.SMALL_LEFT) if small_slate else R
    quota = NB.qb_quotas(P, elig, NB.PILE_QUOTA_N, NB.NQB_BIG, NB.ALPHA, vt_range=R["vt"])
    L = NB.list_setup(P, pool, [t for t in _file_lineups(field_text) if len(t) == 9])
    order, pile_qb, draws = NB.build_pile(P, elig, quota, Rd, L, seed)
    score = {k: sum(P[x]["proj"] for x in k) for k in order}
    sets, j, k = {}, 0, 0
    for c in contests:                                   # the contests being filled, in the file's order
        m = len(c[2])
        if m > SMALL_SET:
            sets[id(c)] = NB.pick_fixed_shares(order, m, random.Random(f"{seed}|150|{j}")); j += 1
        else:
            sets[id(c)] = NB.pick_highest(order, score, m, random.Random(f"{seed}|20|{k}")); k += 1
```

and the upload loop takes `sets[id(c)]` for each contest instead of the shared `"150"` set. With no DraftKings file: one set of the size asked for, `j = 0` or `k = 0`.

Notes for the port:
- `pool` is the same set `eligible` gets today (the sheet and the cores box). `_file_lineups` must be the `Lineups` column, as it is today: it carries Stokastic's names, the same as the projections file (on 11-8 the roster columns say Elijah Mitchell where the projections say Eli Mitchell).
- No Stokastic lineups file: this build cannot run (the list needs the file's 40). Say so; do not fall back silently.
- `qb_quotas` is unchanged. The script breaks a tie between two QBs on the same projection by name; the tool leaves it to the order of a set. It only matters if two QBs tie for the fifteenth place.
- The draws are independent. `build_pile` runs them side by side when `jobs > 1` and never uses a draw past the one that reaches the target, so the pile is the same for any `jobs`. If the app cannot start worker processes, `jobs=1` gives the same pile in about 10 to 15 seconds.
- Unticking a contest moves `j` and `k` for the contests after it, so their sets change. That is expected.
- Keep `build_set` in the file: it is the small-slate build (if you keep it there) and the shadow.

## What is here

- `pile_build.py`: the one script. Standard library only. Five files in, the build out.
- `check.py`: checks the tool's build against an expected folder (`--got`), the tool's pile against the expected fingerprint (`--pile`), or the folder against the script (`--rebuild`).
- `expected/<slate>/`: eight check slates (10-18, 10-25, 11-1, 11-8, 11-15, 11-22, 11-26, 11-29), seed 0:
  - `lineups.csv` and `upload.csv`: every contest of that day's DraftKings file, each with its own draw.
  - `lineups_150.csv`, `lineups_150_second.csv`, `lineups_20.csv`, `lineups_20_second.csv`: the standard sets (150 and 20 entries; the first and the second contest of a kind).
  - `counts.json`: the games ranked, the QB quotas, the QBs the first step takes out, the could-be-breakers, the three most owned at $7,500+, every draw (lineups drawn, added by the QB+3 draw, kept by the list, new to the pile, a fingerprint), what each step threw away, the pile's size and fingerprint, each set's QBs and its fingerprint, the seconds.
  - `pool.txt` (the typed pool as used) and `INPUTS.txt` (the five files and the seed).

```bash
python3 pile_build.py --proj <Stokastic projections.csv> --lineups <Stokastic lineups file.csv> --dk <DraftKings entries file.csv> --pool <pool.txt> --linestar <linestar.csv> --out <folder>
```

```bash
python3 check.py --expected expected/11-29 --got "<the tool's upload.csv>"
```

```bash
python3 check.py --expected expected/11-29 --pile "<the tool's pile after the list, one lineup a row>"
```

```bash
python3 check.py --expected expected/11-29 --rebuild
```

## How to check the port, in order

1. **The lists (no seed needed).** Run `pile_build.py` on a check slate's five files. The tool must show the same games in the same order, the same QB quotas, the same could-be-breakers and the same three most owned at $7,500+. All four are printed and are in `counts.json`.
2. **Draw 0.** `counts.json`, `draws_detail[0]`: the lineups the first draw makes, the lineups the QB+3 draw adds, the lineups the list keeps, and a fingerprint of the draw. This proves `generate(as_drawn=True)` before anything else is looked at. The fingerprint is `fingerprint()` in the script: the lineups sorted, each written as its nine sorted names joined by `|`, one a line, SHA-1, first 16 characters.
3. **The pile.** The number of draws, the size and the fingerprint (`check.py --pile`, or compare the three numbers by eye).
4. **The sets.** `check.py --got` on the upload file: every lineup as a roster and against the eight steps, and each contest pick for pick.

All eight slates are equal for this check. The earlier handovers could only be matched on 11-22, 11-26 and 11-29, because the review's copy used its own own-sum window on the older slates. This build does not use the window.

The same Python gives the same lineups (the tool already relies on that for its seeds). The picks use `random.sample` and string seeds, as `build_set` does today for its QB+3 draw.

## Checked

- **The script is the method that was measured** (`../h_verify.py`, table in `../out/h_verify.md`). On the seven main check slates, seed 0, the script's draw from the five files is the review's copy's draw lineup for lineup (20,910 to 29,657 lineups a slate, all in both). On the review's own piles (1,268,183 lineups) the script's list and the library's list agree on every lineup, with the same could-be-breakers and the same three most owned.
- **The folder and the script agree** (`check.py --rebuild`): every file and the pile's fingerprint, on each slate.
- **One at a time or eight at a time: the same files** (10-18, 11-29 and 11-26, byte for byte; also with a different Python hash seed).
- **`check.py --got` passes every expected set and fails a set that is not the build**: today's 150 on 11-1 breaks the list on 73 of 150 lineups.

## How long a run takes, and the fewest lineups the list left

| slate | games | QBs with a quota | taken out by the first step | draws | lineups drawn | the list leaves | seconds, 8 at a time | one at a time |
|---|---|---|---|---|---|---|---|---|
| 10-18 | 10 | 11 | 2 | 8 | 221,786 | 102,596 | 2 | 10 |
| 10-25 | 10 | 15 | 5 | 11 | 279,610 | 105,457 | 4 | |
| 11-1 | 11 | 15 | 6 | 11 | 267,100 | 102,632 | 5 | |
| 11-8 | 11 | 15 | 5 | 9 | 266,314 | 101,831 | 5 | |
| 11-15 | 10 | 9 | 1 | 12 | 250,737 | **100,653** | 4 | |
| 11-22 | 10 | 12 | 3 | 9 | 226,162 | 108,447 | 4 | |
| 11-29 | 9 | 10 | 2 | 13 | 291,484 | 105,719 | 4 | 14 |
| 11-26 (3 games) | 3 | 6 | 0 | 150 (the limit) | 1,757,683 | **57,666** | 26 | 121 |

- A main slate: **2 to 5 seconds** with eight draws side by side, **10 to 15 seconds** one at a time (about 1.1 seconds a draw, 8 to 13 draws). On this Mac, Python 3.11.
- The fewest the list left on a main check slate: **100,653 (11-15)**. Every main slate passed 100,000.
- The fewest on any check slate: **57,666 (11-26, three games)**, at the 150-draw limit. The draw has run out of different lineups there; more draws would not reach 100,000. That run is 26 seconds side by side, two minutes one at a time.
- Over the twelve slates of the report a draw left 3,400 (9-20) to 12,100 (10-18) after the list, so 9-20 would need about 29 draws: under 40 seconds one at a time.

## Worked example: 11-1 (11 games), seed 0

- The first five games: ARI/DAL 102.2, BAL/BUF 100.3, DET/MIN 99.1, CIN/TEN 92.2, ATL/TB 90.1. Game 6 (LAC/LAR) is 85.6.
- QB quotas of the draw: Allen 16, Prescott 14, Burrow 13, Lawrence 12, Maye 11, Jackson 11, Brissett 10, Goff 9, Murray 9, Stafford 9, Mayfield 8, G. Smith 8, Herbert 7, Cousins 7, Penix 6. The six outside the first five games (Lawrence, Maye, Stafford, G. Smith, Herbert, Cousins) are still drawn; the list's first step then removes their lineups.
- 34 could-be-breakers. The three most owned at $7,500+: CeeDee Lamb, Ja'Marr Chase, Bijan Robinson.
- Draw 0 (seed 0): 17,891 lineups from the first draw, 6,297 more from the QB+3 draw, 10,932 kept by the list, fingerprint `6aba3483cee48059`.
- 11 draws, 267,100 lineups drawn. Thrown, in the list's order: first five games 90,742; no $7,500 player 13,504; lone catcher 12,825; QB's RB 0 (the draw never makes one); under two could-be-breakers 39; four under 5% 20,055; two of the three most owned 7,576; no could-be-breaker WR/TE in the QB's game 2,806. **The list leaves 102,632** (the rest of the gap is lineups drawn more than once).
- The pile by QB: Burrow 18.8%, Jackson 18.3%, Prescott 14.9%, Allen 13.9%, Brissett 13.0%, Mayfield 6.2%, Murray 5.2%, Penix 5.2%, Goff 4.6%.
- The 150 (mini-MAX, `"0|150|0"`): Burrow 28, Jackson 27, Prescott 23, Allen 21, Brissett 19, Mayfield 9, Murray 8, Penix 8, Goff 7. 88 players; the most used non-QB is Jonah Coleman in 58 (39%). Projected 129.7 a lineup. A second 150 (`"0|150|1"`): Burrow 29, Jackson 28, Prescott 22, Allen 21, Brissett 20, Mayfield 9, Penix 8, Murray 7, Goff 6.
- The first 20-max (First Down, `"0|20|0"`): Prescott 11, Burrow 6, Allen 2, Jackson 1. 41 players, projected 141.5 a lineup. The third (Play-Action, `"0|20|2"`): Prescott 11, Burrow 4, Brissett 2, Allen 2, Jackson 1.
- The Flea Flicker has 4 entries, so it is a "20 or fewer" contest (`"0|20|1"`) and gets the 4 highest projected of its own 8,000: four Prescott lineups. Today's tool also gives such a contest its own small set. Not changed.

## What the exact expected sets scored (one draw a slate: read it as one draw)

BACKTEST, seven main check slates, seed 0 (`../h_grade.py`, table in `../out/h_grade.md`). "Today's build" is the review's copy at seed 0.

| set | entries | top-1% lineups | top 0.1% | at a 50th-place score | lineups that cash | return |
|---|---|---|---|---|---|---|
| this build: the 150 | 1,050 | 24 | 4 | 1 | 205 | -15% |
| this build: a second 150 (separate draw) | 1,050 | 18 | 2 | 0 | 206 | -34% |
| today's build: the 150 | 1,050 | 16 | 1 | 0 | 224 | -35% |
| this build: the 20 | 140 | 6 | 0 | 0 | 45 | -34% |
| this build: a second 20 (separate draw) | 140 | 2 | 0 | 0 | 36 | -51% |
| today's build: the 20 | 140 | 3 | 1 | 0 | 37 | -2% |
| today's build: a second 20 | 140 | 4 | 1 | 0 | 37 | +16% |

Two draws of this build differ by more than this build differs from today's. The numbers that carry weight are the 120 sets a slate in the table above, not these.
