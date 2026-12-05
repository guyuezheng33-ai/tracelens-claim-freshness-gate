# Agent fix loop — recorded run

Claim `scan-claim-pillow-1` (pillow 10.0.0) was already blocked by the gate. The model could only read the graph and propose; the gate re-checked every proposal.

- mode: `live` · driver: `model` · rounds: 5 · outcome: `accepted`
- trace id: `82c7ca1ea9c5647064bd0d853e3ba3f4` · spans: 15 · OTLP: `docs/agent-loop.otlp.json`
- final version: `13.0.0` (verdict `ACCEPT`)

| round | model action | gate |
|---|---|---|
| 1 | tool `tracelens_scan_claim` | — |
| 2 | not the protocol (one corrective retry) | — |
| 3 | tool `tracelens_advisory` | — |
| 4 | tool `tracelens_gate_check` | — |
| 5 | propose `13.0.0` | accepted |

Spans (name, duration):

- `tracelens.fixloop` — 3483.1 ms
- `agent.turn` (tracelens_scan_claim) — 669.7 ms
- `llm.turn` — 669.5 ms
- `mcp.tools/call` (tracelens_scan_claim) — 0.1 ms
- `agent.turn` — 652.0 ms
- `llm.turn` — 652.0 ms
- `agent.turn` (tracelens_advisory) — 742.7 ms
- `llm.turn` — 741.6 ms
- `mcp.tools/call` (tracelens_advisory) — 1.0 ms
- `agent.turn` (tracelens_gate_check) — 767.5 ms
- `llm.turn` — 764.3 ms
- `mcp.tools/call` (tracelens_gate_check) — 3.2 ms
- `agent.turn` — 651.1 ms
- `llm.turn` — 651.0 ms
- `gate.check` (13.0.0) — 0.0 ms

The gate is not in the model's hands: `gate_decides: true`, `model_can_override: false`. A model that keeps proposing the vulnerable version gets `round_cap` and `BLOCK_MERGE_TEXT` (see `tests/test_fixloop.py::test_model_proposal_cannot_release_a_rejected_claim`).
