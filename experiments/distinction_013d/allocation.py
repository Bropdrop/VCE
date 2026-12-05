"""Fixture owner; cache and admission code receive no role names or unseen packet contents."""
from hashlib import shake_256,sha256
from itertools import permutations
from .wire import EVID,PHASES,HORIZONS,key,save,require

PERMS=list(permutations(range(4)))


def noise(n,*parts):
    return shake_256("/".join(map(str,("013D/v1",*parts))).encode()).digest(n)


def renamed(t,p):
    return [p[t[4*b+p.index(s)]] for b in range(2) for s in range(4)]


def make(f,role,trial):
    b=noise(10,"machine",f,role,trial)
    p,q=[PERMS[int.from_bytes(b[i:i+2],"big")%24] for i in (0,2)]
    if role in "ABF":
        return list(p+q) if p!=q else None
    if role=="E":
        return renamed([(2*s+(bit^(b[4]&1)))%4 for bit in range(2) for s in range(4)],p)
    return [b[5]%4 if bit==b[4]%2 else p[s] for bit in range(2) for s in range(4)]


def suffix(role,phase,table,data):
    if role not in "CD":
        return data[0]
    reset=int(len(set(table[:4]))!=1)
    mod=(2,16)[(int(role=="D")+phase)%2]
    return sum((reset if b%mod==0 else 1-reset)<<i for i,b in enumerate(data[:8]))


def packets(f,j,n,role,table):
    for slot in range(n):
        data=noise(264,"packet",f,j,slot)
        yield data[0]%4,data[1:256]+bytes([suffix(role,j//8,table,data[-8:])])


def packet_hash(batch):
    h=sha256()
    for s,p in batch:
        h.update(bytes([s])+p)
    return h.hexdigest()


def allocate():
    public=[]
    registry={}
    draws=[]
    commitments=[]
    for f in range(4):
        seen=set()
        versions={}
        for role in "ABCDEF":
            for k in range(128):
                t=make(f,role,k)
                token=min(tuple(renamed(t,p)) for p in PERMS) if t else None
                ok=token is not None and token not in seen
                draws.append([f,role,k,ok])
                if ok:
                    break
            else:
                raise ValueError("allocation cap")
            seen.add(token)
            alternatives=[p for p in PERMS if renamed(t,p)!=t]
            p=alternatives[noise(1,"permutation",f,role)[0]%len(alternatives)]
            for g,row in enumerate((t,renamed(t,p))):
                version=noise(10,"revision",f,role,g).hex()
                require(version not in registry,"revision collision")
                registry[version]=row
                versions[role,g]=version
        jobs=[]
        seals=[]
        for j,role in enumerate("".join(PHASES)):
            phase=j//8
            v=versions[role,int(phase==1)]
            n=HORIZONS[(j+phase+f)%8]
            history=[suffix(role,phase,registry[v],noise(8,"history",f,j,i)) for i in range(16)]
            jobs.append(dict(revision=v,n=n,history=history,host=(0,1,1,0)[j%4],generation=phase))
            seals.append(packet_hash(packets(f,j,n,role,registry[v])))
        public.append(dict(source=[versions["A",0],versions["F",0]],jobs=jobs))
        commitments.append(seals)
    return dict(public=public,registry=registry,allocation=dict(public=key(public),registry=key(registry),
                draws=draws,packets=commitments))


if __name__=="__main__":
    for n,v in allocate().items():
        save(EVID,n,v)
