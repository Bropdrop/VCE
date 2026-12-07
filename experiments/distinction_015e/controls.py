"""Deterministic positive and negative checks outside the three experimental units."""
from copy import deepcopy
from fractions import Fraction

from experiments.distinction_015b.scoring import Invoice
from .contract import Broker, need, public_panel
from .policy import decide, select
from .verify import check_selection, reference_plan, score_check


def run():
    public = dict(queries={"q":"test"}, labels={"q":{"k":1}}, offers=[["q","h"]])
    ranks = [{"q":["k","x"]}, {"q":["h","k"]}]
    def choice(method, grade, price=34816, orders=ranks):
        calls = []
        def observe(pair):
            calls.append(pair)
            return grade
        record = decide(method, public, orders, observe, Invoice(), price)
        need(len(calls) <= 1, "request cap")
        return record
    low, high = choice("contrast",0), choice("contrast",2)
    e = low["values"][0]
    v = Fraction(e["value_numerator"], e["value_denominator"])
    need(v>34816 and low["chosen"]==0 and high["chosen"]==1 and low["queried"] == ["q","h"],
         "useful grade not recognized")
    need(choice("contrast",0,v)["queried"] is None, "price equality must abstain")
    same = [ranks[0], ranks[0]]
    need(choice("contrast",0,0,same)["queried"] is None, "identical rankings cannot justify a grade")
    need(choice("eager",0,34816,same)["queried"] == ["q","h"], "wasteful purchase control")
    need(choice("direct",0)==low and choice("no-buy",0)["queried"] is None, "matched decisions")
    start, entries, sums = reference_plan(public,ranks,Invoice())
    need((start,entries,sums)==(low["no_buy_action"],low["values"],low["before_numerators"]),
         "analytic/enumeration disagreement")
    packet = dict(docs={"a":["","amber amber"], "b":["","grey"], "c":["","amber grey"]},
                  queries={"q":"amber"},labels={"q":{"a":2,"b":0}})
    pub = public_panel("fixture",packet)
    broker = Broker(pub,packet["labels"],Invoice())
    record = select("eager",pub,broker,Invoice())
    check = lambda r: check_selection("fixture","eager",packet,pub,r,Invoice())
    check(record)
    rejected = {}
    def reject(name, fn):
        try:
            fn()
        except ValueError as exc:
            rejected[name] = str(exc)
        else:
            raise AssertionError("accepted " + name)
    reject("repeated request", lambda: broker.buy(pub["offers"][0]))
    reject("unassessed request", lambda: Broker(pub,packet["labels"],Invoice()).buy(["q","c"]))
    for name in ("wrong grade","wrong binding","altered prefix","wrong pre-purchase action",
                 "altered valuation","wrong deployment","extra receipt"):
        rec = deepcopy(record)
        if name == "wrong grade":
            rec["receipts"][0]["grade"] = (rec["receipts"][0]["grade"]+1)%3
        elif name == "wrong binding":
            rec["scope"] = "wrong"
        elif name == "altered prefix":
            rec["prefixes"][0]["q"].reverse()
        elif name == "wrong pre-purchase action":
            rec["no_buy_action"] = 1-rec["no_buy_action"]
        elif name == "altered valuation":
            rec["values"][0]["value_numerator"] += 1
        elif name == "wrong deployment":
            rec["definition"] = [["graph",8]]
        else:
            rec["receipts"] *= 2
        reject(name,lambda:check(rec))
    leaked = deepcopy(pub)
    q,d = pub["offers"][0]
    leaked["labels"][q][d] = packet["labels"][q][d]
    reject("offer grade visible before purchase",
           lambda:check_selection("fixture","eager",packet,leaked,record,Invoice()))
    reject("falsified held-out quality",lambda:score_check(["a","b"],{"a":1},{"dcg10":0}))
    return dict(beneficial_value_ticks=str(v), action_by_grade=e["actions"],
                price_equality="DECLINE", no_information="DECLINE", wasted_eager_requests=1,
                verified_honest_receipt=True, rejected=rejected)
