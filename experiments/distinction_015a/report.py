"""Developer-scoped outcomes and per-arm lifecycle invoices; no selection functions."""
from math import ceil
from statistics import mean
from .common import CORPORA, read
from .metrics import macro


def summarize(arms,work,common_cost,common_timing,drift_cost):
    outcomes={}
    invoices={}
    profiles={}
    all_runs={}
    for arm in arms:
        base=work/arm
        final=read(base/"reserved/quality.json")
        per={ds:dict(mean=final[ds]["mean"],queries=len(final[ds]["queries"]),
                     zero_top10=sum(r["miss10"] for r in final[ds]["queries"].values()),
                     zero_top100=sum(r["miss100"] for r in final[ds]["queries"].values())) for ds in CORPORA}
        means=[v["mean"] for v in per.values() if v["queries"]]
        result=dict(corpora=per,macro=macro(means),per_query={ds:final[ds]["queries"] for ds in CORPORA})
        phases={}
        meters={}
        for stage,task in (("source","develop"),("update","develop"),("reserved","index"),
                           ("reserved","rank"),("reserved","quality")):
            label=stage+"-"+task
            phases[label]=read(base/stage/(task+"-invoice.json"))
            meters[label]=read(base/stage/(task+"-meter.json"))
        total=common_cost+drift_cost[arm]+sum(v["total"] for v in phases.values())
        invoices[arm]=dict(steward_and_common_source=common_cost,drift_monitor=drift_cost[arm],
                           phases=phases,total=total)
        latencies=sorted(meters["reserved-rank"]["query_wall_ns"])
        profile=dict(cpu_ns=sum(x["process_cpu_ns"] for x in meters.values())+common_timing["cpu_ns"],
                     wall_ns=sum(x["process_wall_ns"] for x in meters.values())+common_timing["wall_ns"],
                     gpu_ns=0,peak_worker_RSS_KiB=max(x["peak_process_rss_KiB"] for x in meters.values()),
                     p50_query_ns=latencies[(len(latencies)-1)//2] if latencies else None,
                     p95_query_ns=latencies[ceil(.95*len(latencies))-1] if latencies else None,phases=meters)
        profiles[arm]=profile
        result["expr"]=read(base/"reserved/installed.json")["expr"]
        outcomes[arm]=result
        all_runs[arm]=read(base/"reserved/rankings.json")
    for arm,result in outcomes.items():
        result["changed_vs_compact"]={}
        for ds in CORPORA:
            a=result["per_query"][ds]
            b=outcomes["compact"]["per_query"][ds]
            delta=[a[q]["ndcg10"]-b[q]["ndcg10"] for q in a]
            result["changed_vs_compact"][ds]=dict(better=sum(x>0 for x in delta),worse=sum(x<0 for x in delta),
                                                  tied=sum(x==0 for x in delta))
    def q(arm):
        return [outcomes[arm]["macro"][k] for k in ("ndcg10","recall10","recall100")]
    pareto=[]
    for arm in arms:
        v=q(arm)+[-invoices[arm]["total"]]
        if not any(all(a>=b for a,b in zip(q(other)+[-invoices[other]["total"]],v))
                   and q(other)+[-invoices[other]["total"]]!=v for other in arms):
            pareto.append(arm)
    certified=any(read(work/"adaptive"/stage/"decision.json").get("certificate_indices") for stage in ("source","update"))
    aq,cq,dq=q("adaptive"),q("compact"),q("direct")
    conclusion=dict(observed_adaptive_extension=certified,scientific_gate=bool(certified and aq[0]>cq[0] and aq[2]>=cq[2]),
                    economic_gate=aq[0]>=dq[0] and aq[2]>=dq[2] and invoices["adaptive"]["total"]<invoices["direct"]["total"],
                    pareto=pareto,independent_family_CEI="NOT_RUN")
    return outcomes,invoices,profiles,all_runs,conclusion
