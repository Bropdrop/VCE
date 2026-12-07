# DISTINCTION-015C · When is another relevance judgment worth buying?

**Fixed BM25 won the held-out comparison.** The controller deployed TF-IDF on ArguAna and retained verified BM25 on NFCorpus and SciFact. Across 48 new queries and 1,536 new documents, it matched fixed BM25 on recorded Recall@100, lost 0.0119 macro nDCG@10 and cost 13,071,970 more ticks. Pricing optional evidence beat buying four grades automatically. Skipping the pricing exercise altogether was cheaper still. [Results](evidence/results.json) · [Invoices](evidence/invoices.json)

## When recall justifies further evaluation

One fit route requires a Recall@100 improvement of at least 0.05 with nondecreasing nDCG@10. The other requires a 0.01 nDCG gain with nondecreasing recall. A passing fit candidate faces a fresh approval panel and the same thresholds against BM25. A sealed BM25 index is available even if verification of a challenger fails. A corrupted baseline stops service. Rankers and all disclosures were frozen before final indexing. [Protocol](PROTOCOL.md) · [Verified definitions](freeze.json) · [Control results](evidence/controls.json)

In the **fresh** experiment the extra recall route changed zero nominations relative to the matched nDCG-only controller. On ArguAna, TF-IDF beat BM25 on the approval panel (0.5702 vs 0.5350 nDCG@10) and lost to it on the reserved queries (0.8640 vs 0.8995). On SciFact, approval rejected TF-IDF (0.8289 vs 0.9375). NFCorpus had no eligible small-menu challenger. Every method served a verified index; none deployed compact. Both direct selectors evaluated 43 fit expressions per corpus and returned to BM25 after approval. This guarantee concerns executable integrity and the fallback decision. Approval on eight queries can still select a ranker with worse future performance. [Fit trials and approval decisions](evidence/develop.json.gz)

In a **separate retrospective check**, the original 015B NFCorpus fit panel gave BM25 and compact identical nDCG@10 of zero, while recorded Recall@100 rose from 0.2500 to 0.4375. Applying the new admission rule would have sent BM25 to the original eight approval queries. There its nDCG rose from **0.0083 to 0.1321** and its Recall@100 from **0.0956 to 0.3017**, against historical compact. The extra approval measurements cost 3,167,091 tariff ticks before archive stewardship. This supplies a concrete case for buying further evaluation. The original 015B releases and scores are preserved. [Supplementary evidence and method](supplement/README.md)

## What the controller bought

Only NFCorpus had outstanding fit offers. For each shortlisted document the controller recomputed the four small-menu rankers' utilities under each possible grade (0, 1 and 2). It compared the expected benefit of choosing after seeing the grade with choosing the best ranker before seeing it. The separate checker rebuilt rankings and reproduced the contingent utilities. For a uniform planning prior and a declared value of 4 million ticks per full unit of fit utility, the highest one-step value among the eight examined offers was **8,148 ticks** (PLAIN-2469 / MED-1321). At the posted price of **34,816 ticks**, the controller stopped with zero purchases. Six offers had zero modeled value. This decision depends on the prior, exchange rate, shortlist and one-step horizon. Multiple observations together could have different value.

The eager control bought four historic grades (1, 1, 1 and 2) for 139,264 posted-price ticks. It produced the same final rankings and no compact collision witness. The governed controller saved **154,938** lifecycle ticks against eager acquisition. The no-buy control also produced identical rankings and saved **1,257,645** ticks against governed, including avoided valuation and independent verification work. No purchasing advantage over that control was observed. A disclosed fixture exercised a purchase above the economic threshold and a refusal at a higher price. The fixture is excluded from public performance counts. [Offers and receipts](evidence/develop.json.gz) · [Oracle and decision audit](verify.py)

## Quality and complete tariff

All seven methods had access to the same eligible inputs, purchase capability and resource caps. Fixed BM25 could decline all fit work. Each corpus supplied eight fit and eight approval queries on 384 development documents and 16 held-out queries on 512 new documents. Prior 015A/015B normalized texts were excluded across roles and corpora. The final collection is an eligible, positive-bearing public subsample. The table uses corpus-macro averages. CPU/wall are seconds from one shared-cache Linux run.

| Method | nDCG@10 | Recall@10 | Recall@100 | Ticks | CPU s | Wall s |
|---|---:|---:|---:|---:|---:|---:|
| Governed | 0.6637 | 0.7331 | 0.8082 | 192,662,079 | 11.90 | 11.91 |
| No-buy | 0.6637 | 0.7331 | 0.8082 | 191,404,434 | 11.00 | 11.01 |
| Always-buy | 0.6637 | 0.7331 | 0.8082 | 192,817,017 | 11.62 | 11.64 |
| nDCG-only | 0.6637 | 0.7331 | 0.8082 | 192,662,079 | 11.47 | 11.48 |
| Matched direct | 0.6756 | 0.7331 | 0.8082 | 202,278,259 | 13.64 | 13.66 |
| Direct without purchases | 0.6756 | 0.7331 | 0.8082 | 201,020,614 | 13.40 | 13.42 |
| Fixed BM25 | **0.6756** | 0.7331 | 0.8082 | **179,590,109** | 8.08 | 8.09 |

All methods missed a recorded positive in the first ten on 10/48 queries. The controller saved 9,616,180 ticks against equally informed direct selection and lost nDCG. The common charge was 161,175,526 ticks per arm. Bills include stewardship, software, scored queries, grade deliveries, simulated and independently checked decisions, fallback and candidate indexes, verification, storage and retirement. The controller paid for 160 development ranker-query evaluations including audit, 40 development grade deliveries, 48 final retrieval queries and 127 final grade deliveries. The tariffs are reproducible proxies; the planning exchange rate is excluded from realized savings. Governance/control fixtures, research reporting, actual human annotation labor and historical CI are outside operational invoices. The resource sample sums worker and shared stewardship phases, excluding interpreter startup. Peak worker RSS was 141,608 KiB for each alternative and includes inherited process memory. No GPU work, experimental model calls or paid inference. [Cost records](evidence/invoices.json) · [Timing sample](sampled-resources.json)

## How much of the ranking was actually judged?

For the governed arm, **43 of 480 top-ten query/document positions** had an assessment. The remaining **437 were unjudged**. Conventional recorded-qrel nDCG and recall give unjudged hits no recorded gain. A missing label supplies no negative observation or obstruction certificate.

Each record reports coverage and the possible Recall@10/100 if unknown grades can vary freely. The minimum puts all unknown positives outside the cutoff; the maximum puts them all inside. Both can be attained. For graded nDCG, the checker divides the least possible top-ten gain by the greatest possible ideal gain for the lower bound, and conversely for the upper bound, capped at one. Those bounds can be conservative because numerator and denominator depend on the same labels. Grade range is 0–2. The governed arm's mean true Recall@100 could range from **0.0032 to 0.9887** on this finite collection under these assumptions. Mean nDCG@10 is enclosed by **0.0550 to 1.0000**. A control enumerated all 81 completions of four unknown grades and checked the recall extrema and nDCG enclosure.

For sampling sensitivity, the governed arm beat BM25 on observed nDCG for one query, tied on 44 and lost on three. Removing one query at a time while keeping corpus weights fixed gave a mean delta ranging from −0.0209 to −0.0015. These descriptive ranges answer a different question from uncertainty about missing judgments. They give no assurance about independently held-out families. Independent-family CEI remains **NOT_RUN**. [Per-query uncertainty](evidence/score.json.gz) · [Paired results](evidence/results.json)

## Replay

From the repository root on Linux with Python 3.12:

```sh
bash experiments/distinction_015c/check.sh
```

The command checks hashes for all 2,051 pre-existing tracked files and this milestone, repeats the primary experiment, compares deterministic evidence byte for byte, then rechecks the separate historical case and independently audits 336 final per-query uncertainty records and all seven invoices. Use `--cache /path/to/verified-zips` for offline replay, and optionally `--work /path/to/empty-directory` to retain packets and invoices. The first uncached run fetches the three original SHA-pinned BEIR archives. The 015A retrieval CLI accepts the frozen expressions. Historical grade “purchases” are a budgeted simulation. All custody is local to one administrator. [Protocol commit](https://github.com/Bropdrop/VCE/commit/b5806ff277bb462625582836d9de7db832ab1521) · [Source and release freeze](https://github.com/Bropdrop/VCE/commit/a63da9840694ac126bd780f422afb64bc7524374) · [Release chain](evidence/release-chain.json) · [Retrieval CLI](../distinction_015a/REPRODUCTION.md)
