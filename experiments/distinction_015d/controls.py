"""Small independently enumerated completions and deliberate evidence errors."""
import csv
from collections import Counter
from copy import deepcopy
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path
from math import log2

from . import audit, verify
from .inputs import PRIOR, load, require


def run():
    docs = [f"d{i:03}" for i in range(104)]
    left = docs[:100]
    right = left.copy()
    right[0], right[5] = right[5],right[0]
    right[2],right[10] = right[10],right[2]
    right[98] = docs[101]
    unknown = [docs[i] for i in (0,5,98,102)]
    labels = {d:int(i in (1,2,101)) for i,d in enumerate(docs) if d not in unknown}
    def score(order, filled):
        def total(values):
            return sum((2**g-1)/log2(i+2) for i,g in enumerate(values[:10]))
        observed = total([filled.get(i,0) for i in order])
        return dict(dcg10=observed,ndcg10=observed/total(sorted(filled.values(),reverse=True)),
                    recall100=sum(filled.get(i,0)>0 for i in order)/sum(g>0 for g in filled.values()))
    historic = {a:dict(quality=score(r,labels),ticks=i+1)
                for i,(a,r) in enumerate(zip(("governed","bm25"),(left,right)))}
    cases = [("fixture","q",docs,labels,left,right)]
    rep,rows = audit.run(cases,historic,Counter())
    outcomes = []
    for vals in product(range(3),repeat=len(unknown)):
        filled = {**labels,**dict(zip(unknown,vals))}
        a,b = [score(r,filled) for r in (left,right)]
        outcomes.append({m:a[m]-b[m] for m in a})
    for m in outcomes[0]:
        vals = [row[m] for row in outcomes]
        for x,y in zip(rep["macro"]["bounds"][m],(min(vals),max(vals))):
            verify.close(x,y)
    rejected = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"priority.csv"
        audit.write_priority(path,rows)
        table = list(csv.DictReader(path.read_text().splitlines()))
        verify.verify(cases,historic,rep,table,Counter())
        def reject(label, change):
            altered = deepcopy(rep)
            change(altered)
            try:
                verify.verify(cases,historic,altered,table,Counter())
            except ValueError:
                rejected.append(label)
            else:
                raise AssertionError(label)
        reject("incorrect normalized maximum", lambda r:r["macro"]["bounds"]["ndcg10"].__setitem__(1,9.0))
        reject("known label presented as missing", lambda r:r["joint_example"]["exceptions"].append(["fixture","q",docs[1],2]))
        reject("omitted query", lambda r:r["queries"]["fixture"].pop("q"))
        reject("changed historical cost", lambda r:r["historic_costs"].update(bm25=0))
        reject("omitted normalized endpoint", lambda r:r["queries"]["fixture"]["q"]["normalized_witnesses"].clear())
        prior = Path(tmp)/"untrusted-inputs"
        (prior/"evidence").mkdir(parents=True)
        (prior/"EVIDENCE.sha256").write_bytes((PRIOR/"EVIDENCE.sha256").read_bytes())
        (prior/"evidence"/"rank.json.gz").write_bytes(b"altered rank input")
        for name in ("altered frozen input", "untrusted 015C manifest"):
            try:
                load(Counter(), prior)
            except ValueError as exc:
                require(name in str(exc), "wrong input rejection reason")
                rejected.append(name)
            else:
                raise AssertionError(name)
            (prior/"EVIDENCE.sha256").write_bytes(b"replacement manifest")

    same = audit.query(docs,labels,left,left,Counter())[0]
    require(all(v==[0.0,0.0] for v in same["bounds"].values()), "identical rankings fail to cancel")
    return dict(completions=len(outcomes),metrics=["DCG@10","nDCG@10","Recall@100"],
                identical_rankings="all paired intervals zero", rejected=rejected)
