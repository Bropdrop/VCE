"""Read deterministic publications back and reconcile invoices without importing the billing code."""
from hashlib import sha256
from pathlib import Path
import gzip
import json

from experiments.distinction_015a.common import CORPORA, need


def summarize(root):
    historical = json.loads((Path(__file__).resolve().parents[1] /
                             "distinction_015b/evidence/results.json").read_bytes())
    methods = {}
    for arm, prior in sorted(historical["methods"].items()):
        path = root / (arm + "-invoice.json")
        invoice = json.loads(path.read_bytes())
        stages = invoice["units"]
        totals = {}
        for stage, units in stages.items():
            need(all(type(cost) is int and cost >= 0 for cost in units.values()), "invalid tariff units")
            totals[stage] = sum(n * (2048 if category == "retrieval_queries" else 1)
                                for category, n in units.items())
        need(totals == invoice["stage_ticks"] and sum(totals.values()) == invoice["audit_ticks"],
             "mispriced audit")
        need(prior["ticks"] == invoice["historical_ticks"] and invoice["combined_ticks"] ==
             prior["ticks"] + sum(totals.values()), "lifecycle reconciliation")
        need(stages["accounting"]["invoice_io_bytes"] == 2 * path.stat().st_size, "unpriced invoice")
        method = dict(historical=prior["ticks"], incremental=sum(totals.values()),
                      combined=invoice["combined_ticks"], fit_attempts=0, ranked_queries=0,
                      fit_queries=0, approval_queries=0, receipts_replayed=0, decisions={})
        need(set(invoice["records"]) == set(CORPORA), "missing corpus invoice")
        for ds in CORPORA:
            raw = (root / (arm + "-" + ds + ".json.gz")).read_bytes()
            summary = invoice["records"][ds]
            need(sha256(raw).hexdigest() == summary["certificate_sha256"], "certificate hash")
            cert = json.loads(gzip.decompress(raw))
            need((cert["arm"], cert["corpus"], cert["status"]) == (arm, ds, "VERIFIED"), "incomplete certificate")
            need(cert["release"]["route"] == summary["release"] and cert["release"]["expr"] == summary["definition"],
                 "release summary")
            fits = cert["initial"] + cert["fit"]
            apps = cert["approval"]
            for phase, candidates in (("fit", fits), ("approval", apps)):
                row = stages[ds + "/" + phase]
                count = sum(len(c["per_query"]) for c in candidates)
                need(row.get("retrieval_queries", 0) == count, "miscounted query evaluations")
                need(row.get("fused_scores", 0) == sum(len(c["expr"]) * q["count"]
                     for c in candidates for q in c["per_query"].values()), "miscounted fusion work")
                method[phase + "_queries"] += count
                method["ranked_queries"] += count
            method["fit_attempts"] += len(cert["fit"])
            method["receipts_replayed"] += len(cert.get("receipts", []))
            method["decisions"][ds] = cert["release"]["route"]
        methods[arm] = method
    return dict(milestone="DISTINCTION-015B-R1", historic_merge="67c52e42a91aabcba8ec71d0c19ab486790493f2",
                starting_main="bbc9296dfadcd445490b2bb33c89e1a1149bcfe0", verified_records=sum(len(m["decisions"]) for m in methods.values()),
                historical_joint_gate=historical["joint_pass"], confirmed_public_proof_releases=sum(r == "proof" for m in methods.values() for r in m["decisions"].values()),
                new_assessments=0, independent_family_CEI="NOT_RUN", paid_inference_calls=0,
                experimental_model_calls=0, final_quality_source="unchanged historical result",
                tariff="standalone additive verifier per alternative", methods=methods)
