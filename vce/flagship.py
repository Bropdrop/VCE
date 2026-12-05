"""Live, reproducible walkthrough of the matched DISTINCTION-013A search."""
from math import comb
from vce.checker import check, polynomial
from vce.contract import require
from vce.engine import compile_table, learn
from experiments.distinction_013a.allocation import EVID, read


def expression(report, bit, variables):
    pieces = []
    for index in report["outputs"][bit]:
        atom = report["atoms"][index]
        if isinstance(atom,int):
            pieces.append("".join(v for i,v in enumerate(variables) if atom>>i&1) or "1")
        else:
            pieces.append("H("+",".join(variables[i] for i in atom)+")")
    return " XOR ".join(pieces) or "0"


def demo():
    p,q = [read(EVID,f"panel{n}.json") for n in (3,4)]
    parent = learn(p)
    require(parent==read(EVID,"source.json") and check(p,parent) is not None,"source replay")
    print("LEARN  | Eight observations of three switches")
    print("mask   | "+" ".join(f"{x:03b}" for x,_ in p["observations"]))
    print("count  | "+"   ".join(str(y) for _,y in p["observations"]))
    a,b = parent["parity_witness"]
    labels = dict(p["observations"])
    print(f"Masks {a:03b} and {b:03b} have equal parity and counts {labels[a]} and {labels[b]}.")
    print(f"Search tested {parent['candidates']} expressions. Its high bit is true when at least two switches are on.\n")
    args = dict(parent_panel=p,parent=parent)
    carry = learn(q,mode="carry",**args)
    reset = learn(q)
    records = read(EVID,"models.json")
    require(carry==records["carry"]["report"] and reset==records["reset"]["report"],"paired replay")
    require(check(q,carry,**args) is not None and check(q,reset) is None,"independent paired check")
    print("PROMOTE | Make the verified high bit callable")
    print("H(a,b,c) = "+expression(parent,carry["promoted"],"abc")+"\n")
    print("COMPARE | Same 16 observations, same inherited solver, same four-term cap")
    print("Carry   | middle bit = "+expression(carry,1,"abcd"))
    print(f"        | Complete counter certified after {carry['candidates']:,} expressions.")
    compiled = compile_table(carry,(parent,carry["promoted"]))
    require(compiled==check(q,carry,**args),"compiled instruction failed")
    print(f"        | Run it on a=0, b=1, c=1, d=0: counter returns {compiled[6]}.")
    coeff = polynomial([y>>1&1 for _,y in q["observations"]],4)
    required = ["".join(c for i,c in enumerate("abcd") if mask>>i&1)
                for mask in range(16) if coeff>>mask&1]
    census = sum(comb(16,k) for k in range(5))
    require(len(required)>reset["terms"] and reset["candidates"]==census and
            reset["status"]=="EXCLUDED_WITHIN_GRAMMAR","exclusion proof")
    print("Reset   | middle bit requires "+" XOR ".join(required))
    print(f"        | Unique Boolean polynomial has {len(required)} terms. All {census:,} admissible expressions excluded.")
    totals=read(EVID,"totals.json")
    print("\nDEPLOY  | Archived one-fleet invoices (run python -m vce replay to regenerate)")
    for arm in ("carry","fixed","hand"):
        print(f"{arm:7} | {totals[arm]['total']:,} ticks")
    print("The hand-written batch implementation was cheapest of these three.")


if __name__=="__main__":
    demo()
