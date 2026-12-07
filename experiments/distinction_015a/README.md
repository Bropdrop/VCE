# DISTINCTION-015A · Verified retrieval representation evolution

**The adaptive method did not discover a verified improvement on the public pilot.** Its release rule required a permitted, same-query pair with identical document features and unequal explicit grades. The source and update packets contained 451 equal-feature pair comparisons and 12 unequal-grade comparisons. Their intersection was empty. The method retained its six-bit representation. Missing judgments could not supply the counterexample. [Frozen protocol](PROTOCOL.md) · [Independent census and all attempted candidates](evidence/development.json.gz)

The economic gate also failed. On 48 held-out queries, adaptive and fixed compact scored **0.0060 macro nDCG@10**. The equally informed direct constructor scored **0.6109** using compact, BM25 and sparse TF-IDF ranks. Adaptive cost fewer ticks than the constructor, but its ranking quality fell short. It also spent **13,933 more ticks** than compact for identical held-out rankings. Fixed BM25 achieved the highest macro nDCG in this pilot at **0.6119**. [All quality results](evidence/outcomes.json) · [Lifecycle invoices](evidence/invoices.json)

## Held-out quality and cost

Each corpus supplied 768 new indexed documents and 16 new queries. Metrics below are unweighted means over the three corpus means. A miss means no recorded positive in the first ten. Recall denominators use positives judged within the sampled, self-ID-excluded collection. The candidate pools, eligibility filter, token caps and graded gain convention define this pilot. These figures are unsuitable for comparison to full-corpus BEIR leaderboard scores.

| Method | nDCG@10 | Recall@10 | Recall@100 | Misses@10 / 48 | Lifecycle ticks | CPU s | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| adaptive | 0.0060 | 0.0208 | 0.2856 | 47 | 242,667,060 | 10.63 | 14.52 |
| direct | 0.6109 | 0.6536 | 0.7892 | 9 | 289,066,306 | 31.61 | 35.53 |
| bm25 | 0.6119 | 0.6536 | 0.7892 | 9 | 270,736,728 | 12.40 | 16.29 |
| tfidf | 0.5868 | 0.6744 | 0.7897 | 8 | 270,738,514 | 12.51 | 16.41 |
| low | 0.0812 | 0.1042 | 0.4021 | 38 | 247,866,589 | 11.79 | 15.68 |
| hybrid | 0.6054 | 0.6726 | 0.7944 | 7 | 331,868,733 | 27.24 | 31.14 |
| compact | 0.0060 | 0.0208 | 0.2856 | 47 | 242,653,127 | 9.81 | 13.71 |
| retain | 0.0060 | 0.0208 | 0.2856 | 47 | 242,662,689 | 10.12 | 14.00 |
| supplement | 0.6109 | 0.6536 | 0.7892 | 9 | 273,727,888 | 24.16 | 28.08 |
| direct-cold | 0.6109 | 0.6536 | 0.7892 | 9 | 294,583,500 | 32.26 | 36.18 |

Compact, BM25, TF-IDF, signed rank-32 projection and the lexical/character hybrid comprised the Pareto set under the declared tariff and all three quality metrics. Direct construction improved nDCG over compact on 39 final queries and tied on nine. Its unchanged, cold-reconstructed definition gave the same rankings but cost 5,517,194 more ticks over the lifecycle. At update alone cold reconstruction cost 1,843,000 fewer ticks than restoring, checking and extending the prior direct index. The repeat service reversed that advantage. Costs here describe this implementation and two batches of final service. [Deterministic charges](evidence/invoices.json) · [Measured latency, memory and storage](MEASUREMENTS.md)

| Corpus | Adaptive nDCG@10 | Direct nDCG@10 | Adaptive misses@10 | Direct misses@10 |
|---|---:|---:|---:|---:|
| ArguAna | 0.0000 | 0.7025 | 16/16 | 1/16 |
| NFCorpus | 0.0000 | 0.3720 | 16/16 | 5/16 |
| SciFact | 0.0181 | 0.7582 | 15/16 | 3/16 |

## What the feedback permitted

The compact representation records the presence of six research-related words. A scorer receiving the query and those bits must return the same score for equal bits. ID ordering resolves display ties and contributes no feature evidence. Public ArguAna and SciFact packets contained only grade 1. The NFCorpus source census found 11 different-grade pairs and 429 equal-feature pairs. At update it found one different-grade pair and 22 equal-feature pairs. None satisfied both conditions. This is an inconclusive diagnosis. Poor aggregate retrieval can justify trying a better ranker without establishing this specific obstruction certificate.

The direct constructor evaluated 37 bounded expressions at source and 37 at update using the same data, operators and independent checks. It installed a weighted fusion of compact (1), BM25 (8) and TF-IDF (4) and retained it after updating. The supplement control acquired the same expression on update without requiring a collision. These are developments within a supplied vocabulary. The sparse alternative uses TF-IDF; the low-rank alternative is a fixed signed linear sketch. The practical hybrid combines lexical and character evidence. No neural embedding service was used. [Frozen executable definitions](freeze.json)

Each update added 256 documents per corpus, introducing 2,108 new word types in ArguAna, 2,226 in NFCorpus and 2,730 in SciFact on the full-text drift measure. The long-query workload increased mean query length from 3.1 to 10.8 words on NFCorpus and 13.6 to 18.2 on SciFact. A contradictory revision of an observed grade was quarantined separately on each development corpus; every live index pin was retained. The original public judgments remain intact. [Drift records](evidence/drift.json)

The separately labeled positive controls exercised a release path the public feedback could not trigger. Explicit grades for an amber-prism query certified the first missing distinction and led to a BM25 extension. An update preferring “red blue” to “blue red” then certified an obstruction under that retained representation. Directed word pairs supplied the second repair. These fixtures were declared after observing public development abstention and before any reserved release. Their successes are excluded from both primary outcomes. [Control protocol](CONTROL_PROTOCOL.md) · [Witnesses and rejection tests](evidence/controls.json)

## Evidence and limits

The protocol and the ten fitted definitions were frozen in distinct commits. The freeze was published before the first reserved indexing. All document indexes were sealed before query delivery and all rankings before label delivery. The final audit found zero overlaps between the 2,368 distinct normalized development bodies/query texts and the 2,325 reserved ones. This is a developer-held-out public-data test. Corpus eligibility depends on having a judged positive in scope, and judgments can be incomplete. A mathematical check of a scorer establishes its executable semantics. Semantic generality, independent-family CEI transfer and autonomous invention of the supplied language remain unestablished. [Freeze commit](https://github.com/Bropdrop/VCE/commit/0d9d5a5b0e123004c4c7f8b9ca8ecb84dfbd84e2) · [Release sequence](evidence/release-chain.json) · [Claim ledger](claim_ledger.json)

The independent reader re-tokenizes bound documents, reconstructs every installed feature and recomputes scores by scanning rows. The serving engine uses postings. Checks cover every eligible document for each evaluated query, including ties, all candidate fusions and final ranks. Separate relevance calculations check the declared metrics. Controls reject altered indexes, incorrect feature values under rehash, wrong scope, an old document generation, unjudged or false certificates, a fabricated ranking, unsupported operations and attempted selection on foreign or reserved packets. No retrieved text is executed. [Independent reader](reference.py) · [Judgment checker](audit.py) · [Data manifests](evidence/manifests.json.gz) · [Rankings](evidence/rankings.json.gz)

## Reproduce

```sh
bash experiments/distinction_015a/reproduce.sh
```

The replay checks all 1,983 prior files and the milestone manifests, re-runs acquisition and evaluation, and compares deterministic records. The observed CPU and wall times above include a common cold acquisition and stewardship charge plus per-arm subprocess costs. They are a single local sample. No GPU, experimental model calls or paid inference were used. See the runnable CLI example and timing limitations in the [reproduction guide](REPRODUCTION.md).

Data come from the BEIR distribution of ArguAna (Wachsmuth et al.), SciFact (Wadden et al.) and NFCorpus (Boteva et al.). The archive SHA-256 digests identify the exact revisions. The repository publishes IDs, bindings and derived results; obtain the original texts under their respective source terms. [BEIR datasets and citations](https://github.com/beir-cellar/beir) · [Pinned inputs](contract.json)
