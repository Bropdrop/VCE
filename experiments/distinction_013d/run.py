"""Two-phase experiment. Planning is callable without a production packet interface."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from .operator import Customer
from .policy import seeded
from .wire import ARMS,PHASES,HERE,ROOT,EVID,encode,key,require,read,save,digest


def design():
    manifest=(HERE/"DESIGN.sha256").read_bytes()
    for line in manifest.decode().splitlines():
        h,p=line.split("  ",1)
        require(digest((ROOT/p).read_bytes())==h,"design mismatch "+p)
    return digest(manifest)


def experiment(folder,batches=None,clock=False,offset=0):
    public,registry,alloc=[read(folder,k) for k in ("public","registry","allocation")]
    require(key(public)==alloc["public"] and key(registry)==alloc["registry"],"allocation mismatch")
    def observe(revision,i):
        return registry[revision][i]
    plans=[]
    logs=[]
    artifacts={}
    times={a:0 for a in ARMS}
    with TemporaryDirectory() as tmp:
        for f,stream in enumerate(public):
            decisions={}
            events={}
            forced=None
            # Locked actions require the primary trace. In timing runs it is already frozen.
            order=ARMS if not clock else ARMS[offset:]+ARMS[:offset]
            for a in order:
                arm_start=perf_counter_ns() if clock else 0
                c=Customer(a,Path(tmp)/f"{f}-{a}")
                entries=[]
                if seeded(a):
                    for v in stream["source"]:
                        entries.append(c.event(v,observe,None,None,None,artifacts,not entries))
                choices=[]
                for j,job in enumerate(stream["jobs"]):
                    shadow=a in ("learn_rebuild_locked","direct_locked")
                    target=forced[j] if shadow and not clock else None
                    if shadow and clock:
                        target=clock[f]["learn_keep"][j]
                    data=None if batches is None else batches[f][j]
                    event=c.event(job["revision"],observe,job,data,target,artifacts,not entries)
                    entries.append(event)
                    choices.append(event["choice"])
                removed=c.store.close()
                entries[-1]["closed_files"]=removed
                entries[-1]["bill"]["decommission"]=8*(1+removed)
                if clock:
                    times[a]+=perf_counter_ns()-arm_start
                if a=="learn_keep":
                    forced=choices
                decisions[a]=choices
                events[a]=dict(events=entries,models={t.hex():v for t,v in c.models.items()})
            logs.append(events)
            plans.append(decisions)
    return plans,logs,artifacts,times


def freeze(folder):
    plans,_,_,_=experiment(folder)
    save(folder,"decisions",plans)
    save(folder,"freeze",dict(allocation=key(read(folder,"allocation")),decisions=key(plans),design=design()))


def opened(folder):
    from .allocation import packets,packet_hash
    plans=read(folder,"decisions")
    alloc=read(folder,"allocation")
    require(read(folder,"freeze")==dict(allocation=key(alloc),decisions=key(plans),design=design()),"invalid freeze")
    pub,reg=[read(folder,k) for k in ("public","registry")]
    require(key(pub)==alloc["public"] and key(reg)==alloc["registry"],"input mismatch")
    all_batches=[]
    for f,s in enumerate(pub):
        fleet=[]
        for j,job in enumerate(s["jobs"]):
            b=list(packets(f,j,job["n"],"".join(PHASES)[j],reg[job["revision"]]))
            require(packet_hash(b)==alloc["packets"][f][j],"changed packet commitment")
            fleet.append(b)
        all_batches.append(fleet)
    return plans,all_batches


def score(folder):
    plans,batches=opened(folder)
    actual,logs,artifacts,_=experiment(folder,batches)
    require(actual==plans,"admission changed during scoring")
    save(folder,"execution",logs)
    save(folder,"artifacts",artifacts)


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("freeze","score"))
    (freeze if p.parse_args().phase=="freeze" else score)(EVID)
