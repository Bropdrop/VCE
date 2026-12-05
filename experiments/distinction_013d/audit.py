"""Pure state-machine audit of evidence. No imports from controller, compiler or file store."""
from collections import Counter
from hashlib import sha256
from .reference import canon,truth,verify_allocation,service_oracle,source_price
from .wire import HERE,ROOT,ARMS,encode,key,read,require


def image(names):
    return sum((ROOT/n).stat().st_size for n in names)


def program_image(learn):
    paths=["experiments/distinction_013d/"+n+".py" for n in ("backend","storage","pricing","policy","operator","wire")]
    paths+=["experiments/distinction_013c/"+n+".py" for n in ("vm","gate","wire")]+["vce/contract.py"]
    if learn:
        paths+=["experiments/distinction_013d/origin.py","vce/engine.py","vce/checker.py",
                "experiments/distinction_013a/tariff.py"]
    return image(paths)


def transitions(f,arm,stream,events,models,plans,registry,oracle,assets):
    versions=set()
    intermediates=set()
    provenance=set()
    trust=set()
    central=[]
    hosts={}
    bases={}
    native=arm in ("hand","never")
    learned=arm.startswith("learn")
    capacity={"learn_rebuild_locked":0,"direct_rebuild":0,"never":0,"direct_roomy":6,"hand":12}.get(arm,2)
    seeded=arm in ("learn_keep","learn_rebuild_locked","direct_locked","direct_seed")
    locked=arm in ("direct_locked","learn_rebuild_locked")
    jobs=([(v,None) for v in stream["source"]] if seeded else [])+[(j["revision"],j) for j in stream["jobs"]]
    require(len(jobs)==len(events) and len(plans[arm])==24,"event scope")
    generation=-1
    j=-1
    for index,((v,job),log) in enumerate(zip(jobs,events,strict=True)):
        t,p=canon(registry[v],native)
        label=t.hex()
        io=Counter()
        bill=dict(registry_checks=12)
        if index==0:
            bill["controller_image"]=program_image(learned)
        queries=[]
        if v not in versions:
            queries=list(map(list,enumerate(registry[v])))
            versions.add(v)
            bill.update(observations=344,binding=8 if native else 584)
        if label not in intermediates:
            intermediates.add(label)
            bill["nibble_build_check"]=1728
        available="build"
        answer=scans=None
        h=None
        if job is None:
            d=dict(buy=True,samples=0,work=1)
            bill["source_export"]=1280
        else:
            j+=1
            n=job["n"]
            h=job["host"]
            if generation!=job["generation"]:
                if hosts or bases:
                    io["deletes"]+=len(hosts)+len(bases)
                hosts.clear()
                bases.clear()
                generation=job["generation"]
                vm=image(["experiments/distinction_013c/vm.py","experiments/distinction_013d/backend.py",
                          "experiments/distinction_013d/storage.py","experiments/distinction_013c/gate.py"])
                bill["host_start"]=2*(128+vm)
            available=("resident" if hosts.get(h)==label else "peer" if label in hosts.values() else
                       "central" if label in central else "build")
            _,s4=truth(t,4)
            _,s8=truth(t,8)
            if native:
                d=dict(buy=arm=="hand" and 255 in s4,work=16 if arm=="hand" else 1,samples=0)
            else:
                add=capacity>0 and label not in central
                cost=16680 if available=="build" else 2608
                if available!="resident":
                    cost+=5176
                if add:
                    cost+=1288+8*(len(central)==capacity)
                extra=1320*((h not in hosts)+int(add and len(central)<capacity))+40*(label not in trust)
                cost+=(extra+7)//8
                cost-=208+168*(bases.get(h)!=label)+15*(h not in bases)
                cost+=15000*(learned and label not in provenance)
                if locked:
                    cost=plans["learn_keep"][j]["threshold"]
                u=sum(s4[x%16]==255 for x in job["history"])
                w=sum(s8[x]==255 for x in job["history"])
                benefit=256*n*(6*u-2*w)
                d=dict(buy=benefit>16*cost,threshold=cost,benefit_numerator=benefit,samples=16,work=40+9*u)
            require(d==plans[arm][j],"decision or price quote")
            answer,u4,u8=oracle[j]
            scans=u8 if d["buy"] else u4
            bill["execution"]=5*n+256*scans*(2 if d["buy"] else 6)
            bill["state_translation"]=0 if native else 2*n

        if d["buy"]:
            src=available
            if src=="build":
                if learned and label not in provenance:
                    require(label in models,"missing model")
                    bill.update(source_price(t,models[label]))
                    provenance.add(label)
                trust.add(label)
                block,last=truth(t,8)
                blob=block+last
                assets[label]=dict(blob=blob.hex(),seal=sha256(b"013D/byte-v1/MSB/state-major/"+t+blob).hexdigest())
                bill["byte_build_check"]=16680
            else:
                io.update(dict(reads=1,read_bytes=1280,auth_bytes=1320))
            if capacity:
                if label in central:
                    central.remove(label)
                else:
                    if len(central)==capacity:
                        central.pop(0)
                        io.update(dict(evictions=1,deletes=1))
                    io.update(dict(writes=1,write_bytes=1280))
                central.append(label)
            if h is not None and src!="resident":
                hosts[h]=label
                io.update(dict(writes=1,write_bytes=1280,shipped=1280,reads=1,read_bytes=1280,auth_bytes=1320))
        else:
            src="none"
            if bases.get(h)!=label:
                bases[h]=label
                io.update(dict(writes=1,write_bytes=80,shipped=80))
            io.update(dict(reads=1,read_bytes=80,auth_bytes=120))
        sizes=dict(versions=30*len(versions),intermediates=88*len(intermediates),
                   provenance=sum(len(encode(models[k])) for k in provenance),trust=40*len(trust),
                   central=1320*len(central),hosts=1320*len(hosts)+120*len(bases))
        bill.update(sampling=44*d["samples"],decision=d["work"]+len(encode(d)),
                    io_ops=8*sum(io[k] for k in ("reads","writes","deletes")),
                    io_bytes=sum(io[k] for k in ("read_bytes","write_bytes","auth_bytes","shipped")),
                    cache_control=12+4*io["evictions"],event_receipt=96,rent=(sum(sizes.values())+7)//8)
        expected=dict(revision=v,key=label,perm=list(p),queries=queries,choice=d,source=src,central=list(central),
                      hosts={str(k):x for k,x in hosts.items()},io=dict(io),bytes=sizes,bill=bill,answers=answer,scans=scans)
        if index+1==len(events):
            closed=len(hosts)+len(bases)+len(central)
            expected["closed_files"]=closed
            bill["decommission"]=8*(1+closed)
        require(expected==log,f"fleet {f} arm {arm} event {index}: trace, release or invoice")
    require(provenance==set(models),"unearned models")


def verify(folder):
    public,registry,allocation,plans,freeze,logs,artifacts=[read(folder,n) for n in
        ("public","registry","allocation","decisions","freeze","execution","artifacts")]
    verify_allocation(public,registry,allocation)
    require(freeze==dict(design=sha256((HERE/"DESIGN.sha256").read_bytes()).hexdigest(),
                         decisions=key(plans),allocation=key(allocation)),"selection freeze")
    require(len(logs)==len(plans)==len(allocation["packets"])==4,"fleet scope")
    expected={}
    for f,(s,plan,fleet) in enumerate(zip(public,plans,logs,strict=True)):
        require(set(plan)==set(fleet)==set(ARMS) and len(allocation["packets"][f])==24,"arm or commitment scope")
        oracle=[service_oracle(f,j,job,registry[job["revision"]],allocation["packets"][f][j])
                for j,job in enumerate(s["jobs"])]
        for a in ARMS:
            v=fleet[a]
            transitions(f,a,s,v["events"],v["models"],plan,registry,oracle,expected)
    require(expected==artifacts,"instruction catalogue")
