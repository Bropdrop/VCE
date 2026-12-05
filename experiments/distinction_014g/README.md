# DISTINCTION-014G · Unload the compiler, keep its rules

**The planner, compiler and installation checker can leave the serving process with only five bytes of learned state per rule. Direct forecasting was cheaper on both workloads.** The disposable design cost 2,173,621 extra ticks on the locked 014F streams and 2,082,711 extra ticks on the fresh streams. Even free backing-store rent and free loading overhead would leave direct ahead.

## Try the shipped controller

On Linux with CPython 3.12.14, run this from the repository root:

```bash
d=experiments/distinction_014g
python -I -S "$d/probe.py" "$d/evidence/split.pyz" 80 81 20
```

At horizon 16, the direct forecast would buy at 80. The controller actually starts an isolated worker, obtains a verified harvest instruction for prices 77–112, and waits for the child to exit before returning harvest. At 81 it returns harvest from the same five bytes with zero launches. At 20 a cheap bound settles the choice to buy. The probe reports the action, launch count, retained bytes, child reaping and whether the planner is imported in the parent. A control removes the backing file from a temporary deployment between 80 and 81. The second request still succeeds. [Working image](evidence/split.pyz) · [Worker source](evidence/worker.py) · [Fault controls](evidence/controls.json)

To serve complete fleets, copy those two files into one directory and run `python -I -S /path/to/split.pyz`. Send contracts and purchased replies using the [014F stream protocol](../distinction_014f/README.md). To build your own copy from the pinned sources, run `python -m experiments.distinction_014g.images split /tmp/vce-014g`. Each process starts empty. An absent or unapproved backing file leaves existing rules usable and falls back to direct on an uncovered request.

## Economic test

Each column is a separate, fully charged deployment of 144 fleets on two hosts. The locked column reuses 014F unchanged. The fresh column uses a new salt and an unscreened allocation under the same family contract. Every arm served 1,908 promised targets and 144 unrestricted sentinels per column.

| Controller | Locked total ticks | Fresh total ticks |
|---|---:|---:|
| Unchanged direct | **21,497,130** | **21,572,874** |
| Published-history shortcut | 21,502,243 | 21,577,987 |
| Always-deep | 21,780,988 | 21,783,995 |
| Fixed compiled 014E | 21,862,774 | 21,865,767 |
| Same routing and rules, compiler resident | 23,047,514 | 23,050,561 |
| Disposable worker, retain rules | **23,670,751** | **23,655,585** |
| Disposable worker, discard rules | 29,178,108 | 29,534,312 |

The four inherited control images reproduce their original bytes. On the locked workload their total costs also reproduce 014F exactly. The matched resident arm runs the same paid solver and checker as the child. The discard arm invokes the same child but keeps no rules. [Locked invoices](evidence/locked_assessment.json) · [Fresh invoices](evidence/fresh_assessment.json)

| Disposable controller with retention | Locked | Fresh |
|---|---:|---:|
| Eligible decisions settled by the direct path or lower bound | 74 | 40 |
| Worker processes started, certified and reaped | 8 | 7 |
| Subsequent certified hits | 91 | 112 |
| Hits on a price new to this host | 17 | 22 |
| Actions changed relative to shallow on the actual history | 33 | 18 |
| Differences from deep on the actual history | 0 | 0 |
| Resident rule bytes at stream end, by host | 25, 15 | 10, 25 |

The direct serving image is 16,766 bytes. Adding rule dispatch, authenticated loading and the stream integration brings it to 19,507 bytes. The matched resident image is 22,421 bytes. Its 4,125-byte paid solver is present throughout. In the disposable design that solver lives in a separately priced backing file. The parent briefly reads the source to authenticate and stage it, then releases that buffer. Only the rule store persists as new learned state. Fleet history and protected readouts continue to be held by the ordinary controller.

## What set the break-even point

* **Retention paid within the disposable architecture.** Retention cut deployment launches from 99 to 8 on the locked streams and from 119 to 7 on the fresh streams. Including qualification, it saved 5,507,357 and 5,878,727 ticks over discarding every rule.
* **Storage placement determined the comparison with the matched resident compiler.** The shared backing copy cost 1,058,832 rent ticks per dataset at the same byte tariff as resident code. With that charge, splitting cost 623,237 and 605,024 more than keeping the solver resident. With zero backing rent, splitting would instead save 435,595 and 453,808 against the resident arm.
* **The direct baseline stayed cheaper.** On the fresh workload the split controller saved 188,272 ticks in source and target label purchases combined. Its resident image and live state alone added 707,478 rent ticks over direct. Excluding all one-time preparation still leaves a recurring disadvantage of 1,820,379 ticks. On the locked workload that disadvantage is 1,911,289.

| Split premium over direct | Locked | Fresh |
|---|---:|---:|
| All declared costs | 2,173,621 | 2,082,711 |
| Free backing rent | 1,114,789 | 1,023,879 |
| Free worker loading overhead | 1,862,410 | 1,787,888 |
| Both free | **803,578** | **729,956** |

Loading overhead covers qualification and deployment reads, digest checks, staging, execution-image reads, transient rent, worker IPC and the lifecycle tariff. In the free-load counterfactual actual mathematical work remains charged. Preparation for split was 2,868,860 ticks versus 2,606,528 for direct; subsequent deployment cost was 20,801,891 versus 18,890,602 on the locked streams and 20,786,725 versus 18,966,346 on the fresh streams. The model charges one backing copy across two sequential hosts, full image and rule rent, byte transfers and metered CPython work. Its 256-tick per-launch allowance is an explicit accounting price. It does not convert interpreter startup time into money. Shared Python/OS, researchers' instrumentation and post hoc replay are infrastructure. [Protocol](PROTOCOL.md) · [Preparation and byte counts](evidence/images.json)

## Why the routing and unloading checks work

The shallow and contingent forecasts assign identical scores to wait and buy. Contingent planning only improves the alternative of harvesting. A shallow harvest remains optimal, respecting the published tie order. At the final checkpoint the two calculations coincide. Earlier, every contingent harvest must pay the modeled first block through the next checkpoint; allowing its continuation to cost zero gives a lower bound. If the shallow winner costs strictly less, or ties as the higher-priority wait action, further planning cannot change it. In the remaining cases an interval hit or a paid calculation supplies the full-model action. This gate is sufficient and can still leave calls whose action ultimately agrees with direct.

On a miss the loader reads a size-bounded file, verifies its SHA-256 against the approved image, and stages those exact bytes in a Linux file descriptor sealed against modification, growth and truncation. A new isolated Python interpreter runs that descriptor. The worker derives an interval from its paid trace, independently checks both endpoints along the entire continuation path, and returns a five-byte rule and a four-byte work count. The parent waits for normal completion and checks the scope before installing. A new process or model version starts with an empty library. This assumes a trusted host, approved digest and Python installation. [Loader](loader.py) · [Rule and tie proof](../distinction_014f/PROOF.md)

The outside observer checked actual child parentage, sealed descriptor contents, exit status and removal of the PID. At every protected release it checked for surviving or unreaped children and heavy modules in the serving interpreter. The scientific checker recomputed all intervals and independently calibrated the emitted work counts on 679 eligible horizon/checkpoint/price combinations. Each arm's 2,052 releases were independently decoded against all 256 inputs: **525,312 outcomes per arm per dataset**. Bad digest, failed proof, nonzero exit, a real timeout and an out-of-scope result all returned the safe direct action with an empty store. No nominal run needed a fallback. Missing releases, fabricated eviction and waived worker-read charges were rejected. [Checker](verify.py) · [Controls](evidence/controls.json)

## Physical measurements and scope

A second pass ran the standalone archives without the external line/lifecycle tracer and checked the entire wire transcript against the instrumented runs. Summed wall times across two hosts were 0.645 seconds for split versus 0.626 for direct on locked, and 0.734 versus 0.536 on fresh. Including descendants, standalone CPU on fresh was 0.575 versus 0.401 seconds. The instrumented median from entering the loader to reaping a child was 15.4 ms on locked and 14.9 ms on fresh. Raw timings, PIDs and peak RSS are volatile. Linux high-water marks can include inherited memory before exec. Process exit proves the child has no remaining address space; the kernel may keep file pages cached. These observations establish process lifecycle, with no general wall-time or physical memory advantage claimed. [Raw resource measurements](runtime.json)

## Reproduce

```bash
python -m experiments.distinction_014g.replay --audit-only
python -m experiments.distinction_014g.replay --receipt /tmp/vce-014g-receipt.json
```

Add `--measure /tmp/vce-014g-runtime.json` to full replay to collect new standalone and instrumented OS measurements. Use Linux with CPython 3.12.14. Full replay rebuilds and qualifies all seven architectures, regenerates both workloads, executes 28 fresh host processes, rechecks the failure controls and compares deterministic evidence byte for byte. The shorter audit independently checks the frozen records and runs the public census and fault tests. The protocol, methods, qualified images, fresh allocation and journals were frozen in order at `893ccdf`, `2802825`, `9c68198`, `3a9cc96` and `bbec231`. All prior scientific archives retain their original bytes. These are engineering comparisons within a supplied development family. Independent-family CEI and independently administered governance remain NOT_RUN. Experimental model calls and paid inference calls were zero. [Claim ledger](claim_ledger.json)
