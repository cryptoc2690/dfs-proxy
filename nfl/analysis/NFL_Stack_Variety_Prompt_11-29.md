# NFL Stack Variety Prompt (11-29)

**Review only. Never build, edit, run for a live build or commit anything in the tool (`~/Desktop/dfs-proxy/nfl`). Every change goes on a build list for me to approve in the tool chat.**

This is a separate prompt from `NFL_Main_Slate_Full_Audit_Prompt_11-29.md`. Run both.

## 0. Why this prompt

When I look at my lineups for one QB, they are near copies of each other. Two things happen:

- **The same outside player is in almost all of them.** If I have 10 lineups with a QB, 9 share the same player from another team. When that one player fails, the stack can hit and all 10 lineups are still dead.
- **The stack itself is always the same.** For a QB, every lineup has the same two or three pass catchers. If the game goes to his other receiver, I have the right QB and the wrong stack in every lineup.

**Why the build does this (from the tool chat, who knows the code):**
- Each QB has a quota of lineups. Inside that quota the build takes the highest projected lineups first.
- The 55% cap is counted across the whole 150, not inside one QB. A player can be in 22 of a QB's 24 lineups and still be far under the cap.
- Nothing limits how many players two lineups share, and nothing rotates a QB's pass catchers.

Your own finding is that projection is a coin flip inside my pool. If so, the highest projected version of a QB's lineup is not better than the next one, and putting 9 of 10 lineups on it is one bet made 9 times.

Do not let my words steer the answer. If the copies are not costing anything, say so.

## 1. Measure the sameness

On every main slate (9-13 to 11-22, and 11-29 once graded), for my real entries and for the live build in your harness. The 150 and the 20s separately.

For each QB's block of lineups:
1. How many players do two of his lineups share, on average and at most (out of 9)?
2. **The most repeated outside player** (not the QB, not his pass catchers): what share of the QB's lineups hold him? List the top three.
3. **The stack:** how many different pass-catcher combinations does the QB have, and what share of his lineups is the most common one? How many of his typed pass catchers never appear with him?
4. The bring-back: how many different ones, and the top one's share.
5. The same numbers for the top 1% entrants who play 150 lineups, as a reference only.

## 2. What it cost

1. **The right QB, dead lineups.** Every slate where a QB we held was in the top 1% at a high rate: how many of our lineups with him finished top 1%, and how many could have? For the ones that died, name the player that killed them and the share of that QB's lineups he was in.
2. **The right QB, the wrong stack.** Every slate where a QB hit: which of his pass catchers scored? Which did we pair him with, and in what share? How many of his lineups had the catcher that hit?
3. **The other side:** slates where the repeated player hit and the copies paid. Count both, split first, and give the net.

## 3. Is the best pass catcher knowable?

For every QB who had a big game on these slates:
1. Was his top-scoring pass catcher the one projected highest? The most owned? The most expensive? How often for each, against an even chance across his catchers?
2. Does it differ for WR1, WR2, the slot, the TE?
3. **If it is close to even, the stack should rotate.** Say how the top 1% spread a QB's catchers against how we do.

## 4. Test variety rules

Write the pass line first (the ledger's main-slate line). Graded split, held out, with the cost (mean and cash rate). The 150 and the 20s separately. Each rule alone, then the best ones together.

**Outside players, inside one QB:**
- no outside player in more than 60% / 50% / 40% / 30% of a QB's lineups;
- the same limit for the DST and the bring-back.

**The stack, inside one QB:**
- no pass-catcher combination in more than 50% / 34% / 25% of a QB's lineups;
- every typed pass catcher of the QB used at least once (when the QB has enough lineups);
- pass catchers rotated evenly; rotated by projection; rotated by ownership.

**Between any two lineups in the set:**
- no two lineups share more than 7 / 6 / 5 players.

**The pick inside a QB's quota:**
- highest projected first (today);
- random among the lineups that pass the ranges;
- highest projected first, but each new lineup must differ from the ones already picked.

**Fewer QBs or more:**
- 15 QBs (today) against 10 and 20, with the variety rules on. Is it better to hold fewer QBs with real variety, or more QBs with a few lineups each?

Answer directly:
1. Does variety inside a QB add top-1% lineups, or does it only swap which ones we get?
2. What does it cost in the mean and the cash rate?
3. Which slates does it hurt on?

## 5. What I want back

- `NFL Stack Variety Report.md`: short, plain words, answers first.
- An appendix with every table.
- Ledger rows.

Every number gets its slates, how many were up and down, and split before counted. The cash rate goes in as the cost. Sharks are reference only. "The projection said so" is not a reason.

End with:
- **A build list for me to approve,** or "nothing clears". For each item give:
  - what changes, and which step of the tool;
  - the numbers;
  - the cost;
  - the slates it hurts on;
  - its pass line, and when it gets decided.
- **A shadow list** for anything ahead but not proven.

**Review only: never build, edit or commit anything in the tool.**
