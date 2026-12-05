# DISTINCTION-014H · A controller with no runtime router or worker loader

**A fixed contingent forecast can be compiled into the controller's ordinary purchase decision. It beat unchanged direct forecasting on both 144-fleet workloads. Giving shallow forecasting the same compiler produced the lowest total cost on both.** The new deep image is 16,487 bytes. It runs as a single file with no worker, rule store or separate decision runtime. The installer still authenticates the whole approved image. [Frozen protocol](PROTOCOL.md) · [Claim ledger](claim_ledger.json)

## The 729,956-tick target

The first column below repeats the fresh cohort of 014G with the same two warm hosts and the same prices, hidden worlds and tariff. The second is a new unscreened allocation within that development family. Each column pays its own full preparation bill for each alternative. [Replayed 014G cohort](evidence/014g_fresh_assessment.json) · [New cohort](evidence/new_assessment.json)

| Standalone policy | Image bytes | Preparation ticks | 014G cohort, total ticks | New cohort, total ticks |
|---|---:|---:|---:|---:|
| Unchanged direct | 16,766 | 2,606,528 | 21,572,874 | 21,399,373 |
| Published-history shortcut | 16,890 | 2,578,063 | 21,577,987 | 21,404,486 |
| Always run the planner | 17,702 | 2,665,252 | 21,783,995 | 21,615,996 |
| Embedded 014E program | 17,313 | 2,852,621 | 21,865,767 | 21,697,768 |
| Disposable 014G worker and retained rules | 19,507 | 2,868,860 | 23,655,585 | 23,541,921 |
| Direct with certified exceptions in its source | 17,062 | 2,986,591 | 21,929,459 | 21,761,390 |
| **Compiled deep** | **16,487** | **2,754,519** | **21,544,323** | **21,376,163** |
| **Compiled shallow** | **16,209** | **2,701,010** | **21,519,079** | **21,345,560** |

On the 014G cohort the split controller's 2,082,711-tick premium over direct still falls to **729,956** if both backing rent and loading overhead are waived. Compiled deep cost **758,507 fewer ticks than that discounted split**, leaving it 28,551 ahead of unchanged direct. On the new cohort it saved 23,210 over unchanged direct. On both it reproduced every purchase and release of the always-deep planner. All five historical controls reproduced their original invoices on the 014G cohort.

The matched shallow build changes the economic conclusion. Deep cost 53,509 more to prepare. Once installed, deep saved 28,265 and 22,906 per cohort over compiled shallow. This left shallow ahead by **25,244** and **30,603** on total cost. If an approved build could be reused without change and these deployment costs repeated exactly, the first net win for deep would occur on the second identical 014G cohort or the third identical new cohort. Those repetitions are arithmetic scenarios. The experiment deployed each cohort once.

Keeping the direct forecast implementation and appending its four certified exceptions also worked. It lost to unchanged direct by 356,585 and 362,017. That arm paid the original program's 214,639-tick acquisition bill. Removing a loader alone therefore gives no guarantee of an economic win.

## What actually runs

At horizon 16 and price 80 the unchanged controller buys. The contingent forecast harvests. With the same public contract, the same empty history and a deterministic controller, byte-identical direct code must still return buy. Something that affects the decision must differ. Here it is the installed policy code. The experiment removes the choice of computational backend, authentication of a second executable and the interval interpreter. The controller still branches on the actual problem inputs to choose an action.

The compiler reads the public forecast, enumerates its decisions, merges consecutive equal prices, and emits native comparisons at the regular acquisition site. The same compiler builds the shallow control. The resulting stream images omit the unused quote generator and private score diagnostics. Commands, purchase ordering, protected readouts, sentinel handling and emitted messages keep their existing contract. The fused variant preserves the direct calculation and its diagnostics and appends only its certified action corrections. [Compiler](compiler.py) · [Image construction](images.py) · [Qualified images and public action records](evidence/images.json)

For the standard model, whole-image approval replaces per-miss authenticated loading. Both authenticated reads and installation are priced. A changed model requires a fresh build, certificate and installation. These deployments perform no online rule installation. The dynamic retention and disposal result remains in 014G. An unchanged trusted host, interpreter and approved digest are assumptions. Post-install hostile replacement and independent governance are outside this experiment.

## Why the certification covers this service

The valid horizons and checkpoints give seven ordered pairs. For each, all 97 admissible prices are checked. A full prefix at a positive checkpoint must pass the original six-group shape test. A missing prefix uses the full scenario list regardless of how many panels are missing. Its quote depends on whether there are six groups. These facts follow directly from the forecast definitions. They reduce action generation to 7 full contexts and 8 missing contexts, or **1,455 public action evaluations per native build**, including conservative missing-group cases. Contiguous equal-price runs implement exactly those finite rows. The native compiler reads no fleet observations.

A separate reference costs contingent continuations using exact rational arithmetic. It checks every public action record. A separate code inspection accepts only native comparisons and literal action assignments in the generated decision body, binds the rest of the package to direct, and checks the unchanged shape guard and protected methods. Each installed alternative was originally qualified on 679 full cases, 4,074 missing-prefix snapshots and 776 outside-shape snapshots. Every new build reruns that 5,529-case installed qualification before deployment. The construction and extensional checks concern actions under the declared service contract. The shape tests are specific snapshot constructions. [Independent action and closure checks](certify.py) · [Fleet and invoice checks](verify.py)

Each arm on each cohort served 1,908 promised targets and 144 unrestricted sentinels. The independent checker decoded the readouts on all 256 inputs, giving **525,312 checked outcomes per arm per cohort**. The observer found zero dispatcher calls, worker launches or heavy modules at release in the three new arms. A standalone control ran a complete fleet and sentinel from an otherwise empty directory containing only the installed archive. Other controls rejected a changed price cutoff, a stale digest, an unapproved call, a falsified certificate row, missing release, undeclared worker and waived authentication charge. [Control outcomes](evidence/controls.json)

## Costs, reproduction and scope

Invoices use 014G's logical-byte and CPython line-event prices. They include build tools, construction, checking, qualification traffic and execution, certificate bytes, installation, digest reads, rent, source and target purchases, service, and teardown. Research-only observation and replay and the shared OS and interpreter follow the earlier infrastructure convention. The whole-image trust boundary remains the same across alternatives. The deterministic totals measure the published tariff. A separate uninstrumented run reproduced the wire messages. Summed across the two hosts, direct took 0.533 s and compiled deep 0.640 s on the 014G cohort. On the new one the respective times were 0.544 and 0.684 s. These single measurements include protocol I/O. Linux peak RSS can reflect the parent before exec. [Physical measurements](runtime.json)

Rebuild and independently replay from the repository root on Linux with CPython 3.12.14.

```bash
python -m experiments.distinction_014h.replay --receipt /tmp/vce-014h.json
```

Add `--measure /tmp/vce-014h-runtime.json` to repeat the standalone timings. Replay checks manifests and preservation, regenerates the images, commitments, purchase transcripts and outcomes, and reruns the fault controls. To see the first certified deep action without running the whole benchmark, invoke the installed archive's own controller.

```bash
python -I -S -c 'import sys; sys.path.insert(0,sys.argv[1]); from controller import run; run(16,80,first=True)' experiments/distinction_014h/evidence/native_deep.pyz
```

Launching the archive itself with `python -I -S experiments/distinction_014h/evidence/native_deep.pyz` serves the existing JSONL contract. The protocol, methods, images, new workload commitments and deployment journals were committed in that order at `a48c063`, `1141f5c` plus `ddaec50`, `2055488`, `700495c` and `265d1ff`. The local supplier opened the fresh allocation for checking after all arms finished. There was no independent custodian. This is ahead-of-deployment specialization within one supplied family. Independent-family CEI and independently administered governance remain NOT_RUN. Experimental model calls and paid inference calls were zero.
