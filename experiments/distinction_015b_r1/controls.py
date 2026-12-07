"""Scientific regression fixtures; historic producer only supplies *test inputs* here."""
from collections import defaultdict
from copy import deepcopy

from experiments.distinction_015a.common import hashof, need
from experiments.distinction_015b.scoring import Invoice
from experiments.distinction_015b.verify import audit as historical_check
from experiments.distinction_015b.worker import develop

from .inputs import Bill
from .reconstruct import adjudicate, compare


def fixture():
    docs = {f"d{i:02}": ["", "grey"] for i in range(24)}
    docs["d23"] = ["", "amber amber"]
    return dict(public=dict(docs=docs, queries={"q": "amber"}, anchor={"q": ["d23", 2]},
                            offers={"q": ["d00"]}), bank={"q": {"d00": 1, "d23": 2}},
                approval=dict(queries={"v": "amber detail"}, labels={"v": {"d00": 1}}))


def run_controls():
    failed = fixture()
    good = deepcopy(failed)
    good["approval"]["labels"] = {"v": {"d23": 2}}
    outcomes = {}
    rejected = {}

    def check(packet, row, arm="dual", pin=None, definition=None):
        return adjudicate(arm, "fixture", row, definition if definition is not None else row["release"]["expr"],
                          packet, pin or hashof(packet), defaultdict(Bill))

    def honest(name, packet, arm="dual"):
        row = develop("fixture", arm, packet, Invoice())
        report = check(packet, row, arm)
        outcomes[name] = dict(route=row["release"]["route"], reason=row["release"]["reason"],
                              receipts=len(row["receipts"]), fit=len(report["fit"]))
        return row, report

    loss, cert = honest("failed approval", failed)
    win, _ = honest("approved proof", good)
    need(loss["fit_pin"] == win["fit_pin"] and loss["release"]["reason"] == "approval failed"
         and win["release"]["route"] == "proof", "fixture drift")
    # Historical paired-panel regression. Both inputs are genuine producer outputs;
    # same docs, fit lock, receipts and candidate. Only the approval judgments changed.
    historical_check("dual", failed, win["receipts"], win["proposal"], win["release"], win["fit_pin"], Invoice())

    def reject(name, fn, match):
        try:
            fn()
        except ValueError as exc:
            need(match in str(exc), "unrelated failure for " + name + ": " + str(exc))
            rejected[name] = str(exc)
        else:
            raise AssertionError("accepted invalid fixture: " + name)

    reject("genuine passing approval attached to failed panel", lambda: check(failed, win), "approval record")
    inconsistent = deepcopy(loss)
    release = inconsistent["release"]
    release["base"]["quality"].update(ndcg10=0, recall100=0)
    release.update(route="proof", reason="approval passed", expr=loss["proposal"]["expr"])
    reject("incorrect reported incumbent and installation", lambda: check(failed, inconsistent), "approval record")
    for field in ("ndcg10", "recall10", "recall100", "miss10", "miss100"):
        altered = deepcopy(loss)
        altered["release"]["candidate"]["quality"][field] += .00001
        reject("approval metric " + field, lambda: check(failed, altered), "approval record")
    altered = deepcopy(loss)
    altered["release"]["reason"] = "approval passed"
    reject("wrong refusal reason", lambda: check(failed, altered), "approval record")
    for mutation in ("query text", "grade", "drop query", "extra query", "document text", "fit on approval"):
        packet = deepcopy(failed)
        panel = packet["approval"]
        if mutation == "query text":
            panel["queries"]["v"] = "grey"
        elif mutation == "grade":
            panel["labels"]["v"]["d00"] = 2
        elif mutation == "drop query":
            del panel["queries"]["v"]
        elif mutation == "extra query":
            panel["queries"]["foreign"] = "amber detail"
        elif mutation == "document text":
            packet["public"]["docs"]["d00"][1] = "amber"
        else:
            panel["queries"] = packet["public"]["queries"]
        reject(mutation + " with original trust root", lambda: check(packet, loss, pin=hashof(failed)),
               "wrong development packet")

    for mutation in ("initial", "incumbent", "losing candidate", "ordered", "tie", "omit candidate"):
        row = deepcopy(loss)
        p = row["proposal"]
        if mutation == "initial":
            p["initial"].update(ndcg10=1, recall100=1)
        elif mutation == "incumbent":
            p["attempts"][0]["quality"]["miss10"] = .3
        elif mutation == "losing candidate":
            p["attempts"][-1]["quality"]["recall10"] = .3
        elif mutation == "ordered":
            p["attempts"][-1]["ordered"] = not p["attempts"][-1]["ordered"]
        elif mutation == "tie":
            need(p["attempts"][-1]["quality"] == p["attempts"][-2]["quality"], "fixture lacks a tie")
            p["expr"] = p["attempts"][-1]["expr"]
        else:
            p["attempts"].pop()
        row["fit_pin"] = hashof(p)
        reject("fit " + mutation + " with self-consistent pin", lambda: check(failed, row), "fit proposal")
    for copies in (2, 5):
        row = deepcopy(loss)
        row["receipts"] *= copies
        row["judgments"]["purchases"] = row["receipts"]
        reject(str(copies) + " copies of a receipt", lambda: check(failed, row), "purchase receipts")
    row = deepcopy(loss)
    row["judgments"]["initial"]["q"] = ["d00", 1]
    reject("bank grade attributed to initial fit", lambda: check(failed, row), "judgment ledger")
    row = deepcopy(loss)
    row["fit_pin"] = "0" * 64
    reject("corrupt prior fit lock", lambda: check(failed, row), "fit lock")
    reject("wrong archived installation", lambda: check(failed, loss, definition=[["bm25", 1]]),
           "deployment definition")
    row = deepcopy(loss)
    row["release"]["candidate"] = row["proposal"]["attempts"][1]
    reject("fit metric row reused for approval", lambda: check(failed, row), "approval record")

    for mutation in ("missing member", "duplicate member", "changed full-order hash", "changed bound arm"):
        evidence = deepcopy(cert)
        per = evidence["approval"][0]["per_query"]
        if mutation == "missing member":
            per.pop("v")
        elif mutation == "duplicate member":
            evidence["approval"].append(evidence["approval"][0])
        elif mutation == "changed full-order hash":
            per["v"]["full_order"] = "0"*64
        else:
            evidence["arm"] = "direct"
        reject(mutation, lambda: compare(evidence, cert, "per-query certificate", Bill()), "per-query certificate")

    early = deepcopy(failed)
    early["public"]["anchor"]["q"] = ["d00", 1]
    early["public"]["offers"]["q"] = ["d23"]
    honest("threshold retention", early)
    no_answer = deepcopy(failed)
    del no_answer["bank"]["q"]["d00"]
    unavailable, _ = honest("unavailable judgment", no_answer)
    need(unavailable["receipts"][0]["grade"] is None and not unavailable["proposal"]["witness"], "unknown label")
    empty = deepcopy(failed)
    empty["approval"] = dict(labels={}, queries={})
    honest("empty approval", empty)
    empty_fit = deepcopy(failed)
    empty_fit["bank"] = {}
    for key in ("queries", "offers", "anchor"):
        empty_fit["public"][key] = {}
    honest("empty fit", empty_fit)
    honest("direct without purchases", failed, "direct-no-buy")
    perf = deepcopy(good)
    perf["public"]["offers"]["q"] = []
    del perf["bank"]["q"]["d00"]
    honest("empirical approval", perf)
    bad_bank = deepcopy(early)
    bad_bank["bank"]["q"]["d00"] = 0
    reject("invalid anchor even on early exit", lambda: check(bad_bank, loss), "unbound anchor")
    fixed = {"release": {"route": "fixed", "expr": [["bm25", 1]]}}
    check(None, fixed, "bm25")
    reject("fixed arm with fictitious fit work", lambda: check(None, dict(fixed, receipts=[]), "bm25"), "fixed record")
    unscorable = deepcopy(failed)
    unscorable["approval"]["labels"]["v"] = {"d00": 0}
    reject("no explicit positive at approval", lambda: check(unscorable, loss), "unscorable query")
    return dict(honest=outcomes, rejected=rejected, fixed_checked=True, approval_regression=dict(
        fixture="015B controls.py failed approval", original_verifier_accepted_wrong_panel=True,
        corrected_verifier_rejected_wrong_panel=True, same_fit_lock=loss["fit_pin"],
        incumbent=loss["release"]["base"]["quality"], candidate=loss["release"]["candidate"]["quality"]))
