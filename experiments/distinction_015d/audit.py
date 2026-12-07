"""Paired bounds by finite grade histograms and rearrangement."""
import csv
from collections import Counter
from math import fsum, log2
from statistics import mean

from .inputs import require

METRICS = ("dcg10", "ndcg10", "recall100")
DISCOUNT = [1 / log2(r + 1) for r in range(1, 11)]
GAIN = (0, 1, 3)


def ideal(twos, ones):
    two = min(10, twos)
    return 3 * fsum(DISCOUNT[:two]) + fsum(DISCOUNT[two:min(10, two + ones)])


def normalized(known, active, neutral, twos, ones, work):
    """For each histogram optimize its numerator; optimize neutral normalization separately."""
    outputs = []
    for maximize in (False, True):
        ordered = sorted(active, key=lambda d: (-active[d] if maximize else active[d], d))
        prefix = [fsum(active[d] for d in ordered[:j]) for j in range(len(ordered)+1)]
        best = None
        for n2 in range(len(ordered)+1):
            for n1 in range(len(ordered)-n2+1):
                num = known + 2 * prefix[n2] + prefix[n2+n1]
                for tail in ((0, 2) if neutral else (0,)):
                    value = num / ideal(twos+n2+(neutral if tail else 0), ones+n1)
                    work["histogram_endpoint_tests"] += 1
                    if best is None or (value > best[0] if maximize else value < best[0]):
                        best = (value, n2, n1, tail)
        value, n2, n1, tail = best
        outputs.append((value, dict(neutral_grade=tail, active_grades={
            d: (2 if i < n2 else 1) for i, d in enumerate(ordered[:n2+n1])})))
    return [x[0] for x in outputs], [x[1] for x in outputs]


def query(docs, labels, left, right, work):
    ranks = [{d: i for i, d in enumerate(ids, 1)} for ids in (left, right)]
    # Only members of either prefix can affect either numerator.
    union = sorted(ranks[0].keys() | ranks[1].keys())
    contrasts = []
    weights, membership = {}, {}
    union10 = set(left[:10]) | set(right[:10])
    for d in union:
        a, b = [r.get(d) for r in ranks]
        wa, wb = [DISCOUNT[i-1] if i and i <= 10 else 0.0 for i in (a, b)]
        w = wa - wb
        c = int(a is not None) - int(b is not None)
        if w or c:
            contrasts.append(dict(document=d, governed_rank=a, bm25_rank=b, grade=labels.get(d),
                                  discount_delta=w, recall_hit_delta=c))
        if w:
            weights[d] = w
        if c:
            membership[d] = c
    work["prefix_union_rows"] += len(union)
    known = fsum(w * GAIN[labels[d]] for d, w in weights.items() if d in labels)
    active = {d: w for d, w in weights.items() if d not in labels}
    grades = Counter(labels.values())
    positives = grades[1] + grades[2]
    original_ideal = ideal(grades[2], grades[1])
    hits = sum(c for d, c in membership.items() if labels.get(d, 0) > 0)
    unknown = len(docs) - len(labels)
    norm, witnesses = normalized(known, active, unknown-len(active), grades[2], grades[1], work)
    plus, minus = [sum(1 for d, c in membership.items() if d not in labels and c == sign) for sign in (1, -1)]
    neutral = unknown-plus-minus
    recall = [min((hits-minus)/(positives+minus+n) for n in (0, neutral)),
              max((hits+plus)/(positives+plus+n) for n in (0, neutral))]
    observed = dict(zip(METRICS, (known, known/original_ideal, hits/positives)))
    bounds = dict(dcg10=[known+fsum(3*w for w in active.values() if w < 0),
                         known+fsum(3*w for w in active.values() if w > 0)],
                  ndcg10=norm, recall100=recall)
    counts = dict(eligible=len(docs), known=len(labels), unknown=unknown, union10=len(union10),
                  unknown_union10=len(union10-labels.keys()), active_unknown10=len(active),
                  active_known10=len(weights)-len(active), unknown_plus100=plus, unknown_minus100=minus)
    details = dict(observed=observed, bounds=bounds, normalized_witnesses=witnesses, counts=counts)
    return details, contrasts, (weights, membership, grades)


def sparse_search(cases, queries, aux, query_weights, baseline, work):
    """Every single unjudged departure from zero, including denominator-only changes."""
    best = None
    reversals = []
    tested = 0
    for ds, q, docs, labels, _, _ in cases:
        w, rc, grades = aux[ds, q]
        old = queries[ds][q]["observed"]
        positives = grades[1] + grades[2]
        factor = query_weights[ds]
        for doc in docs:
            if doc in labels:
                continue
            for g in (1, 2):
                tested += 1
                num = old["dcg10"] + GAIN[g]*w.get(doc, 0)
                nd = num/ideal(grades[2]+int(g==2), grades[1]+int(g==1))
                rr = (round(old["recall100"]*positives)+rc.get(doc, 0))/(positives+1)
                paired = {m:baseline[m]+factor*(v-old[m]) for m,v in zip(METRICS, (num, nd, rr))}
                if paired["ndcg10"] > 1e-12 and paired["recall100"] >= -1e-12:
                    reversals.append(dict(corpus=ds, query=q, document=doc, grade=g, deltas=paired))
                    if best is None or (paired["ndcg10"], paired["recall100"]) > best[0]:
                        best = ( (paired["ndcg10"], paired["recall100"]), [[ds,q,doc,g]], paired)
    work["single_grade_completions"] += tested
    if best:
        return dict(single_tests=tested, single_reversals=len(reversals), qualifying_changes=reversals, exceptions=best[1], deltas=best[2])
    exceptions, scores = [], Counter()
    for ds, q, _, labels, _, _ in cases:
        w, rc, grades = aux[ds, q]
        favorable = [d for d in w if d not in labels and w[d] > 0 and rc.get(d, 0) >= 0]
        exceptions.extend([ds, q, d, 2] for d in sorted(favorable))
        original = queries[ds][q]["observed"]
        n = len(favorable)
        p = grades[1]+grades[2]
        num = original["dcg10"] + fsum(3*w[d] for d in favorable)
        nd = num/ideal(grades[2]+n, grades[1])
        rr = (round(original["recall100"]*p)+sum(rc.get(d,0) for d in favorable))/(p+n)
        for m,v in zip(METRICS,(num,nd,rr)):
            scores[m] += query_weights[ds]*v
    return dict(single_tests=tested, single_reversals=0, qualifying_changes=[], exceptions=exceptions, deltas=dict(scores))


def run(cases, historic, work):
    queries, aux, rows = {}, {}, []
    sizes = Counter(c[0] for c in cases)
    factors = {ds:1/(len(sizes)*n) for ds,n in sizes.items()}
    for ds,q,docs,labels,left,right in cases:
        detail, contrasts, aux[ds,q] = query(docs,labels,left,right,work)
        queries.setdefault(ds,{})[q] = detail
        for row in contrasts:
            width = 3*abs(row["discount_delta"])*factors[ds] if row["grade"] is None else 0
            rows.append(dict(corpus=ds, query=q, **row, macro_dcg_width_removed=width))
    rows.sort(key=lambda r: (-r["macro_dcg_width_removed"], r["corpus"], r["query"], r["document"]))
    def aggregate(group):
        records = list(group)
        return dict(observed={m:mean(r["observed"][m] for r in records) for m in METRICS},
                    bounds={m:[mean(r["bounds"][m][i] for r in records) for i in (0,1)] for m in METRICS})
    corpora = {ds:aggregate(v.values()) for ds,v in queries.items()}
    result = aggregate(corpora.values())
    for m in ("ndcg10","recall100"):
        require(abs(result["observed"][m] - (historic["governed"]["quality"][m]-historic["bm25"]["quality"][m]))
                < 1e-12, "015C recorded metric mismatch")
    counts = Counter()
    for panel in queries.values():
        for record in panel.values():
            counts.update(record["counts"])
    sparse = sparse_search(cases,queries,aux,factors,result["observed"],work)
    return dict(macro=result, corpora=corpora, counts=dict(counts), queries=queries, joint_example=sparse,
                historic_costs={arm:r["ticks"] for arm,r in historic.items()}), rows


def write_priority(path, rows):
    with path.open("w", encoding="utf8", newline="") as stream:
        fields = ("corpus","query","document","governed_rank","bm25_rank","grade","discount_delta",
                  "recall_hit_delta","macro_dcg_width_removed")
        w = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
