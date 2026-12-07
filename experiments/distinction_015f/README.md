# DISTINCTION-015F · Is it worth starting the ranker selector?

**A preflight check can rule out unprofitable calibration before it reads a grade or loads the selector. Fixed BM25 still won on complete cost.** On 24 fresh held-out queries at the primary price, the selector chose TF-IDF for all three corpora. Its mean recorded nDCG@10 improved from **0.589152 to 0.599252** and Recall@100 from **0.756076 to 0.763021**. Across the three contracts the quality gain earned 121,193 ticks against 25,352,745 extra ticks of work. [Verified ledger](claim_ledger.json) · [Results by corpus and price](evidence/results.json)

015E paid 50.8 million extra ticks to consider changing BM25. Here both selection and fixed BM25 can share the same verified data preparation. A gate receives a small, bound price quote before opening a calibration packet. An equally informed direct cap uses the same information. [015E](../distinction_015e/README.md) · [Related value-of-information theorem in 008A](../distinction_008a/README.md)

## A certificate the worker can check before opening

The contract owes the client a verified BM25 result. An optional service can evaluate a supplemental TF-IDF ranking and publish it alongside the baseline. Each corpus pays V ticks per unit of improvement in mean nDCG@10 on its query panel. For any assignment of admissible grades, nDCG lies between zero and one, so even a perfect alternative can earn at most V extra ticks. Normalization uses the same judgments for both rankers. The bound applies to any improvement attainable under this normalized contract.

Let B be the serialized calibration packet size, G its explicit grade count, and Q its number of queries. The frozen optional service must consume B bytes, receive G grades at 32,768 ticks each, and run two rankers on every query at 2,048 ticks per query and expression. Its incremental bill must therefore be at least

`L = B + 32,768 G + 4,096 Q`.

All other costs of opening are nonnegative, and opening cannot remove the mandatory baseline service. Net benefit over baseline is at most V − L. **If L ≥ V, skip the service, including on equality.** A smaller L leaves profitability open. These assumptions matter if a different service can stream part of the packet, reuse already paid grades, replace the baseline, earn value on additional future deployments or use a different tariff. The issuer verifies the packet digest and counts. The worker checks the bound quote before opening, and a second interpreter checks each arithmetic certificate.

| Reused corpus | Fit bytes B | Grades G | Queries Q | Lower bound L | Actual primary fit-stage ticks, certified arm |
|---|---:|---:|---:|---:|---:|
| ArguAna | 550,392 | 8 | 8 | 845,304 | 5,293,374 |
| NFCorpus | 826,933 | 48 | 8 | 2,432,565 | 6,983,101 |
| SciFact | 781,169 | 9 | 8 | 1,108,849 | 5,512,661 |

Actual fit work alone exceeded the primary four-million-tick maximum in every corpus. Those realized costs were unavailable to the gate at admission. The frozen bound was too loose to reject those three openings. [Quotes](evidence/quotes.json) · [Frozen fit decisions and per-query checks](evidence/fit.json.gz)

## What the gate saved

| Value V per corpus | Certified openings | Saving vs always selecting | Certified premium vs direct full cap | Certified premium vs shared-platform fixed BM25 |
|---|---:|---:|---:|---:|
| 250,000 | 0 / 3 | 25,345,237 | 2,387 | 5,106 |
| 1,000,000 | 1 / 3 | 17,830,970 | 2,389 | 7,519,375 |
| 4,000,000 (primary) | 3 / 3 | −2,400 | 2,385 | 25,352,745 |

At 250,000 ticks even the grade fees alone ruled out all three openings. Denied workers performed zero calibration packet reads, grade deliveries or fit ranker queries. The optional selector module never loaded in the all-denied process. At one million ticks the certified and direct full caps opened only ArguAna. The grade-fee-only cap also opened SciFact and had higher recorded quality at greater cost. At four million every policy that considered selection chose TF-IDF on every corpus. The three price settings reuse the same fresh panels and represent three economic interventions, not nine independent corpora.

| Primary alternative | Mean nDCG@10 | Recall@100 | Total ticks |
|---|---:|---:|---:|
| Fixed BM25 | 0.589152 | 0.756076 | 58,821,526 |
| Always select | 0.599252 | 0.763021 | 84,171,871 |
| Grade-fee-only cap | 0.599252 | 0.763021 | 84,171,865 |
| Direct full cap | 0.599252 | 0.763021 | 84,171,886 |
| Independently certified full cap | 0.599252 | 0.763021 | 84,174,271 |

Certificate and direct cap had identical admissions, deployments and rankings at all three prices. The independent receipt made no additional decision and cost more. The primary joint quality/cost test failed. Differences of a few ticks between equivalent execution paths can reflect serialized receipt/permit lengths. [Reconciled invoices](evidence/invoices.json)

## Scope and accounting

The protocol was committed before allocation, followed by a predeclared dedicated-BM25 cost sensitivity. All code, fit transcripts, inputs and choices were locked before ranking and scoring evaluation queries. The 1,536 documents are exactly the three 015C final libraries. The new calibration and evaluation query panels each have eight queries per corpus. Normalized texts used by the older panels were excluded from query allocation. The two phases have disjoint query texts and 65 and 57 scoped grades respectively. Five alternatives at three prices on three corpora produced 45 fit decisions. The three paired corpora are the scientific units. Evaluation eligibility requires a recorded positive in the library. Only 19 of the 240 primary TF-IDF top-ten slots had an explicit grade. The primary gains combine an ArguAna nDCG increase of 0.006701, an NFCorpus decrease of 0.017130 and a SciFact increase of 0.040728. Missing feedback remains unknown. [Protocol](PROTOCOL.md) · [Selection freeze](freeze.json) · [Held-out scores and coverage](evidence/score.json.gz)

Each alternative pays the full 47,192,259-tick shared steward bill once per contract tier. It includes archive access, partition work, quote issue and the cost of preparing packets even if they are declined. Independently executing a dedicated steward without calibration produced byte-identical evaluation inputs at 42,871,406 ticks. Combining its measured bill with fixed BM25's measured serving, scoring and code costs gives **54,500,673 ticks** at the primary tier. This is a recomposition of measured phases. It further favors the fixed alternative.

Primary certified costs include 17,789,722 fit-phase ticks, 17,052,403 ranking ticks, 2,060,304 scoring ticks and 79,583 source bytes alongside shared stewardship. The tariff charges attached source, quote/permit I/O, historical grade disclosures, inference-free ranker calls, fit and independent score calculations, indexing, binding, storage/retirement and operational evidence. The small resident gate can decline without loading the optional 17,226 bytes of selector and checker source. The standalone billing model prices optional code when loaded by that alternative, and its applicable resident source even on an all-denied deployment. Source size is a tariff proxy for shipment; actual network transfers were not measured. Independent replay uses the 015A reference reader and 015B-R1 fit checker. It verifies both rankers on every admitted fit panel. Each tested evaluation deployment really built, read and retired its indexes. All baseline and supplemental ranks were committed before scoring. [Rank commitments](evidence/rank-seals.json) · [Rank records](evidence/rank.json.gz)

In one Linux sample, shared stewardship plus the primary certified worker phases took 5.019 CPU seconds and 5.024 elapsed seconds, against 2.923 CPU and 2.923 elapsed for fixed BM25. Peak RSS reached 135,956 KiB including the common steward. Timings carry machine and cache effects, and process high-water values can include inherited memory. CI, publication packaging, human engineering, interpreter startup and the original annotation labor are outside the operational tariff. There were zero new assessor orders or model calls. The software shares one administrative trust domain. A changed quote, packet, arithmetic certificate or quality claim must fail. The controls also removed a denied packet from disk, exercised exact price equality and demonstrated an independently verified positive TF-IDF fit. Independent-family CEI evaluation remains NOT_RUN. [Measurements](sampled-resources.json) · [Controls](evidence/controls.json)

## Reproduce

From the repository root on Linux with Python 3.12, obtain the pinned public archives once and replay:

```sh
bash experiments/distinction_015f/check.sh --acquire
```

With the archives cached, use:

```sh
VCE_015_CACHE=/path/to/verified-zips bash experiments/distinction_015f/check.sh
```

The command checks 2,168 prior files, regenerates the fit freeze, and verifies all deterministic records and the claim ledger. Use `--work /path/to/empty-directory` to keep fresh artifacts, access counters and timing samples.
