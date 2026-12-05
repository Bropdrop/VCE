# DISTINCTION-014E · Can an existing controller carry the compiled decision?

**The 40-byte program runs inside the existing controller and passes independent certification. The published-history shortcut remains cheaper.** On the same 54 fleets, embedding saved 1,282,862 fully charged ticks over shipping the separate decision runtime. It cost 371,900 ticks more than the history shortcut. The preregistered economic test failed.

## Run the controller

Download or copy the single [embedded.pyz](evidence/embedded.pyz) archive. With CPython 3.12, the following works outside the repository, offline. The initial action on this contract is `harvest`.

```bash
sha256sum experiments/distinction_014e/evidence/embedded.pyz
python -I -S experiments/distinction_014e/evidence/embedded.pyz 16 90 --first
```

The certified archive digest is `4704aa90efc611766b4067db34c0b848e7e80ba42ccc4d34f0d335aaa4e31019`. To rebuild it, run `python -m experiments.distinction_014e.bundle embedded /tmp/controller.pyz`.

Omit `--first` to serve one entire fleet. The controller prints one JSON request per line. For a `source` request, reply with a JSON string encoding 32 bytes as hex. For a `target` request, reply with a JSON list of bits in the order of the requested `xs`. A `release` line contains the checked readout and a digest of the executed service. It needs no reply. Each fleet ends with the unrestricted sentinel. The serving process derives its own history.

## Matched deployment result

| Controller | Delivered bytes per cold fleet | Planner calls | Preparation ticks | Recurring ticks | Fully charged ticks |
|---|---:|---:|---:|---:|---:|
| Published-history shortcut | 15,942 | 0 | 2,552,020 | 7,498,164 | **10,050,184** |
| Direct shallow forecast | 15,818 | 0 | 2,580,607 | 7,556,671 | 10,137,278 |
| Always-deep | 16,754 | 72 | 2,638,401 | 7,685,734 | 10,324,135 |
| Embedded program | 16,365 | **0** | 2,826,212 | 7,595,872 | **10,422,084** |
| Separate inline runtime | 21,379 | 0 | 2,966,062 | 8,738,884 | 11,704,946 |

Embedding removed 5,014 shipped bytes per fleet relative to the separate runtime. Its image was still 423 bytes larger than history's. Embedded spent 266,240 fewer ticks on source labels than history but 234,608 more on target labels. The remaining deployment and execution charges reversed that observation saving. The embedded preparation premium was 274,192 ticks and its recurring excess was 97,708 ticks. Repeating the same cohort with a single preparation cannot yield break-even against history. Against always-deep it would first win on the third identical cohort if the measured tariffs and workloads hold. [Paired invoices, including promised-job subtotals](evidence/assessment.json)

## What the certification covers

The 014D compiler had already specialized the contingent forecast into nine interval instructions. We integrated its exact bytes into the 014C engine's direct decision branch. For a complete admissible prefix, only the harvest alternative can improve under contingent planning. Thus the shallow choice plus the instruction's action-change bit suffices to return the full-model choice. On missing prefixes the two forecasts coincide. The existing shape guard controls out-of-model histories. The embedded backend consumes the first flag; the other bits remain in the original bytes. No separate Advisor, guard VM, bridge, planner or VDR file is present in its archive. Python and the existing controller's other components are still needed. This is a deployment of a previously generated procedure. Online discovery of successive shortcuts was outside this experiment. [Build](bundle.py) · [Original compiler and derivation](../distinction_014d/README.md)

The checker used its independent rational model to qualify each **actual installed controller** on 679 complete-prefix cases, 4,074 missing-prefix cases and 776 outside-shape cases. The last two counts cover specified snapshot constructions; they do not enumerate all possible history bytes. Its static checks bind the program, archive closure, unchanged release gate and protected engine methods. Isolated deployments verify the qualified image digest before first use. The trust assumptions include the approved digest, checker, Python and host. [Qualification records](evidence/images.json) · [Independent checker](verify.py)

Workers saw only their public contract and replies to their requests. The evaluator checked all 256 inputs on each of 468 promised readouts and 54 unrestricted sentinels per arm, **133,632 outcomes per arm**. It reconstructed the original release oracle and material invoices, then required equality of every request, answer, deployed partition, readout and served-output digest. For embedded and separate the comparator was always-deep. A fresh interpreter recorded actual archive code execution. Negative controls rejected a changed program, a changed interpreter with intact bytes, a stale digest, an extra runtime, removal of the gate, unsupported contracts, lost sentinel, fabricated readout and false call count. [Transcripts](evidence/runs.json) · [Controls](evidence/controls.json)

## Accounting and scope

Each compiled arm pays the original 214,639-tick acquisition invoice once. Each arm pays for its own image build, verifier tooling, image qualification work, bytes exchanged during qualification and digest registration. Each fleet pays for the entire delivered archive, install, digest read, logical storage rent, source and target observations, history, protected releases, execution and retirement. All arms use the same standalone, uncompressed ZIP format and JSON service. The byte and line-event prices are accounting proxies. Python, its standard library, test instrumentation and post hoc research replay are common infrastructure. The original 014D primary endpoint used a different image convention and excluded the sentinel. Comparing the new paired arms holds these changes constant. [Protocol](PROTOCOL.md) · [Preparation charges](evidence/images.json)

Across 54 cold processes, embedded used 5.71 measured CPU seconds and history used 5.67 on this run. These measurements include instrumentation and vary by host. They establish no physical speed advantage. The 54 fleets were already public in 014D. This experiment adds a packaging and execution comparison on a locked development workload. Independent-family CEI and independent governance remain NOT_RUN. [Physical measurements](runtime.json) · [Claim ledger](claim_ledger.json)

## Reproduce or challenge the result

```bash
python -m experiments.distinction_014e.replay --receipt /tmp/vce-014e-receipt.json
```

The replay rebuilds every archive in a temporary directory, cold-starts all 270 deployments, checks every release, reruns fault injection and compares deterministic records byte for byte. The method and images were frozen before the matched run. No outside reproduction was reported at publication. [Clean-checkout instructions and discrepancy reporting](OUTSIDE_REPRODUCTION.md)
