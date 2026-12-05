"""Pair policies within fleet; charge public compilation once per consuming cohort."""
from collections import Counter
from .verify import MODES


def summarize(worlds,runs,build):
    arms={}
    for mode in MODES:
        phases=Counter()
        reasons=Counter()
        fleet=[]
        loaded=calls=actions=changed=targets=source=0
        incl=0
        for w,all_runs in zip(worlds,runs,strict=True):
            trace=all_runs[mode]
            bills=Counter()
            for step in trace[:-1]:
                out=step["release"]
                bills.update(out["bill"])
                calls+=out["deep_calls"]
                q=step["events"][-1]["request"]
                d=q["decision"]
                targets+=len(q["xs"])
                source+=256*(len(step["events"])-1)
                if d is not None:
                    actions+=1
                    reasons[d.get("reason","fixed_method")]+=1
                    # Use the independent direct computation on the actual history.
                    if d.get("reason") in ("invoked","inline"):
                        from experiments.distinction_014c.verify import forecast
                        direct=forecast(w["horizon"],w["price"],q["job"],d["retained"],
                                        len(d["sizes"]),"direct")[0]
                        changed+=direct!=d["action"]
            loaded+=trace[-1]["release"]["loaded_after"]
            cost=sum(bills.values())
            fleet.append(cost)
            incl+=cost+sum(trace[-1]["release"]["bill"].values())
            phases.update(bills)
        prep=build["total"] if mode in ("guard","inline") else 0
        arms[mode]=dict(recurring=sum(fleet),preparation=prep,primary=sum(fleet)+prep,
                        with_controls=incl+prep,planner_calls=calls,fleets_loading_planner=loaded,
                        decisions=actions,reason_counts=reasons,action_changes_on_invocation_or_inline=changed,
                        target_labels=targets,source_labels=source,fleet_costs=fleet,phase_ticks=phases)
    oracle=sum(map(min,zip(arms["direct"]["fleet_costs"],arms["deep"]["fleet_costs"],strict=True)))
    for mode,row in arms.items():
        row["regret"]=row["primary"]-oracle
        row["regret_per_fleet_before_shared_prep"]=[v-min(a,b) for v,a,b in zip(row["fleet_costs"],
            arms["direct"]["fleet_costs"],arms["deep"]["fleet_costs"],strict=True)]
        row["strict_break_even_batches"]={}
        for competitor in ("direct","deep"):
            saving=arms[competitor]["recurring"]-row["recurring"]
            row["strict_break_even_batches"][competitor]=row["preparation"]//saving+1 if saving>0 else None
    n=sum(w["horizon"] for w in worlds)
    return dict(fleets=len(worlds),promised=n,sentinels=len(worlds),checks_per_mode=256*(n+len(worlds)),
                recurring_oracle=oracle,arms=arms,primary_success=arms["guard"]["primary"]<
                min(arms[m]["primary"] for m in ("direct","deep")))


def ledger(s):
    return dict(milestone="DISTINCTION-014D", program_generated_and_executed=True,
                primary_economic_success=s["primary_success"],checks_per_mode=s["checks_per_mode"],
                costs={k:v["primary"] for k,v in s["arms"].items()},
                calls={k:v["planner_calls"] for k,v in s["arms"].items()},
                domain="supplied finite 014C forecast vocabulary on fresh development fleets",
                independent_family_CEI="NOT_RUN",independent_governance="NOT_RUN",subjective_awareness="UNESTABLISHED",
                experimental_model_calls=0,paid_inference_calls=0)
