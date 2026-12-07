# DISTINCTION-015D · Which missing judgments could reverse the ranking decision?

**One unjudged ArguAna document can reverse the recorded quality comparison. No assignment of missing grades can reverse the measured 015C cost comparison.** This retrospective audit used the frozen governed and BM25 rankings, 48 queries, 1,536 documents and 127 existing query/document judgments. It bought zero grades and ran zero retrieval queries. [Frozen protocol](PROTOCOL.md) · [Results and completion certificates](evidence/audit.json)

| Governed minus fixed BM25 | Recorded difference | Lowest compatible | Highest compatible |
|---|---:|---:|---:|
| Mean DCG@10 | −0.011861 | −1.260555 | +1.272416 |
| Mean nDCG@10 | −0.011861 | −0.154689 | +0.153338 |
| Mean Recall@100 | 0.000000 | −0.322915 | +0.322915 |

The bounds are sharp for each metric separately under the 015C grade range 0–2. Rankings share the same completion, normalized metrics share the same denominator per query, and each corpus has equal weight. Every one of the 16 ArguAna queries can favor either system on nDCG. The 32 NFCorpus/SciFact comparisons tie for every completion. The governed arm had deployed BM25 on both corpora. An unjudged pair has unknown relevance; zero gain in the recorded score is an evaluation convention. [Derivation and verification algorithms](THEOREM.md)

## One explicit reversal

For ArguAna query `test-politics-oeplhbuwhmi-pro02a`, governed put `training-economy-epechbuwbbe-con01b` first and BM25 put it eleventh. Keep all known grades fixed and set every other missing grade to zero. Assigning this document grade **1** gives a macro nDCG gap of **+0.003887**; grade **2** gives **+0.010924**. The recall gap stays exactly zero in both cases because both systems retrieve the document within 100. These are hypothetical assignments. Learning this one grade while all the other grades remain unknown would not settle the comparison.

Across 24,443 unknown pairs, six of the 48,886 single grade-1/grade-2 changes reverse nDCG while preserving or improving Recall@100. They concern five distinct documents on two queries. All six assignments and their deltas are in `joint_example.qualifying_changes` in the results. Both the original zero-filled completion and an explicit challenger-favoring completion are independently scored. [Single-change census](evidence/audit.json)

## Where judging would matter

The union of the systems' top tens contains 528 query/document pairs, including 485 unjudged. Only **164 unjudged pairs** have different discounts and can change the raw DCG difference. The other 321 have equal discounts. Per pair, resolving a grade removes exactly three times the absolute difference in discount, multiplied by its macro weight. The CSV lists all documents with a top-ten discount difference or a top-100 membership difference, with both original ranks and any recorded grade. Blank grade means unknown. A blank rank means outside the saved top hundred.

| ArguAna query | Unjudged document | Governed rank | BM25 rank | Macro DCG width removed |
|---|---|---:|---:|---:|
| test-politics-oeplhbuwhmi-pro02a | training-economy-epechbuwbbe-con01b | 1 | 11 | 0.06250 |
| test-education-pstrgsehwt-pro02a | test-politics-grcrgshwbr-pro03b | 15 | 2 | 0.03943 |
| test-education-pstrgsehwt-pro02a | training-politics-pggvhbophd-con01a | 2 | 22 | 0.03943 |
| test-philosophy-ippelhbcp-con01a | training-law-phsdpww-con02a | 14 | 2 | 0.03943 |

Separately, 506 unjudged pairs occur only in the governed top hundred and 506 only in BM25's. In this sample none of those 1,012 pairs has a nonzero top-ten discount difference. Documents with equal numerator weights can still affect a shared nDCG ideal or recall denominator. A complete judgment census of the 164 would determine raw DCG but may leave normalized macro comparisons unresolved. [Full priority list](evidence/priority.csv)

## Economics

015C spent 192,662,079 ticks on governed and 179,590,109 on fixed BM25. Reassigning hypothetical grades cannot repay the **13,071,970-tick** premium. BM25 remains the lower-cost choice under the historical joint test. Under a different contract that pays for quality, deployment would also require an explicit exchange rate and evidence about actual grades.

The retrospective audit cost **3,730,862 proxy ticks**: 24,684 source bytes, 1,829,011 generator units and 1,877,167 independent-verifier units. Each process read 361,358 frozen input bytes, decoded 1,232,159 JSON bytes and bound 9,600 ranked positions and 127 historical grade rows. The generator tested 4,648 numerator/denominator endpoints plus the single-grade completions. The verifier checked 57,495 finite-state transitions and 24,443 recall histograms. The invoice charges one tick per specified byte or logical unit, including the 142,357 bytes of results/priority evidence written and independently reread. It is a reproducible work proxy, not a measurement of individual CPU instructions or an invoice for paid services. Research controls, historical-file preservation, self-accounting metadata, interpreter startup and CI are outside that operational tariff.

| Phase | Sample CPU seconds | Sample wall seconds | Peak RSS KiB |
|---|---:|---:|---:|
| Generator | 0.219 | 0.219 | 21,256 |
| Independent verifier | 0.279 | 0.280 | 20,620 |

At the old posted price of 34,816 ticks per answered request, 164 fresh assessments would cost 5,709,824 ticks; all 485 unjudged top-ten-union assessments would cost 16,885,760. Those are price illustrations for resolving the raw difference under full assessor availability. No assessor was contacted. No prospective comparison, live model trial, paid inference or independently held-out family evaluation took place. [Deterministic invoice](evidence/invoice.json) · [Single-run measurements](sampled-resources.json)

## Verify offline

```sh
bash experiments/distinction_015d/check.sh
```

The replay needs only Python 3.12 and the checkout. It authenticates the 015C inputs, checks 2,085 pre-existing tracked files, regenerates the result and priority table, and runs a separate numerical verifier. The generator enumerates grade histograms and uses the rearrangement inequality. The verifier uses a capped-count dynamic program with high-precision discounts and an independent rational recall calculation. Both begin at the archived rankings and judgments. Controls include a literal 81-completion census, identical rankings, altered bounds and costs, a known label presented as unknown, omitted query/endpoint evidence and changed input commitments. An initial control run found that aggregating Python counters discarded zero-count fields on a small fixture. The generator now preserves those fields explicitly; the corrected fixture passes. Use `--work /path/to/empty-directory` to retain the regenerated records and timings. [Controls](evidence/controls.json) · [Claim ledger](claim_ledger.json)
