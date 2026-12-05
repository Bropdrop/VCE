# DISTINCTION-014C · When should an investigator buy knowledge?

A prospective planner beat both fixed acquisition strategies on the frozen 36-fleet mixture. It cost **3,148,775 ticks**, saving **274,501** against always buying and **542,797** against learning only from completed targets. The equally informed direct controller cost **3,141,840 ticks**. The primary test passed; the extra planning machinery missed the stronger direct comparison by **6,935 ticks**.

```bash
python -m experiments.distinction_014c.replay
```

Run from the repository root on Linux with CPython 3.12. The replay regenerates the allocation, request journal digest, 252 separate worker sessions, proposals, invoices, regret and controls. All seven policies passed **324/324 promised jobs** and **36/36 unrestricted controls** apiece. The independent checker evaluated each submitted program on every byte, totaling **92,160 input/output checks per policy**. [Frozen protocol](PROTOCOL.md) · [Decision rule and proof](METHOD.md) · [Claim ledger](claim_ledger.json)

## A decision that changed with the evidence

Fleet 13 announced sixteen jobs and a source price of 90 ticks per label. The worker knew that ordinary work could reveal all eight hidden input classes on job 3, 4 or 11. It received no assigned completion time. Its actual decisions were:

| When | Certified observations available | Decision |
|---|---|---|
| Before work | One undivided input domain | Serve raw and use the resulting target tables to refine the partition. |
| After three jobs | Six groups. Two pairs of latent classes still unresolved. Completion times 4 and 11 remained compatible. | Harvest the fourth job. It could eliminate the need for any purchase. |
| After four jobs | The same six groups remained. Under the supplied timing model the next target-only completion was job 11. | Buy source evidence. Two panels completed the certificate. |

In a counterfactual replay we exchanged the fourth and eleventh readouts while preserving the first three completed jobs. The worker made the identical fourth request. The changed fourth response completed its partition; it then served job five with eight target labels and bought no source panels. With three constant targets outside its forecasting model, it recorded an unsupported forecast and used full raw certification. These are tests of evidence-dependent behavior. The investor's forecast never certifies an answer. [Causal fork and negative controls](evidence/controls.json)

## Paired cost and hindsight regret

| Prospective policy | Source labels | Promised target labels | Promised ticks | Regret vs best fixed per fleet | Regret vs best of seven per fleet |
|---|---:|---:|---:|---:|---:|
| Always buy in advance | 27,648 | 2,592 | 3,423,276 | 484,546 | 500,913 |
| Always bootstrap from targets | 0 | 38,304 | 3,691,572 | 752,842 | 769,209 |
| Defer and serve raw | 0 | 82,944 | 5,625,504 | 2,686,774 | 2,703,141 |
| Harvest until job 3, then buy if unresolved | 6,144 | 24,912 | 3,334,092 | 395,362 | 411,729 |
| Harvest until job 4, then buy if unresolved | 2,560 | 27,888 | 3,294,447 | 355,717 | 372,084 |
| Direct, comparing three courses | 18,432 | 8,544 | **3,141,840** | **203,110** | **219,477** |
| Planner, pricing the option to reconsider | 14,592 | 14,000 | 3,148,775 | 210,045 | 226,412 |

The fixed-strategy oracle chooses the cheaper of advance and bootstrap separately on each fleet, after seeing their final bills. It cost **2,938,730** ticks. Advance won 20 fleets and bootstrap won 16. Even among the six identical expensive, long public contracts, advance won twice and bootstrap four times. The broader oracle chooses from all seven actual bills and cost **2,922,363**. Neither oracle is executable prospectively, and neither minimizes over arbitrary action sequences. The planner's fixed-oracle regret was positive on every fleet, ranging from 3,204 to 33,892 ticks. [Every fleet, choice, component invoice and comparator](evidence/assessment.json)

The planner initially bought on 18 fleets, waited on 12 and harvested on six. On the six expensive long fleets it bought later on the two stalled streams, requiring two panels on one and one on the other. There it saved **62,773** ticks against direct. The two decision-makers chose the same actions on the other 30 fleets, where the extra planner image and computation increased cost. Including the common unrestricted controls, the planner cost 3,709,223 and direct cost 3,698,760. Under the secondary universal-image tariff, all arms pay for distributing both controller modules; the planner then costs 80,605 fewer ticks than direct. The primary comparison charges each only for the modules it deploys. A retrospective check found that the planner made the same purchases and received the same answers as the fixed job-4 switch on those six expensive long contracts. This leaves open whether computing the decision tree is necessary for the observed behavior.

These invoices charge labels, refinement, packing, verification, the actual controller image, controller execution, history I/O, service, rent and retirement. The planner paid 456,552 ticks each for image delivery and installation, 2,160 for forecast calculation and 1,110 for decision dispatch. Each worker's observed wall time, CPU time and maximum RSS are recorded separately. Across the 36 original worker sessions, wall time summed to 1.884 seconds for the planner and 1.968 for direct. These single-run figures include local interpreter startup and do not establish a physical speed advantage. [All worker measurements](runtime.json) · [Tariff and source-work expectation](METHOD.md)

## What was frozen and what remains open?

The protocol, executable methods, fresh salted commitments and prospective submissions were published in order at `a8b3827`, `e4d6248`, `bf32575` and `29b2979`. The trusted supplier wrote each worker's request before replying. Workers received only the public quote/horizon, their own observations and the supplied model; each fleet/arm started a fresh process. The supervisor had evaluator access. There was no hostile-code sandbox or external custodian. All outcomes and openings are public for replay. Eight promised target tables matched a source table up to complement. No identity hint or prior tag authorized reuse. The certificate still required evidence on every recovered class.

The result concerns pricing and reacting to certified progress under a designed finite prior. The timing law and decision machinery were supplied. This experiment does not measure subjective awareness or independent invention of that machinery. Forecast optimality under other workloads, a general speed advantage and independent-family CEI transfer remain unestablished. Independent governance remains NOT_RUN. No experimental model or paid inference calls occurred.
