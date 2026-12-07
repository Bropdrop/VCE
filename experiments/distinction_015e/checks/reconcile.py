"""Post-study publication reconciliation. Uses archived certificates, no selector imports."""
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(obj):
    return sha256(json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True,
                             separators=(",", ":")).encode()).hexdigest()


def ledger(directory):
    def load(name):
        raw = (directory/name).read_bytes()
        return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)
    records, rankings, scores = [load(k+".json.gz") for k in ("fit","rank","score")]
    report, bills, history, chain = [load(k+".json") for k in ("results","invoices","historical","release-chain")]
    pre = json.loads((directory.parent/"freeze.json").read_bytes())
    require(sha(records)==pre["submissions"] and sha(pre)==chain[0]["freeze"]==chain[1]["freeze"],
            "frozen submissions")
    require(set(records)==set(rankings)==set(scores)==set(bills)==set(report["arms"])==
            {"contrast","bm25","eager","direct","wide-direct","no-buy"}, "arm coverage")
    receipts = {}
    judged = load("fit-manifest.json.gz")
    evaluation = load("evaluation-manifest.json.gz")
    require(sha(judged)==pre["fit_manifest"] and not set().union(*(set(v["normalized"]) for v in judged.values())) &
            set().union(*(set(v["normalized"]) for v in evaluation.values())), "panel overlap or binding")
    changed = {}
    costs = {}
    query_count = sum(len(v["queries"]) for v in evaluation.values())
    for arm, invoice in bills.items():
        sub = records[arm]
        require(sha(rankings[arm])==chain[1]["rank_pins"][arm], "rank binding")
        need_grades = 0
        changed[arm] = 0
        receipts[arm] = sum(len(d["receipts"]) for d in sub.values())
        for ds, d in sub.items():
            require(pre["definitions"][arm][ds]==d["definition"]==rankings[arm][ds]["actual"], "choice")
            require(set(scores[arm][ds])==set(evaluation[ds]["queries"]), "score panel")
            if arm != "bm25":
                require(len(d["receipts"])<=1, "receipt cap")
                for receipt in d["receipts"]:
                    require(receipt["scope"]==d["scope"] and receipt["pair"]==d["queried"], "receipt pin")
                    e, = [x for x in d["values"] if x["pair"]==receipt["pair"]]
                    require(e["actions"][receipt["grade"]]==d["chosen"] and
                            (arm=="eager" or Fraction(e["value_numerator"],e["value_denominator"])>34816),
                            "receipt decision")
                    changed[arm] += d["chosen"] != d["no_buy_action"]
                # One assessment hidden on each of up to four distinct eligible queries.
                need_grades += judged[ds]["grades"] - min(4,len(judged[ds]["queries"])) + len(d["receipts"])
        arm_report = report["arms"][arm]
        for k, observed in arm_report["macro"].items():
            independently = mean(mean(row["observed"][k] for row in rows.values())
                                 for rows in scores[arm].values() if rows)
            require(independently==observed, "macro metric")
        stages = invoice["stages"]
        require(stages["fit"]["units"].get("assessor_requests",0)==receipts[arm] and
                stages["fit"]["units"].get("grades_delivered",0)==need_grades and
                stages["score"]["units"]["grades_delivered"]==sum(v["grades"] for v in evaluation.values()),
                "request or grade invoice")
        total = invoice["program_bytes"] + sum(sum(row.values()) for row in invoice["shared"].values())
        for p in stages.values():
            price = {"retrieval_queries":2048,"grades_delivered":32768,"assessor_requests":2048}
            require(all(type(n) is int and n>=0 for n in p["units"].values()) and p["total"]==
                    sum(n*price.get(k,1) for k,n in p["units"].items()), "stage tariff")
            total += p["total"]
        require(total==invoice["total"]==arm_report["ticks"], "standalone bill")
        costs[arm] = total
    same = []
    for arm in sorted(rankings):
        if all(rankings[arm][ds]["queries"]==rankings["bm25"][ds]["queries"] for ds in evaluation):
            same.append(arm)
    overall = report["arms"]["contrast"]
    wins = {}
    for a in ("bm25","direct","wide-direct"):
        alt = report["arms"][a]
        pairs = [(overall["macro"][k],alt["macro"][k]) for k in ("ndcg10","recall100")]
        wins[a] = all(x>=y for x,y in pairs) and costs["contrast"]<=costs[a] and (
            costs["contrast"]<costs[a] or any(x>y for x,y in pairs))
        require(wins[a]==report["comparison"][a]["passes"], "comparison gate")
    require(all(wins.values())==report["passes_primary"], "joint gate")
    return dict(milestone="DISTINCTION-015E", starting_main="6b2f85d0c9f3bfa994a5b457f623637feecd7cd4",
                protocol_commit="125cc6a684a3e4a937bff7aef725bbfd95c0d101",
                frozen_choice_commit="5138b416bce56981ba05ca1b0d052c039bdeaf9f", verified_arms=len(costs),
                corpora=len(evaluation), held_out_queries=query_count, standalone_ticks=costs,
                archived_grade_purchases=receipts, purchases_changing_selected_definition=changed,
                identical_to_fixed_bm25_full_order_hashes_and_top100=same, primary_comparisons=wins,
                passes_joint_gate=all(wins.values()), historical_requests=history["requests"],
                empirical_purchase_benefit_observed=any(changed.values()), experimental_model_calls=0,
                paid_calls=0, independently_held_out_family="NOT_RUN")


if __name__=="__main__":
    print(json.dumps(ledger(Path(__file__).resolve().parents[1]/"evidence"),indent=2,sort_keys=True))
