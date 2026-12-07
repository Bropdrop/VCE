"""Coverage and partial identification from explicit judgments on eligible documents."""
from math import log2
from statistics import mean

from experiments.distinction_015a.common import need
from experiments.distinction_015a.metrics import metric
from experiments.distinction_015a.audit import check_metrics


def dcg(grades):
    return sum(((1 << grade) - 1) / log2(i + 2) for i, grade in enumerate(grades))


def describe(order, n, labels, bill):
    prefix = order[:100]
    need(len(prefix) == min(n, 100) and len(prefix) == len(set(prefix)), "incomplete ranking prefix")
    need(all(type(g) is int and 0 <= g <= 2 for g in labels.values()), "grade outside declared range")
    positives = sum(g > 0 for g in labels.values())
    unknown = n - len(labels)
    need(positives > 0 and unknown >= 0, "invalid judgment scope")
    observed = metric(prefix, labels)
    check_metrics(observed, prefix, labels)
    result = dict(eligible=n, judged=len(labels), known_positives=positives, unjudged=unknown)
    for k in (10, 100):
        top = prefix[:k]
        assessed = [labels[d] for d in top if d in labels]
        hits = sum(g > 0 for g in assessed)
        inside = len(top) - len(assessed)
        outside = unknown - inside
        need(outside >= 0, "judgment scope outside ranking")
        result[str(k)] = dict(judged=len(assessed), unjudged=inside, known_hits=hits,
                              recall_bounds=[hits / (positives + outside), (hits + inside) / (positives + inside)])
    ideal = sorted(labels.values(), reverse=True)[:10]
    max_ideal = sorted([2] * min(unknown, 10) + ideal, reverse=True)[:10]
    result["ndcg10_bounds"] = [dcg([labels.get(d, 0) for d in prefix[:10]]) / dcg(max_ideal),
                               min(1.0, dcg([labels.get(d, 2) for d in prefix[:10]]) / dcg(ideal))]
    bill["metric_bound_and_checker_positions"] += 5 * len(prefix) + 5 * len(prefix[:10])
    bill["metric_bound_and_checker_judgments"] += 7 * len(labels)
    return dict(observed=observed, coverage=result)


def summary(rows):
    cov = [row["coverage"] for row in rows]
    def bounds(values):
        return [mean(pair[i] for pair in values) for i in (0, 1)]
    return dict(judged_top10=sum(r["10"]["judged"] for r in cov),
                unjudged_top10=sum(r["10"]["unjudged"] for r in cov),
                mean_recall100_bounds=bounds([r["100"]["recall_bounds"] for r in cov]),
                mean_ndcg10_bounds=bounds([r["ndcg10_bounds"] for r in cov]))


def paired(left, right):
    results = {}
    for key in ("ndcg10", "recall100"):
        groups = {ds: [r["observed"][key] - right[ds][q]["observed"][key] for q, r in rows.items()]
                  for ds, rows in left.items() if rows}
        flat = [x for values in groups.values() for x in values]
        overall = mean(mean(v) for v in groups.values())
        deletions = [overall + (mean(v[:i] + v[i+1:]) - mean(v)) / len(groups)
                     for v in groups.values() if len(v) > 1 for i in range(len(v))]
        results[key] = dict(mean_delta=overall, wins=sum(x > 0 for x in flat), ties=flat.count(0),
                            losses=sum(x < 0 for x in flat),
                            leave_one_query_out=[min(deletions), max(deletions)] if deletions else None)
    return results
