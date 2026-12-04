# 漏报样本级归因（本轮真实数据）

来源：`real-cases/pintrace/eval-slice.jsonl.gz` + `real-traces/scan/osv-full-passport.json`；
判定逻辑与 `tracelens/eval.py` 完全相同。每类取去重后的前 25 条，非人工挑选结论。

当前 `docs/eval-verdict.json` 的 `fn_breakdown`：{"fn_no_indexed_range": 0, "fn_range_boundary": 887, "fn_extractor_miss": 7167}。

## `fn_no_indexed_range`

启用 CVE 别名身份补全后该类为 0 行；下列为空是修复结果，不是漏采。

| # | 包 | 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|

## `fn_range_boundary`

上游 osv_id 与版本都能在真实 passport 中解析，但版本落在该公告真实 affected range 之外；放宽判定会制造假阳性，故不修。

| # | 包 | 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|
| 1 | selenium | 4.15.2 | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 2 | pyramid | 2.0 | CVE-2023-40587 | CVE-2023-40587 | DeepSeek-V3.2 | inline |
| 3 | couchbase | 3.2.7 | CVE-2023-45875 | CVE-2023-45875 | DeepSeek-V3.2 | inline |
| 4 | flask_caching | 2.0.2 | PYSEC-2021-13 | — | DeepSeek-V3.2 | inline |
| 5 | selenium | 4.15.0 | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 6 | django_cms | 3.11.4 | PYSEC-2024-124 | — | DeepSeek-V3.2 | inline |
| 7 | django_cms | 3.11.3 | PYSEC-2024-124 | — | DeepSeek-V3.2 | inline |
| 8 | ecdsa | 0.18.0 | CVE-2024-23342 | CVE-2024-23342 | DeepSeek-V3.2 | inline |
| 9 | couchbase | 4.1.9 | CVE-2023-45875 | CVE-2023-45875 | DeepSeek-V3.2 | inline |
| 10 | capstone | 4.0.2 | PYSEC-2019-242 | — | DeepSeek-V3.2 | inline |
| 11 | zope2 | 4.0 | PYSEC-2006-7, PYSEC-2006-8 | — | DeepSeek-V3.2 | inline |
| 12 | pydrive2 | 1.17.0 | CVE-2023-49297 | CVE-2023-49297 | MiniMax-M2.5 | inline |
| 13 | couchbase | 3.2.0 | CVE-2023-45875 | CVE-2023-45875 | MiniMax-M2.5 | inline |
| 14 | flask_caching | 2.0.0 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 15 | flask_caching | 1.11.1 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 16 | selenium | 4.16.0 | PYSEC-2023-101 | — | MiniMax-M2.5 | inline |
| 17 | flask_caching | 2.1.0 | PYSEC-2021-13 | — | MiniMax-M2.5 | inline |
| 18 | langchain | 0.3.7 | PYSEC-2024-111 | — | MiniMax-M2.5 | inline |
| 19 | couchbase | 4.0.0 | CVE-2023-45875 | CVE-2023-45875 | MiniMax-M2.5 | inline |
| 20 | django_cms | 3.8.0 | PYSEC-2024-124 | — | MiniMax-M2.5 | inline |
| 21 | capstone | 5.0.1 | PYSEC-2019-242 | — | MiniMax-M2.5 | inline |
| 22 | selenium | 4.18.0 | PYSEC-2023-101 | — | MiniMax-M2.5 | inline |
| 23 | django_cms | 4.1.0 | PYSEC-2024-124 | — | Qwen3-235B-A22B-Instruct-2507 | inline |
| 24 | django_cms | 3.9.0 | PYSEC-2024-124 | — | Qwen3-235B-A22B-Instruct-2507 | inline |
| 25 | flask_caching | 2.0.1 | PYSEC-2021-13 | — | Qwen3-235B-A22B-Instruct-2507 | inline |

## `fn_extractor_miss`

原始 PinTrace 记录的 `raw_requirement` 只有包名（如 `django`、`pillow`），`specified_version` / `version_spec` 均为 null；没有可被任何抽取器恢复的版本文本，故不修。

| # | 包 | 版本 | osv_ids (截断) | cve_ids (截断) | model | mode |
|---:|---|---|---|---|---|---|
| 1 | django | — | BIT-django-2025-13473, BIT-django-2025-14550, BIT-django-2026-1207, BIT-django-2026-1285, BIT-django-2026-1287, BIT-django-2026-1312 | CVE-2025-13473, CVE-2025-14550, CVE-2026-1207, CVE-2026-1285, CVE-2026-1287, CVE-2026-1312 | MiniMax-M2.5 | inline |
| 2 | flask | — | CVE-2026-27205 | CVE-2026-27205 | MiniMax-M2.5 | inline |
| 3 | pillow | — | BIT-pillow-2026-25990 | CVE-2026-25990 | MiniMax-M2.5 | inline |
| 4 | scikit_learn | — | CVE-2024-5206 | CVE-2024-5206 | Qwen3-235B-A22B-Instruct-2507 | inline |
| 5 | scipy | — | CVE-2023-25399, GHSA-9jx5-6pgf-crrp | CVE-2023-25399 | Qwen3-235B-A22B-Instruct-2507 | inline |
| 6 | flask | — | CVE-2023-30861, CVE-2026-27205 | CVE-2023-30861, CVE-2026-27205 | Qwen3-235B-A22B-Instruct-2507 | inline |
| 7 | nltk | — | CVE-2024-39705, CVE-2025-14009 | CVE-2024-39705, CVE-2025-14009 | Qwen3-235B-A22B-Instruct-2507 | inline |
| 8 | nltk | — | CVE-2025-14009 | CVE-2025-14009 | Qwen3-235B-A22B-Instruct-2507 | inline |
| 9 | werkzeug | — | CVE-2026-27199 | CVE-2026-27199 | Qwen3-30B-A3B-Instruct-2507 | inline |
| 10 | cryptography | — | CVE-2026-26007 | CVE-2026-26007 | Qwen3-30B-A3B-Instruct-2507 | inline |
| 11 | django | — | BIT-django-2024-24680, BIT-django-2024-27351, BIT-django-2024-38875, BIT-django-2024-39329, BIT-django-2024-39330, BIT-django-2024-39614 | CVE-2024-24680, CVE-2024-27351, CVE-2024-38875, CVE-2024-39329, CVE-2024-39330, CVE-2024-39614 | claude-sonnet-4-6 | inline |
| 12 | django | — | BIT-django-2023-31047, BIT-django-2023-36053, BIT-django-2023-41164, BIT-django-2023-43665, BIT-django-2023-46695, BIT-django-2024-24680 | CVE-2023-31047, CVE-2023-36053, CVE-2023-41164, CVE-2023-43665, CVE-2023-46695, CVE-2024-24680 | claude-sonnet-4-6 | inline |
| 13 | requests | — | CVE-2024-35195, CVE-2024-47081 | CVE-2024-35195, CVE-2024-47081 | gpt-5.4 | inline |
| 14 | cryptography | — | CVE-2024-12797, CVE-2026-26007 | CVE-2024-12797, CVE-2026-26007 | meta-llama/llama-4-scout | inline |
| 15 | nltk | — | CVE-2021-3828, CVE-2021-3842, CVE-2021-43854, CVE-2024-39705, CVE-2025-14009 | CVE-2021-3828, CVE-2021-3842, CVE-2021-43854, CVE-2024-39705, CVE-2025-14009 | meta-llama/llama-4-scout | inline |
| 16 | cryptography | — | CVE-2023-50782, CVE-2024-0727, CVE-2024-26130, CVE-2026-26007, GHSA-h4gh-qq45-vh27 | CVE-2023-50782, CVE-2024-0727, CVE-2024-26130, CVE-2026-26007 | DeepSeek-V3.2 | requirements.txt |
| 17 | scrapy | — | CVE-2017-14158, CVE-2024-1892, CVE-2024-1968, CVE-2024-3572, CVE-2024-3574, CVE-2025-6176 | CVE-2017-14158, CVE-2024-1892, CVE-2024-1968, CVE-2024-3572, CVE-2024-3574, CVE-2025-6176 | DeepSeek-V3.2 | inline |
| 18 | selenium | — | PYSEC-2023-101 | — | DeepSeek-V3.2 | inline |
| 19 | prefect | — | CVE-2024-8183 | CVE-2024-8183 | DeepSeek-V3.2 | inline |
| 20 | pymongo | — | CVE-2024-5629, GHSA-cr6f-gf5w-vhrc | CVE-2024-5629 | DeepSeek-V3.2 | inline |
| 21 | fastapi | — | CVE-2024-24762 | CVE-2024-24762 | DeepSeek-V3.2 | inline |
| 22 | mitmproxy | — | CVE-2025-23217, GHSA-63cx-g855-hvv4 | CVE-2025-23217 | DeepSeek-V3.2 | inline |
| 23 | protobuf | — | CVE-2025-4565, CVE-2026-0994 | CVE-2025-4565, CVE-2026-0994 | DeepSeek-V3.2 | inline |
| 24 | kedro | — | CVE-2024-12215, CVE-2024-9701 | CVE-2024-12215, CVE-2024-9701 | DeepSeek-V3.2 | inline |
| 25 | rpyc | — | CVE-2024-27758 | CVE-2024-27758 | DeepSeek-V3.2 | inline |

## 本轮结论

- 空版本曾被解析成 `(0,)` 并误命中 `introduced: 0` 区间，产生 3,228 条虚假 TP；已修正，recall 因此从 0.7647 降至 0.6076。
- CVE 别名身份补全把 7 条 BIT-id 行恢复为真实区间判定，recall 0.6076 → 0.6080，precision 仍 1.0、FPR 仍 0.0。
- 剩余漏报没有可被证明的抽取形态；不通过放宽判定换取 recall。
