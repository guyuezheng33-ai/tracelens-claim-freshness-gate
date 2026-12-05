# Blind restatement test — does the first screen survive a stranger?

A copy change is only real if a reader who has never seen the repo can restate it. This page records that
test, including the version of the copy that **lost**.

## Method

- **What the reader sees:** only `README.md` above the metrics table — 737 characters, no links followed,
  no repo access, no other file.
- **Who reads:** 8 independent readers per panel, 4 on `qwen-plus` (DashScope) and 4 on `deepseek-chat`
  (DeepSeek), each with a different persona (product judge, graph engineer, non-expert, skeptic, docs,
  investor, student, security). Two bases on purpose: a single base hides base-specific blind spots.
- **What they answer (structured, ≤25 chars each):** *what do you get* · *who uses it* · *which decision does
  it settle* · *why does this need a graph* · *what existing tool does it most look like*.
- **How it is scored (two verdicts, kept apart):**
  - **card** = the frozen theme card's own bar: the reader can name the actor and the decision. This is the
    gate (≥6/8).
  - **mechanism** = additionally, the "why a graph" answer is right **and** the reader did not file the
    product as a vote aggregator or a scanner — the two misreads the theme exists to prevent.
- Scoring is a keyword matcher, not a semantic judge; raw answers are kept so a human can overrule it.

## Two copy variants

| | First screen says | Panels | card | mechanism | filed as "vote aggregator" |
|---|---|---|---|---|---|
| **A** | "十个模型的 22 条答案，只有 8 个事实…" + "**它不是投票器。** 投票会把五张嘴数成一份共识…" | 2 (n=16) | 16/16 | 10/16 · 62.5% | **6/16 · 37.5%** |
| **B** | same opening + "**五张嘴，一个事实。** …把答案排成一排，你得到四种意见；把图走一遍，你得到一个刚过期的事实" | 5 (n=40) | 40/40 | **33/40 · 82.5%** | **4/40 · 10%** |

B is the shipped copy. Per-panel detail for B: 6/8, 8/8, 6/8, 7/8, 6/8 on mechanism; 2, 0, 1, 0, 1 readers on
the vote-aggregator misread.

## What the numbers actually say

1. **The card bar is not the hard part.** 56/56 readers named the actor and the decision. "A stranger cannot
   tell what this is for" was never the real risk; both variants clear 6/8 on every panel.
2. **The mechanism line is the fragile part.** A opens with a negation ("it is not a voter"), which makes the
   reader hold the wrong frame before the right one — 37.5% of A's readers still filed it as a vote
   aggregator even though the sentence denies exactly that. B never says the word on its first screen and
   the misread drops to 10%.
3. **The misread is base-specific.** In A, every vote-aggregator answer came from the weaker base
   (`deepseek-chat`); `qwen-plus` instead fell back to "dependency analyzer". A judge who skims the way a weak
   reader reads will see the weak base's version, so that is the reader worth writing for.
4. **Sample size is honest but small.** n=16 (A) vs n=40 (B), 8 readers per panel. The vote-aggregator gap is
   wide enough to survive that; the 20-point mechanism gap is directionally consistent across all five B
   panels but not significant on its own. This is a copy regression test, not a benchmark.

## Residual

4/40 readers still say "vote/consensus aggregator", all on the weaker base. Removing the word entirely would
require dropping "十个模型" from the subject position, which costs the 10→8 scale story; on the current
evidence the trade is not worth it.

## Reproduce

Harness: `restate_test.py` (evaluation side, not shipped) — `python restate_test.py --submission <repo>
--api-file <keys> --out <dir>`; `--rescore <dir>` re-applies the matcher to stored answers without new calls.

## Raw panels

| Panel | Copy | card | mechanism | vote misread |
|---|---|---|---|---|
| 20261205T024600Z | B | 8/8 | 6/8 | 2 |
| 20261205T024613Z | B | 8/8 | 8/8 | 0 |
| 20261205T024626Z | B | 8/8 | 6/8 | 1 |
| 20261205T024648Z | B | 8/8 | 7/8 | 0 |
| 20261205T024701Z | B | 8/8 | 6/8 | 1 |
| 20261205T024526Z | A | 8/8 | 5/8 | 3 |
| 20261205T024539Z | A | 8/8 | 5/8 | 3 |
