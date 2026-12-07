# DISTINCTION-015B-R1 · Can the approval be recovered from its panel?

**The historical verifier accepted an approval on the wrong panel. All 15 genuine public development records nevertheless agree with independent reconstruction.** R1 replays the archived decisions from raw corpus text and scoped judgments, including the candidates that lost. The dual controller still fails its original joint quality-and-cost gate. [Ledger](claim_ledger.json) · [Original P2 finding](https://github.com/Bropdrop/VCE/pull/72#discussion_r4819964787)

## The counterexample

In 015B's failed-approval fixture, two genuine development runs share the same 24 documents, fit queries, receipts, proposed compact(1)+BM25(8) ranker and fit lock. They disagree only about the approval judgment for “amber detail”. One panel credits d23 and the other credits d00. The latter puts the credited document first under compact and second under the proposal. Compact therefore has nDCG@10 **1.000000** and the proposal **0.630930**; both have Recall@100 **1**. The required outcome is retention.

We executed the archived checker with the passing run's release on the failed panel. It accepted. R1 rejected the mismatch, accepted the honest refusal and accepted the honest proof on its own passing panel. R1 also rejected the P2 variant that reported both incumbent threshold metrics as zero. The historical execution in this replay uses the two genuine producer outputs. The zeroed-field variant was separately reported in the original review. Neither fixture counts as a public-data proof release. [Executed controls](evidence/controls.json) · [Fixture code](controls.py)

## Public records

| Method | ArguAna | NFCorpus | SciFact | Fit candidates incl. incumbent | Ranking evaluations, fit + approval |
|---|---|---|---|---:|---:|
| Dual | BM25, performance | Retain compact | BM25, performance | 9 | 96 + 32 |
| Direct with purchases | BM25 | Character | Character | 129 | 1,056 + 48 |
| Direct without purchases | BM25 | Character | Character | 129 | 1,032 + 48 |
| Fixed BM25 | BM25 | BM25 | BM25 | 0 | 0 |
| Fixed compact | Compact | Compact | Compact | 0 | 0 |

On each corpus the direct methods tried 43 expressions including the incumbent. Each arm had its own evidence and tariff. The 2,312 query/expression evaluations include the compact initial test where applicable. On NFCorpus the dual policy replayed two purchases that returned the same grade as the anchors. Neither candidate passed fit, so no approval ranking was warranted. The six fixed records had exactly their authorized fixed definitions and no selection work. Eight empirical deployments passed approval across the three adaptive arms; zero public proof releases occurred. All final-service quality values below come from the authenticated original results. [Frozen results](../distinction_015b/evidence/results.json)

## What the audit charges

| Alternative | Historical lifecycle ticks | Additional audit ticks | Combined ticks | Archived nDCG@10 / Recall@100 |
|---|---:|---:|---:|---:|
| Dual | 181,266,675 | 61,138,776 | 242,405,451 | 0.5692 / 0.6908 |
| Direct with purchases | 202,032,616 | 100,950,130 | 302,982,746 | 0.5358 / 0.8094 |
| Direct without purchases | 201,871,277 | 99,947,132 | 301,818,409 | 0.5358 / 0.8094 |
| Fixed BM25 | 177,485,079 | 181,893 | 177,666,972 | 0.6239 / 0.8122 |
| Fixed compact | 170,773,365 | 182,015 | 170,955,380 | 0.0192 / 0.3574 |

The full campaign's five standalone audits cost **262,399,946** additional proxy ticks. The original dual premium over BM25 was **3,781,596**. The two methods' combined totals differ by **64,738,479**. A fixed definition needs no BEIR packet reconstruction, candidate search or approval rankings. The original economic verdict and all earlier charges stay in the historical column.

For dual, archive recovery cost 45,389,981 ticks; panel binding 3,210,580; fit 8,165,078; approval 3,824,710; certificate storage and readback 79,680; common code and inputs 458,717; the audit invoice's own I/O 10,030. Each standalone arm pays for its own common work once. Prices follow the historical 2,048 ticks per query/expression and one per ordinary byte or work unit. Categories expose checked archive and decoded bytes, raw rows inspected, code, anchored grades and receipts, constructed feature occurrences, feature state and reader statistics, cached channel and fused scores, rank scans, decisions, full-order hashes, serialization, comparisons and durable evidence. Transient index and channel state is priced on construction and retirement in canonical bytes. Cached query channels are reused within a panel. No serving index was deployed. Re-reading already acquired grades costs inspection work; there were zero new assessor requests or grade deliveries. [Per-arm invoices and certificates](evidence)

On one Linux/Python 3.12 run, dual took 1.192 CPU seconds, 1.192 seconds elapsed and peaked at 51,584 KiB. Direct with purchases took 4.217 CPU seconds, 4.219 seconds elapsed and peaked at 65,400 KiB. Per-arm, per-corpus and per-phase measurements are available. RSS is a process high-water mark. The tariff measures logical work and canonical state size. Clock times include Python overhead inside the worker. Interpreter startup, administrative replay of the research manifests/controls, preparation of the publication, CI, historic annotation labor and human engineering are outside the standalone decision tariff. [Resource sample](sampled-resources.json)

## What makes the check independent

1. R1 pins the historical freeze, fit archive, development manifest and economic inputs at PR #72. It reads the SHA-pinned BEIR archives and selects the committed document/query IDs, checks their text bindings, discards conflicted and self judgments, reconstructs anchors/offers and both panels, and verifies the whole-packet hash. The ordered split and its historical curator are trusted inputs. A hash chosen by a submitted report cannot authorize a panel.
2. The checker feeds raw document text into the independent 015A row interpreter and metric implementation. The 015B producer, scoring and policy functions do not determine the expected result. They are invoked only by the regression fixtures. Fit starts with its own anchors. Only returned grades enter subsequent fit metrics. Missing grades carry no evidence of irrelevance or a collision.
3. For every attempted expression, R1 independently derives competition ranks, integer fusion scores, deterministic ID ties, all five per-query metrics and macro means. Certificates bind the corpus, arm, phase, expression, ordered score/ID hash and scoped judgments. R1 compares the *entire* reconstructed historical record using the canonical 015B wire encoding, with no numeric tolerance on Python 3.12. It checks every losing candidate and its witness-order flag, eligibility, winner and tie break. For a proof it also establishes full old-feature equality, unequal explicit grades and actual feature/score separation.
4. Only after authenticating the reconstructed fit proposal and lock does R1 score the disjoint approval queries for compact and the locked candidate. R1 re-applies the gain of at least 0.01 nDCG and nondecreasing Recall@100 and reconciles the outcome with the installed definition. Per-query records are new audit evidence, reconstructed from raw data. Historic records contained aggregates. On replay every deterministic invoice and certificate must match byte for byte. A separate accounting check reconciles charges against per-query certificates. Failure, incomplete access and an unscorable panel have distinct statuses and cannot produce a verified release.

The controls exercised both honest approval outcomes, retention, empty panels, unavailable grades, direct no-buy and a fixed arm. All 33 incorrect or unscorable inputs were rejected, including altered losing scores, wrong ties, wrong panels, a self-consistent wrong fit lock, omitted query evidence and repeated receipts. A separate local missing-cache check recorded INCOMPLETE for each of the dual arm's three corpora. R1 covers fit through frozen deployment definition under the historical common administrator. It provides no independent-family evaluation and makes no new claim about semantic relevance on unjudged documents. [Audit contract](PROTOCOL.md)

## Reproduce

From the repository root on Linux with Python 3.12, acquire the three SHA-pinned public archives on first use:

```sh
bash experiments/distinction_015b_r1/check.sh --acquire
```

Subsequent runs are offline. For an existing cache, use:

```sh
VCE_015_CACHE=/path/to/verified-zips bash experiments/distinction_015b_r1/check.sh
```

Use `--work /path/to/empty-directory` to retain the regenerated certificates, independent invoices and fresh timings. The replay checks 2,104 pre-existing tracked files against starting main `bbc9296`. All changes are additive. [Original archive](../distinction_015b/README.md)
