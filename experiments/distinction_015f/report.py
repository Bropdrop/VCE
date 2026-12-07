"""Reconcile executable tariffs, access counters, ranking hashes and deployment decisions."""
from statistics import mean
from .wire import ARMS,BM25,CORPORA,HERE,VALUES,hashof,need,read,write


def shipped(arm, opened):
    # Shared source charged once per standalone three-corpus alternative.
    a,b,c,e,r1=(HERE.parent/("distinction_"+v) for v in ("015a","015b","015c","015e","015b_r1"))
    files=[HERE/p for p in ("study.py","wire.py","data.py","worker.py")]
    files += [a/p for p in ("common.py","contract.json","reference.py","engine.py","audit.py","metrics.py",
                             "retrieval.py","steward.py","feedback.py")]
    files += [b/"steward.py",b/"scoring.py",c/"uncertainty.py",e/"verify.py",e/"contract.py"]
    if arm!="fixed":
        files.append(HERE/"gate.py")
    if arm=="certified":
        files.append(HERE/"certificate.py")
    optional=[HERE/"fit.py",r1/"inputs.py",r1/"reconstruct.py"] if opened else []
    return dict(resident_bytes=sum(p.stat().st_size for p in files),loaded_selector_bytes=sum(p.stat().st_size for p in optional))


def price(receipt):
    units=receipt["units"]
    tariff={"grades_delivered":32768,"retrieval_queries":2048,"assessor_requests":2048}
    total=sum(n*tariff.get(k,1) for k,n in units.items())
    need(all(type(n) is int and n>=0 for n in units.values()) and total==receipt["ticks"],"tariff mismatch")
    return total


def publish(root,manifest,decisions,ranks,scores):
    invoices,results,meters={},{},{}
    shared=read(root/"shared-invoice.json")
    dedicated=read(root/"dedicated/shared-invoice.json")
    quotes=read(root/"records/quotes.json")
    for value in VALUES:
        v=str(value)
        rows,fees,times={},{},{}
        for a in ARMS:
            out=root/v/a
            stages={p:read(out/(p+"-invoice.json")) for p in ("fit","rank","score")}
            costs={p:price(b["meta"])+sum(map(price,b["corpora"].values())) for p,b in stages.items()}
            domains={}
            opened=0
            for ds in CORPORA:
                q=quotes[ds]
                info=decisions[v][a][ds]
                fit=stages["fit"]["corpora"][ds]
                u=fit["units"]
                lower=q["bytes"]+32768*q["grades"]+2*q["queries"]*2048
                threshold={"fixed":value,"always":-1,"fees":32768*q["grades"],"direct":lower,"certified":lower}[a]
                predicted=bool(q["queries"]) and threshold<value
                need(info["opened"]==predicted and bool(u.get("quote_read_bytes",0))==(a!="fixed"),"incorrect admission")
                need(u.get("fit_read_bytes",0)==(q["bytes"] if predicted else 0) and
                     u.get("grades_delivered",0)==(q["grades"] if predicted else 0) and
                     u.get("retrieval_queries",0)==(4*q["queries"] if predicted else 0),"unauthorized work")
                if predicted:
                    need(price(fit)>=lower, "attested floor exceeded observed cost")
                    opened+=1
                active="baseline" if info["chosen"]==BM25 else "supplement"
                rr=ranks[v][a][ds]
                need(rr["baseline"]==ranks[v]["fixed"][ds]["baseline"] and rr[active]["expr"]==info["chosen"],
                     "baseline or deployment binding")
                ss=scores[v][a][ds]
                need(ss["baseline"]==scores[v]["fixed"][ds]["baseline"] and
                     set(ss[active])==set(manifest[ds]["evaluation"]["queries"]), "held-out quality scope")
                samples=list(ss[active].values())
                quality={k:mean(r["observed"][k] for r in samples) for k in samples[0]["observed"]} if samples else {}
                domains[ds]=dict(opened=predicted,lower_bound=lower,fit_ticks=price(fit),
                                 evaluated_queries=len(samples),quality=quality,choice=info["chosen"],
                                 judged_in_top10=sum(r["coverage"]["10"]["judged"] for r in samples))
            loaded=read(out/"loader.json")["optional_fit_loaded"]
            need(loaded==bool(opened),"denied-only loader state")
            code=shipped(a,loaded)
            total=sum(costs.values())+price(shared)+sum(code.values())
            fees[a]=dict(stages=stages,stage_ticks=costs,source=code,total=total)
            times[a]={p:read(out/(p+"-meter.json")) for p in stages}
            measured=[r["quality"] for r in domains.values() if r["quality"]]
            need(measured,"no evaluable query")
            macro={k:mean(r[k] for r in measured) for k in measured[0]}
            rows[a]=dict(total=total,opened=opened,supplements=sum(r["choice"]!=BM25 for r in domains.values()),
                         domains=domains,macro=macro)
        floor_only=rows["fixed"]["total"]-price(shared)+price(dedicated)
        for a,r in rows.items():
            delta=r["total"]-rows["fixed"]["total"]
            gain=sum(d["quality"]["ndcg10"]-rows["fixed"]["domains"][ds]["quality"]["ndcg10"]
                     for ds,d in r["domains"].items() if d["quality"])
            r.update(extra_vs_fixed=delta,observed_quality_credit_ticks=value*gain,
                     net_vs_fixed_ticks=value*gain-delta)
        for ds in CORPORA:
            need(decisions[v]["direct"][ds]["chosen"]==decisions[v]["certified"][ds]["chosen"]
                 and rows["direct"]["domains"][ds]==dict(rows["certified"]["domains"][ds],
                 fit_ticks=rows["direct"]["domains"][ds]["fit_ticks"]), "direct/certificate disagreement")
        ours=rows["certified"]
        def dominates(alt):
            deltas=[alt["total"]-ours["total"]]+[ours["macro"][k]-alt["macro"][k] for k in ("ndcg10","recall100")]
            return min(deltas)>=0 and max(deltas)>0
        results[v]=dict(arms=rows,dedicated_fixed_recomposed=floor_only,
                        passes=all(dominates(rows[a]) for a in ("fixed","direct")))
        invoices[v]=fees
        meters[v]=times
    write(root/"records/results.json",results)
    write(root/"records/invoices.json",dict(shared=shared,dedicated=dedicated,arms=invoices))
    write(root/"timing.json",dict(shared=read(root/"shared-meter.json"),dedicated=read(root/"dedicated/shared-meter.json"),arms=meters))
    print({v:(r["arms"]["certified"]["opened"],r["arms"]["certified"]["net_vs_fixed_ticks"],r["passes"]) for v,r in results.items()})
