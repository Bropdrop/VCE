"""Independent replay of versioned purchases, readouts, service and edge invoices."""
from collections import Counter
from hashlib import sha256
from experiments.distinction_014c.verify import RAW,asset,bits,classes,values
from .contract import check,wire
from .reference import panels_action


def audit(host,record,meta,v,tier):
    rows,meter=record["fleets"],record["meter"]
    check(len(host)==len(rows)==72 and not meter["launches"] and not meter["dispatch"],"host scope")
    check(set(meter["work"])=={str(f) for f in range(-1,72)},"unmetered period")
    size=meta["bytes"]
    bill=Counter(delivery=size,install=size,digest_read=size,initialization=sum(meter["work"]["-1"].values()))
    for f,(w,row) in enumerate(zip(host,rows,strict=True)):
        h,p=w["horizon"],w["price"]
        events=iter(row["events"])
        active,panels,pending,source,action=RAW,[],0,0,"wait"
        def append(panel):
            nonlocal active,panels,pending
            old=pending
            panels.append(panel)
            ids=classes(panels)
            k=len(set(ids))
            check(k<=8,"partition")
            if k==8:
                active=asset(ids)
                panels,pending=[],0
                bill.update(asset_install=137,asset_delivery=137)
            else:
                pending=1+32*(len(panels)+k)
            bill.update(history_read=old,history_write=pending,history_retire=int(bool(old)))
        bill["wire"]+=len(wire([h,p,71-f]))
        for j in range(h+1):
            chosen=None
            if active==RAW and j<h and j in (0,3,4):
                action=chosen=panels_action(v,tier,h,p,j,panels)
                bill["decision_read"]+=pending
            while chosen=="buy" and active==RAW:
                check(source<3,"source cap")
                q=dict(kind="source",job=j,index=source,action=chosen)
                a=w["source"][source]
                check(next(events,None)==dict(request=q,answer=a),"source request")
                bill.update(wire=len(wire(q))+len(wire(a)),source_input=32,source_labels=256*p)
                append(a)
                source+=1
            use=active if j<h else RAW
            codes=values(bytes.fromhex(use[0]))
            xs=sorted(codes.index(c) for c in set(codes))
            truth=bits(w["target"][j])
            ys=[truth[x] for x in xs]
            q=dict(kind="target",job=j,action=chosen,xs=xs,artifact=use)
            check(next(events,None)==dict(request=q,answer=ys),"wrong policy or target purchase")
            out=next(events,None)
            check(out and out["kind"]=="release" and out["job"]==j,"missing release")
            blob=bytes.fromhex(out["readout"])
            number=int.from_bytes(blob,"little")
            check(len(blob)*8==len(xs) and tuple(number>>c&1 for c in codes)==truth,"wrong prediction")
            n=(8,64,512,64)[j%4]
            check(out["served"]==n and out["service"]==sha256(bytes(truth[(73*i+19*j)%256]
                  for i in range(n))).hexdigest(),"service")
            if use==RAW and j<h and action=="harvest":
                append(w["target"][j])
            check(out["active"]==active and out["pending"]==pending,"state")
            live=size+pending+137*(active!=RAW)+len(blob)
            bill.update(wire=len(wire(q))+len(wire(ys))+len(wire(out)),target_labels=43*len(xs),
                        target_input=len(xs)//8,readout_install=len(blob),readout_delivery=len(blob),
                        rent=(live+7)//8,retire=1+(int(active!=RAW)+int(bool(pending)))*(j==h))
        check(row["end"]==dict(kind="end",events=[],memory=0) and next(events,None) is None,"fleet end")
        snap=meter["snapshots"][str(f)]
        check(snap["releases"]==h+1 and not snap["live_children"] and not snap["heavy_imported"],"runtime")
        bill.update(wire=len(wire(row["end"])),execution=sum(meter["work"][str(f)].values()))
    bill["retire"]+=1
    return dict(bill)
