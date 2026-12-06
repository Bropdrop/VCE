"""Independent model semantics and approval of the executable, without a compiler import."""
from collections import Counter
from functools import lru_cache
from io import BytesIO
import json
import subprocess
import sys
from zipfile import ZipFile

from experiments.distinction_014e.verify import qualification
from experiments.distinction_014h.certify import ENGINE, QUOTES, inspect_image
from .contract import G, check, digest, spec, wire

ACTIONS = ("wait", "harvest", "buy")


@lru_cache(maxsize=16000)
def answer(v, tier, h, p, j, full, six):
    # Backward induction. Each scenario contributes its own physical block cost.
    weights = {3:1, 4:1 if v == "A" else 2, 11:1}
    check(v in ("A","B"), "model")
    def scores(pos, complete, six_groups):
        stop = next((k for k in (3,4) if pos < k < h and complete and tier == "deep"), h)
        weights_here = [(t,w) for t,w in weights.items() if not complete or t > pos]
        n = sum(w for _,w in weights_here)
        buy = n*(175000+(67 if six_groups else 105)*(256*p+32))
        wait = n*420000*(h-pos)
        harvest = sum(w*35*(12700*((min(t,stop) if complete else stop)-pos)
                                +5000*(complete and t<=stop)) for t,w in weights_here)
        if stop < h and any(t>stop for t,_ in weights_here):
            harvest += min(scores(stop, True, True))
        return wait, harvest, buy
    offers = scores(j, full, six)
    return ACTIONS[offers.index(min(offers))]


def expected(v,tier,h,p,j,packed):
    raw = bytes.fromhex(packed)
    n = raw[0] if raw else 0
    sizes = [int.from_bytes(raw[i:i+32],"little").bit_count() for i in range(1+n*32,len(raw),32)]
    if n == j and j and sorted(sizes) != [32]*4+[64]*2:
        return "wait"
    return answer(v,tier,h,p,j,n==j,len(sizes)==6)


def qualify(v,tier,path,base,approved_digest):
    image = path.read_bytes()
    if tier == "plain":
        with ZipFile(BytesIO(image)) as z, ZipFile(BytesIO(base)) as old:
            check(digest(base) == approved_digest and z.namelist()==old.namelist(), "plain closure")
            for name in old.namelist():
                src = old.read(name)
                if v=="B" and name==QUOTES:
                    src=src.replace(b"TIMES = (3, 4, 11)", b"TIMES = (3, 4, 4, 11)")
                check(z.read(name)==src, "plain model or protection")
    else:
        inspect_image("native_deep",image,base,approved_digest)
    inputs, _, scope = qualification("direct")
    predicted = [expected(v,tier,*row) for row in inputs]
    data = json.dumps(inputs,separators=(",",":")).encode()
    proc = subprocess.run([sys.executable,"-I","-S",str(G/"isolated.py"),"qualify",str(path),digest(image)],
                          input=data,capture_output=True,check=True)
    check(json.loads(proc.stdout)==predicted, "incorrect installed policy for version")
    lines = sum(json.loads(proc.stderr)["meter"]["work"]["-1"].values())
    record = dict(model=spec(v),tier=tier,image=digest(image),actions=digest(wire(predicted)),cases=scope)
    return record, len(data)+len(proc.stdout), lines


def panels_action(v,tier,h,p,j,panels):
    from experiments.distinction_014c.verify import classes
    counts = Counter(classes(panels))
    if len(panels)==j and j and sorted(counts.values()) != [32]*4+[64]*2:
        return "wait"
    return answer(v,tier,h,p,j,len(panels)==j,len(counts)==6)
