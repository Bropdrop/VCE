# Why one paid trace can certify other integer prices

Fix a supported horizon, eligible checkpoint and valid full-prefix shape. In the published contingent forecast, the compatible completion times and the next checkpoint depend only on that public state. Wait has price slope zero. Buy has slope $256 k n_t$, where $n_t$ is the number of compatible completion times and $k$ is 105 at checkpoint zero and 67 after a six-group prefix. Scores are in the model's exact 1/35-unit scale. At the last checkpoint harvest has slope zero. At an earlier checkpoint harvest equals the price-independent cost of the block plus its continuation's minimum score.

Start at the last checkpoint actually visited at price $p$. Its alternatives are affine in price. If action $w$ wins there, it continues to win against rival $a$ at integer price $q$ exactly when

```text
score_a(p) - score_w(p) + (slope_a - slope_w) * (q - p) >= penalty
```

The penalty is one if the rival precedes the winner in the published tie order, otherwise zero. This integer inequality gives an inclusive upper or lower bound, or no further restriction when the slopes agree. Intersect with [16,112] and repeat for every rival. Within this interval the selected value remains affine with its selected slope. At the preceding checkpoint, use that slope for the harvest continuation. Induction back to the observed root proves the result on the intersection of all constraints. The constructor produces the maximal interval containing the anchor on which this *whole choice sequence* is unchanged. The root action alone can be constant on a wider range.

The installer derives the complete sequence of ordered minima independently at each endpoint, directly pricing the possible completion times. At the leaf the score differences are affine, so an inequality satisfied at both endpoints remains satisfied between them. Its tie priority also remains satisfied. Inductively the continuation has the same affine value throughout, allowing the same endpoint argument one level up. Comparing only the root winners at two sample prices would omit this induction. Comparing the entire continuation sequences certifies the five-byte dispatch record. No learned procedure may authorize its own installation or a target release.

The post-deployment verifier uses a third check: the archived rational scenario evaluator operated at every integer price. It reconstructs boundaries from adjacent equal complete paths, checks every submitted trace, and checks every covered price at installation. The adversarial census compares the **actual compiled image** at all 679 possible full-prefix anchors. These are finite checks and a written proof within one fixed forecast model. Model changes require a fresh process and empty library. None of these arguments proves that a forecast minimizes the realized cost of a hidden fleet.
