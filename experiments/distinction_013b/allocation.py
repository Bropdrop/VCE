"""Evaluator-owned fixed development allocation; selection accepts only public jobs and history."""
from hashlib import sha256
from pathlib import Path
from vce.contract import encode, key, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVID = HERE / "evidence"


def draw(*address):
    return int.from_bytes(sha256(("/".join(map(str, ("013B/v1", *address)))).encode()).digest(), "big")


def source_bit(k, a, b, c):
    return [(a+b+c >= 2), (b if a else c), a^b^c][k]


def table(group, split, j, attempt):
    addr = (group, split, j, attempt)
    kind = (group+1) % 4 if split=="test" and j>=4 else group
    if kind==3 or draw(*addr, "mix")%4==0:
        return draw(*addr, "uniform") % 65536
    wires = sorted(range(4), key=lambda i: draw(*addr,"wire",i))
    gated = draw(*addr,"gate") % 2
    terms = [draw(*addr,"residual",i)%16 for i in range(draw(*addr,"size")%4)]
    out = 0
    for mask in range(16):
        a,b,c,d = [mask>>i&1 for i in wires]
        y = int(source_bit(kind,a,b,c)) & (d if gated else 1)
        for term in terms:
            y ^= int(mask & term == term)
        out |= y<<mask
    return out


def allocate():
    contexts = [sha256(f"013B/context/{i}".encode()).hexdigest()[:12] for i in range(4)]
    sources = [dict(width=3,bits=2 if k==0 else 1,observations=[
        [x,x.bit_count() if k==0 else int(source_bit(k,x&1,x>>1&1,x>>2&1))] for x in range(8)])
        for k in range(3)]
    history, public, reserved, attempts = [], [], {}, []
    seen = set()
    for split,count in (("history",4),("test",6)):
        for g,context in enumerate(contexts):
            for j in range(count):
                ident = f"{split}-{g}-{j}"
                for retry in range(128):
                    value = table(g,split,j,retry)
                    if value not in seen:
                        break
                else:
                    raise ValueError("allocation cap")
                seen.add(value)
                attempts.append([ident,retry+1])
                if split=="history":
                    history.append(dict(context=context,table=value))
                else:
                    public.append(dict(id=ident,context=context,sweeps=(1,64,1024)[(g+j)%3]))
                    reserved[ident] = value
    data=dict(sources=sources,history=history,public=public,reserved=reserved,draws=attempts)
    return data | {"allocation":{name:key(val) for name,val in data.items()}}


def write(folder, name, value):
    (folder/(name+".json")).write_bytes(encode(value))


if __name__=="__main__":
    for name,value in allocate().items():
        write(EVID,name,value)
