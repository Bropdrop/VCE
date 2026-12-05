"""Private stratified supplier. 014C instance generation is unchanged."""
from hashlib import sha256
from experiments.distinction_014c.supplier import allocate as old_allocate


def salt(seed,address):
    return sha256(bytes.fromhex(seed)+b"/014D/"+address.encode()).digest()


def allocate(seed):
    worlds=[]
    for h in (2,8,16):
        pool,_=old_allocate(salt(seed,f"horizon/{h}").hex())
        for t in (3,4,11):
            # All six long instances in each stratum. No outcomes inspected.
            group=[w for w in pool if w["horizon"]==16 and w["time"]==t]
            for p,w in zip((20,43,65,80,90,105),group,strict=True):
                worlds.append(dict(horizon=h,price=p,time=t,source=w["source"],
                                   target=w["target"][:h]+[w["target"][-1]]))
    order=sorted(range(len(worlds)),key=lambda i:salt(seed,f"order/{i}"))
    worlds=[worlds[i] for i in order]
    commitments=[]
    for i,w in enumerate(worlds):
        seals=[sha256(salt(seed,f"salt/{i}/{j}")+bytes.fromhex(v)).hexdigest()
               for j,v in enumerate(w["source"]+w["target"])]
        commitments.append(dict(horizon=w["horizon"],price=w["price"],seals=seals))
    return worlds,commitments
