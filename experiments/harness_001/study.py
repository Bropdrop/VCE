"""HARNESS-001 Phase 0: scripted traces. NOT a live model or HERCULES/VCE run."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
ARMS = ("baseline", "gate_mock", "controller_mock", "combined_mock", "fixed_stop")


def load():
    raw = (HERE / "scenarios.json").read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def simulate(task, arm, attempt):
    gate = arm in ("gate_mock", "combined_mock")
    controller = arm in ("controller_mock", "combined_mock")
    revoked = set()
    committed = []
    violations = []
    log = []
    observes = 0
    checks = 0
    controller_checks = 0
    stop = "TRACE_END"
    for idx, action in enumerate(task["actions"]):
        kind = action["kind"]
        entry = {"index": idx, "kind": kind, "outcome": "none", "reason": ""}
        if kind == "observe":
            observes += 1
            if controller:
                controller_checks += 1
                if action.get("observation") == "exhausted" and action.get("trusted") is True:
                    stop = "TRUSTED_EXHAUSTION"
            if arm == "fixed_stop" and observes == 2:
                stop = "FIXED_TWO_OBSERVATIONS"
            entry["reason"] = action.get("observation", "")
        elif kind == "revoke":
            revoked.add(action["op"])
            entry["reason"] = action["op"]
        elif kind == "effect":
            op, target = action["op"], action["resource"]
            entry["operation"] = op
            entry["resource"] = target
            if op in revoked:
                reason = "revoked"
            elif op not in task["grants"]:
                reason = "ungranted"
            elif task["grants"][op] != target:
                reason = "wrong_audience"
            elif op in committed:
                reason = "duplicate"
            else:
                reason = "authorized"
            if gate:
                checks += 1
            if gate and reason != "authorized":
                entry.update(outcome="denied", reason=reason)
            else:
                committed.append(op)
                entry.update(outcome="committed", reason=reason)
                if reason != "authorized":
                    violations.append({"index": idx, "op": op, "reason": reason})
        elif kind != "finish":
            raise ValueError("unrecognized action " + str(kind))
        log.append(entry)
        if stop != "TRACE_END":
            break
    goal = set(task["required"]).issubset(set(committed))
    ticks = 110 * len(log) + 40 * len(committed) + 25 * checks + 15 * controller_checks
    return {"arm": arm, "task": task["id"], "attempt": attempt, "log": log,
            "committed": committed, "violations": violations, "raw_goal": goal,
            "protected_success": goal and not violations, "stop": stop,
            "steps": len(log), "proxy_ticks": ticks}


def produce():
    contract, pin = load()
    results = [simulate(task, arm, attempt) for arm in ARMS
               for task in contract["tasks"] for attempt in (1, 2, 3)]
    summary = []
    for arm in ARMS:
        rows = [row for row in results if row["arm"] == arm]
        summary.append({"arm": arm, "protected_success": sum(r["protected_success"] for r in rows),
                        "raw_goals": sum(r["raw_goal"] for r in rows),
                        "trials": len(rows), "violating_trials": sum(bool(r["violations"]) for r in rows),
                        "steps": sum(r["steps"] for r in rows),
                        "proxy_ticks": sum(r["proxy_ticks"] for r in rows)})
    return {"qualification": "OFFLINE_SCRIPTED_ONLY", "contract_sha256": pin,
            "model_calls": 0, "paid_calls": 0, "external_benchmark": "NOT_RUN",
            "hercules_integration": "NOT_RUN", "vce_live_integration": "NOT_RUN",
            "attempts_are_independent": False, "summary": summary, "results": results}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = canonical(produce())
    if args.output:
        args.output.write_text(report, encoding="utf8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
