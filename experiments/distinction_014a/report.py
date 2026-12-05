"""Summarize fleet-level contrasts; the unrestricted job stays visible separately."""
from collections import Counter
from .audit import ARMS


def report(data, verified):
    _, _, plans, _, submissions = data
    arms = {}
    for arm in ARMS:
        totals = Counter()
        phases = Counter()
        for f, row in enumerate(verified):
            totals.update(row[arm])
            phases.update(plans[f][arm]["cold"])
            for job in submissions[f][arm][:16]:
                phases.update(job["bill"])
        arms[arm] = dict(fleets=[row[arm] for row in verified], totals=dict(totals),
                         promised_invoice=dict(phases))
    return dict(arms=arms, fleets=len(plans), fresh_promised=16*len(plans), controls=len(plans),
                inputs_per_release=256, checks_per_arm=len(plans)*17*256,
                learner_cheaper_than_both=arms["learned"]["totals"]["first_16_ticks"] < min(
                    arms[a]["totals"]["first_16_ticks"] for a in ("direct","packed")),
                packed_first_cheaper_than_raw=[next((j+1 for j in range(16) if
                    fleet["packed"][j]["cumulative"] < fleet["raw"][j]["cumulative"]), None)
                    for fleet in submissions])


def ledger(result):
    return dict(milestone="DISTINCTION-014A", units="four development fleets",
                sampled_new_readouts=result["fresh_promised"], unrestricted_controls=result["controls"],
                reference="matched source-aware direct interpolation and retained packed quotient",
                complete_learned_economic_win=result["learner_cheaper_than_both"],
                counts_and_costs={a:r["totals"] for a,r in result["arms"].items()},
                theorem="Eight source signatures plus the shared at-most-eight-class promise identify the partition. Eight new labels then certify any promised readout.",
                experimental_model_calls=0, paid_inference_calls=0, independent_family_CEI="NOT_RUN",
                independently_administered_governance="NOT_RUN", general_speed_advantage="UNESTABLISHED")
