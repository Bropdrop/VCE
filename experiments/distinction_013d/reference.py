"""Independent allocation, conjugacy, scalar answers and executable semantics."""
from hashlib import sha256,shake_256
from itertools import permutations
from vce.checker import check
from .wire import encode,key,require

SCHEDULE="AABABAABCDEBCEDAABADABCA"
LOAD=(128,1,64,16,256,4,64,128)


def raw(n,*parts):
    return shake_256("/".join(["013D","v1",*map(str,parts)]).encode()).digest(n)


def conjugacies(table):
    for order in permutations(range(4)):
        mapper=tuple(order.index(i) for i in range(4))
        yield bytes(mapper[table[4*b+s]] for b in (0,1) for s in order),mapper


def canon(t,native=False):
    return (bytes(t),tuple(range(4))) if native else min(conjugacies(t))


def last_byte(role,phase,t,data):
    if role not in ("C","D"):
        return data[0]
    reset=0 if len(set(t[:4]))==1 else 1
    mask=1 if (phase+(role=="D"))%2==0 else 15
    return sum((reset if not (v&mask) else reset^1)*(2**i) for i,v in enumerate(data[:8]))


def verify_allocation(public,registry,alloc):
    require(alloc["public"]==key(public) and alloc["registry"]==key(registry) and len(public)==4,"allocation identity")
    perm=list(permutations(range(4)))
    seen_revisions={}
    draws=[]
    for f,stream in enumerate(public):
        by_role={}
        classes=set()
        for role in "ABCDEF":
            for k in range(128):
                data=raw(10,"machine",f,role,k)
                p,q=(perm[(256*data[i]+data[i+1])%24] for i in (0,2))
                if role in "ABF":
                    t=p+q
                elif role=="E":
                    t=tuple(p[2*(p.index(s)%2)+(b^(data[4]%2))] for b in (0,1) for s in range(4))
                else:
                    t=tuple(data[5]%4 if b==data[4]%2 else p[s] for b in (0,1) for s in range(4))
                c=canon(t)[0]
                ok=c not in classes and (role not in "ABF" or p!=q)
                draws.append([f,role,k,ok])
                if ok:
                    break
            else:
                raise ValueError("allocation cap")
            classes.add(c)
            # Allocation orders permutations by old-to-new maps.
            variants=sorted((m,word) for word,m in conjugacies(t) if word!=bytes(t))
            alt=variants[raw(1,"permutation",f,role)[0]%len(variants)][1]
            for g,word in enumerate((t,alt)):
                rev=raw(10,"revision",f,role,g).hex()
                by_role[role,g]=rev
                seen_revisions[rev]=list(word)
        require(stream["source"]==[by_role["A",0],by_role["F",0]] and len(stream["jobs"])==24,"source offers")
        for j,(role,job) in enumerate(zip(SCHEDULE,stream["jobs"],strict=True)):
            phase=j//8
            v=by_role[role,int(phase==1)]
            hist=[last_byte(role,phase,seen_revisions[v],raw(8,"history",f,j,i)) for i in range(16)]
            require(job==dict(revision=v,n=LOAD[(f+j+phase)%8],generation=phase,host=(0,1,1,0)[j%4],history=hist),
                    "contract allocation")
    require(seen_revisions==registry and alloc["draws"]==draws,"registry or allocation draws")


def truth(t,width):
    states=[[i] for i in range(4)]
    for _ in range(width):
        states=[[t[s+4*b] for s in stage for b in range(2)] for stage in states]
    code=bytes(x for row in states for x in row)
    return code,bytes(col[0] if len(set(col))==1 else 255 for col in zip(*states))


def service_oracle(f,j,job,t,commitment):
    packet_hash=sha256()
    answers=bytearray()
    _,g4=truth(t,4)
    _,g8=truth(t,8)
    unresolved4=unresolved8=0
    for i in range(job["n"]):
        data=raw(264,"packet",f,j,i)
        s=data[0]&3
        suffix=last_byte(SCHEDULE[j],j//8,t,data[256:])
        payload=data[1:256]+bytes([suffix])
        packet_hash.update(bytes([s])+payload)
        for byte in payload:
            for shift in (7,6,5,4,3,2,1,0):
                s=t[4*((byte>>shift)%2)+s]
        answers.append(s)
        unresolved4+=g4[suffix%16]==255
        unresolved8+=g8[suffix]==255
    require(packet_hash.hexdigest()==commitment,"production input drift")
    return sha256(answers).hexdigest(),unresolved4,unresolved8


def source_price(t,m):
    panel=dict(width=3,bits=2,observations=[[i,v] for i,v in enumerate(t)])
    require(m["terms"]==6 and m["fuel"]==247 and check(panel,m)==list(t),"model proof mismatch")
    search=m["candidates"]*3+m["xor_work"]
    bill=dict(records=len(encode(panel))+len(encode(m)),search=search,construction=64,verification=search+112,
              diagnosis=128,ast_compile=8*(3+sum(2+i.bit_count() for bits in m["outputs"] for i in bits)),
              nibble_replay=1728,proof_write=len(encode(m)))
    require(sum(bill.values())<=15000,"source quote exceeded")
    return {"source_"+k:v for k,v in bill.items()}
