"""Independent prices, lifecycle, store, release and invoice reconstruction."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.distinction_014c.verify import RAW, asset, bits, classes, decision, forecast, require, values
from experiments.distinction_014f.verify import ACTIONS, encoded, interval, reference, verify_worlds

HERE=Path(__file__).resolve().parent
MODES=("direct","history","deep","embedded","resident","split","forget")
DYNAMIC=("resident","split","forget")


def direct_proof(h,j,d):
    stops=[s for s in (3,4) if j<s<h]
    choice=d["action"]
    if not stops or choice=="harvest":
        return "direct"
    end=stops[0]
    inevitable=sum(444500*(min(t,end)-j)+175000*(t<=end) for t in d["times"])
    margin=inevitable-d["scores"][choice]
    return "bound" if margin>0 or (margin==0 and choice=="wait") else None


def census_index(rows):
    index={}
    for h,j,p,raw,work in rows:
        require(raw==interval(h,j,p) and type(work) is int and work>0,"core interval census")
        a,t,s=forecast(h,p,j,j,6 if j else 1,"direct")
        if direct_proof(h,j,dict(action=a,times=t,scores=s)):
            require(a==ACTIONS[reference(h,j,p)[1]],"unsound direct proof")
        index[h,j,p]=raw,work
    require(len(rows)==len(index)==679,"core census scope")
    return index


def check_launch(row,h,p,j,img):
    require(row and row["args"]==list(map(str,(h,p,j))) and row["parent_ok"] and row["isolated"]
            and row["reaped"] and row["status"]==0 and row["seals"]==15 and row["size"]==img["worker_bytes"]
            and row["digest"]==img["worker_digest"],"unverified child lifetime")


class Host:
    def __init__(self,mode,image,index):
        self.mode,self.image,self.index=mode,image,index
        self.rules=[]
        self.seen=set()
        self.origins=[]
        self.first_transfer=None

    def route(self,f,h,p,j,base,deep,r,launches,stats,bill):
        require(r and (r["p"],r["j"],r["children"])==(p,j,0),"dispatch coverage or live child")
        raw,work=self.index[h,j,p]
        reason=direct_proof(h,j,base)
        paid=None
        if not reason:
            for code,origin in self.rules:
                rh,rj,low,high,winner=bytes.fromhex(code)
                bill["rule_read"]+=5
                if (rh,rj)==(h,j) and low<=p<=high:
                    reason="hit"
                    require(ACTIONS[winner]==deep,"wrong cached action")
                    origin["hits"]+=1
                    if p not in self.seen and origin["fleet"]<f:
                        stats["hits_on_new_host_price"]+=1
                        if self.first_transfer is None:
                            self.first_transfer=dict(fleet=f,price=p,rule=code,anchor=origin["price"],action=deep)
                    break
        if reason is None:
            if r["reason"]=="fallback":
                # A degraded run remains visible; refuse economic success even if releases stay correct.
                require(not r["rule"] and not r["work"],"unverified fallback")
                reason="fallback"
            else:
                paid=raw
                reason="transient" if self.mode=="forget" or len(self.rules)>=24 else "install"
                if reason=="install":
                    rh,rj,lo,hi,winner=bytes.fromhex(raw)
                    require(all(reference(rh,rj,q)[1]==winner for q in range(lo,hi+1)),"uncertified installation")
                    origin=dict(rule=raw,fleet=f,price=p,hits=0)
                    self.origins.append(origin)
                    self.rules.append((raw,origin))
                    bill["rule_install"]+=5
            if self.mode!="resident":
                size=self.image["worker_bytes"]
                # Nominal trials require successful loads. Fault experiments are separate.
                load=next(launches,None)
                if reason!="fallback" or load is not None:
                    check_launch(load,h,p,j,self.image)
                    bill.update(worker_read=size,worker_digest=size,worker_stage=size,worker_exec_read=size,
                                worker_rent=(size+7)//8,worker_boot=256,worker_retire=1,
                                worker_wire=9+sum(len(str(v))+1 for v in (h,p,j)))
                    stats["reaped_children"]+=1
                if paid:
                    bill["worker_work"]+=work
            if paid:
                stats["forecasts"]+=1
        expect=base["action"] if reason in ("direct","bound","fallback") else deep
        require(r==dict(j=j,p=p,action=expect,reason=reason,rule=paid or "",
                        work=work if paid and self.mode!="resident" else 0,memory=5*len(self.rules),children=0),
                "dispatch, worker work or retention")
        stats[reason]+=1
        stats["changes_from_direct"]+=int(expect!=base["action"])
        stats["changed_hits"]+=int(reason=="hit" and expect!=base["action"])
        stats["differences_from_deep"]+=int(deep!=expect)
        return expect

    def fleet(self,f,w,row,meter,bill,stats):
        h,p=w["horizon"],w["price"]
        mode=self.mode
        key=str(f)
        routes=iter(meter["dispatch"].get(key,[]))
        launches=iter(meter["launches"].get(key,[]))
        observed=meter["snapshots"][key]
        require(observed["releases"]==h+1 and observed["live_children"]==0,"child survived at release")
        if mode in DYNAMIC:
            require(observed["heavy_imported"]==(h+1 if mode=="resident" else 0),"resident module scope")
        stats["release_samples"]+=h+1
        before=stats["forecasts"]
        log=iter(row["events"])
        panels,active,pending,source,action=[],RAW,0,0,"wait"
        def append(vec):
            nonlocal panels,active,pending
            old=pending
            panels.append(vec)
            ids=classes(panels)
            k=len(set(ids))
            require(k<=8,"partition promise")
            if k==8:
                active=asset(ids)
                panels,pending=[],0
                bill.update(asset_install=137,asset_delivery=137)
            else:
                pending=1+32*(len(panels)+k)
            bill.update(history_read=old,history_write=pending,history_retire=int(bool(old)))
        bill["wire"]+=len(encoded([h,p,71-f]))
        for j in range(h+1):
            chosen=None
            if active==RAW and j<h and j in (0,3,4):
                direct=decision("direct",h,p,j,panels)
                model="planner" if mode not in ("direct","history") else "direct"
                if mode=="history" and h>=16 and p>=90:
                    model="switch4"
                d=decision(model,h,p,j,panels)
                chosen=d["action"]
                if mode in DYNAMIC and direct["status"]=="prefix":
                    chosen=self.route(f,h,p,j,direct,chosen,next(routes,None),launches,stats,bill)
                if mode=="deep" and d["status"] in ("prefix","missing_prefix"):
                    stats["forecasts"]+=1
                action=chosen
                bill["decision_read"]+=pending
            while chosen=="buy" and active==RAW:
                require(source<3,"source limit")
                q=dict(kind="source",job=j,index=source,action=chosen)
                answer=w["source"][source]
                require(next(log,None)==dict(request=q,answer=answer),"source receipt")
                bill.update(wire=len(encoded(q))+len(encoded(answer)),source_input=32,source_labels=256*p)
                append(answer)
                source+=1
            use=active if j<h else RAW
            codes=values(bytes.fromhex(use[0]))
            xs=sorted(codes.index(c) for c in set(codes))
            truth=bits(w["target"][j])
            ys=[truth[x] for x in xs]
            q=dict(kind="target",job=j,action=chosen,xs=xs,artifact=use)
            require(next(log,None)==dict(request=q,answer=ys),"action or target receipt")
            out=next(log,None)
            require(out and out["kind"]=="release" and out["job"]==j,"missing release")
            blob=bytes.fromhex(out["readout"])
            v=int.from_bytes(blob,"little")
            require(len(blob)*8==len(xs) and tuple(v>>c&1 for c in codes)==truth,"false release")
            n=(8,64,512,64)[j%4]
            require(out["served"]==n and out["service"]==sha256(bytes(truth[(73*i+19*j)%256] for i in range(n))).hexdigest(),"wrong service")
            if use==RAW and j<h and action=="harvest":
                append(w["target"][j])
            require(out["active"]==active and out["pending"]==pending,"incorrect state")
            live=self.image["bytes"]+5*len(self.rules)+pending+137*(active!=RAW)+len(blob)
            bill.update(wire=len(encoded(q))+len(encoded(ys))+len(encoded(out)),target_labels=43*len(xs),
                        target_input=len(xs)//8,readout_install=len(blob),readout_delivery=len(blob),
                        rent=(live+7)//8,retire=1+(int(active!=RAW)+int(bool(pending)))*(j==h))
            if self.image["worker_bytes"]:
                bill["backing_rent"]+=(self.image["worker_bytes"]+7)//8
        require(row["end"]==dict(kind="end",events=[],memory=5*len(self.rules)) and
                next(log,None) is None and next(routes,None) is None and next(launches,None) is None,"end or uncovered events")
        require(observed.get("resident_solve",0)==(stats["forecasts"]-before if mode=="resident" else 0)
                and observed.get("planner",0)==(stats["forecasts"]-before if mode=="deep" else 0),"false forecast count")
        work=meter["work"][key]
        require(work and all(type(v) is int and v>0 for v in work.values()),"unmetered controller")
        bill.update(wire=len(encoded(row["end"])),execution=sum(work.values()))
        self.seen.add(p)


def assess(opening,commits,runs,images,rows):
    verify_worlds(opening,commits)
    index=census_index(rows)
    require(len(runs)==2 and set(images)==set(MODES),"scope")
    arms={}
    for mode in MODES:
        img=images[mode]
        stats,invoice=Counter(),Counter()
        costs,libraries=[],[]
        for i,(worlds,record) in enumerate(zip(opening["hosts"],runs,strict=True)):
            require(set(record)==set(MODES),"missing arm")
            arm=record[mode]
            mem=Host(mode,img,index)
            meter=arm["meter"]
            require(len(arm["fleets"])==72 and set(meter["work"])=={str(n) for n in range(-1,72)},"meter scope")
            require(all(set(row)<=set(img["members"]) for row in meter["work"].values()),"unshipped execution")
            for f,(w,row) in enumerate(zip(worlds,arm["fleets"],strict=True)):
                bill=Counter()
                if f==0:
                    bill.update(delivery=img["bytes"],install=img["bytes"],digest_read=img["bytes"],
                                initialization=sum(meter["work"]["-1"].values()))
                mem.fleet(f,w,row,meter,bill,stats)
                if f==71:
                    bill["retire"]+=1+len(mem.rules)
                costs.append(sum(bill.values()))
                invoice.update(bill)
            libraries.append(dict(rules=mem.origins,first_transfer=mem.first_transfer))
        if img["worker_bytes"]:
            invoice.update(backing_registration=3*img["worker_bytes"],backing_retire=1)
        prep=sum(img["bill"].values())
        recurring=sum(invoice.values())
        arms[mode]=dict(preparation=prep,recurring=recurring,total=prep+recurring,stats=stats,
                        invoice=invoice,fleet_costs=costs,libraries=libraries)
    split=arms["split"]
    direct=arms["direct"]["total"]
    excess=split["total"]-direct
    invoices=split["invoice"]
    loads=sum(v for k,v in invoices.items() if k.startswith("worker_") and k!="worker_work")
    backing=invoices["backing_rent"]
    free_loads=loads+images["split"]["bill"]["qualification_loads"]
    releases=sum(1+w["horizon"] for h in opening["hosts"] for w in h)
    return dict(arms=arms,total_excess_over_direct=excess,
                strict_win=excess<0 and not split["stats"]["fallback"] and not split["stats"]["differences_from_deep"],
                recurring_excess=split["recurring"]-arms["direct"]["recurring"],
                excess_with_free_backing_rent=excess-backing,excess_with_free_loads=excess-free_loads,
                excess_with_both_free=excess-backing-free_loads,
                saved_vs_resident=arms["resident"]["total"]-split["total"],
                saved_vs_forget=arms["forget"]["total"]-split["total"],
                fleets=144,releases_per_arm=releases,checked_outcomes_per_arm=256*releases)
