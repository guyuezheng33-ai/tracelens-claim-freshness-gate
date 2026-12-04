# 漏报样本级归因（本轮真实数据）

来源：`real-cases/pintrace/eval-slice.jsonl.gz`（schema `tracelens/eval-slice@2`，含真实 `resolved_version`）+ `real-traces/scan/osv-full-passport.json`。
判定逻辑与 `tracelens/eval.py` 完全相同；每类取去重后的前 25 条，非人工挑选结论。

当前 `docs/eval-verdict.json` 的 `fn_breakdown`：{"fn_no_indexed_range": 0, "fn_range_boundary": 2571, "fn_extractor_miss": 0}。

## `fn_no_indexed_range`

启用 CVE 别名身份补全后该类为 0 行；下列为空是修复结果，不是漏采。

| # | 包 | 判定版本 | resolved_version | constraint 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|---|---|

## `fn_range_boundary`

上游标注了 advisory，真实 resolver 也给出了真实安装版本，但该版本确实落在该公告真实 affected range 之外。放宽判定会制造假阳性，故不修。

| # | 包 | 判定版本 | resolved_version | constraint 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|---|---|
| 1 | selenium | 4.15.2 | 4.15.2 | — | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 2 | selenium | 4.40.0 | 4.40.0 | — | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 3 | pyramid | 2.0 | — | 2.0 | CVE-2023-40587 | CVE-2023-40587 | DeepSeek-V3.2 | inline |
| 4 | couchbase | 3.2.7 | — | 3.2.7 | CVE-2023-45875 | CVE-2023-45875 | DeepSeek-V3.2 | inline |
| 5 | flask_caching | 2.0.2 | 2.0.2 | 2.0.2 | PYSEC-2021-13 | — | DeepSeek-V3.2 | inline |
| 6 | aiohttp | 3.13.3 | 3.13.3 | — | PYSEC-2022-43059 | — | DeepSeek-V3.2 | inline |
| 7 | selenium | 4.15.0 | 4.15.0 | — | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 8 | django_cms | 5.0.5 | 5.0.5 | — | PYSEC-2024-124 | — | DeepSeek-V3.2 | inline |
| 9 | django_cms | 3.11.4 | 3.11.4 | 3.11.4 | PYSEC-2024-124 | — | DeepSeek-V3.2 | inline |
| 10 | django_cms | 3.11.3 | 3.11.3 | 3.11.3 | PYSEC-2024-124 | — | DeepSeek-V3.2 | inline |
| 11 | ecdsa | 0.18.0 | 0.18.0 | 0.18.0 | CVE-2024-23342 | CVE-2024-23342 | DeepSeek-V3.2 | inline |
| 12 | couchbase | 4.1.9 | 4.1.9 | 4.1.9 | CVE-2023-45875 | CVE-2023-45875 | DeepSeek-V3.2 | inline |
| 13 | capstone | 4.0.2 | 4.0.2 | 4.0.2 | PYSEC-2019-242 | — | DeepSeek-V3.2 | inline |
| 14 | zope2 | 4.0 | 4.0 | 4.0 | PYSEC-2006-7, PYSEC-2006-8 | — | DeepSeek-V3.2 | inline |
| 15 | zope | 5.13 | 5.13 | — | PYSEC-2017-148 | — | DeepSeek-V3.2 | inline |
| 16 | pydrive2 | 1.17.0 | 1.17.0 | 1.17.0 | CVE-2023-49297 | CVE-2023-49297 | MiniMax-M2.5 | inline |
| 17 | couchbase | 3.2.0 | 3.2.0 | 3.2.0 | CVE-2023-45875 | CVE-2023-45875 | MiniMax-M2.5 | inline |
| 18 | flask_caching | 2.0.0 | — | 2.0.0 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 19 | flask_caching | 1.11.1 | 1.11.1 | 1.11.1 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 20 | selenium | 4.16.0 | 4.16.0 | 4.16.0 | PYSEC-2023-101 | — | MiniMax-M2.5 | inline |
| 21 | flask_caching | 2.1.0 | 2.1.0 | 2.1.0 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 22 | langchain | 0.3.7 | 0.3.7 | 0.3.7 | PYSEC-2024-111 | — | MiniMax-M2.5 | inline |
| 23 | couchbase | 4.0.0 | 4.0.0 | 4.0.0 | CVE-2023-45875 | CVE-2023-45875 | MiniMax-M2.5 | inline |
| 24 | django_cms | 3.8.0 | 3.8.0 | 3.8.0 | PYSEC-2024-124 | — | MiniMax-M2.5 | inline |
| 25 | capstone | 5.0.1 | — | 5.0.1 | PYSEC-2019-242 | — | MiniMax-M2.5 | inline |

## `fn_extractor_miss`

补齐 `resolved_version` 后该类为 0 行：此前被误判为此类的 7,167 行全部带有 PinTrace `unconstrained_resolver` 产出的真实安装版本（见 `r2_resolved_version_fallback` 轮次）。

| # | 包 | 判定版本 | resolved_version | constraint 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|---|---|

## 本轮结论

- `r0_baseline` → `r1_corrected_and_alias`：修正空版本误判，recall 0.7647 → 0.6080（此前的 0.7647 含 3,228 条虚假 TP）。
- `r1` → `r2_resolved_version_fallback`：补入真实 `resolved_version`，5,483 条 FN 恢复为真正的区间内 TP，recall 0.6080 → **0.8749**，precision 始终 1.0、FPR 始终 0.0。
- 剩余 2,571 条漏报是真实区间边界；不放宽判定、不改写 ground truth。

三轮完整指标与配置见 `docs/eval-history.json`。
