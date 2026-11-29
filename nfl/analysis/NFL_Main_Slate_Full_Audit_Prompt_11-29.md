# NFL Main Slate Full Audit Prompt (11-29)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). Every change goes on a build list for me to approve in the tool chat.**

## 0. Why this prompt

The main slate has been brutal. Showdown does great. Two things I keep seeing on main:
- **We keep fading the players who break the slate.**
- **Your own finding: inside my pool, picking by projection is no better than picking at random.** But the build still picks by projection at three steps (below). If projection is a coin flip, it is not a reason to pick one pool player over another. I want a better reason, or a build that stops pretending to have one.

Audit every rule. Do not defend a rule because it is in the ledger: re-test it. Do not let my words steer you either. If the answer is "nothing before lock tells you", say that plainly and tell me what the build should do in that case.

**Two answers wanted:**
1. **A fast note today, before the 1:00 PM ET lock if you can:** anything already clear enough to act on today, and the one or two things to watch.
2. **The full report** after.

## 1. The live main-slate build (what you are auditing)

In order. Each numbered line is one rule to test.

**Who can be in a lineup**
1. Only the typed pool (plus every DST).
2. QBs: only those with a game total of 41.5+.

**How lineups are drawn**
3. 15 QBs for the 150 (7 for a 20), each with a quota weighted by projection².
4. QB+1 on 35% of draws, QB+2 on 65%. QB+3 at Stokastic's file share (about 4%, new 11-24).
5. Bring-back on 60% of draws.
6. Never the QB's own RB.
7. DST drawn first, never facing a player in the lineup.
8. Every other slot filled by a draw weighted by projection².

**Which drawn lineups are kept**
9. Own sum inside the field's expected sum −26.5 / +36.9.
10. At most 3 players under 5% projected own.
11. At most 1 player under 2% projected own.
12. At most $400 left.

**Which kept lineups are entered**
13. Greedy by projected points, highest first.
14. No player over 55% (looser passes to 65%, 70%, then none if the set can't fill).
15. 55% of the set QB+2.

**Across contests**
16. The 150-max gets the 150. Each 20-max gets its own separate 20 (a different seed).

Projection decides at rules 3, 8 and 13.

## 2. Who broke each slate, and which rule cut him

On every main slate (9-13 to 11-22, and 11-29 once it is graded):

1. **Name the slate-breakers.** Define it yourself from the standings (for example: in the top 1% far above his field share, or the players the winning lineups had that the field did not). Say the definition.
2. **For each one, trace him through the build:**
   - Was he in the typed pool? If not, the pool cut him, not the build. Count these separately.
   - If he was in the pool: his field share, his top-1% share, his share of the drawn candidates, his share after the ranges filter, his share of the final 150.
   - **Name the rule where he was lost** (the draw weight, the own-sum window, the under-5% / under-2% limits, the greedy pick by projection, the cap, a QB quota).
3. **Add it up over all slates.** Which rule cut the most slate-breakers? A table: rule, breakers cut, slates.
4. Do the same for the players we were heavily on who failed. Which rule put us there?

I expect rules 10, 11 and 13 to be the ones. Prove me right or wrong.

## 3. Every rule on its own

For each of the 16 rules, through your harness, graded split first, held out, with the cost (mean and cash rate):
- the rule as it is;
- the rule off;
- one looser and one tighter setting.

One table: rule, as-is, off, best setting, slates up / down, verdict (holds / does nothing / hurts). Then the same for the 20-max sets.

## 4. If projection is a coin flip, what picks?

Replace projection at rules 3, 8 and 13 (one at a time, then together) with each of these, and grade them:
- **Nothing:** every pool player equal (flat weight, random pick among kept lineups).
- **The field's share:** each pool player at about his projected ownership.
- **Even spread:** hold every pool player inside a band of exposure, nobody near zero.
- **Ceiling numbers:** Stokastic's Ceiling, Boom % and Std Dev in place of the mean.
- **Leverage:** Boom % against ownership, or top-1% rate against field share by price and position from earlier slates.
- **The second source:** where LineStar's projection or ownership disagrees with Stokastic's.
- **Anything else you can compute before lock.**

Answer directly:
1. Is any of these better than projection, held out? By how much, on how many slates?
2. **If none is, is "flat" at least as good as projection?** If so, the honest build is the flat one: it stops zeroing out pool players for no reason. Say what that costs in cash rate.
3. How many pool players got under 5% of the 150 on each slate, and how many of them were slate-breakers?

## 5. The highest-total game, and betting markets

### The highest-total game

The NBA reviews found that the game with the highest total mostly failed for DFS. The field piles into it, and our build follows: QB quotas and every slot are weighted by projection, and projection follows the total. On Thursday (11-26) CHI @ DET had the highest total by a wide margin (56.5 against 48.5 and 45.5). It scored, but PHI @ DAL scored more, so the top game was not the one you had to have.

On every main slate, and on Thursday:
1. Rank the games by total before lock. **How often did the highest-total game produce the top stack, or the most players in the top 1%?** How often the second, third, and so on? Compare with an even chance per game.
2. How much of the field's ownership sat in the top one and top two games? How much of ours? How much of the top 1%'s?
3. **Is the total a coin flip for picking the game?** If it is partly real, how much: what share of the top 1% should the top game get, against what the field and we give it?
4. Test, graded split and held out:
   - today's build (QB quotas by projection²);
   - QB quotas even across games (every game the same share, both sides 50/50, as the NBA neutral build does);
   - quotas by the total, but capped so no game is over the field's share of it;
   - under the field on the top game, over on the rest.
5. Does the 41.5 game-total floor for QBs (rule 2) still hold? Which slate-breaking QBs and stacks came from games under it?

### Betting and prediction markets

Kalshi and the sportsbooks price team totals, spreads and player props (touchdowns, yards).

1. **What you have now:** the LineStar files carry the game total, the spread, the moneyline and each team's implied total. Do any of them say who beats his projection, which stacks hit, or who the slate-breakers are? Test team implied total, spread, and totals against the field's ownership of that game.
2. **What you do not have:** player props. Say what a prop file would need to hold for you to test it (which markets, which columns, when pulled). I will get it before lock on future slates. If you can pull closing prop lines for past slates yourself, do it and test: does a player priced by the market above his projection beat it?
3. Is the market's number just the projection again (no new information), or does it add something?

## 6. Fading, and finding low-owned players

1. **Fading.** When did being under the field on a popular player pay, and by how much? When did it cost? Is there anything before lock that separates the chalk that failed from the chalk that hit? (Your chalk report said no. Re-check from the other side: start from the failures.) If nothing separates them, what is the right default: the field's share on everyone?
2. **Low-owned pieces.** The 11-22 winner had an extremely low-owned player. On every slate, list the players under 5% projected own who were in the top 1%.
   - Were they in my pool?
   - What did they have in common before lock: price, position, team total, role, a QB stack or bring-back they belonged to, a chalk teammate they replaced?
   - Could a rule have found them, or only a person?
   - **How many low-owned players does a winning lineup hold?** Compare with rules 10 and 11 (at most 3 under 5%, at most 1 under 2%).

## 7. Two contests of the same kind: the same lineups or different?

I often enter two contests of the same kind on one slate (two mini-MAX 150s, or two 20-maxes). Today each 20-max gets its own separate 20.

Test, split finishes and money both:
- the same set in both contests;
- two fully different sets;
- half shared.

Does it change the expected return, or only the swings? Does the answer differ for the 150s and the 20s, or when the two contests are different sizes?

## 8. What showdown and NBA do that main does not

Showdown wins. NBA has rules main never tried. Test whether any of these carry over to the main slate:

| From | Rule | Main slate today |
|---|---|---|
| Showdown | Half the 150 is Stokastic's own lineups, half ours (75 / 75) | all ours |
| Showdown | Lineups ranked by simulation: how often each beats the field's 99th-percentile score | ranked by projected points |
| Showdown | Ownership is shown but never steers the build | an own-sum window and low-own limits |
| NBA 5–7 games | The 150 comes from Stokastic's lineups whose least-owned player is at 2–10% ("one live piece") | at most 1 player under 2% |
| NBA | Main game rotated evenly across the slate's games, both sides 50/50 | QB quotas by projection² |
| NBA | A team limit sized by the slate | none |
| NBA | Weak chalk left out: popular with no role change behind it | no such rule |
| NBA | A leverage block: 30 of the 150 built around one low-owned stud with a reason | no such rule |
| NBA | A floor of 2× own for 5–20% players with an easy matchup | no such rule |
| NBA | The 20-max is 20 of the 150 (every 7th) | its own separate set |

Also say why you think showdown works and main does not. Is it the build, the contest, or the pool?

## 9. What I want back

- **Today:** the fast note (section 0).
- `NFL Main Slate Full Audit Report.md`: short, plain words, answers first.
- An appendix with every table.
- Ledger rows updated, with every re-tested rule marked holds / does nothing / hurts.

Every number gets its slates, how many were up and down, and split before counted. The cash rate goes in as the cost. Sharks are reference only. "The projection said so" is not a reason.

End with:
- **A build list for me to approve,** or "nothing clears". For each item give:
  - what changes, and which step of the tool;
  - the numbers;
  - the cost;
  - the slates it hurts on;
  - its pass line, and when it gets decided.
- **A shadow list** for anything ahead but not proven.
- **Rules to remove:** any live rule that does nothing or hurts.

**Review only: never build, edit or commit anything in the tool.**
