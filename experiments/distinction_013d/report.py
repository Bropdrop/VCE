"""Economic endpoints from independently reconstructed, closed invoices."""
from collections import Counter
from fractions import Fraction
from .wire import ARMS,read


def summ(events):
    costs=Counter()
    io=Counter()
    locations=Counter()
    epochs=observations=builds=0
    for e in events:
        costs.update(e["bill"])
        io.update(e["io"])
        io["deletes"]+=e.get("closed_files",0)
        locations[e["source"]]+=1
        epochs+=sum(e["bytes"].values())
        observations+=len(e["queries"])
        builds+="byte_build_check" in e["bill"]
    return dict(total=sum(costs.values()),bill=costs,io=io,from_location=locations,byte_epochs=epochs,
                label_queries=observations,builds=builds)


def lasting(values):
    return next((i for i in range(len(values)) if all(v>0 for v in values[i:])),None)


def summarize(folder):
    logs=read(folder,"execution")
    public=read(folder,"public")
    result={}
    curves={}
    for a in ARMS:
        all_events=[]
        curves[a]=[]
        for f in logs:
            events=f[a]["events"]
            start=len(events)-24
            prefix=[sum(sum(e["bill"].values()) for e in events[:start])]
            for e in events[start:]:
                prefix.append(prefix[-1]+sum(e["bill"].values()))
            curves[a].append(prefix)
            all_events.extend(events)
        result[a]=summ(all_events)
        result[a]["source_offer_ticks"]=sum(row[0] for row in curves[a])
        result[a]["phase_ticks"]=[sum(row[j+8]-row[j] for row in curves[a]) for j in (0,8,16)]
        result[a]["fleet_totals"]=[row[-1] for row in curves[a]]
    keep="learn_keep"
    reset="learn_rebuild_locked"
    matches=[]
    for c,s in zip(curves[keep],curves[reset],strict=True):
        delta=[b-a for a,b in zip(c,s,strict=True)]
        matches.append(dict(delta=delta,first=next((i for i,g in enumerate(delta) if g>0),None),lasting=lasting(delta)))
    aggregate=[sum(m["delta"][i] for m in matches) for i in range(25)]
    alternative_crossings={}
    for a in ARMS:
        delta=[sum(curves[a][f][i]-curves[keep][f][i] for f in range(4)) for i in range(25)]
        alternative_crossings[a]=dict(delta=delta,first=next((i for i,g in enumerate(delta) if g>0),None),
                                      lasting=lasting(delta))
    observed=result[reset]["total"]-result[keep]["total"]
    nonrent=observed+result[keep]["bill"]["rent"]-result[reset]["bill"]["rent"]
    delta_bytes=result[keep]["byte_epochs"]-result[reset]["byte_epochs"]
    sensitivity={}
    for rate in (Fraction(0),Fraction(1,32),Fraction(1,8),Fraction(1,4),Fraction(1,2),Fraction(1),Fraction(2)):
        priced={}
        for a in (keep,reset):
            priced[a]=result[a]["total"]-result[a]["bill"]["rent"]+sum(
                (sum(e["bytes"].values())*rate.numerator+rate.denominator-1)//rate.denominator
                for f in logs for e in f[a]["events"])
        sensitivity[str(rate)]=priced[reset]-priced[keep]
    repeated=[]
    for f,stream in enumerate(logs):
        events=stream[keep]["events"]
        seen=set()
        for e in events:
            if e["source"]!="none":
                if e["key"] in seen and e["queries"]:
                    repeated.append([f,e["revision"],e["key"],e["source"]])
                seen.add(e["key"])
    strong=("direct_locked","direct_seed","direct_demand","direct_roomy","direct_rebuild","hand","never")
    return dict(fleets=4,contracts=96,packets=sum(j["n"] for s in public for j in s["jobs"]),
                arms=result,cumulative=curves,matched_by_fleet=matches,aggregate_paired=aggregate,
                alternative_prefix_comparisons=alternative_crossings,
                first_positive=next((i for i,g in enumerate(aggregate) if g>0),None),
                lasting_positive=lasting(aggregate),matched_retention_saving=observed,
                nonrent_saving=nonrent,extra_byte_epochs=delta_bytes,
                unrounded_break_even_rent=str(Fraction(nonrent,delta_bytes)) if delta_bytes else None,
                rent_sensitivity=sensitivity,revision_reencounters=repeated,
                retention_supported=observed>0,origin_advantage_supported=all(result[keep]["total"]<result[a]["total"] for a in strong))


def ledger(r):
    return dict(milestone="DISTINCTION-013D",fleets=r["fleets"],production_contracts=r["contracts"],
                correct_packet_answers_per_arm=r["packets"],matched_retention_saving=r["matched_retention_saving"],
                matched_origin_premium=r["arms"]["learn_keep"]["total"]-r["arms"]["direct_locked"]["total"],
                retention_supported=r["retention_supported"],origin_advantage_supported=r["origin_advantage_supported"],
                full_costs={a:v["total"] for a,v in r["arms"].items()},experimental_model_calls=0,paid_inference_calls=0,
                independent_family_CEI="NOT_RUN",independently_administered_governance="NOT_RUN")
