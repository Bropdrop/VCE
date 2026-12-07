"""Price the already issued 015D certificate against the frozen deployment rule."""
import csv
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
import io
import json

from .contract import HERE, need, pack


def historical():
    d = HERE.parent / "distinction_015d/evidence"
    c = HERE.parent / "distinction_015c/evidence"
    costs = {"source_bytes": (HERE / "historical.py").stat().st_size}
    def bound(path, pin):
        raw = path.read_bytes()
        need(sha256(raw).hexdigest() == pin, "unbound historical certificate")
        costs["input_bytes"] = costs.get("input_bytes", 0) + len(raw)
        return raw
    audit = json.loads(bound(d / "audit.json", "d1350d4e63ddcadb23abefa0c04a6d909d760f732f00f30d7309bd7460b26e3e"),
                       parse_float=Decimal)
    csv_bytes = bound(d / "priority.csv", "07ac58da1bf4b5103a646ba74653a913b91843ddb12bac33d69f9045208cc1e5")
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode())))
    count = sum(r["grade"] == "" and Decimal(r["discount_delta"]) != 0 for r in rows)
    issue = json.loads(bound(d / "invoice.json", "391f7f9104993ba1dfeea6336239adf1254350067dd6b4d298e9d34168ee7b90"))
    old = json.loads(bound(c / "results.json", "434c0a3b0f6b3add105140bb2c80b36b34c54b9538e721ba6f95993a9e77d0d0"))["arms"]
    premium = old["governed"]["ticks"] - old["bm25"]["ticks"]
    upper = audit["macro"]["bounds"]["ndcg10"][1]
    safe = upper.quantize(Decimal(".000001"), rounding=ROUND_CEILING)
    ceiling = int((4000000*safe).to_integral_value(rounding=ROUND_CEILING))
    need(ceiling < premium, "this certificate does not exclude a profitable change")
    costs["rows_and_decisions"] = len(rows) + 8
    report = dict(historical_premium=premium, upper_ndcg=str(upper), outward_rounded_upper=str(safe),
                  maximum_quality_credit_ticks=ceiling, minimum_remaining_deficit=premium-ceiling,
                  break_even_ticks_per_unit_ndcg_approx=round(premium/upper),
                  metric_range_only_credit_ceiling_ticks=4000000,
                  metric_range_alone_excludes_switch=4000000 < premium,
                  unknown_nonzero_discount_pairs=count, action="bm25", requests=0, value_of_information_ticks=0,
                  prior_issuance_ticks=issue["total_proxy_ticks"],
                  historical={a: old[a] for a in ("bm25", "governed", "direct", "direct-no-buy")})
    costs["decision_record_bytes"] = len(pack(report))
    report.update(consumption_units=costs, consumption_ticks=sum(costs.values()),
                  cold_certificate_ticks=sum(costs.values())+issue["total_proxy_ticks"])
    return report
