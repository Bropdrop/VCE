"""Read-back audit of decisions, arithmetic, observed quality and complete tariffs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean


def require(test, name):
    if not test:
        raise ValueError(name)


def canonical(record):
    return json.dumps(record,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def load(folder, name):
    data=(folder/name).read_bytes()
    return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)


def reconcile(folder):
    quotes=load(folder,"quotes.json")
    fits,ranks,scores=[load(folder,name+".json.gz") for name in ("fit","rank","score")]
    stages=load(folder,"invoices.json")
    result=load(folder,"results.json")
    manifest=load(folder,"allocation.json.gz")
    seals=load(folder,"rank-seals.json")
    freeze=load(folder.parent,"freeze.json")
    require(sha256(canonical(fits)).hexdigest()==freeze["decision_pin"] and
            sha256(canonical(manifest)).hexdigest()==freeze["issuer"],"frozen calibration")
    keys=lambda phase: set().union(*(set(m[phase]["normalized"]) for m in manifest.values()))
    require(not (keys("fit") & keys("evaluation")), "query leakage")
    out={}
    requested={"fixed","always","fees","direct","certified"}
    for v, group in fits.items():
        require(set(group)==requested, "arms")
        stats={}
        for arm, domains in group.items():
            inv=stages["arms"][v][arm]
            total=stages["shared"]["ticks"]+sum(inv["source"].values())
            for phase,phase_bill in inv["stages"].items():
                cost=0
                for b in [phase_bill["meta"],*phase_bill["corpora"].values()]:
                    units=b["units"]
                    require(all(type(x) is int and x>=0 for x in units.values()),"work units")
                    ticks=sum(units.values())+2047*units.get("retrieval_queries",0)+32767*units.get("grades_delivered",0)
                    require(ticks==b["ticks"],"incorrect price")
                    cost+=ticks
                require(cost==inv["stage_ticks"][phase],"phase cost")
                total+=cost
            require(total==inv["total"]==result[v]["arms"][arm]["total"],"standalone total")
            nd,rr,op,supp=[],[],0,0
            for ds,r in domains.items():
                q=quotes[ds]
                fee=32768*q["grades"]
                l=fee+q["bytes"]+q["queries"]*4096
                enter=arm!="fixed" and q["queries"]>0 and (arm=="always" or int(v)>(fee if arm=="fees" else l))
                require(r["opened"] is bool(enter),"admission")
                op+=enter
                bill=inv["stages"]["fit"]["corpora"][ds]
                require(bill["units"].get("fit_read_bytes",0)==int(enter)*q["bytes"] and
                        bill["units"].get("grades_delivered",0)==int(enter)*q["grades"],"calibration access")
                if enter:
                    require(l<=bill["ticks"],"lower bound")
                if r["certificate"] is not None:
                    c=r["certificate"]
                    require(c==dict(corpus=ds,packet=q["packet_sha256"],terms=[q["bytes"],fee,4096*q["queries"]],
                                    value=int(v),minimum=l,headroom=int(v)-l,enter=bool(enter)),"certificate")
                ranked=ranks[v][arm][ds]
                require(sha256(canonical(ranked)+b"\n").hexdigest()==seals["pins"][v][arm][ds],"rank commitment")
                require(ranked["baseline"]==ranks["4000000"]["fixed"][ds]["baseline"],"unequal baseline")
                supplement="supplement" in ranked
                require(supplement==(r["chosen"]==[["tfidf",1]]),"wrong supplement")
                supp+=supplement
                panel=scores[v][arm][ds]["supplement" if supplement else "baseline"]
                require(set(panel)==set(manifest[ds]["evaluation"]["queries"]),"panel coverage")
                if panel:
                    nd.append(mean(x["observed"]["ndcg10"] for x in panel.values()))
                    rr.append(mean(x["observed"]["recall100"] for x in panel.values()))
            row=result[v]["arms"][arm]
            require(mean(nd)==row["macro"]["ndcg10"] and mean(rr)==row["macro"]["recall100"],"macro quality")
            stats[arm]=dict(openings=op,supplements=supp,ticks=total,ndcg10=mean(nd),recall100=mean(rr))
        ours=stats["certified"]
        def passes(b):
            deltas=[b["ticks"]-ours["ticks"],ours["ndcg10"]-b["ndcg10"],ours["recall100"]-b["recall100"]]
            return min(deltas)>=0 and max(deltas)>0
        win=all(passes(stats[a]) for a in ("fixed","direct"))
        require(win==result[v]["passes"],"joint gate")
        out[v]=dict(arms=stats,passes=win,
                    proof_premium_vs_direct=ours["ticks"]-stats["direct"]["ticks"],
                    saving_vs_always=stats["always"]["ticks"]-ours["ticks"])
    return dict(milestone="DISTINCTION-015F",starting_main="cb08dad979897ca3e15a06e2c4a28ffde76cb32c",
                protocol="2579b2cb1c9cf48ddeb3bb88874d974e8073633e",
                prespecified_dedicated_control="d589c03ddceecb9266ef6eb34c5296ac3d7b04c3",
                frozen_fit="b47b8364171b296f96f631180239159a16df839c",primary_contract=4000000,
                passes_primary=out["4000000"]["passes"],tiers=out,fit_queries=sum(len(m["fit"]["queries"]) for m in manifest.values()),
                held_out_queries=sum(len(m["evaluation"]["queries"]) for m in manifest.values()),
                reused_documents_per_corpus=512,external_family="NOT_RUN",new_assessor_orders=0,
                experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    print(json.dumps(reconcile(Path(__file__).resolve().parents[1]/"evidence"),sort_keys=True,indent=2))
