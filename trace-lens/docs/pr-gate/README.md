# PR #1 merge block — offline reproduction

This folder is the offline, judge-reproducible copy of the merge block that
really happened on [demo PR #1](https://github.com/guyuezheng33-ai/tracelens-claim-freshness-gate/pull/1).
The GitHub Actions bot posted `comment.md` verbatim as a PR review comment.

**Data nature, stated explicitly:**
- `pr-body.txt` is an **author-written scenario fixture** reproducing the PR
  text that contained the born-stale claim. It is not a customer ticket.
- The advisory `GHSA-9hjg-9r4m-mvj7`, its aliases `PYSEC-2026-1872` /
  `CVE-2024-47081`, the affected range and the fixed version `2.32.4` are
  **real records from the committed full OSV PyPI passport**. Nothing about
  the advisory is invented or hand-labelled.
- `pr.lock` is the fixture's clean lockfile. The gate reads **PR text only**;
  it never executes PR code.

One command reproduces the block offline (from `trace-lens/`):

```bash
python -m tracelens.scan \
  --text docs/pr-gate/pr-body.txt \
  --lockfile docs/pr-gate/pr.lock \
  --as-of 2026-11-24T00:00:00Z \
  --store build/pr-repro.rl \
  --out build/pr-verdict.json
```

`pr-verdict.json` and `comment.md` in this folder are the recorded output of
that exact command. `tests/test_pr_gate_offline.py` re-runs it and asserts the
advisory URL, both cross-database aliases and the pin in the comment.
