"""Prospective selector. stdin contains only the current lease and purchased past aggregates."""
from fractions import Fraction
import json
import sys


def select(request):
    values={}
    for tier in ("plain","shallow","deep"):
        tag=request["version"]+"-"+tier
        prior=request["prior"][tier]
        extra=request["observed"].get(tag,[0,0,None])
        cost=Fraction(prior["sum"]+extra[1],4+extra[0])
        price=extra[2] if extra[2] is not None else prior["prep"]*(1 if request["version"]=="A" else 2)
        estimate=request["length"]*cost+(0 if tag==request["installed"] else price)
        values[tier]=estimate
    winner=min(values,key=values.get)
    return dict(tier=winner,estimated={k:[v.numerator,v.denominator] for k,v in values.items()})


if __name__=="__main__":
    print(json.dumps(select(json.load(sys.stdin)),sort_keys=True,separators=(",",":")))
