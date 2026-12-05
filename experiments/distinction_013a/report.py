from .allocation import read
from .tariff import ARMS


def ledger(folder):
    models = read(folder,"models.json")
    choices = read(folder,"choices.json")
    scores = read(folder,"assessment.json")
    totals = read(folder,"totals.json")
    carry = totals["carry"]["total"]
    agreement = sum(r["arms"]["carry"]["selected"]==r["arms"]["fixed"]["selected"] for r in choices)
    return dict(milestone="DISTINCTION-013A", source_observations=8, next_observations=16,
                development_devices=len(choices), reserved_slots=sum(len(row["answers"]) for row in scores),
                established_reach=(models["carry"]["report"]["status"]=="CERTIFIED" and
                                   models["reset"]["report"]["status"]=="EXCLUDED_WITHIN_GRAMMAR"),
                decisions_equal_to_reference=agreement,
                complete_economic_endpoint=(agreement==18 and carry < min(totals[a]["total"] for a in ("fixed","hand"))),
                outcomes={a:models[a]["report"]["status"] for a in models},
                costs={a:totals[a]["total"] for a in ARMS}, baseline="fixed_validation_optimizer/v1",
                experimental_model_calls=0, paid_inference_calls=0,
                independently_withheld_family_CEI="NOT_RUN", independent_administration="NOT_RUN")


def verify_preservation(root, local, name):
    from hashlib import sha256
    paths = set()
    for line in (local/name).read_text().splitlines():
        h,p = line.split("  ",1)
        if p in paths or sha256((root/p).read_bytes()).hexdigest()!=h:
            raise ValueError("manifest mismatch " + p)
        paths.add(p)
    return paths
