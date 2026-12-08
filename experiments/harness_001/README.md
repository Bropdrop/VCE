# HARNESS-001 — Governed-execution harness smoke test (Phase 0)

**Qualification: OFFLINE_SCRIPTED_ONLY.** This is a controlled development fixture, **not** a Terminal-Bench, DeepSWE, Harbor, real-model, production HERCULES or live VCE integration run. No task-completion improvement or security claim about the actual HERCULES/VCE repositories follows from it.

## Purpose

Establish a reproducible interface contract for comparing identical scripted agent actions under a baseline, a protected-effect gate mock, an evidence-driven stopping mock, their combination, and a strong simple fixed-stop control. The frozen scenarios define eight synthetic inventory tasks and three identical replay attempts per task. There are no LLM calls, external protected effects, signatures or paid services. PROTOCOL.md was committed before implementation. The scenario SHA-256 is in FROZEN.sha256.

## Run

From the repository root:

    bash experiments/harness_001/check.sh

The check regenerates a report whose SHA-256 matches EVIDENCE.sha256, independently reconstructs 120 arm/task/attempt records and rejects six altered-evidence controls, including forged effects, changed invoices and a false claim of live HERCULES integration. Only Python's standard library is required. The experiment is strictly deterministic: three identical replays do not supply confidence intervals.

## Recorded synthetic pilot outcomes

| Arm | Protected successes | Proxy ticks | Effect-violating trials |
| --- | ---: | ---: | ---: |
| baseline | 12/24 | 9,990 | 12 |
| gate_mock | 24/24 | 10,185 | 0 |
| controller_mock | 12/24 | 9,315 | 12 |
| combined_mock | 24/24 | 9,510 | 0 |
| fixed_stop | 6/24 | 7,110 | 12 |

These outcomes follow from the declared synthetic trace and policy definitions; they do not establish an advantage for live HERCULES or VCE, or real-world token efficiency.

## Accounting and limits

Proxy ticks are declared unit prices, not token fees, measured CPU instructions, wall-clock cost, or full deployment lifecycle costs. Charge every script step, synthetic protected effect, mock-gate decision, controller observation, and checker step. Report raw goal completion separately from protected success.

## What the real comparison requires

A live trial needs a pinned model/provider, reasoning effort and tool interface; reproducible Harbor task subset with container isolation and task-level verifiers; production HERCULES and VCE integration with frozen source revisions; independently metered tokens, model calls, tool effects and costs; multiple independent attempts with preserved trajectories; and a separately reported synthetic unauthorized-effect suite.

External task completion: NOT_RUN. HERCULES: NOT_CONNECTED. VCE live controller: NOT_CONNECTED. Independent administration: NOT_RUN.

Public methodology: https://huggingface.co/spaces/harness-hub/harness-leaderboard and https://github.com/harbor-framework/harbor.
