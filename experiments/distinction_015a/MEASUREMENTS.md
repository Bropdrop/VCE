# Sampled deployment resource costs

The first local reserved run used Python 3.12.14 on Linux and fetched all three pinned archives into an empty cache. Each timed method ran in its own sequential subprocess for each stage. The CPU and wall sums include startup and the common acquisition, stewardship and overlap audit. The cache acquisition took 3.986 wall seconds for 9,038,128 bytes. Query latency below excludes index loading and independent verification. Persistent bytes cover the three final JSON index payloads. The raw measurements include each query, phase and storage total. [Raw timing sample](observed-timing.json.gz) · [Logical invoices](evidence/invoices.json)

| Method | Installed bytes | Peak worker RSS (MiB) | Query p50 (ms) | Query p95 (ms) | CPU (s) | Wall (s) |
|---|---:|---:|---:|---:|---:|---:|
| adaptive | 291,583 | 47.14 | 0.47 | 0.72 | 10.63 | 14.52 |
| direct | 3,222,797 | 248.09 | 3.54 | 9.36 | 31.61 | 35.53 |
| direct-cold | 3,222,797 | 248.17 | 3.85 | 10.72 | 32.26 | 36.18 |
| compact | 291,583 | 47.14 | 0.46 | 0.78 | 9.81 | 13.71 |
| bm25 | 3,180,210 | 47.14 | 1.97 | 7.31 | 12.40 | 16.29 |
| tfidf | 3,180,210 | 47.14 | 1.87 | 4.15 | 12.51 | 16.41 |
| low | 737,805 | 47.14 | 2.17 | 3.65 | 11.79 | 15.68 |
| hybrid | 8,616,273 | 101.79 | 12.88 | 30.50 | 27.24 | 31.14 |
| retain | 291,583 | 47.14 | 0.48 | 0.76 | 10.12 | 14.00 |
| supplement | 3,222,797 | 247.72 | 4.26 | 10.31 | 24.16 | 28.08 |

The primary scalar tariff charges deterministic work and lifecycle bytes. Latency, CPU, memory and storage are also reported in their native units so an operator can apply local prices. RSS is an observed process high-water mark, not a time integral. No GPU work, external embeddings or paid inference were used. These measurements do not establish a portable speed ranking. The shared-cost portion was 226,215,064 ticks per alternative, including the steward re-reading the source archives at the separate document, query and label releases. The research replay, negative-control test suite, artifact packaging and writing the report are offline administration outside the serving invoices.
