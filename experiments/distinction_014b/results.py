"""Fleet-paired analysis of the frozen invoices."""
from collections import Counter
from .audit import ARMS, image, size


def summarize(starts, runs):
    arms = {}
    for mode in ARMS:
        fleets, phases = [], Counter()
        for states, outcomes in zip(starts, runs, strict=True):
            state = states[mode]
            cold = sum(state["bill"].values())
            phases.update(state["bill"])
            fixed = image(mode,False)
            lean = image(mode,True)
            total, small = cold, cold - 2*(fixed-lean)
            prefixes, narrow, queries = [], [], []
            for j, record in enumerate(outcomes[mode]):
                event = record["submission"]
                bill = event["bill"]
                tick = sum(bill.values())
                total += tick
                payload = size(event["active_after"]) + event["history_bytes"] + len(bytes.fromhex(event["result"]))
                small += tick - bill["rent"] + (lean+payload+7)//8
                prefixes.append(total)
                narrow.append(small)
                queries.append(len(record["answers"]))
                if j < 16:
                    phases.update(bill)
            fleets.append(dict(source_labels=256*len(state["panels"]), target_labels=queries,
                               prefix_ticks=prefixes, lean_ticks=narrow, setup_ticks=cold))
        primary = sum(f["prefix_ticks"][15] for f in fleets)
        assert primary == sum(phases.values())
        arms[mode] = dict(fleets=fleets, primary_ticks=primary,
                          control_inclusive_ticks=sum(f["prefix_ticks"][16] for f in fleets),
                          lean_primary_ticks=sum(f["lean_ticks"][15] for f in fleets),
                          source_labels=sum(f["source_labels"] for f in fleets),
                          promised_labels=sum(sum(f["target_labels"][:16]) for f in fleets),
                          primary_components=dict(phases))
    contrasts = {}
    for a,b in [("compiled","symbolic"),("compiled","direct"),("direct","paid_raw"),
                ("direct","cold_raw"),("direct","bootstrap"),("bootstrap","cold_raw")]:
        diff = [y["prefix_ticks"][15]-x["prefix_ticks"][15] for x,y in
                zip(arms[a]["fleets"],arms[b]["fleets"],strict=True)]
        contrasts[f"{a}_savings_vs_{b}"] = dict(fleets=diff, total=sum(diff), wins=sum(d>0 for d in diff))
    return dict(arms=arms, contrasts=contrasts, promised_tasks=64, unrestricted_tasks=4,
                full_checks_per_arm=68*256, served_per_arm=sum((8,64,512,64)[j%4] for j in range(17))*4,
                structural_source_success=sum(s["direct"]["active"][0]!="52" for s in starts),
                first_short_bootstrap_job=[next((i+1 for i,x in enumerate(f["bootstrap"][:16])
                                          if len(x["answers"])==8), None) for f in runs])


def ledger(result):
    arms = result["arms"]
    return dict(milestone="DISTINCTION-014B", experimental_units=4, fresh_readouts=64,
                unrestricted_controls=4, matched_compiled_direct_bytes=True,
                cost_unit="declared logical ticks, paid cold start through 16 promised jobs per fleet",
                primary_ticks={k:v["primary_ticks"] for k,v in arms.items()},
                contrasts=result["contrasts"], scope="policy interventions within the shared-partition development family",
                role_name_has_causal_advantage="NO", independent_family_CEI="NOT_RUN",
                independent_governance="NOT_RUN", experimental_model_calls=0, paid_inference_calls=0)
