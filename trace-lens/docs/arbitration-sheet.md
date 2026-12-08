# TraceLens — arbitration sheet

Version claims from 10 sources (9 models + 1 human source; the `human:stackoverflow` source covers 5 captured Stack Overflow posts): **22 answers → 8 advisories → 17 (package, version) rows**.

Counting notes: 4 of the 22 answers are the same upstream record counted twice (batch demo line + standalone case), so distinct records = 18. A Stack Overflow version may come from the asker's question (e.g. an install log), not from an answer; see `declaration_where` in each `real-cases/real-user/*/source.json`.

Reproduce: `python -m tracelens.convergence --sheet docs/arbitration-sheet.md`

## 1. One advisory, many mouths (the fact is the advisory, not the version)

| # | Advisory | Package | Pin to | Published | Sources | Answers | Versions cited |
|---|---|---|---|---|---|---|---|
| 1 | `GHSA-4grg-w6v8-c28g` | flask | `3.1.1` | 2025-05-13 | 4 | 7 | `3.0.3`, `2.3.3`, `2.2.2`, `2.2.5`, `2.3.2`, `2.0.1`, `1.1.2` |
| 2 | `GHSA-22hg-r758-rrw9` | pillow | `13.0.0` | 2026-10-21 | 5 | 5 | `9.5.0`, `10.0.1`, `10.0.0`, `11.2.1` |
| 3 | `GHSA-2mcm-79hx-8fxw` | django | `6.0.2` | 2026-02-03 | 1 | 2 | `4.2.7` |
| 4 | `GHSA-9hjg-9r4m-mvj7` | requests | `2.32.4` | 2025-06-09 | 1 | 2 | `2.31.0` |
| 5 | `GHSA-cpwx-vrp4-4pq7` | jinja2 | `3.1.6` | 2025-03-05 | 1 | 2 | `3.1.2` |
| 6 | `GHSA-fpfv-jqm9-f5jm` | numpy | `1.22` | 2021-12-18 | 1 | 2 | `1.21.0` |
| 7 | `GHSA-2xpw-w6gg-jr37` | urllib3 | `2.6.0` | 2025-12-05 | 1 | 1 | `2.0.7` |
| 8 | `GHSA-3pqx-4fqf-j49f` | pyyaml | `5.2` | 2021-04-20 | 1 | 1 | `3.13` |

## 2. Where each mouth points (same version, same advisory)

| # | Fact (package version) | Models / answers | Advisory | Pin to |
|---|---|---|---|---|
| 1 | `pillow 10.0.0` | 2 / 2 | `GHSA-22hg-r758-rrw9` | `13.0.0` |
| 2 | `django 4.2.7` | 1 / 2 | `GHSA-2mcm-79hx-8fxw` | `6.0.2` |
| 3 | `jinja2 3.1.2` | 1 / 2 | `GHSA-cpwx-vrp4-4pq7` | `3.1.6` |
| 4 | `numpy 1.21.0` | 1 / 2 | `GHSA-fpfv-jqm9-f5jm` | `1.22` |
| 5 | `requests 2.31.0` | 1 / 2 | `GHSA-9hjg-9r4m-mvj7` | `2.32.4` |
| 6 | `flask 1.1.2` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 7 | `flask 2.0.1` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 8 | `flask 2.2.2` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 9 | `flask 2.2.5` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 10 | `flask 2.3.2` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 11 | `flask 2.3.3` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 12 | `flask 3.0.3` | 1 / 1 | `GHSA-4grg-w6v8-c28g` | `3.1.1` |
| 13 | `pillow 10.0.1` | 1 / 1 | `GHSA-22hg-r758-rrw9` | `13.0.0` |
| 14 | `pillow 11.2.1` | 1 / 1 | `GHSA-22hg-r758-rrw9` | `13.0.0` |
| 15 | `pillow 9.5.0` | 1 / 1 | `GHSA-22hg-r758-rrw9` | `13.0.0` |
| 16 | `pyyaml 3.13` | 1 / 1 | `GHSA-3pqx-4fqf-j49f` | `5.2` |
| 17 | `urllib3 2.0.7` | 1 / 1 | `GHSA-2xpw-w6gg-jr37` | `2.6.0` |

## How to read this

- The unit of agreement is the **advisory**, not the version string: sources can each cite a different version and still all sit inside the same affected range.
- 2 of 8 advisories were cited by more than one model; 1 of 17 (package, version) rows were. Version-level agreement is rare — that is why a vote over version strings settles nothing.
- The **Pin to** column is the advisory's own `fixed` version, read back from the graph, not typed in.
- Every advisory id above resolves to a public OSV record; `docs/convergence-verdict.json` holds the node ids behind each row.
