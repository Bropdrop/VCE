"""Paired results. Oracles choose from frozen realized bills only after unsealing."""
from collections import Counter
from .verify import MODES,footprint


def summary(worlds,runs):
    arms={m:dict(primary_ticks=0, inclusive_ticks=0, universal_image_ticks=0, source_labels=0,
                 target_labels=0, undisclosed_checks=0, decisions=Counter(),phases=Counter(),
                 signed_fixed_regret=0, seven_policy_regret=0) for m in MODES}
    rows=[]
    fixed_wins=Counter()
    for i,(w,sessions) in enumerate(zip(worlds,runs,strict=True)):
        costs={}
        decisions={}
        for mode,trace in sessions.items():
            out=arms[mode]
            bill=Counter()
            width=footprint(mode)
            extra=footprint(mode,True)-width
            sensitivity=2*extra
            journal=[]
            for step in trace[:-1]:
                checked=step["release"]
                bill.update(checked["bill"])
                q=step["events"][-1]["request"]
                d=q["decision"]
                if d:
                    out["decisions"][d["action"]]+=1
                    journal.append([q["job"],d["groups"],d["action"],len(step["events"])-1])
                out["source_labels"]+=256*(len(step["events"])-1)
                out["target_labels"]+=len(q["xs"])
                out["undisclosed_checks"]+=256-len(q["xs"])
                live=width+(137 if checked["active"][0]!="52" else 0)+checked["pending"]+len(bytes.fromhex(checked["readout"]))
                sensitivity+=(live+extra+7)//8-(live+7)//8
            cost=sum(bill.values())
            costs[mode]=cost
            decisions[mode]=journal
            out["primary_ticks"]+=cost
            out["universal_image_ticks"]+=cost+sensitivity
            out["inclusive_ticks"]+=cost+sum(trace[-1]["release"]["bill"].values())
            out["phases"].update(bill)
        fixed=min(costs["advance"],costs["bootstrap"])
        best=min(costs.values())
        fixed_modes=[m for m in ("advance","bootstrap") if costs[m]==fixed]
        fixed_wins["+".join(fixed_modes)]+=1
        for m,v in costs.items():
            arms[m]["signed_fixed_regret"]+=v-fixed
            arms[m]["seven_policy_regret"]+=v-best
        sources={int(v,16) for v in w["source"]}
        overlaps=sum(int(v,16) in sources or (((1<<256)-1)^int(v,16)) in sources for v in w["target"][:-1])
        rows.append(dict(fleet=i,h=w["horizon"],price=w["price"],hidden_completion=w["time"],costs=costs,
                         decisions=decisions,fixed_winners=fixed_modes,fixed_min=fixed,seven_min=best,
                         seven_winners=[m for m in MODES if costs[m]==best],source_target_overlaps=overlaps,
                         fixed_regret={m:c-fixed for m,c in costs.items()},
                         seven_regret={m:c-best for m,c in costs.items()}))
    n=sum(r["h"] for r in rows)
    return dict(arms=arms,fleets=rows,fixed_wins=fixed_wins,promised=n,unrestricted=len(rows),
                exhaustive_checks_per_arm=(n+len(rows))*256,
                fixed_oracle=sum(r["fixed_min"] for r in rows),seven_oracle=sum(r["seven_min"] for r in rows),
                overlaps=sum(r["source_target_overlaps"] for r in rows))


def ledger(s):
    fees={m:v["primary_ticks"] for m,v in s["arms"].items()}
    return dict(milestone="DISTINCTION-014C",fleets=len(s["fleets"]),fixed_wins=s["fixed_wins"],
                primary_cost=fees,primary_success=(fees["planner"]<min(fees["bootstrap"],fees["advance"]) and
                all(s["fixed_wins"].get(k,0)>0 for k in ("advance","bootstrap"))),
                beats_direct=fees["planner"]<fees["direct"], promised=s["promised"], unrestricted=s["unrestricted"],
                planner_fixed_regret=s["arms"]["planner"]["signed_fixed_regret"],
                planner_seven_regret=s["arms"]["planner"]["seven_policy_regret"],price="matched development tariffs",
                subjective_awareness="UNESTABLISHED",independent_family_CEI="NOT_RUN",
                independent_governance="NOT_RUN",experimental_model_calls=0,paid_inference_calls=0)
