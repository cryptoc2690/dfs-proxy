# The open seat: one switch on the 12-05 pile build (off by default)

From `NFL Open Seat Report.md`. Review only: nothing in the tool was built, edited, run or committed. Written against `newbuild.py` as it stands today (`PILE_SPEC = "pile-2026-12-05"`).

**Read this first. It is a lean, not a pass.** The open seat as asked (one seat of the draw allowed to leave the pool) does not hold for any rule. What is here is the one form that came out ahead on the season, and it fails one of the five lines written before the count (the middle slate). It is handed over because you asked for a switch, off by default. Whether to turn it on is yours.

## The switch, in seven lines

1. `SECOND_SET = 0` in `newbuild.py`. 0 = off = the 12-05 build, lineup for lineup. Measured at 20.
2. **A named back** = an RB who is not on the sheet and not scratched, projected 2+ points and 5%+ owned, and his team's clear lead back (the team's highest projected RB, with the team's next RB projecting 60% of him or less). About one a slate. On six of the twelve slates nobody.
3. The pile is built exactly as today. Nothing in it changes.
4. **A second, small pile.** For every seed the pile used, the same two draws again with the named backs allowed in (one a lineup at most; a fill seat or the bring-back, never the QB's own team), the same eight-step list, and only the lineups that hold a named back are kept.
5. **A 150** gets 130 from the pile the way it does today (fixed shares by QB, with 130 in place of 150) and 20 drawn at random from the second pile. A contest of m entries: `round(SECOND_SET × m / 150)`.
6. Nobody named on the slate: the build is the 12-05 build, lineup for lineup. A 20-max never changes.
7. The page shows the named backs before lock whether the switch is on or off (below).

## What you are trading (BACKTEST, twelve 2026 main slates, 32 draws a slate)

| | a top 50 in a season | without its two best slates | a top 5 | return: mean / middle slate / without two | a losing season |
|---|---|---|---|---|---|
| the pile build as it is | 77.7% | 55.2% | 13.3% | +73% / -3% / -10% | 49% |
| the switch at 20 | 81.3% | 57.1% | 14.5% | +88% / +22% / -2% | 38% |
| at 10 | 79.6% | | 13.9% | | |
| at 30 | 82.7% | | 15.1% | | |

- **What it passes.** Ahead in 293 of 300 resampled sets of slates. Ahead on each half of the draws alone (+3.3 and +3.6 points). Still ahead with its two best slates left out (+0.6). Held out (the rule picked on the other eleven slates each time): the same rule on all twelve, 81.3% against 77.7%. Against the same 20 given to a random outside back: beats 390 of 400 (any outside back) and 400 of 400 (the back nearest him in projection).
- **What it fails.** The middle slate. The set's density at the 50th on the middle slate goes from 2.24x to 2.17x. On a slate where the named back does nothing, 20 lineups are spent on him. The plan said before the count that this line would fail for that reason, and it did.
- **How thin it is.** Nine named backs on six slates. Four slates gained (10-4 Javonte Williams, 11-29 Stevenson, 11-1 Warren, 9-20 Montgomery and Hampton a little), two lost a little (9-13 with three named, 11-15 Woody Marks). One slate, 10-4, is most of the gain: 27.8% to 35.3%.
- **The script's own piles** (seeds the review never measured on, `out/ho_proof.md`): seed 0, 80.9% to 83.9%; seed 1000, 81.9% to 84.7%. The same size.
- **Not measured:** the 20-max (unchanged), 3- and 4-game slates, 2025 (no typed pool exists for it). 10 and 30 are beside 20 in the report; 20 was fixed before its checks were run and no size was picked afterwards.

## What the page should show (switch on or off)

One line under the pile line, every main slate:

> **Lead backs off your sheet (projected 5%+):** Rhamondre Stevenson (NE, $5,900, 13.0 pts, 5.6%). Not in any lineup unless you add him or turn the second set on.

or `none` when there is nobody. It is `named_backs(P, pool, removed)` and nothing else. On the twelve slates it would have read: 9-13 Chase Brown, James Cook III, Travis Etienne Jr.; 9-20 David Montgomery, Omarion Hampton; 10-4 Javonte Williams; 11-1 Jaylen Warren; 11-15 Woody Marks; 11-29 Rhamondre Stevenson; nobody on the other six.

Typing those names into the sheet instead of using the switch was measured too: 79.6% a season against 77.7% (ahead in 292 of 300), a top 5 12.4% against 13.3%. It helps less than the second set because a typed-in back spreads over the whole draw and pushes out lineups that were winning without him. The main-slate page shows no off-the-sheet list today (`_pool_gaps_owned` only runs on the old path), and that list's five names were measured as well: typed in, 77.6%, not ahead.

## Exactly where, in the tool's own terms

Every function below is in `pile_build.py` under the same name and can be lifted as it is.

**1. `newbuild.py`, the numbers** (beside `SEED_WORTH`):

```python
SECOND_SET = 0              # lineups of a 150 that hold a named back (0 = off). Measured at 20
SECOND_OWN = 5.0            # a named back is projected this % owned or more
LEAD_GAP = 0.60             # a clear lead back: the next RB of his team projects this share of him or less
```

**2. `newbuild.generate`: one new argument, `open_set=None`.** Five places. With `open_set` empty every pool is the pool it was and no random call moves (proved: the switch off rebuilds all eight 12-05 folders byte for byte).

```python
def generate(P, elig, quota, rng, R, p_bb=P_BB, stack_probs=None, min_proj=MIN_PROJ,
             dst_first=None, npc_ok=(1, 2), as_drawn=False, open_set=None):
    ...
    OUTS = frozenset(x for x in (open_set or ()) if x in P and x not in elig
                     and P[x]["pos"] in SKILL and P[x]["proj"] >= min_proj)
    for n in sorted(set(elig) | OUTS):                    # was: sorted(elig)
        ...
    def wsample(pool, k, nout=0):                         # was: wsample(pool, k)
        out, pool = [], list(pool)
        while pool and len(out) < k:
            pick = rng.choices(pool, [W(n) for n in pool])[0]
            out.append(pick)
            pool.remove(pick)
            if OUTS and pick in OUTS:                     # one outside player a lineup
                nout += 1
                pool = [n for n in pool if n not in OUTS]
        return out, nout                                  # was: return out
    ...
        bb_pool = [...]                                   # unchanged
        bb_in = [n for n in bb_pool if n not in OUTS] if OUTS else bb_pool
        for _ in range(per_qb(q)):
            ...
            picked, nout = wsample(pcs_pool, s)           # was the one line: picked = wsample(...) + (wsample(bb_pool, 1) if ... else [])
            bbp = bb_pool if not nout else bb_in
            if bbp and rng.random() < p_bb:
                b_, nout = wsample(bbp, 1, nout)
                picked = picked + b_
            ...
                pool = [...]                              # the fill seat's pool, unchanged
                if OUTS and nout:
                    pool = [n for n in pool if n not in OUTS]
                if not pool:
                    ok = False
                    break
                pick = rng.choices(pool, [W(n) for n in pool])[0]
                ...
                if OUTS and pick in OUTS:
                    nout = 1
```

`SKILL` must be defined above `generate` (today it sits below it). The DST-last branch (`dst_first=False`) is never used by the pile build; leave it alone.

**3. `newbuild.draw_as_drawn`: pass it through.**

```python
def draw_as_drawn(P, elig, quota, seed, R, open_set=None):
    a, t1 = generate(P, elig, quota, random.Random(seed), R, as_drawn=True, npc_ok=None, open_set=open_set)
    b, t2 = generate(P, elig, quota, random.Random(f"{seed}|qb3"), R, stack_probs={3: 1.0}, npc_ok=(3,), as_drawn=True, open_set=open_set)
    ...
```

**4. New in `newbuild.py`** (copy from `pile_build.py`): `named_backs`, `_init2`, `_one2`, `build_second`, `pick_150`.

**5. `app._run_main`**, after `NB.build_pile(...)`:

```python
        named = NB.named_backs(P, pool, removed)          # the same pool and scratches eligible() gets
        order2, draws2 = (NB.build_second(P, elig, quota_p, {"left": R["left"]}, L, named,
                                          [d["seed"] for d in draws])
                          if (NB.SECOND_SET and named) else ([], []))
        for k2 in order2:
            score_p[k2] = sum(P[x]["proj"] for x in k2)
        say("info", "Lead backs off your sheet (projected 5%+): " + (", ".join(...) or "none"))
```

and in the contest loop, and in the no-contest branch, the 150's line becomes

```python
                pile["picks"][lab] = NB.pick_150(order, order2, m, sd_, NB.SECOND_SET)
```

in place of `NB.pick_fixed_shares(order, m, random.Random(sd_))`. `pick_150` with the switch off or nobody named is that same call. The 20-max line does not change.

Notes for the port:
- The second pile's lineups are never in the pile (they hold a player the pile cannot), so the 150 has no lineup twice.
- The 20 from the second pile are the last 20 entries of the contest. They are drawn at random, not by QB share.
- Anything that reads `pile["order"]` for the page (QB shares, exposure) should add the 20 for the set it shows.
- `build_second` takes about as long as the pile (the same draws again). It only runs when the switch is on and somebody is named.
- A named back who is later typed into the sheet stops being named, and the build is the 12-05 build with him in the pool.
- The list does not count a named back as a could-be-breaker (he is not in the pool). Counting him was measured: no difference.

## What is here

- `pile_build.py`: the 12-05 script with the switch. `../ho_patch.py` makes it from the 12-05 script: every difference between the two is one replacement in that file.
- `check.py`: the 12-05 check script; reads `--second-set` from the folder's `INPUTS.txt`.
- `expected/<slate>/`: the eight check slates, seed 0, **the switch on at 20**. Somebody is named on three: 11-1 (Jaylen Warren), 11-15 (Woody Marks), 11-29 (Rhamondre Stevenson); there the 150s differ from 12-05 and the 20s do not. On the other five (10-18, 10-25, 11-8, 11-22, 11-26) every file is the 12-05 file byte for byte. `counts.json` adds `named_backs`, `second_pile`, `second_pile_fingerprint`, `second_draws` (each draw: lineups drawn, holding a named back, kept by the list) and, for each set, `holding_a_named_back`. `run.txt` is what the run printed.

```bash
python3 pile_build.py --proj <Stokastic projections.csv> --lineups <Stokastic lineups file.csv> --dk <DraftKings entries file.csv> --pool <pool.txt> --linestar <linestar.csv> --out <folder> --second-set 20
```

## How to check the port, in order

1. **Off changes nothing.** With `SECOND_SET = 0` the tool's build must still pass the 12-05 check on all eight slates:

```bash
python3 check.py --expected ../../source/handover/expected/11-29 --got "<the tool's upload.csv, switch off>"
```

2. **The named backs.** Turn the switch on, run 11-29 from the files in `expected/11-29/INPUTS.txt`, seed 0. The page line must read Rhamondre Stevenson (11-1: Jaylen Warren; 11-15: Woody Marks; the other five: none).
3. **The second pile.** 11,870 lineups on 11-29 (10,052 on 11-1; 14,261 on 11-15):

```bash
python3 check.py --expected expected/11-29 --second-pile "<the tool's second pile, one lineup a row: QB,RB,RB,WR,WR,WR,TE,FLEX,DST>"
```

4. **The sets, pick for pick.**

```bash
python3 check.py --expected expected/11-29 --got "<the tool's upload.csv, switch on>"
```

5. A slate with nobody named (10-25) with the switch on must still pass against either folder.

The folder against the script (proves they still agree): 

```bash
python3 check.py --expected expected/11-29 --rebuild
```
