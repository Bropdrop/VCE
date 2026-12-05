"""Buy and validate one of the fixed deployment actions for a single customer."""
from vce.contract import encode, require
from .allocation import HERE, ROOT
from .compiler import compile_meter
from .gate import certify
from .machine import WORDS, evaluate
from .source import CATALOGUE


def image(files):
    return sum((ROOT/f).stat().st_size for f in files)


def components(action):
    local = "experiments/distinction_013b/"
    files = [local+s+".py" for s in ("compiler","service","gate","machine")]
    files += ["vce/contract.py"]
    if action.isdigit():
        files += ["vce/engine.py","vce/checker.py", local+"source.py","experiments/distinction_013a/tariff.py"]
    elif action=="catalogue":
        files += [local+"source.py"]
    return image(files)


def library(action,sources):
    if action=="catalogue":
        return {str(i):body for i,body in enumerate(CATALOGUE)}, sum(8*sum(2+m.bit_count() for m in body)
                     +len(encode(body)) for body in CATALOGUE)
    if action.isdigit():
        rec = sources[int(action)]
        return {action:rec["body"]},sum(rec["bill"].values())
    require(action in ("raw","none"),"unsupported action")
    return {},0


def quote(table, action, sources, horizons):
    bodies, installed = library(action,sources)
    count, planning, winners = compile_meter(table,bodies,horizons,action=="raw")
    offers = {}
    for h,(_,program,tick,size) in winners.items():
        certify(program,table,bodies)
        actual = [evaluate(program,words,bodies) for words in WORDS]
        require(actual==[table&255,table>>8],"packed implementation mismatch")
        costs = dict(observations=16*43, install=installed, image=components(action), planning=planning,
                     program=size, release=18*tick+32, execute=2*h*tick)
        offers[str(h)]=dict(program=program,costs=costs,price=sum(costs.values()),candidates=count)
    return offers


def serve(table, offer, bodies, horizon):
    program = offer["program"]
    expected = (table&255,table>>8)
    for _ in range(horizon):
        for i,words in enumerate(WORDS):
            require(evaluate(program,words,bodies)==expected[i],"deployed answer mismatch")
    return 16*horizon
