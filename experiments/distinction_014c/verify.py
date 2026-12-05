"""Independent population semantics, information boundary, quote and tariff verification."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256,shake_256
from pathlib import Path
from experiments.distinction_014a.audit import bits, values, require

HERE=Path(__file__).resolve().parent
A=HERE.with_name("distinction_014a")
B=HERE.with_name("distinction_014b")
MODES=("advance","bootstrap","raw","switch3","switch4","direct","planner")
WORK={"policy","decision","forecast","snapshot","refinement","build","partition_check","fit","release_check","service"}
RAW=["52",""]


def classes(panels):
    signatures=list(zip(*(bits(p) for p in panels))) if panels else [()]*256
    names=list(dict.fromkeys(signatures))
    return tuple(names.index(s) for s in signatures)


def footprint(mode,universal=False):
    files=[A/"gate.py",A/"machine.py",B/"policy.py",HERE/"engine.py"]
    if mode in ("direct","planner") or universal:
        files.append(HERE/"forecast.py")
    if mode=="planner" or universal:
        files.append(HERE/"planning.py")
    return 6+sum(p.stat().st_size for p in files)


def asset(ids):
    require(len(set(ids))==8,"unsupported quotient")
    integer=sum(c<<(3*x) for x,c in enumerate(ids))
    blob=b"L"+integer.to_bytes(96,"little")
    binding=sha256(blob).digest()+bytes(ids.index(i) for i in range(8))
    return [blob.hex(),binding.hex()]


def forecast(h,p,j,n,k,model):
    # Different formulation: condition on each trajectory, cost its realized
    # interval, and take a minimum only within indistinguishable branches.
    times=[t for t in (3,4,11) if n!=j or j<t]
    def invoice(pos,subset,full,six,branch):
        price=Fraction(67,35) if six else 3
        offers={"wait":12000*(h-pos)*len(subset),
                "buy":(5000+price*(256*p+32))*len(subset)}
        end=next((b for b in (3,4) if pos<b<h and branch and full),h)
        probe=0
        left=[]
        for t in subset:
            if full and t<=end:
                probe+=(t-pos)*12700+5000
            else:
                probe+=(end-pos)*12700
                left.append(t)
        if end<h and left:
            probe+=min(invoice(end,left,True,True,True).values())
        offers["harvest"]=probe
        return offers
    fees=invoice(j,times,n==j,k==6,model=="planner")
    scores={key:int(v*35) for key,v in fees.items()}
    choice=min(("wait","harvest","buy"),key=scores.__getitem__)
    return choice,times,scores


def decision(mode,h,p,j,panels):
    k=len(set(classes(panels)))
    status="fixed"
    if mode in ("direct","planner"):
        status="prefix" if len(panels)==j else "missing_prefix"
    if status=="prefix" and j and sorted(Counter(classes(panels)).values())!=[32]*4+[64]*2:
        status,a,t,s="outside_forecast","wait",[],{}
    elif mode in ("direct","planner"):
        a,t,s=forecast(h,p,j,len(panels),k,mode)
    else:
        t,s=[],{}
        a={"raw":"wait","advance":"buy","bootstrap":"harvest",
           "switch3":"buy" if j>=3 else "harvest",
           "switch4":"buy" if j>=4 else "harvest"}[mode]
    return dict(status=status,action=a,times=t,scores=s,retained=len(panels),groups=k)


def audit_session(w,mode,trace):
    h,p=w["horizon"],w["price"]
    require(len(trace)==h+1,"release count")
    image=footprint(mode)
    base=RAW
    action="wait"
    source_index=0
    panels=[]
    pending=0
    for j,turn in enumerate(trace):
        events,res=turn["events"],turn["release"]
        require(res["kind"]=="release" and res["job"]==j,"release order")
        fees=Counter()
        if not j:
            fees.update(image_delivery=image,image_install=image)
        d=None
        if base==RAW and j<h and j in (0,3,4):
            d=decision(mode,h,p,j,panels)
            action=d["action"]
            fees["decision_read"]+=pending
        def append(vec):
            nonlocal base,pending
            old=pending
            panels.append(vec)
            ids=classes(panels)
            k=len(set(ids))
            require(k<=8,"broken class promise")
            if k==8:
                base=asset(ids)
                pending=0
                panels.clear()
            else:
                pending=1+32*(len(panels)+k)
            installed=137 if base!=RAW else 0
            fees.update(history_read=old,history_write=pending,history_retire=int(bool(old)),
                        asset_install=installed,asset_delivery=installed)
        for event in events[:-1]:
            q,v=event["request"],event["answer"]
            require(d is not None and action=="buy" and base==RAW and source_index<3, "unearned source")
            require(q==dict(job=j,kind="source",index=source_index,decision=d) and
                    v==w["source"][source_index],"source disclosure")
            fees.update(source_labels=256*p,source_input=32)
            append(v)
            source_index+=1
        require(not(d and action=="buy" and base==RAW),"partial buy")
        q,ys=events[-1]["request"],events[-1]["answer"]
        current=base if j<h else RAW
        codes=values(bytes.fromhex(current[0]))
        xs=sorted(codes.index(k) for k in set(codes))
        require(q==dict(kind="target",job=j,xs=xs,artifact=current,decision=d),"decision or coverage")
        truth=bits(w["target"][j])
        require(ys==[truth[x] for x in xs],"false observation")
        readout=bytes.fromhex(res["readout"])
        require(len(readout)*8==len(xs),"truncated readout")
        actual=tuple((int.from_bytes(readout,"little")>>c)&1 for c in codes)
        require(actual==truth,"false release")
        served=(8,64,512,64)[j%4]
        require(res["served"]==served and res["service"]==sha256(bytes(
            truth[(73*i+19*j)%256] for i in range(served))).hexdigest(),"wrong service")
        if current==RAW and action=="harvest" and j<h:
            append(w["target"][j])
        require(res["active"]==base and res["pending"]==pending,"illicit memory")
        rent=(image+(137 if base!=RAW else 0)+pending+len(readout)+7)//8
        fees.update(target_labels=43*len(xs),target_input=len(xs)//8,readout_install=len(readout),
                    readout_delivery=len(readout),rent=rent,retire=1+(1+int(base!=RAW)+int(bool(pending)))*(j==h))
        bill=res["bill"]
        require(all(type(v)==int and v>=0 for v in bill.values()),"invalid cost")
        require({k:v for k,v in bill.items() if k not in WORK}==dict(fees),"material invoice")
        require(all(bill.get(k,0)>0 for k in ("policy","service","release_check","fit","decision")),
                "missing work")
        require((bill.get("forecast",0)>0)==(d is not None and d["status"] in ("prefix","missing_prefix")),
                "missing forecast charge")


def verify(opening,commits,runs):
    worlds=opening["worlds"]
    require(len(worlds)==len(commits)==len(runs)==36,"fleet count")
    counts=Counter()
    for i,(w,c,arms) in enumerate(zip(worlds,commits,runs,strict=True)):
        h,p,t=w["horizon"],w["price"],w["time"]
        counts[h,p,t]+=1
        vectors=w["source"]+w["target"]
        require(len(w["target"])==h+1 and len(w["source"])==3,"allocation scope")
        seals=[]
        for j,v in enumerate(vectors):
            salt=shake_256(bytes.fromhex(opening["seed"])+f"fleet/{i}/salt/{j}".encode()).digest(32)
            require(len(bytes.fromhex(v))==32,"vector length")
            seals.append(sha256(salt+bytes.fromhex(v)).hexdigest())
        require(c==dict(horizon=h,price=p,seals=seals),"allocation commitment")
        ids=classes(w["source"])
        require(sorted(Counter(ids).values())==[32]*8,"unbalanced partition")
        targets=w["target"][:-1]
        require(len({min(int(v,16),((1<<256)-1)^int(v,16)) for v in targets})==h,"target repetition")
        require(len(set(classes(w["source"]+targets)))==8,"violated shared partition")
        for j in range(1,h+1):
            k=len(set(classes(targets[:j])))
            require(k==(min(2**j,4) if j<3 else (6 if j<t else 8)),"timing mixture")
        delta=[x for x,(a,b) in enumerate(zip(bits(targets[0]),bits(w["target"][-1]))) if a!=b]
        require(len(delta)==1 and delta[0] not in {ids.index(k) for k in set(ids)},"bad sentinel")
        require(set(arms)==set(MODES),"arm count")
        for mode in MODES:
            audit_session(w,mode,arms[mode])
    require(counts==Counter({(h,p,t):2 for h in (2,16) for p in (20,43,90) for t in (3,4,11)}),
            "unmatched cells")
