# DISTINCTION-015E · When is a relevance judgment worth buying?

**Fixed BM25 won the full-cost comparison.** The two-ranker investigator declined every offer and reproduced BM25's full ranking hashes on all 24 held-out queries. Deciding to abstain still cost **50,819,657 ticks more** than deploying BM25 directly. A wider direct selector found two judgments worth buying under the planning prior. Both returned grade 1, and neither changed its selected ranker. [Ledger](claim_ledger.json) · [Results](evidence/results.json)

## What 015D could settle without a purchase

The historical governed deployment cost 13,071,970 ticks more than BM25. At the frozen exchange rate of four million ticks per unit of mean nDCG@10, the sharp 015D upper bound of 0.1533383144 permits **at most 613,356 ticks** of additional quality credit, rounded outward. Even learning all 24,443 missing grades would leave a deficit of at least **12,458,614 ticks**. All 164 top-ten pairs with a nonzero unjudged discount contrast therefore have zero deployment decision value under this contract. Which system has higher true nDCG is still unresolved.

The rate would need to reach about 85.25 million ticks per full nDCG unit even for the most favorable completion to cover the historical premium. The cheaper argument that nDCG spans at most one unit already rules out a switch at four million. Consuming the published audit cost 157,291 proxy ticks here, or 3,888,153 including its original issuance. The detailed proof bought a tighter bound but did not change the decision. No fresh judgment exists in that audit for any of its hypothetical completions. [Historical calculation and comparison with the original direct selectors](evidence/historical.json)

## A separate test with answers the broker could deliver

The experiment allocated 24 calibration and 24 disjoint evaluation queries across three public corpora, excluding normalized document and query texts used by 015A–C. Calibration used 661 documents and 55 scoped grades. Evaluation used 647 documents and 43 scoped grades. NFCorpus had 149 eligible calibration documents and 135 evaluation documents against a cap of 256. No cohort was replaced. Four existing assessor grades per calibration corpus were withheld by a value-blind hash rule. Each arm could purchase at most one per corpus. Every delivered response came from the pinned BEIR archive.

The deployment contract was [committed before allocation](https://github.com/Bropdrop/VCE/commit/125cc6a684a3e4a937bff7aef725bbfd95c0d101). All six arms' definitions, inputs, source hashes and fit transcripts were [committed before evaluation](https://github.com/Bropdrop/VCE/commit/5138b416bce56981ba05ca1b0d052c039bdeaf9f). All rankings were sealed before evaluation grades were passed to the scorer. The historical calculation values normalized DCG. The new deployment contract values *recorded raw* DCG@10 at the same numeric exchange rate and requires a 0.01 improvement to switch from BM25. These are separate contracts. [Protocol](PROTOCOL.md)

| Calibration corpus | Best one-grade value, BM25/TF-IDF | Best value, 42 rankers | Wide-selector action |
|---|---:|---:|---|
| ArguAna | 0 | 92,713⅓ ticks | Bought; retained its pre-purchase composite |
| NFCorpus | 0 | 0 | Declined; deployed BM25 |
| SciFact | 0 | 48,178⅓ ticks | Bought; retained its pre-purchase BM25 |

The posted price was **34,816 ticks**. On ArguAna the wide selector would switch to BM25 on grade 2. On SciFact it would switch to a compact/BM25/title composite on grade 0. Grade 1 left each action unchanged. Thus the expected surpluses were 57,897⅓ and 13,362⅓ ticks under the specified prior, while the realized improvement attributable to the disclosures was zero. Those two purchases consumed 69,632 ticks in request and grade fees alone. The eager arm spent 104,448 on three zero-value offers. The transcript lists every offer, its exact break-even price and the action under each grade. Equality with the price means abstention. [Fit records](evidence/fit.json.gz)

## Complete held-out comparison

| Arm | Additional grades bought | nDCG@10 | Recall@100 | Standalone ticks |
|---|---:|---:|---:|---:|
| Fixed BM25 | 0 | 0.629059 | 0.975379 | 49,044,886 |
| Two-ranker contrast selector | 0 | 0.629059 | 0.975379 | 99,864,543 |
| Two-ranker no-buy | 0 | 0.629059 | 0.975379 | 99,859,865 |
| Two-ranker eager | 3 | 0.629059 | 0.975379 | 99,970,323 |
| Matched direct enumeration | 0 | 0.629059 | 0.975379 | 99,868,815 |
| Wide direct enumeration | 2 | 0.509960 | 0.975379 | 126,670,185 |

The matched direct and contrast selectors produced identical fit transcripts independently. The contrast formula saved 4,272 billed computation ticks relative to literal enumeration. Any direct implementation can use the same formula. Omitting offer valuation entirely saved another 4,678 ticks on these panels. The wide selector's quality loss arose from its pre-purchase ArguAna choice; the answer did not cause that loss. Across the 240 held-out BM25 top-ten slots, only 20 were judged. Recorded gains, coverage and uncertainty bounds are available per query. [Per-query scores and coverage](evidence/score.json.gz) · [Sealed rankings](evidence/rank.json.gz)

The contrast arm paid 84,850,390 ticks for calibration and evaluation stewardship, 67,271 for shipped source, 8,384,988 for fit and independent verification, 4,917,207 for index installation, checked ranking and retirement, and 1,644,687 for scoring and evidence. Its fresh total is 99,864,543; carrying the entire historical certificate and consumption bill alongside it gives 103,752,696. Fixed BM25 can skip calibration stewardship. Each alternative pays the applicable common work in full. Metrology includes historical grade delivery, requests, cache-backed archive reads, text partitioning, consumed bytes, feature and score checks, rank queries, hypothetical branches, receipt checking, baseline/candidate deployment and evaluation. Execution time, corpus preparation and process RSS are reported separately. Operations and canonical bytes are tariff proxies. They do not measure individual CPU instructions. CI, research packaging and controls, Python startup, human engineering and the original human annotation effort are outside this standalone tariff. [Itemized invoices](evidence/invoices.json) · [Sampled timings](sampled-resources.json)

In one Linux run, including the applicable shared phases, fixed BM25 used 2.787 CPU seconds; contrast 5.197; matched direct 5.174; wide direct 9.107. High-water measurements reached 127,708 KiB, including shared stewardship and inherited process memory. This sample gives no wall-clock advantage to contrast over matched direct.

## Why the purchase calculation works

For a query-document pair let its coefficient be the rounded reciprocal logarithmic discount at ranks 1–10 and zero elsewhere. The difference of two such coefficients is the 015D paired raw-DCG contrast. Recorded DCG adds coefficient times gain over the panel. Known grades contribute directly. Each hidden grade has stipulated independent probability one third for each gain in {0,1,3}; its mean gain is 4/3. Conditioning on one answer replaces only that term. The chooser evaluates the stopping payoff and every post-answer payoff using integers, including the 40,000-tick switching hurdle for a challenger. The hurdle expresses the deployment preference; only incurred work is billed in the invoice.

If U is that payoff and A the menu, gross one-query value equals the mean over three possible replies of max over A of conditional expected U, minus max over A of initial expected U. A purchase is worthwhile under this one-query model precisely when this difference exceeds price. A grade that leaves an initial maximizing action optimal for every response has zero such value. With at most four offers, exhaustive direct selection averages over at most 81 complete grade assignments. The formula and enumeration give the same result by linearity of expectation. This is a one-request decision under the declared prior and price; the independently measured planning cost determines whether running the policy pays off overall. Unoffered, unjudged documents have unknown relevance. The posterior is a planning assumption, not an estimated frequency of assessor grades.

An independent row-oriented ranker reconstructs fit orders from raw text and a separate checker reconstructs the full finite payoff table before certifying a choice. Eleven adverse controls reject false receipts, out-of-scope and duplicate requests, prematurely disclosed grades, incorrect fit rankings, valuations, deployments and held-out metrics. A disclosed positive fixture gives a genuine decision change and a break-even fee of 1,516,280/3 ticks. Public corpus results and fixture outcomes are counted separately. The broker, selector and verifier share one administrator. The deterministic selector uses the order capability and its own receipts; the Python object boundary is not a security sandbox. The archive contains incomplete public assessments. Human prospective assessment, calibrated real-world demand, semantic generalization and independent-family CEI evaluation remain untested. [Controls](evidence/controls.json)

## Reproduce

Run from the repository root with Python 3.12 on Linux. First use can acquire the three SHA-pinned public archives:

```sh
bash experiments/distinction_015e/check.sh --acquire
```

For offline replay with an existing cache:

```sh
VCE_015_CACHE=/path/to/verified-zips bash experiments/distinction_015e/check.sh
```

The command verifies all 2,139 pre-existing tracked files, reruns the 015D audit, independently certifies every fit decision, checks the frozen submissions before evaluation, regenerates the rankings, scores and invoices byte for byte, and reconciles the ledger. Supply `--work /path/to/empty-directory` to keep fresh artifacts and timing samples.
