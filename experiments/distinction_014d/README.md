# DISTINCTION-014D · When is another forecast worth running?

VCE now ships a working decision feature. A compiler derived **nine interval instructions in 40 bytes** from the public purchase model. The guard can decline a planner call, approve it, or honor a caller's hard limit. A second backend uses the same bytes to return the full-model action directly. Both run outside the experiment through the CLI and the Python Advisor API. The specific price intervals are generated; the bytecode language, economics and compiler were supplied.

On 54 precommitted fleets the guard ran the deeper planner **7 times** across 66 eligible decisions, loading it in only five fleet processes. All seven invocations changed the shallow recommendation. Always-deep ran 72 times, following a different trajectory. The inline backend made **zero** deployment calls and reproduced the always-deep policy's purchases, target labels and readouts. The primary economic test **failed**.

## Run the actual feature

From the repository root with CPython 3.12:

```bash
python -m vce.deliberation build --output /tmp/acquisition.vdr
python -m vce.deliberation decide --guard /tmp/acquisition.vdr --horizon 16 --price 80
python -m vce.deliberation decide --guard /tmp/acquisition.vdr --horizon 16 --price 90
python -m vce.deliberation decide --horizon 16 --price 90 --budget 0
python -m vce.deliberation decide --horizon 16 --price 90 --mode inline --budget 0
```

At price 80 the shallow forecast recommends buying; deeper analysis would favor harvesting, with a modeled improvement of 1,880.72 ticks. A cold call is quoted at 3,481. The guard returns `buy` and the process reports `planner_loaded: false`. At price 90 the modeled improvement is 7,927.2 ticks. The guard loads the planner and returns `harvest`. A zero-call budget returns `buy` with reason `budget_exhausted`. Inline returns `harvest` while the planner remains unloaded. Build-time deep evaluations are charged separately.

For successive decisions on one fixed fleet:

```bash
python -m vce.deliberation serve --horizon 16 --price 90 --budget 1 <<'END'
{"completed":0,"retained":0,"groups":[256]}
{"completed":3,"retained":3,"groups":[64,64,32,32,32,32]}
END
```

The first response uses the call budget. The second retains the resident module but spends no further call. Supported horizons are 2, 8 and 16, integer prices 16 through 112, and increasing unresolved checkpoints 0, 3 and 4 below the horizon. The CLI accepts a caller's public history summary and returns advice. In the serving experiment the worker derives that summary from its own certified releases, and the release checker authorizes every prediction independently. [Production API](../../vce/acquisition.py) · [Bytecode VM](../../vce/guard_vm.py) · [Executable](../../vce/acquisition.vdr)

## How the executable was generated and checked

For each admissible state the compiler compares the shallow action with the action from the full contingent forecast. The latter can only reduce the cost assigned to harvesting: a continuation may always retain the original bootstrap plan. Other actions keep the same scores and tie order. Therefore a changed action must be harvest. This permits a single bit to encode a full-forecast action change. Two further bits encode whether its modeled value exceeds the cold and resident invocation quotes. The compiler merges equal adjacent prices, then combines identical instructions across public states. Four bytes encode an applicability mask, inclusive lower and upper prices, and the three result bits. A four-byte header identifies the format. The VM rejects a payload whose digest differs from the approved version in the trusted installation. Changing the model or tariff requires a new build and certificate.

The independent checker uses exact rational trajectory costs and tests all **679** valid full-prefix horizon/price/checkpoint combinations, including prices absent from the trial. The study separately metered **1,067** calls over full and missing prefix cases. The maximum forecast-function cost was 80 line events against a 256-tick allowance. A positive forecast advantage is an estimate, not a guarantee about the realized hidden fleet. The hand-written control uses the more optimistic assumption of a free continuation to bound the possible gain. [Certificate](certificate.py) · [Build and measurement invoice](evidence/build.json) · [Controls](evidence/controls.json)

## Cold-start economics

| Policy | Deep calls | Fleets loading planner | Recurring ticks | One-time preparation | Fully charged ticks |
|---|---:|---:|---:|---:|---:|
| Direct shallow forecast | 0 | 0 | 5,190,104 | 0 | 5,190,104 |
| Always-deep forecast | 72 | 54 | 5,236,249 | 0 | 5,236,249 |
| Hand-written optimistic bound | 21 | 17 | 5,738,899 | 0 | 5,738,899 |
| Generated cost guard | 7 | 5 | 5,897,162 | 214,639 | 6,111,801 |
| Generated inline full action | 0 | 0 | 5,881,555 | 214,639 | 6,096,194 |
| Published-history shortcut | 0 | 0 | **5,142,539** | 0 | **5,142,539** |

Each generated policy is a separate counterfactual deployment and pays its whole build once. The primary column covers 468 promised targets. Each policy also passed all 54 unrestricted sentinels, for 133,632 independently checked input/output cases per policy. The simple historical shortcut uses the 014C job-4 switch only for horizon ≥16 and price ≥90. Its fleet schedule was frozen before allocation. The hindsight per-fleet minimum of direct and deep cost 5,002,501 ticks. The guard incurred 1,109,300 ticks of regret against that comparator, including preparation. [Every invoice and fleet comparison](evidence/assessment.json) · [Claim ledger](claim_ledger.json)

Actual deployment charges include source and target observations, artifact bytes, image installation and delivery, changing residency, storage rent, source and target checks, service and retirement. The study tracks imports using the worker's Python module registry and counts actual planner entry events. No synthetic invocation toll is added. The guard's startup image delivery alone totaled 892,836 ticks, versus 642,762 for shallow. Avoiding calls saved less than distributing and holding the runtime cost. Even with the original build fully amortized, the guard cost 707,058 ticks more per identical cohort than direct. This tariff measures priced logical work. Observed worker CPU totaled 2.700 seconds for the guard and 2.624 for direct on this single run; no physical speed advantage was established. [OS measurements](runtime.json)

## Reproduce

```bash
python -m experiments.distinction_014d.replay
```

The protocol (`43c8221`), methods and approved executable (`33e0ea3`), salted workloads (`1774e09`), and all prospective answers and invoices (`ed25f0d`) were frozen in order. The supplier reused every long slot of three independently seeded 014C template batches, assigning horizons and quotes by the predeclared design. Worker processes received only the public contract and their own purchased evidence. The full truths were opened for validation after submission. They are public for replay. There was no adversarial filesystem sandbox or external custodian. The runtime, synthesis and serving experiment are offline; experimental model and paid inference calls were zero. Independent-family CEI and independent governance remain NOT_RUN. [Protocol](PROTOCOL.md) · [Submissions](evidence/runs.json)
