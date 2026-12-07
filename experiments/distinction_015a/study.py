"""Staged data release, experiment execution and deterministic replay."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

from . import controls, steward
from .common import CONTRACT, CORPORA, HERE, binding, hashof, need, pack, read, write
from .feedback import revision
from .report import summarize
from .selection import ARMS, authorize


def compress(path,obj):
    buf=io.BytesIO()
    with gzip.GzipFile(fileobj=buf,mode="wb",mtime=0) as f:
        f.write(pack(obj))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(buf.getvalue())


def program():
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*.py"))}


def meter():
    return time.perf_counter_ns(),time.process_time_ns()


def elapsed(t):
    return dict(wall_ns=time.perf_counter_ns()-t[0],cpu_ns=time.process_time_ns()-t[1])


def child_cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return round((r.ru_utime+r.ru_stime)*1e9)


def dispatch(root,arm,stage,task):
    start,cpu=time.perf_counter_ns(),child_cpu()
    subprocess.run([sys.executable,"-m","experiments.distinction_015a.worker",
                    str(root/"delivery"),str(root/"arms"),arm,stage,task],check=True)
    path=root/"arms"/arm/stage/(task+"-meter.json")
    data=read(path)
    data.update(process_wall_ns=time.perf_counter_ns()-start,process_cpu_ns=child_cpu()-cpu)
    write(path,data)


def deliver(root,cache,i,parts):
    t=meter()
    stage=steward.STAGES[i]
    m=steward.release(cache,root/"delivery",i,parts)
    dest=root/"delivery"/(stage+"-manifest.json")
    if dest.exists():
        old=read(dest)
        for ds in CORPORA:
            m[ds]["parts"]={**old[ds]["parts"],**m[ds]["parts"]}
    write(dest,m)
    stamp=elapsed(t)
    charge=0
    for ds in CORPORA:
        path=cache/(ds+".zip")
        charge+=path.stat().st_size
        with ZipFile(path) as z:
            charge+=sum(f.file_size for f in z.infolist() if f.filename.endswith((".jsonl",".tsv")))
        for part in parts:
            charge+=(root/"delivery"/stage/ds/(part+".json")).stat().st_size
    write(root/"meter"/(stage+"-"+"-".join(parts)+".json"),dict(**stamp,tariff=charge,
          peak_coordinator_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    return m


def develop(root,cache):
    need(not root.exists() or not any(root.iterdir()),"use an empty trial workspace")
    root.mkdir(parents=True,exist_ok=True)
    t=meter()
    cold={}
    for ds in CORPORA:
        was_cached=(cache/(ds+".zip")).exists()
        start=meter()
        path=steward.archive(cache,ds)
        cold[ds]=dict(cached=was_cached,bytes=path.stat().st_size,**elapsed(start))
    write(root/"meter/acquire.json",dict(downloads=cold,**elapsed(t),tariff=sum(r["bytes"] for r in cold.values())))
    for i,stage in enumerate(("source","update")):
        meta=deliver(root,cache,i,("docs","queries","labels"))
        authorize(stage,meta)
        for arm in ARMS:
            dispatch(root,arm,stage,"develop")
    decisions={arm:{stage:read(root/"arms"/arm/stage/"decision.json") for stage in ("source","update")} for arm in ARMS}
    drift={}
    drift_cost={}
    start=meter()
    reads=0
    for ds in CORPORA:
        directory=root/"delivery"
        load=lambda s,k:read(directory/s/ds/(k+".json"))
        old,new=load("source","docs"),load("update","docs")
        need(all(new.get(i)==v for i,v in old.items()),"incremental input")
        import re
        def vocab(words):
            return re.findall("[a-z0-9]+",words.lower())
        prior=set(t for title,body in old.values() for t in vocab(title)+vocab(body))
        added={i:r for i,r in new.items() if i not in old}
        novel=set(t for title,body in added.values() for t in vocab(title)+vocab(body))-prior
        questions=[load(s,"queries") for s in ("source","update")]
        labels=load("update","labels")
        qid=next(iter(sorted(labels)),None)
        rows=[(q,i,g) for q,j in labels.items() for i,g in j.items()]
        conflict=[]
        if qid is not None:
            did=sorted(labels[qid])[0]
            grade=labels[qid][did]
            conflict=rows+[(qid,did,grade+1)]
        drift[ds]=dict(added_documents=len(added),new_terms=len(novel),
            mean_query_words=[sum(len(vocab(t)) for t in m.values())/max(1,len(m)) for m in questions],
            conflicting_revision={})
        reads+=sum(len(pack(v)) for v in (old,new,*questions,labels))
        for arm in ARMS:
            pin=decisions[arm]["update"]["pins"][ds]
            response=revision(conflict,pin)
            if conflict:
                need(response["action"]=="abstain" and response["active_pin"]==pin,"conflict changed release")
            drift[ds]["conflicting_revision"][arm]={k:v for k,v in response.items() if k!="accepted"}
            drift_cost[arm]=drift_cost.get(arm,0)+len(conflict)
    write(root/"meter/drift.json",dict(**elapsed(start),tariff=reads))
    write(root/"drift-cost.json",drift_cost)
    evidence=root/"records"
    compress(evidence/"development.json.gz",decisions)
    write(evidence/"drift.json",drift)
    write(evidence/"controls.json",controls.run())
    freeze=dict(version=CONTRACT["version"],code=program(),contract=hashof(CONTRACT),
                development=hashof(decisions),expressions={a:d["update"]["expr"] for a,d in decisions.items()},
                source_packets=read(HERE/"development-pins.json"),drift=hashof(drift),
                controls=hashof(read(evidence/"controls.json")))
    write(root/"proposed-freeze.json",freeze)
    return freeze


def evaluate(root,cache):
    committed=read(HERE/"freeze.json")
    need(read(root/"proposed-freeze.json")==committed and committed["code"]==program()
         and committed["contract"]==hashof(CONTRACT),"unfrozen construction or source")
    need(not (root/"delivery/reserved").exists(),"reserved evaluation already opened in this workspace")
    arms=root/"arms"
    def snapshot(filename):
        return {a:hashof(read(arms/a/"reserved"/filename)) for a in ARMS}
    chain=[dict(event="definitions frozen",digest=hashof(committed))]
    all_parts={}
    for part,task,artifact in (("docs","index","installed.json"),("queries","rank","rankings.json"),
                                ("labels","quality","quality.json")):
        if part=="queries":
            need(chain[-1]["pins"]==snapshot("installed.json"),"unsealed index")
        elif part=="labels":
            need(chain[-1]["pins"]==snapshot("rankings.json"),"unsealed rankings")
        meta=deliver(root,cache,2,(part,))
        all_parts={ds:meta[ds]["parts"][part]["sha256"] for ds in CORPORA}
        write(root/"authorized-delivery.json",dict(task=task,freeze=hashof(committed),manifest=hashof(meta),
             previous=chain[-1].get("pins",{})))
        chain.append(dict(event=part+" authorized",pins=all_parts))
        for arm in ARMS:
            dispatch(root,arm,"reserved",task)
        chain.append(dict(event=artifact+" sealed",pins=snapshot(artifact)))
        write(root/"records/release-chain.json",chain)
    manifests={s:read(root/"delivery"/(s+"-manifest.json")) for s in steward.STAGES}
    for ds in CORPORA:
        final=manifests["reserved"][ds]["parts"]
        for previous in ("source","update"):
            parts=manifests[previous][ds]["parts"]
            for k in ("docs","queries"):
                need(not (final[k]["records"].keys() & parts[k]["records"].keys()),"duplicate held-out ID")
                need(not (set(final[k]["records"].values()) & set(parts[k]["records"].values())),"duplicate held-out text")
    # Check cross-role and cross-corpus normalized text overlap after all rankings have been sealed.
    import re
    audit_start=meter()
    text_sets=[]
    bytes_checked=0
    for phases in (("source","update"),("reserved",)):
        normalized=set()
        for stage in phases:
            for ds in CORPORA:
                directory=root/"delivery"/stage/ds
                for kind in ("docs","queries"):
                    file=directory/(kind+".json")
                    bytes_checked+=file.stat().st_size
                    for raw in read(file).values():
                        text=(raw[1] or raw[0]) if kind=="docs" else raw
                        normalized.add(hashof(" ".join(re.findall(r"[a-z0-9]+",text.lower()))))
        text_sets.append(normalized)
    overlaps=text_sets[0]&text_sets[1]
    write(root/"records/separation.json",dict(development_texts=len(text_sets[0]),reserved_texts=len(text_sets[1]),
                                               cross_role_and_corpus_intersection=sorted(overlaps)))
    need(not overlaps,"held-out text previously available")
    write(root/"meter/separation.json",dict(**elapsed(audit_start),tariff=bytes_checked))
    common_records={p.stem:read(p) for p in sorted((root/"meter").glob("*.json"))}
    shared=sum(x["tariff"] for x in common_records.values())
    shared+=sum((HERE/f).stat().st_size for f in ("steward.py","study.py","report.py","controls.py"))
    timing={k:sum(x[k] for x in common_records.values()) for k in ("cpu_ns","wall_ns")}
    outcomes,invoices,profiles,runs,verdict=summarize(ARMS,arms,shared,timing,read(root/"drift-cost.json"))
    target=root/"records"
    compress(target/"manifests.json.gz",manifests)
    compress(target/"rankings.json.gz",runs)
    write(target/"outcomes.json",outcomes)
    write(target/"invoices.json",invoices)
    write(target/"verdict.json",verdict)
    stages={k:r["tariff"] for k,r in common_records.items()}
    write(target/"common-charges.json",{"stages":stages,"total_including_common_code":shared})
    compress(root/"observed-timing.json.gz",dict(common=common_records,profiles=profiles))


def replay(root,cache):
    develop(root,cache)
    evaluate(root,cache)
    for p in (HERE/"evidence").iterdir():
        need((root/"records"/p.name).read_bytes()==p.read_bytes(),"evidence mismatch "+p.name)
    print(json.dumps(read(root/"records/verdict.json"),sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("develop","evaluate","replay"))
    p.add_argument("--work",type=Path)
    p.add_argument("--cache",type=Path,default=Path.home()/".cache/vce-015a")
    a=p.parse_args()
    if a.action=="replay" and a.work is None:
        with tempfile.TemporaryDirectory() as tmp:
            replay(Path(tmp),a.cache)
    else:
        need(a.work is not None,"specify --work")
        {"develop":develop,"evaluate":evaluate,"replay":replay}[a.action](a.work,a.cache)
