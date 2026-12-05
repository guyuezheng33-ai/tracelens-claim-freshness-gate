# Blind restatement test — does the first screen survive a stranger?

A copy change is only real if a reader who has never seen the repo can restate it. This page records that
test, including the version of the copy that **lost**.

## Method

- **What the reader sees:** only `README.md` above the metrics table — 737 characters, no links followed,
  no repo access, no other file.
- **Who reads:** 8 independent readers per panel, 4 on `qwen-plus` (DashScope) and 4 on `deepseek-chat`
  (DeepSeek), each with a different persona (product judge, graph engineer, non-expert, skeptic, docs,
  investor, student, security). Two bases on purpose: a single base hides base-specific blind spots.
- **Who these "readers" are:** every reader below is an LLM persona driven by one of the two bases
  above; **no human blind read has been run yet.** The scores are a copy-regression signal, not a
  human panel.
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

## 本轮修复后复测（2026-12-05，首屏换成"五个模型四种版本全错"之后）

首屏重写（第一句=五个模型四种版本全错 → 同一受影响区间 → 再给仲裁表）后，同一套 20 秒盲读复述测试重跑两批：

| 批次 | 读者 | 卡 a) 说出"替谁做了什么决定" | 机制读对 | 读成计票/聚合器 |
|---|---|---|---|---|
| C | 8（4 qwen-plus / 4 deepseek-chat） | 8/8 | 8/8 | 0 |
| D | 24（12 / 12） | 24/24 | 21/24（87.5%） | 0 |
| 合计 | 32 | 32/32 | 29/32（90.6%） | 0/32 |

三条结论：

1. 首屏换掉"十个模型的答案收敛成一张表"之后，计票误读从 4/40 掉到 **0/32**；机制读对从 33/40（82.5%）抬到 29/32（90.6%）。
2. 剩下 3 条不是误读成投票，而是停在"工具层"：例如"一个能生成仲裁表格的命令行工具"——它说得出决定、说不出图为什么必需。这是可接受的残余，不再靠首屏继续压。
3. 样本量仍是 32，不是统计显著；数字只用来证明方向，不做精确比例声明。两批原始 `results.json` 存在评测侧工作目录（`state/relate-hackathon/restate-C/`、`restate-D/`，不进仓库），可由 `restate_test.py` 复跑。

**口径更正（2026-12-05，事实核对后）**：这两批盲读用的首屏写的是"五个模型"，但数据里第 5 个来源其实是 1 条人工 Stack Overflow 问答（`human:stackoverflow`，节点前缀 `ans:stackexchange-*`），`distinct_models` 把它计作 1 个"模型"，于是"五个模型"多算了一个。真实口径是 **五条答案 / 四个模型 + 一条人工回答 / 22 条答案来自 9 个模型 + 1 条人工回答**。现行文案已按此改写；上述 a) 与"计票误读"结论不受影响——被测的是机制理解，不是模型计数——但"五个模型"这个说法本身不再使用。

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
