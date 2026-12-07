"""Qrel-scoped metrics. Absent judgments never enter an obstruction certificate."""
from math import log2
from statistics import mean

KEYS=("ndcg10","recall10","recall100","miss10","miss100")


def metric(order,judged):
    positives=sum(v>0 for v in judged.values())
    if positives==0:
        raise ValueError("query without a scoped recorded positive")
    def dcg(grades):
        return sum((2**max(0,g)-1)/log2(j+2) for j,g in enumerate(grades))
    h10=sum(judged.get(i,0)>0 for i in order[:10])
    h100=sum(judged.get(i,0)>0 for i in order[:100])
    return dict(zip(KEYS,(dcg([judged.get(i,0) for i in order[:10]])/dcg(sorted(judged.values(),reverse=True)[:10]),
                          h10/positives,h100/positives,int(not h10),int(not h100))))


def macro(rows):
    return {k:mean(r[k] for r in rows) for k in KEYS} if rows else {k:0 for k in KEYS}
