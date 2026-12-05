"""Precommitted development workload allocator. Never included in a controller."""
from hashlib import sha256
from experiments.distinction_014c.supplier import allocate


def workloads(seed):
    def draw(tag):
        return sha256(bytes.fromhex(seed)+b"/014F/"+tag.encode()).digest()

    hosts = []
    for host in range(2):
        centre = 24+int.from_bytes(draw(f"{host}/centre"))%81
        fleets = []
        for phase in range(4):
            batch,_ = allocate(draw(f"{host}/{phase}/batch").hex())
            pool = [w for w in batch if w["horizon"]==16]
            if len(pool)!=18:
                raise ValueError("wrong source batch")
            for i,w in enumerate(pool):
                h = 16
                offset = (0,0,1,-1,2,-2)[i%6]
                if phase==1:
                    h = (8,2)[i%2]
                    price = 16+int.from_bytes(draw(f"{host}/{phase}/{i}/price"))%97
                elif phase==2:
                    price = 128-centre+offset
                elif phase==3:
                    price = centre+(0,0,3,-3,4,-4)[i%6]
                else:
                    price = centre+offset
                fleets.append(dict(horizon=h,price=price,time=w["time"],source=w["source"],
                                   target=w["target"][:h]+w["target"][-1:]))
        hosts.append(fleets)
    return hosts
