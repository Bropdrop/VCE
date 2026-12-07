# DISTINCTION-015B · When to buy evidence, test a ranker, or retain an index

The controller released BM25 on performance evidence for ArguAna and SciFact. It bought two assessor judgments on NFCorpus and kept the compact index there. Neither purchase established a collision with different relevance grades. The proof-driven route succeeded on a separate constructed fixture. On fresh public data the adaptive controller improved on compact, lost recall to direct selection, and cost more than fixed BM25. **The joint quality-and-cost test failed.** [Protocol](PROTOCOL.md) · [Results](evidence/results.json)

## What changed

015A required proof of a missing distinction before testing a replacement. A poor score alone could never supply that proof. In 015B a selector can lock one empirically promising replacement and validate it on disjoint approval queries. A performance release certifies the executable ranker and the measured quality change. A proof release additionally requires two explicitly assessed documents with identical full incumbent features, unequal grades for the same query, and a verified extension that strictly orders the pair correctly. In either route failed approval keeps the incumbent.

Each corpus supplied eight fit and eight approval queries on 384 development documents. The selector received one positive anchor per fit query and an inventory of IDs with additional historical assessments in scope. It could buy up to four grades per corpus. On the final split each method indexed 512 new documents and served 16 queries per corpus, totaling 1,536 documents and 48 queries. Hash-based exclusion covered normalized texts previously used by 015A and separated 015B fit/approval workloads from the final collection. Fit and approval share development documents. Selection, scope filtering and incomplete judgments limit generalization. [Sampling and staged release](steward.py) · [Frozen releases](freeze.json)

| Corpus | Controller action | Approval nDCG@10, compact → proposed | Final nDCG@10, controller / BM25 |
|---|---|---:|---:|
| ArguAna | Performance release of BM25 | 0.0986 → 0.8609 | 0.8015 / 0.8015 |
| NFCorpus | Bought two grades, tested both alternatives, retained compact | No proposal cleared fit | 0.0000 / 0.1640 |
| SciFact | Performance release of BM25 | 0.0000 → 0.7894 | 0.9062 / 0.9062 |

The two purchased assessments were NFCorpus PLAIN-1523 / MED-2335 and PLAIN-3212 / MED-4033. Each returned grade 1, equal to its anchor. Their combined posted price was 69,632 ticks including both requests and both grades. The selector exhausted the eligible equal-feature offers before reaching its four-request cap. Both BM25 and TF-IDF improved fit Recall@100 from 0.25 to 0.4375 on NFCorpus. Neither moved fit nDCG@10 above zero. The gain requirement therefore blocked approval. Fixed BM25 later outscored compact on that final corpus. This is a measured cost of the release decision. [Observed purchases, fit trials, approval panels and releases](evidence/development.json.gz)

## Complete comparison

Macro means give each corpus equal weight. A miss has no recorded positive in the first ten. Rank and grade records preserve per-query results. CPU and wall seconds include the common stewardship phases plus each arm's measured worker phases.

| Method | nDCG@10 | Recall@10 | Recall@100 | Misses / 48 | Lifecycle ticks | CPU s | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dual-route controller | 0.5692 | 0.6250 | 0.6908 | 18 | 181,266,675 | 8.63 | 8.64 |
| Direct with purchases | 0.5358 | 0.6375 | 0.8094 | 14 | 202,032,616 | 14.31 | 14.33 |
| Direct without purchases | 0.5358 | 0.6375 | 0.8094 | 14 | 201,871,277 | 13.82 | 13.85 |
| Fixed BM25 | **0.6239** | **0.6636** | **0.8122** | **12** | 177,485,079 | 7.75 | 7.76 |
| Fixed compact | 0.0192 | 0.0417 | 0.3574 | 46 | **170,773,365** | 7.21 | 7.23 |

The controller saved 20,765,941 ticks against the direct selector with matched purchases. Both direct selectors tested 43 expressions per corpus, selected BM25 on ArguAna and character features on NFCorpus and SciFact, and produced identical final rankings. The no-purchase selector saved 161,339 ticks against its purchasing counterpart, including the avoided search for offers. Fixed BM25 saved 3,781,596 ticks against the controller. Even waiving the posted price of the two additional assessments alone leaves a 3,711,964-tick deficit. Under the declared tariff and recorded metrics, fixed compact and fixed BM25 form the Pareto frontier. [Invoices](evidence/invoices.json) · [Per-query quality](evidence/score.json.gz) · [Full-order hashes and top 100](evidence/rank.json.gz)

Development charged the controller for 128 ranker-query evaluations, 24 initial grades, two additional grades and 16 approval grades. Final service charged all five methods for 48 ranker queries and 158 evaluation grades. The common charge was 159,882,432 ticks per alternative, including repeated reads by the steward. Invoices also include input and program bytes, ranking work, checked scores, and index installation, loading and retirement. Prices are declared accounting units. Purchases replay existing public assessor work. There were zero human annotation orders, experimental model calls or paid inference calls.

Timings are one shared-cache Linux sample and exclude process startup, offline research controls and repository CI. The worker process high-water readings included inherited process memory; they do not isolate an arm's incremental heap. The raw measurements give wall time, CPU time and RSS for each phase. [Resource sample](sampled-resources.json)

## Verification and reproduction

Before final indexing, the source and all corpus-specific definitions were locked in Git. The steward then sealed every index before query delivery and every ranking before grade delivery. The independent row-oriented implementation recomputed features, component scores, fusion and ordering against the serving implementation. Relevance metrics and purchase provenance have separate checks. Five constructed behaviors exercised the diagnostic and release paths, and nine negative controls rejected fabricated evidence, unauthorized purchases, stale scopes and other invalid claims. The fixture demonstrations contribute zero public-data successes. [Protocol commit](https://github.com/Bropdrop/VCE/commit/fc6b2375905dd91490bd895563d86cdf4cef16f6) · [Freeze commit](https://github.com/Bropdrop/VCE/commit/a7896b2dcd92c8a8591095831bde398b2034fa47) · [Release chain](evidence/chain.json) · [Control outcomes](evidence/controls.json)

From the repository root, use Python 3.12 on Linux.

```sh
bash experiments/distinction_015b/reproduce.sh
```

The first run downloads the three SHA-pinned BEIR archives (about 9 MB). Use `--cache /path/to/verified-zips` for offline replay. Use `--work /path/to/empty-directory` to keep the local packets, stage invoices and new timing sample. The script verifies the 2,023 historical files, source and evidence manifests, regenerates all decisions and rankings and compares deterministic bytes. The 015A retrieval CLI can run each literal expression in freeze.json. [CLI instructions](../distinction_015a/REPRODUCTION.md)

Only development grades visible to selection entered its decisions. The steward, purchase broker, release gate and checker operate under one administrator with access to the public archives. The code enforces their data flow. This developer-held-out pilot provides no external custody or guarantee about relevance on other document collections. Independent-family CEI evaluation remains **NOT_RUN**.
