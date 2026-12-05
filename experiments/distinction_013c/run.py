"""Freeze the cold decisions before evaluator-owned packet streams can be scored."""
from pathlib import Path
from hashlib import sha256
from .wire import ARMS,EVID,HERE,ROOT,LENGTH,encode,key,read,require,save
from .preflight import validate
from .vm import baseline
from .delivery import choose,execute,deliver
from .market import SOURCE_CAP,extra,setup_quote


def check_design():
    text=(HERE/"DESIGN.sha256").read_text()
    for line in text.splitlines():
        h,p=line.split("  ",1)
        require(sha256((ROOT/p).read_bytes()).hexdigest()==h,"frozen design changed: "+p)
    return sha256(text.encode()).hexdigest()


def opportunities(public,metadata):
    # Quantified over every possible reserved packet of this length, using no future telemetry.
    bound=setup_quote("learned")
    floor=sum(extra("learned").values())
    require(4*LENGTH < floor <= bound < 4*LENGTH*256,"two-sided setup bound failed")
    groups={m["token"]:m["group"] for m in metadata}
    certified=[]
    for row in public:
        _,guard=baseline(row["table"])
        reason=groups[row["token"]]
        if reason=="reversible":
            require(all(v==255 for v in guard),"reversible guard")
            certified.extend([[row["token"],1,"loss"],[row["token"],256,"gain"]])
        if reason=="suffix":
            require(255 not in guard,"suffix guard")
            certified.extend([[row["token"],n,"loss"] for n in (1,64,256)])
    require(len(certified)==20,"anchor scope")
    return dict(setup_floor=floor,setup_upper=bound,source_upper=SOURCE_CAP,anchors=certified)


def history_for(arm,public,i):
    if arm in ("adaptive","source_free","rotated"):
        return public[(i+(arm=="rotated"))%len(public)]["history"]
    return []


def freeze(folder):
    public=read(folder,"public")
    allocation=read(folder,"allocation")
    require(key(public)==allocation["public_hash"],"changed public observations")
    opportunity=read(folder,"opportunities")
    validate(public,read(folder,"metadata"),opportunity)
    plans=[]
    for i,r in enumerate(public):
        nib,last=baseline(r["table"])
        for n in (1,64,256):
            plans.append(dict(token=r["token"],n=n,choices={arm:choose(arm,n,nib,last,history_for(arm,public,i))
                              for arm in ARMS}))
    save(folder,"decisions",plans)
    save(folder,"freeze",dict(design=check_design(),allocation=key(allocation),opportunities=key(opportunity),decisions=key(plans)))


def score(folder,clock=False):
    from .allocation import packets,batch_hash
    import time
    alloc=read(folder,"allocation")
    public,meta,plans=[read(folder,k) for k in ("public","metadata","decisions")]
    require(read(folder,"freeze")==dict(design=check_design(),allocation=key(alloc),opportunities=key(read(folder,"opportunities")),decisions=key(plans)),
            "invalid decision freeze")
    require(key(meta)==alloc["metadata_hash"] and key(public)==alloc["public_hash"],"changed allocation")
    rows=[]
    times={a:0 for a in ARMS}
    for j,p in enumerate(plans):
        i=j//3
        n=p["n"]
        t=public[i]["table"]
        batch=list(packets(meta[i],n))
        require(batch_hash(batch)==alloc["packets"][p["token"]][str(n)],"changed reserved requests")
        nib,last=baseline(t)
        receipts={m:execute(t,n,nib,last,m,batch) for m in ("base","learned","direct")}
        actions={}
        for a in ARMS[j%len(ARMS):]+ARMS[:j%len(ARMS)]:
            d=p["choices"][a]
            start=time.perf_counter_ns() if clock else 0
            release,bill=deliver(t,n,a,history_for(a,public,i),batch,d)
            if clock:
                times[a]+=time.perf_counter_ns()-start
            require(release==receipts[d["mode"]],"cold replay mismatch")
            actions[a]=dict(mode=d["mode"],decision_bill=bill,total=sum(bill.values())+sum(release["costs"].values()))
        rows.append(dict(token=p["token"],n=n,receipts=receipts,arms=actions))
    if not clock:
        save(folder,"execution",rows)
    return times


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("freeze","score"))
    if p.parse_args().phase=="freeze":
        save(EVID,"opportunities",opportunities(read(EVID,"public"),read(EVID,"metadata")))
        freeze(EVID)
    else:
        score(EVID)
