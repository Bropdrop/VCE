# DISTINCTION-014F · Turn a paid calculation into a rule for the next fleet

Starting with empty memory, the investigator computed a forecast at price **45** and installed the five-byte procedure **“at horizon 16, checkpoint 0, buy at prices 16 through 51.”** The next fleet arrived at price **43**, which this host had never encountered. The procedure returned the independently verified action without calling the planner. This rule served 33 later decisions. The investigator constructed its intervals from its own paid decision traces inside a supplied rule language.

**Retention worked. The complete economic test failed.** Eight installations produced 118 certified hits, including 25 on later fleets arriving at prices previously unseen by their host. Carrying the rules saved 49,527 ticks against resetting only the library. Direct shallow forecasting was cheaper than carry by **1,715,105 ticks**. [All rule origins, uses, and bills](evidence/assessment.json) · [Claim ledger](claim_ledger.json)

## Try the actual feature

```bash
python -m experiments.distinction_014f.demo
python -m experiments.distinction_014f.demo --horizon 8 --prices 20 20 21 70 95
```

The first command sends 40 public offers to the shipped library. Its first two forecasts at price 80 defer installation. On the third it verifies and installs an interval covering 77–112. At 81 it executes the stored harvest instruction. The second command supplies a shorter expected lifetime; an install must earn its estimated cost again. The demo exercises the public initial checkpoint. The complete archive serves real source and target requests, maintains certified history within each fleet, and carries only rules and recent demand across fleets. [Runnable controller](evidence/carry.pyz) · [Retention policy](adaptive.py)

Build a standalone executable using `python -m experiments.distinction_014f.images carry /tmp/carry.pyz`, then run `python -I -S /tmp/carry.pyz`. On stdin send a JSON list of horizon, integer price and remaining fleet count. Answer each source and target request using the [014E wire format](../distinction_014e/README.md). After the unrestricted sentinel, an `end` record gives the decisions and installed memory size. Send the next contract with its remaining count decremented by one. Close stdin after the last fleet. A new process begins with empty memory.

## What the experiment isolated

Two fresh development hosts each received 72 sequential fleets. Each host experienced a cluster of related offers, a volatile phase with changing horizons, a shifted cluster, and a return to the original price region. All seven arms saw the same contracts and could access only their own purchases. The full workload was committed before deployment. The stream exposed the current contract and the remaining count. The allocator, evaluator and future prices were absent from the production images. This separation assumes a trusted host. [Frozen protocol](PROTOCOL.md) · [Commitments](evidence/commitments.json)

| Controller | Paid forecasts | Preparation | Deployment and execution | Complete ticks |
|---|---:|---:|---:|---:|
| Direct shallow forecast | 0 | 2,606,528 | 18,890,602 | **21,497,130** |
| Published-history shortcut | 0 | 2,578,063 | 18,924,180 | 21,502,243 |
| Always-deep | 173 | 2,665,252 | 19,115,736 | 21,780,988 |
| Fixed compiled 014E | 0 | 2,852,621 | 19,010,153 | 21,862,774 |
| Exact-price cache | 82 | 2,689,786 | 19,417,091 | 22,106,877 |
| Carry certified intervals | **55** | 2,752,563 | 20,459,672 | **23,212,235** |
| Reset intervals each fleet | 173 | 2,752,560 | 20,509,202 | 23,261,762 |

Each deep-equivalent arm followed the same purchase and release trajectory. The exact cache avoided 91 of 173 forecasts and carry avoided 118. Reset made 104 installations and had no hits. It kept its demand history, code and access to every opportunity. The sole configuration difference is the reset flag; spelling its value gives reset a one-byte smaller archive. Carry made 47 deferrals, eight installations and zero explicit declines. One installed rule was never reused. Its forecasting heuristic offers no guarantee that an installation pays for itself.

| Phase, both hosts | Installs | Deferrals | Paid forecasts | Hits | Hits at a new host price |
|---|---:|---:|---:|---:|---:|
| Initial cluster | 2 | 4 | 6 | 30 | 6 |
| Volatile | 4 | 32 | 36 | 11 | 9 |
| Shifted cluster | 2 | 11 | 13 | 41 | 5 |
| Return | 0 | 0 | 0 | 36 | 5 |

Of 118 hits, 106 used a price different from the rule's anchor. The stricter count of 25 requires an earlier installation **and** no earlier fleet on that host at the requested price. Thirteen occurred on host zero and twelve on host one. All 36 return-phase decisions used installed rules.

## Why the economic test failed

The carry archive was 22,721 bytes; the direct archive was 16,766. Under the declared tariff, image and live-state rent across all jobs cost carry **1,537,981 extra ticks**. Carry saved 1,024,768 ticks on source labels and spent 821,128 more on target labels. Including preparation, it lost to direct by 1,715,105 and to the published-history shortcut by 1,709,992. Removing all one-time preparation still leaves direct cheaper by 1,569,070 ticks.

The invoices charge preparation and qualification, real executed Python lines, image delivery and digest checks, memory lookup/write/retirement, job-by-job rent, acquisition, target queries, fitting, protected service and protocol bytes including decision receipts. The fixed compiled control pays the original 214,639-tick acquisition. Persistent rule storage is priced by its logical encoding; Python object and interpreter overhead are shared infrastructure. Timings and RSS include the instrumented worker; they are machine-specific. Carry used 2.82 CPU seconds and reset 3.06 on this run. These measurements provide no general physical speed claim. Observer-only replay work is reported separately. [Preparation](evidence/images.json) · [Runtime measurements](runtime.json) · [Full invoices](evidence/assessment.json)

## What was verified

Every installed procedure is backed by an independent endpoint proof for its *complete sequence of continuation choices*. The checker derives that sequence again at both endpoints, including tie-breaking. The post-deployment verifier additionally enumerates every covered integer price. An independent census compared the actual constructor at all 679 possible eligible anchors with the maximal whole-trace interval reconstructed by direct rational evaluation. Every protected release across 1,908 promised targets and 144 unrestricted sentinels was checked on all 256 inputs: **525,312 outcomes per arm**. All proposals, skips and receipts survive in the compressed journal. [Proof](PROOF.md) · [Independent verifier](verify.py) · [Fault injection](evidence/controls.json) · [Journal](evidence/runs.json.xz)

The result is demand-driven compilation and reuse in one supplied forecast family. The substrate, retention heuristic, verifier and trial design were supplied. The experiment did not test optimal retention, independent-family CEI, independently administered governance or autonomous invention of the underlying language. Experimental model and paid inference calls were zero.

## Reproduce and challenge

On Linux, use **CPython 3.12.14** for exact source-line counts. No third-party Python packages or model keys are required.

```bash
python -m experiments.distinction_014f.audit
python -m experiments.distinction_014f.replay --receipt /tmp/vce-014f-receipt.json
```

The audit independently derives results from the frozen receipts. Full replay also rebuilds all seven qualified images, regenerates the allocation and runs the stream on fourteen fresh processes. It compares canonical uncompressed records byte for byte. The protocol, executables, qualification, allocation and submissions were frozen in order at `e0dfbc5`, `c67e4ca`, `cdb830a`, `df61570` and `e376939`. All earlier scientific archives retain their bytes.

An unaffiliated 014E reproduction has been publicly requested. A prior automated review reported identical releases and a four-line-event discrepancy at job zero on Python 3.12.3. Use 3.12.14 when testing 014E's exact cost receipt as well. No outside human reproduction is established by this study. [Public reproduction request](https://github.com/Bropdrop/VCE/issues/59) · [Reported version discrepancy](https://github.com/Bropdrop/VCE/pull/58#discussion_r4813723883)
