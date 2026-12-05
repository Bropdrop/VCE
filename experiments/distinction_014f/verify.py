"""Independent state, trajectory, economic and certificate replay. No production imports."""
from collections import Counter, deque
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from experiments.distinction_014c.verify import RAW, asset, bits, classes, decision, forecast, require, values

HERE = Path(__file__).resolve().parent
MODES = ("history","direct","deep","embedded","exact","reset","carry")
ACTIONS = ("wait","harvest","buy")


def encoded(value):
    return (json.dumps(value,separators=(",",":"),sort_keys=True)+"\n").encode()


@lru_cache(maxsize=679)
def reference(h,j,p):
    _,ts,scores = forecast(h,p,j,j,6 if j else 1,"planner")
    vals = [scores[a] for a in ACTIONS]
    return [j,len(ts),vals],vals.index(min(vals))


def path(h,j,p):
    return [reference(h,z,p) for z in (4,3,0) if j<=z<h]


@lru_cache(maxsize=679)
def interval(h,j,p):
    winners = [w for _,w in path(h,j,p)]
    def same(q):
        return [w for _,w in path(h,j,q)]==winners
    lo,hi=p,p
    while lo>16 and same(lo-1):
        lo-=1
    while hi<112 and same(hi+1):
        hi+=1
    return bytes((h,j,lo,hi,winners[-1])).hex()


def verify_worlds(opening,commits):
    seed,hosts = opening["seed"],opening["hosts"]
    require(len(hosts)==len(commits)==2 and len(bytes.fromhex(seed))==32,"host scope")
    for i,(host,seals) in enumerate(zip(hosts,commits,strict=True)):
        require(len(host)==len(seals)==72,"fleet scope")
        def draw(tag):
            return int.from_bytes(sha256(bytes.fromhex(seed)+b"/014F/"+tag.encode()).digest())
        centre = 24+draw(f"{i}/centre")%81
        for f,(w,c) in enumerate(zip(host,seals,strict=True)):
            phase,k = divmod(f,18)
            h,p,t = w["horizon"],w["price"],w["time"]
            expected_h = (8,2)[k%2] if phase==1 else 16
            offset = ((0,0,3,-3,4,-4) if phase==3 else (0,0,1,-1,2,-2))[k%6]
            expected_p = (16+draw(f"{i}/1/{k}/price")%97 if phase==1 else
                          (128-centre if phase==2 else centre)+offset)
            require((h,p)==(expected_h,expected_p),"contract schedule")
            salt=sha256(bytes.fromhex(seed)+f"/014F/seal/{i}/{f}".encode()).digest()
            require(sha256(salt+encoded(w)).hexdigest()==c,"sealed workload")
            src,targets = w["source"],w["target"]
            require(len(src)==3 and len(targets)==h+1 and all(len(bytes.fromhex(x))==32 for x in src+targets),"world size")
            ids=classes(src)
            require(sorted(Counter(ids).values())==[32]*8 and len(set(classes(src+targets[:-1])))==8,"family promise")
            for j in range(1,h+1):
                require(len(set(classes(targets[:j])))==(2**j if j<3 else 6 if j<t else 8),"world timing")
            diff=[x for x,(v,y) in enumerate(zip(bits(targets[0]),bits(targets[-1]))) if v!=y]
            require(len(diff)==1 and diff[0] not in {ids.index(v) for v in set(ids)},"unrestricted sentinel")
        for f in range(0,72,18):
            require(Counter(w["time"] for w in host[f:f+18])=={3:6,4:6,11:6},"hidden completion strata")


class MemoryAudit:
    def __init__(self,mode):
        self.mode=mode
        self.rules=[]
        self.recent=deque(maxlen=8)
        self.seen=set()
        self.installs=[]
        self.transfers=[]

    def size(self):
        return len(self.rules)*(4 if self.mode=="exact" else 5)+3*len(self.recent)

    def start(self,f,stats,bill):
        self.f=f
        self.calls=self.checks=0
        self.stats=stats
        self.bill=bill
        if self.mode=="reset":
            bill["memory_retire"]+=len(self.rules)
            self.rules.clear()

    def observe(self,h,j,p,event):
        mode,stats,bill=self.mode,self.stats,self.bill
        left=71-self.f
        if mode=="exact":
            key=(h,j,p)
            bill["memory_read"]+=4
            hit=key in self.rules
            if not hit:
                if len(self.rules)==24:
                    self.rules.pop(0)
                    bill["memory_retire"]+=1
                self.rules.append(key)
                bill["memory_install"]+=4
                self.calls+=1
            kind="hit" if hit else "install"
            require(event==dict(kind=kind,j=j),"point cache")
            stats[kind]+=1
            return
        for rule,origin in self.rules:
            bill["memory_read"]+=5
            rh,rj,lo,hi,act=bytes.fromhex(rule)
            if (h,j)==(rh,rj) and lo<=p<=hi:
                require(event==dict(j=j,kind="hit",rule=rule),"unearned or omitted interval hit")
                require(ACTIONS[act]==ACTIONS[reference(h,j,p)[1]],"wrong hit action")
                stats["hit"]+=1
                if origin["price"]!=p:
                    stats["different_from_anchor"]+=1
                if p not in self.seen and origin["fleet"]<self.f:
                    stats["new_host_price_later_fleet"]+=1
                    self.transfers.append(dict(fleet=self.f,price=p,checkpoint=j,action=ACTIONS[act],origin=origin.copy()))
                origin["hits"]+=1
                break
        else:
            self.calls+=1
            raw=interval(h,j,p)
            _,_,lo,hi,act=bytes.fromhex(raw)
            trace=[v for v,_ in path(h,j,p)]
            matches=sum(a==h and b==j and lo<=q<=hi for a,b,q in self.recent)
            uses=left*matches//8
            value,cost=uses*24*len(trace),90*len(trace)+10+5*left
            if len(self.rules)==24 or left*24*len(trace)<=cost:
                kind="decline"
            elif matches==0 or value<=cost:
                kind="defer"
            else:
                kind="install"
            require(event==dict(kind=kind,j=j,rule=raw,trace=trace,matches=matches,uses=uses,value=value,cost=cost),
                    "paid trace, maximal interval or retention decision")
            bill["memory_read"]+=3*len(self.recent)
            stats[kind]+=1
            if kind=="install":
                require(all(reference(h,j,q)[1]==act for q in range(lo,hi+1)),"certified interval")
                origin=dict(fleet=self.f,price=p,rule=raw,hits=0)
                self.rules.append((raw,origin))
                self.installs.append(origin)
                self.checks+=1
                bill["memory_install"]+=5
                stats["certified_prices_with_multiplicity"]+=hi-lo+1
        if len(self.recent)==8:
            bill["memory_retire"]+=1
        self.recent.append((h,j,p))
        bill["memory_install"]+=3


def fleet(w,row,mem,work,counters,image_bytes):
    h,p=w["horizon"],w["price"]
    log=iter(row["events"])
    proposals=iter(row["end"]["events"])
    mode,bill,stats=mem.mode,mem.bill,mem.stats
    active,panels,pending,action=RAW,[],0,"wait"
    source=0
    def append(vec):
        nonlocal pending,panels,active
        old=pending
        panels.append(vec)
        ids=classes(panels)
        k=len(set(ids))
        require(k<=8,"partition promise")
        if k==8:
            active=asset(ids)
            panels=[]
            pending=0
            bill.update(asset_install=137,asset_delivery=137)
        else:
            pending=1+32*(len(panels)+k)
        bill.update(history_read=old,history_write=pending,history_retire=int(bool(old)))

    bill["wire"]+=len(encoded([h,p,71-mem.f]))
    for j in range(h+1):
        chosen=None
        if active==RAW and j<h and j in (0,3,4):
            baseline="direct" if mode in ("history","direct") else "planner"
            if mode=="history" and h>=16 and p>=90:
                baseline="switch4"
            d=decision(baseline,h,p,j,panels)
            chosen=action=d["action"]
            bill["decision_read"]+=pending
            if mode in ("exact","reset","carry") and d["status"]=="prefix":
                mem.observe(h,j,p,next(proposals,None))
            elif mode in ("deep","exact","reset","carry") and d["status"] in ("prefix","missing_prefix"):
                mem.calls+=1
        while chosen=="buy" and active==RAW:
            require(source<3,"source cap")
            q=dict(kind="source",job=j,index=source,action=chosen)
            answer=w["source"][source]
            require(next(log,None)==dict(request=q,answer=answer),"source receipt")
            bill.update(wire=len(encoded(q))+len(encoded(answer)),source_labels=256*p,source_input=32)
            append(answer)
            source+=1
        use=active if j<h else RAW
        codes=values(bytes.fromhex(use[0]))
        xs=sorted(codes.index(c) for c in set(codes))
        truth=bits(w["target"][j])
        ys=[truth[x] for x in xs]
        q=dict(kind="target",job=j,action=chosen,xs=xs,artifact=use)
        require(next(log,None)==dict(request=q,answer=ys),"target receipt or action")
        out=next(log,None)
        require(out and out["kind"]=="release" and out["job"]==j,"release order")
        blob=bytes.fromhex(out["readout"])
        v=int.from_bytes(blob,"little")
        require(len(blob)*8==len(xs) and tuple((v>>c)&1 for c in codes)==truth,"false protected release")
        count=(8,64,512,64)[j%4]
        require(out["served"]==count and out["service"]==sha256(bytes(truth[(73*i+19*j)%256] for i in range(count))).hexdigest(),"served output")
        if use==RAW and j<h and action=="harvest":
            append(w["target"][j])
        require(out["pending"]==pending and out["active"]==active,"deployment state")
        live=image_bytes+mem.size()+pending+(137 if active!=RAW else 0)+len(blob)
        bill.update(wire=len(encoded(q))+len(encoded(ys))+len(encoded(out)),target_labels=43*len(xs),
                    target_input=len(xs)//8,readout_install=len(blob),readout_delivery=len(blob),
                    rent=(live+7)//8,retire=1+(int(active!=RAW)+int(bool(pending)))*(j==h))
    require(next(log,None) is None and next(proposals,None) is None and
            row["end"]["kind"]=="end" and row["end"]["memory"]==mem.size(),"coverage or memory")
    require(counters=={k:v for k,v in dict(planner=mem.calls,install_check=mem.checks).items() if v},"executed planner/check count")
    require(work and all(type(v) is int and v>0 for v in work.values()),"missing execution charges")
    bill.update(wire=len(encoded(row["end"])),execution=sum(work.values()))
    stats["paid_calls"]+=mem.calls
    mem.seen.add(p)


def assess(opening,commits,runs,images):
    verify_worlds(opening,commits)
    require(len(runs)==2 and set(images)==set(MODES),"arm coverage")
    result={}
    for mode in MODES:
        image=images[mode]
        bills,stats=Counter(),Counter()
        phases=[Counter() for _ in range(4)]
        costs=[]
        histories=[]
        for i,(worlds,host) in enumerate(zip(opening["hosts"],runs,strict=True)):
            require(set(host)==set(MODES),"host arms")
            arm=host[mode]
            mem=MemoryAudit(mode)
            work=arm["meter"]["work"]
            counted=arm["meter"]["calls"]
            require(set(work)=={str(i) for i in range(-1,72)} and set(counted)<=set(work)-{"-1"},"meter scope")
            require(all(set(row)<=set(image["members"]) for row in work.values()),"unshipped code")
            require(len(arm["fleets"])==72,"deployment length")
            for f,(w,row) in enumerate(zip(worlds,arm["fleets"],strict=True)):
                b,s=Counter(),Counter()
                if f==0:
                    b.update(delivery=image["bytes"],install=image["bytes"],digest_read=image["bytes"],
                             initialization=sum(work["-1"].values()))
                mem.start(f,s,b)
                fleet(w,row,mem,work[str(f)],counted.get(str(f),{}),image["bytes"])
                if f==71:
                    b["retire"]+=1+len(mem.rules)+len(mem.recent)
                bills.update(b)
                stats.update(s)
                phases[f//18].update(s)
                costs.append(sum(b.values()))
            histories.append(dict(installs=mem.installs,novel_hits=mem.transfers))
        prep=sum(image["bill"].values())
        result[mode]=dict(bytes=image["bytes"],preparation=prep,recurring=sum(costs),total=prep+sum(costs),
                          phases=phases,decision_counts=stats,invoice=bills,fleet_ticks=costs,hosts=histories)
    cheapest=min((m for m in MODES if m!="carry"),key=lambda m:result[m]["total"])
    cap=result["carry"]["decision_counts"]["new_host_price_later_fleet"]>0
    releases=sum(w["horizon"]+1 for host in opening["hosts"] for w in host)
    return dict(arms=result,cheapest_control=cheapest,capability=cap,
                economic_success=cap and result["carry"]["total"]<result[cheapest]["total"],
                excess_vs_cheapest=result["carry"]["total"]-result[cheapest]["total"],
                hosts=2,fleets=144,releases_per_arm=releases,checked_cases_per_arm=256*releases)
