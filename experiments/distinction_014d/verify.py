"""Independent check of purchases, model value, true outcomes, code residency and invoices."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.distinction_014c.verify import classes,asset,bits,values,decision,forecast,require,RAW

HERE=Path(__file__).resolve().parent
OLD=HERE.with_name("distinction_014c")
VCE=HERE.parents[1]/"vce"
MODES=("direct","deep","hand","guard","inline","history")
WORK={"startup","decision","refinement","schedule","execution","deep_work"}


def footprint(mode):
    files=[HERE.with_name("distinction_014a")/n for n in ("gate.py","machine.py")]
    files.extend([HERE.with_name("distinction_014b")/"policy.py",OLD/"engine.py",OLD/"forecast.py"])
    if mode in ("guard","hand","inline"):
        files.extend([VCE/"acquisition.py",HERE/"bridge.py"])
    if mode in ("guard","inline"):
        files.extend([VCE/"guard_vm.py",VCE/"guard_version.py",VCE/"acquisition.vdr"])
    if mode=="history":
        files.append(HERE/"shortcut.py")
    return 6+sum(p.stat().st_size for p in files)


def advice(mode,h,p,j,panels,calls,limit):
    if mode in ("direct","deep","history"):
        ref="planner" if mode=="deep" else "direct"
        if mode=="history" and h>=16 and p>=90:
            ref="switch4"
        d=decision(ref,h,p,j,panels)
        return d,int(ref=="planner" and d["status"]!="outside_forecast")
    ids=classes(panels)
    n=len(panels)
    # Group order in the implementation comes from consecutive one/zero splits.
    tuples=list(zip(*(bits(v) for v in panels))) if panels else [()]*256
    cnt=Counter(tuples)
    sizes=[cnt[s] for s in sorted(cnt,reverse=True)]
    base,times,scores=forecast(h,p,j,n,len(set(ids)),"direct")
    full,_,future=forecast(h,p,j,n,len(set(ids)),"planner")
    fee=256 if calls else 256+1558+1+(h-j+1)*98
    actual,reason,invoked=base,None,0
    if n==j and j and sorted(sizes)!=[32]*4+[64]*2:
        actual,reason,fee="wait","outside_forecast",0
    elif n!=j:
        reason,fee="missing_prefix",0
    elif mode=="inline":
        actual,reason=full,"inline"
    else:
        if mode=="guard":
            worth=future[base]-min(future.values())>35*len(times)*fee
            skip="skip_by_program"
        else:
            end=next((s for s in (3,4) if j<s<h),h)
            floor=sum(12700*(min(end,t)-j)+5000*(t<=end) for t in times)
            worth=(end!=h and base!="harvest" and scores[base]>35*(floor+len(times)*fee))
            skip="skip_by_bound"
        if worth and calls<limit:
            actual,reason,invoked=full,"invoked",1
        else:
            reason="budget_exhausted" if worth else skip
    return dict(action=actual,reason=reason,quote=fee,retained=n,sizes=sizes),invoked


def audit_session(world,mode,trace,limit=3):
    h,p=world["horizon"],world["price"]
    require(len(trace)==h+1,"release count")
    image=footprint(mode)
    active,action,panels=RAW,"wait",[]
    pending=source_index=calls=0
    for j,step in enumerate(trace):
        events,out=step["events"],step["release"]
        require(out["kind"]=="release" and out["job"]==j,"release order")
        bill=Counter()
        if j==0:
            bill.update(image_delivery=image,image_install=image)
            if mode in ("guard","inline"):
                bill["artifact_check_read"]=(VCE/"acquisition.vdr").stat().st_size
        d=None
        before=bool(calls)
        invoke=0
        if active==RAW and j<h and j in (0,3,4):
            d,invoke=advice(mode,h,p,j,panels,calls,limit)
            action=d["action"]
            bill["decision_read"]+=pending
        calls+=invoke
        loaded=bool(calls)
        require((out["deep_calls"],out["loaded_before"],out["loaded_after"])==(invoke,before,loaded),
                "false planner trace")
        optional=(OLD/"planning.py").stat().st_size if loaded else 0
        if loaded and not before:
            bill.update(planner_delivery=optional,planner_install=optional)

        def retain(vec):
            nonlocal pending,active
            old=pending
            panels.append(vec)
            ids=classes(panels)
            k=len(set(ids))
            require(k<=8,"partition promise")
            if k==8:
                active=asset(ids)
                panels.clear()
                pending=0
            else:
                pending=1+32*(len(panels)+k)
            installed=137 if k==8 else 0
            bill.update(history_read=old,history_write=pending,history_retire=int(bool(old)),
                        asset_install=installed,asset_delivery=installed)

        for event in events[:-1]:
            require(d is not None and action=="buy" and active==RAW and source_index<3,"source access")
            require(event==dict(request=dict(kind="source",job=j,index=source_index,decision=d),
                                answer=world["source"][source_index]),"source evidence")
            retain(event["answer"])
            source_index+=1
            bill.update(source_labels=256*p,source_input=32)
        require(not (d and action=="buy" and active==RAW),"incomplete buy")
        use=active if j<h else RAW
        codes=values(bytes.fromhex(use[0]))
        xs=sorted(codes.index(c) for c in set(codes))
        truth=bits(world["target"][j])
        expected=dict(kind="target",job=j,xs=xs,artifact=use,decision=d)
        require(events[-1]==dict(request=expected,answer=[truth[x] for x in xs]),"target decision or labels")
        result=bytes.fromhex(out["readout"])
        v=int.from_bytes(result,"little")
        require(len(result)*8==len(xs) and tuple((v>>c)&1 for c in codes)==truth,"false release")
        served=(8,64,512,64)[j%4]
        require(out["served"]==served and out["service"]==sha256(bytes(
            truth[(73*i+19*j)%256] for i in range(served))).hexdigest(),"service")
        if j<h and use==RAW and action=="harvest":
            retain(world["target"][j])
        require(out["active"]==active and out["pending"]==pending,"state")
        live=image+optional+(137 if active!=RAW else 0)+pending+len(result)
        bill.update(target_labels=43*len(xs),target_input=len(xs)//8,readout_install=len(result),
                    readout_delivery=len(result),rent=(live+7)//8,
                    retire=1+(1+int(active!=RAW)+int(bool(pending))+int(loaded))*(j==h))
        got=out["bill"]
        require(all(type(x)==int and x>=0 for x in got.values()) and
                {k:v for k,v in got.items() if k not in WORK}==dict(bill),"material invoice")
        require((got.get("deep_work",0)>0)==bool(invoke) and got.get("deep_work",0)<=256,"deep work")
        require(all(got.get(k,0)>0 for k in ("decision","schedule","execution")),"missing work")


def verify(opening,commits,runs):
    worlds=opening["worlds"]
    require(len(worlds)==len(commits)==len(runs)==54,"fleet count")
    cells=Counter()
    for i,(w,c,arms) in enumerate(zip(worlds,commits,runs,strict=True)):
        h,p,t=w["horizon"],w["price"],w["time"]
        cells[h,p,t]+=1
        require(len(w["source"])==3 and len(w["target"])==h+1,"world size")
        seals=[]
        for j,v in enumerate(w["source"]+w["target"]):
            salt=sha256(bytes.fromhex(opening["seed"])+f"/014D/salt/{i}/{j}".encode()).digest()
            require(len(bytes.fromhex(v))==32,"vector")
            seals.append(sha256(salt+bytes.fromhex(v)).hexdigest())
        require(c==dict(horizon=h,price=p,seals=seals),"commitment")
        ids=classes(w["source"])
        targets=w["target"][:-1]
        require(sorted(Counter(ids).values())==[32]*8 and len(set(classes(w["source"]+targets)))==8,"world classes")
        require(len({min(int(v,16),((1<<256)-1)^int(v,16)) for v in targets})==h,"repeated readout")
        for j in range(1,h+1):
            require(len(set(classes(targets[:j])))==(2**j if j<3 else (6 if j<t else 8)),"completion")
        delta=[x for x,(a,b) in enumerate(zip(bits(targets[0]),bits(w["target"][-1]))) if a!=b]
        require(len(delta)==1 and delta[0] not in {ids.index(k) for k in set(ids)},"sentinel")
        require(set(arms)==set(MODES),"arm scope")
        for mode in MODES:
            audit_session(w,mode,arms[mode])
        for a,b in zip(arms["inline"],arms["deep"],strict=True):
            require([e["answer"] for e in a["events"]]==[e["answer"] for e in b["events"]]
                    and a["release"]["readout"]==b["release"]["readout"],"inlining equivalence")
    require(cells==Counter({(h,p,t):1 for h in (2,8,16) for p in (20,43,65,80,90,105)
                            for t in (3,4,11)}),"mixture")
