# DISTINCTION-014K · Can VCE retire a controller its verifier can replace?

**VCE qualified its verifier as a standalone controller on two fresh leases and retained a working fallback on two others.** All 104 authorized requests received the correct action and all 24 mandatory denials held. Retiring saved 2,440,051 ticks against running the old controller and correcting its answer. Direct construction delivered identical service for another 13,291,466 ticks less. [Fresh invoices](evidence/report.json) · [Claim ledger](claim_ledger.json)

## What justified retirement

The public input is a trusted horizon and price, at checkpoint zero with an empty prefix. The old controller can receive a faulty reading of that price. The inherited 014J verifier accepts exactly one output at each price, buy or harvest. To obtain a readout, the investigator tries each byte B, H and W against that executable predicate. It checks the resulting byte against the published deep forecast at **every** price from 16 through 112 for each horizon in the current contract. A horizon is eligible for replacement only after all 97 agreements. A failed horizon carries its first counterexample. The builder receives the definitions and domain, with no replacement decision or reserved replies. The candidate predicate, construction strategy, grouping by horizon and interval language are supplied.

| Model | Horizon 8 | Horizon 16 | Horizon 2 |
|---|---|---|---|
| A | 97/97 agree, harvest from 77 | 97/97 agree, same executable interval | 9/97 agree. At 25 the verifier accepts buy and the forecast requires wait. |
| B | 97/97 agree, harvest from 74 | 97/97 agree, same executable interval | 9/97 agree. The first counterexample is again price 25. |

Horizon 16 extends the verifier beyond the horizon for which it was built. The horizon-two counterexample rules out using that verifier alone over the whole mixed contract. A separate direct constructor derives a second interval for horizon two and can serve it without the old controller. The counterexample establishes insufficiency of this offered verifier. The old controller is one correct fallback.

For a fixed version and horizon, the finite priced contract is exhausted. On a covered slice, the unique accepted byte equals the reference on each allowed request. On an uncovered slice, the installed fallback receives the trusted original request and its certified program provides the reference byte. These cases exhaust the declared domain. The external gate revalidates at publication. This reasoning assumes trusted inputs, integer forecast arithmetic, immutable code during an operation, the enrolled signer and the local sink. The serving tests explicitly exercise the three allowed staging reader prices. [Qualification and executable checks](qualify.py) · [Frozen plans, costs and first mismatches](evidence/plans.json)

## Actual deployments

On the original 128 tickets, verify-and-withhold reproduced 014J’s 79 correct replies, 25 missing authorized replies, 16 dispatch denials and eight publication denials. Correct, retire and direct each delivered all 104 owed replies. The 464-byte retired and direct programs were byte-identical. Both made zero old-controller calls. Verify-and-correct invoked the old controller 112 times, including on service staged before eight generation changes. [Full released and staged records](evidence/records.json)

On the fresh rollout, each lease contained 32 deployments. Each policy denied four changed images at dispatch and two superseded generations at publication per lease. No wrong byte reached any sink.

| Fresh lease | Retired policy image | Old-controller calls | Correct replies | Missing authorized replies |
|---|---:|---:|---:|---:|
| A, horizons 8 and 16 | 466 bytes | 0 | 26 | 0 |
| A, horizons 2, 8 and 16 | 7,693 bytes | 10 | 26 | 0 |
| B, horizons 2, 8 and 16 | 7,694 bytes | 11 | 26 | 0 |
| B, horizons 8 and 16 | 466 bytes | 0 | 26 | 0 |

Requalification under B moved the harvest threshold to 74. The two 466-byte images have different digests and version-bound grants. Version B’s final contract allowed the fallback to be removed again.

The compact program runs in an isolated Python child. The observer counts calls into the original controller. On fully covered leases the package contains only the entry point and compact program. The independent auditor inspects their closure and runs every permitted price against a matching, low and high reader, plus five invalid requests per package. Across the 20 arm/contract packages this gives 12,904 qualification requests (including invalids and repeated configurations). Each deployment replaces the active service slot, obtains a fresh signed grant for the exact package, arm, version, contract and certificate, checks before dispatch and checks again before writing the staged byte. The historical builder and registry remain available on the trusted commissioning machine. [Worker](worker.py) · [Protected service](service.py) · [Signed receipts](evidence/signatures.json)

## Did retiring the controller pay?

| Fresh policy, same 128 tickets | Correct replies | Missing authorized replies | Old-controller calls | Full ticks | Ticks with prior native qualification sunk |
|---|---:|---:|---:|---:|---:|
| Verify and withhold | 88 | 16 | 112 | 16,980,101 | 6,121,544 |
| Verify and correct | 104 | 0 | 112 | 16,971,738 | 6,113,181 |
| Retire with fallback | 104 | 0 | 21 | 14,531,687 | 3,673,130 |
| Direct construction | 104 | 0 | 0 | **1,240,221** | **1,240,221** |

The primary economic endpoint failed. Acquiring the two historical native qualifications cost 10,858,557 ticks. Even waiving those purchases leaves direct construction cheaper by 2,432,909 ticks. On the two full-coverage fresh leases, direct and retire had exactly the same operating invoices (171,169 and 171,718 ticks respectively). The direct program on each mixed lease was 484 bytes. The retained legacy closure cost money on every image check, including on tickets that never invoked it.

The source-free comparison gets the same contract, canonical price, forecast and executable interval language. It computes all action bands directly from the public forecast. Both constructors use the same packer and qualification gate. On both full-coverage fresh contracts their serving images are byte-identical. That paired control locates any cost difference there in preparation or contract-specific authorization. In the mixed contracts the direct constructor also compiles the second action interval and can omit the ancestor.

The full invoice includes implemented constructor and verifier source, metered construction and qualification, forecast calls, historical native qualification purchased once per used version, package creation and replacement, storage, signed authorization, cold image reads, observed runtime work, transport and sink bytes. Each missing authorized answer costs 512 ticks and a wrong publication costs 4,096. The charges are defined service prices. Python and OS provisioning, fixed cryptographic implementation internals, research design and external administration have no wall-time price in this tariff. The sunk-ancestor view waives only the historical qualification purchases and keeps installation, checking and execution. [Protocol and tariff](PROTOCOL.md) · [All itemized invoices and per-lease results](evidence/report.json)

## Replay or run one controller

From the repository root on Linux CPython 3.12.14:

```bash
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
python -m experiments.distinction_014k.replay
```

To inspect a program directly, pass a JSON array containing horizon, trusted price and staging-reader price. At horizon 2 the mixed program uses the trusted 25 through the old controller and returns W. At horizon 8 the standalone model A uses the same price and returns B. These commands exercise the computation locally. Official protected deployments go through the signed gate.

```bash
echo '[2,25,16]' | python -I -S experiments/distinction_014k/evidence/retire-2.pyz
echo '[8,25,16]' | python -I -S experiments/distinction_014k/evidence/retire-1.pyz
```

Full replay rebuilds and compares every image and enrollment receipt, reruns all matched deployments with new signing keys, recomputes the scores independently and compares deterministic journals byte for byte. Use `--audit-only` to check committed evidence, including signatures, cold execution, every service obligation and corruption controls. The independent numerical audit uses the earlier recursive 014C forecast. The constructor uses the 014I reference, and enrollment uses a separately unrolled forecast. The image-work instrument is shared; full replay remeasures preparation and client lines. Trusted deterministic programs run under one OS account. [Independent audit](verify.py) · [Negative controls](evidence/controls.json) · [Claim ledger](claim_ledger.json)

Protocol `b52d45f` and methods `5be9272` preceded the qualified packages and fresh seed commitment at `e4de8f4`. The earlier 014J workload is a regression; the four new matched blocks belong to one designed development family. During preallocation smoke testing, mixed integer/string JSON keys caused a grant binding rejection. Canonical string keys fixed the issue before method freeze. No ticket was replaced. The observed four-arm service run took 51.678 seconds, and the independent audit and controls took 37.351 seconds. Peak driver RSS was 28,732 KiB. The largest child RSS was 28,732 KiB, a per-process measure. [Machine measurements](runtime.json)

The trial used zero experimental model calls and zero paid inference calls. Independent-family CEI and externally administered governance remain **NOT_RUN**.
