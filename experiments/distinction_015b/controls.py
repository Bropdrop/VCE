"""Small disclosed fixtures, excluded from the public-data denominators."""
from copy import deepcopy

from experiments.distinction_015a.common import hashof, need
from experiments.distinction_015a.retrieval import restore
from .policy import approve, purchase_service
from .scoring import COMPACT, Invoice, installed
from .verify import audit
from .worker import develop


def run():
    docs = {f"d{i:02}": ["", "grey"] for i in range(24)}
    docs["d23"] = ["", "amber amber"]
    packet = dict(public=dict(docs=docs, queries={"q": "amber"}, anchor={"q": ["d23", 2]},
                              offers={"q": ["d00"]}), bank={"q": {"d00": 1, "d23": 2}},
                  approval=dict(queries={"v": "amber detail"}, labels={"v": {"d23": 2}}))
    bill = Invoice()
    proof = develop("fixture", "dual", packet, bill)
    need(proof["release"]["route"] == "proof" and len(proof["receipts"]) == 1, "proof control")
    empirical = deepcopy(packet)
    empirical["public"]["offers"]["q"] = []
    empirical["bank"]["q"].pop("d00")
    need(develop("fixture", "dual", empirical, bill)["release"]["route"] == "performance",
         "performance control")
    strong = deepcopy(packet)
    strong["public"]["anchor"]["q"] = ["d00", 1]
    strong["public"]["offers"]["q"] = ["d23"]
    early = develop("fixture", "dual", strong, bill)
    need(early["release"]["route"] == "retain" and not early["receipts"] and
         not early["proposal"]["attempts"], "early retention")
    fail = deepcopy(packet)
    fail["approval"]["labels"]["v"] = {"d00": 1}
    need(develop("fixture", "dual", fail, bill)["release"]["reason"] == "approval failed", "failed approval")
    absent = deepcopy(packet)
    absent["bank"]["q"].pop("d00")
    no_label = develop("fixture", "dual", absent, bill)
    need(no_label["receipts"][0]["grade"] is None and no_label["proposal"]["witness"] is None,
         "unknown judgment")
    rejected = []
    def reject(label, fn):
        try:
            fn()
        except ValueError as e:
            rejected.append([label, str(e)])
        else:
            raise AssertionError(label)
    shop, _ = purchase_service(packet["public"], packet["bank"], bill)
    reject("approval query purchase", lambda: shop("v", "d23"))
    shop("q", "d00")
    reject("repeat purchase", lambda: shop("q", "d00"))
    lots = deepcopy(packet["public"])
    lots["offers"]["q"] = list(docs)[:5]
    shop, _ = purchase_service(lots, {}, bill)
    for d in lots["offers"]["q"][:4]:
        shop("q", d)
    reject("fifth request", lambda: shop("q", lots["offers"]["q"][4]))
    prop = proof["proposal"]
    def check(p, receipt, decision, source=packet):
        audit("dual", source, receipt, p, decision, hashof(p), bill)
    bad = deepcopy(proof["receipts"])
    bad[0]["grade"] = 0
    reject("fabricated grade", lambda: check(prop, bad, proof["release"]))
    wrong = deepcopy(packet)
    wrong["public"]["docs"]["d00"] = ["research", "grey"]
    reject("false feature equality", lambda: check(prop, proof["receipts"], proof["release"], wrong))
    wrong = deepcopy(packet)
    wrong["public"]["queries"]["q"] = "grey"
    fake = deepcopy(prop)
    fake["witness"]["query_hash"] = hashof("grey")
    rec = deepcopy(proof["receipts"])
    rec[0]["query_hash"] = hashof("grey")
    reject("separation with wrong score direction", lambda: check(fake, rec, proof["release"], wrong))
    reject("changed proposal lock", lambda: approve(prop, "0"*64, docs, packet["approval"], "test", bill))
    forged = dict(proof["release"], route="performance")
    reject("misclassified release", lambda: check(prop, proof["receipts"], forged))
    obj, seal = installed(docs, COMPACT, "one", bill)
    reject("stale scope", lambda: restore(obj, seal, hashof(seal), docs, "two", COMPACT))
    return dict(verified=["witness repair", "performance repair", "early retention", "approval refusal",
                          "unavailable grade charged request only"], rejected=rejected)
