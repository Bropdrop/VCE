"""Evaluator-owned allocation. SHAKE is used only for reproducible finite streams."""
from hashlib import sha256, shake_256
from itertools import permutations
from .wire import EVID, LENGTH, key, require, save

PERMS = tuple(permutations(range(4)))
GROUPS = ("reversible","suffix","intermittent")


def draw(n,*address):
    seed="/".join(map(str,("013C/v1",*address))).encode()
    return shake_256(seed).digest(n)


def machine(group,i,attempt):
    data=draw(12,"machine",group,i,attempt)
    p,q=[PERMS[int.from_bytes(data[k:k+2],"big")%24] for k in (0,2)]
    flip=data[4]&1
    if group=="reversible":
        return list(p+q) if p!=q else None
    if group=="suffix":
        return [p[(2*p.index(s)+(b^flip))%4] for b in range(2) for s in range(4)]
    return [data[5]%4 if b==flip else p[s] for b in range(2) for s in range(4)]


def suffix(meta, data):
    if meta["group"]!="intermittent":
        return data[0]&15
    table=meta["table"]
    reset=int(len(set(table[:4]))!=1)
    denominator=(2,16)[meta["member"]%2]
    return sum((reset if z%denominator==0 else 1-reset)<<i for i,z in enumerate(data[:4]))


def packets(meta, n):
    for slot in range(n):
        raw=draw(LENGTH+5,"held",meta["token"],n,slot)
        payload=raw[1:LENGTH]+bytes([(raw[LENGTH]&240)|suffix(meta,raw[-4:])])
        yield raw[0]&3,payload


def batch_hash(batch):
    digest=sha256()
    for start,payload in batch:
        digest.update(bytes([start])+payload)
    return digest.hexdigest()


def allocate():
    public,meta_rows,draws=[],[],[]
    seen=set()
    for group in GROUPS:
        for i in range(4):
            for attempt in range(128):
                t=machine(group,i,attempt)
                ok=t is not None and tuple(t) not in seen
                draws.append([group,i,attempt,ok])
                if ok:
                    break
            else:
                raise ValueError("allocation exhausted")
            seen.add(tuple(t))
            meta=dict(token=draw(8,"token",group,i).hex(),group=group,member=i,table=t)
            hist=[suffix(meta,draw(4,"history",meta["token"],j)) for j in range(16)]
            public.append(dict(token=meta["token"],table=t,history=hist))
            meta_rows.append(meta)
    hashes={m["token"]:{str(n):batch_hash(packets(m,n)) for n in (1,64,256)} for m in meta_rows}
    return dict(public=public,metadata=meta_rows,allocation=dict(draws=draws,packets=hashes,
                public_hash=key(public),metadata_hash=key(meta_rows)))


if __name__=="__main__":
    for k,v in allocate().items():
        save(EVID,k,v)
