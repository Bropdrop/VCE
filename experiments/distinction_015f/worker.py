"""One value/arm per process. Baseline service is executed identically on every contract."""
import argparse
from pathlib import Path
import sys
import time
import resource

from .wire import ARMS, BM25, CORPORA, HERE, TFIDF, VALUES, Bill, hashof, need, pack, read, write


def admission(arm, value, ds, folder, pin, bill):
    rec = dict(chosen=BM25, opened=False, certificate=None)
    if arm == "fixed":
        return rec
    from .gate import decide
    quote = bill.load(folder/"quote.json","quote_read_bytes",pin)
    enter, rec["certificate"] = decide(arm,value,quote,ds,bill)
    if enter:
        from .fit import select
        packet = bill.load(folder/"fit.json","fit_read_bytes",quote["packet_sha256"])
        rec.update(select(ds,packet,quote,bill))
    rec.update(opened=enter, quote=pin)
    return rec


def ranked(ds, name, docs, queries, folder, bill):
    from experiments.distinction_015b.scoring import installed, serve
    expr = BM25 if name=="baseline" else TFIDF
    scope = "015F/"+ds+"/"+name
    obj, seal = installed(docs,expr,scope,bill)
    path = folder/(ds+"-"+name+".index")
    write(path,obj)
    pin = hashof(seal)
    runs = serve(docs,expr,scope,read(path),seal,pin,queries,bill)
    path.unlink()
    bill["seal_bytes"] += len(pack(seal))
    return dict(expr=expr,pin=pin,runs=runs)


def score(rank, labels, bill):
    from experiments.distinction_015c.uncertainty import describe,dcg
    from experiments.distinction_015e.verify import score_check
    need(labels.keys()==rank["runs"].keys(),"score panel")
    scored = {}
    for q,grades in labels.items():
        r=rank["runs"][q]
        ids=[d for d,_ in r["top100"]]
        row=describe(ids,r["count"],grades,bill)
        row["observed"]["dcg10"]=dcg([grades.get(d,0) for d in ids[:10]])
        score_check(ids,grades,row["observed"])
        bill["independent_score_visits"] += len(ids)+len(grades)
        scored[q]=row
    return scored


def run(root,arm,value,phase,permit_hash):
    start=time.process_time_ns(),time.monotonic_ns()
    out=root/str(value)/arm
    meta=Bill()
    # The fixed path has no quote, calibration-permit read or selector import.
    permit={} if arm=="fixed" and phase=="fit" else meta.load(out/(phase+"-permit.json"),"permit_read_bytes",permit_hash)
    records,invoices={},{}
    if permit:
        meta["permit_issuance_bytes"] = meta["permit_read_bytes"]
        need((permit["arm"],permit["value"],permit["phase"])==(arm,value,phase),"permit scope")
    for ds in CORPORA:
        bill=Bill()
        source=root/"steward"/ds
        if phase=="fit":
            rec=admission(arm,value,ds,source,permit.get("quotes",{}).get(ds),bill)
        elif phase=="rank":
            def part(k):
                return bill.load(source/(k+".json"),"eval_input_bytes",permit["parts"][ds][k])
            docs,queries=part("docs"),part("queries")
            rec={"baseline":ranked(ds,"baseline",docs,queries,out,bill)}
            if permit["chosen"][ds]!=BM25:
                rec["supplement"]=ranked(ds,"supplement",docs,queries,out,bill)
        else:
            ranks=bill.load(out/(ds+"-rank.json"),"rank_evidence_read_bytes",permit["pins"][ds])
            labels=bill.load(source/"labels.json","eval_input_bytes",permit["parts"][ds]["labels"])
            bill["grades_delivered"]+=sum(map(len,labels.values()))
            rec={name:score(rank,labels,bill) for name,rank in ranks.items()}
        path=out/(ds+"-"+phase+".json")
        write(path,rec)
        bill["evidence_written_bytes"]+=path.stat().st_size
        invoices[ds]=bill.receipt()
        records[ds]=rec
    write(out/(phase+"-invoice.json"),dict(meta=meta.receipt(),corpora=invoices))
    write(out/(phase+"-meter.json"),dict(cpu_ns=time.process_time_ns()-start[0],wall_ns=time.monotonic_ns()-start[1],
          peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    if phase=="fit":
        loaded="experiments.distinction_015f.fit" in sys.modules
        need(loaded==any(r["opened"] for r in records.values()),"cold-path selector import")
        write(out/"loader.json",dict(optional_fit_loaded=loaded))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("arm",choices=ARMS)
    p.add_argument("value",type=int,choices=VALUES)
    p.add_argument("phase",choices=("fit","rank","score"))
    p.add_argument("permit_sha256")
    a=p.parse_args()
    run(a.root,a.arm,a.value,a.phase,a.permit_sha256)
