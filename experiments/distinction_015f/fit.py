"""Optional worker; opened only after admission."""
from experiments.distinction_015b.scoring import Scores
from experiments.distinction_015b_r1.inputs import Bill as AuditBill
from experiments.distinction_015b_r1.reconstruct import Panel

from .wire import BM25, TFIDF, need, pack


def select(ds, p, header, bill):
    qs, labels = p["queries"],p["labels"]
    need(qs.keys()==labels.keys() and len(qs)==header["queries"] and
         sum(map(len,labels.values()))==header["grades"] and bool(qs), "fit census")
    bill["grades_delivered"] += header["grades"]
    scores = Scores(p["docs"],["bm25","tfidf"],ds+"/fit",bill)
    bill["fit_index_build_retire_bytes"] += 2*len(pack(scores.obj))
    results = [scores.evaluate(expr,qs,labels)["quality"] for expr in (BM25,TFIDF)]
    base, alt = results
    switch = alt["ndcg10"]-base["ndcg10"]>=.01-1e-12 and alt["recall100"]>=base["recall100"]-1e-12
    audit_bill = AuditBill()
    checker = Panel(p["docs"],["bm25","tfidf"],audit_bill)
    trace = []
    checked = [checker.evaluate(expr,qs,labels,None,trace)["quality"] for expr in (BM25,TFIDF)]
    need(pack(checked)==pack(results), "independent fit metrics")
    other = checked[1]["ndcg10"]-checked[0]["ndcg10"]>=.01-1e-12 and checked[0]["recall100"]<=checked[1]["recall100"]+1e-12
    need(switch==other,"fit decision")
    bill.update(audit_bill)
    bill["fit_decisions_and_verifications"] += 2
    return dict(chosen=TFIDF if switch else BM25,metrics=results,checks=trace)
