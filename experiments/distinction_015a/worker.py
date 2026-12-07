"""One metered method/stage. Final index, query and qrel deliveries are separate invocations."""
import argparse
from pathlib import Path
import time

from . import engine, reference
from .common import CONTRACT, CORPORA, HERE, hashof, need, pack, read, write
from .audit import check_metrics
from .cost import Bill
from .metrics import macro, metric
from .retrieval import restore, seal
from .selection import COMPACT, FIXED, acquire, atoms, authorize


def scope(ds,stage):
    return ds+"/"+stage+"/"+CONTRACT["archives"][ds]


def load(root,stage,parts,bill):
    meta=read(root/(stage+"-manifest.json"))
    bill.fee("manifest_bytes_read",(root/(stage+"-manifest.json")).stat().st_size)
    if stage!="reserved":
        authorize(stage,meta)
    packets={}
    for ds in CORPORA:
        packet={}
        for part in parts:
            path=root/stage/ds/(part+".json")
            obj=read(path)
            need(hashof(obj)==meta[ds]["parts"][part]["sha256"],"packet digest")
            packet[part]=obj
            bill.fee("input_bytes_"+part,path.stat().st_size)
            if part=="labels":
                bill.fee("feedback_rows",sum(len(v) for v in obj.values()))
        packets[ds]=packet
    return packets


def compile_all(out,packets,arm,stage,expr,bill,previous=None):
    records={}
    for ds in CORPORA:
        docs=packets[ds]["docs"]
        prior=None
        if previous is not None:
            old_dir,old_record=previous
            old_file=old_dir/(ds+".index")
            if arm!="direct-cold":
                prior=read(old_file)
                old_docs={k:docs[k] for k in prior["rows"]}
                prev_exp=old_record["expr"]
                # Trust prior bytes only after validation against the last accepted release.
                with bill.phase("prior_index_check"):
                    restore(prior,old_record["seals"][ds],old_record["pins"][ds],old_docs,scope(ds,"source"),prev_exp)
                bill.fee("read_prior_index_bytes",old_file.stat().st_size)
        with bill.phase("index_and_compile"):
            obj,work=engine.build(docs,atoms(expr),scope(ds,stage),prior)
            bill.fee("index_feature_occurrences",work["emitted"])
            bill.fee("reused_field_copies",work["reused_fields"])
        with bill.phase("independent_index_certification"):
            record,n=seal(docs,obj,expr,scope(ds,stage))
            bill.fee("verification_feature_occurrences",n)
        path=out/(ds+".index")
        with bill.phase("serialize_and_install"):
            write(path,obj)
            size=path.stat().st_size
            bill.fee("installed_bytes",size)
            bill.bytes[ds]=size
        records[ds]=record
    return records


def run_queries(out,packets,expr,seals,pins,bill,cold=False):
    runs={}
    for ds in CORPORA:
        docs=packets[ds]["docs"]
        name=seals[ds]["scope"]
        path=out/(ds+".index")
        if cold:
            with bill.phase("cold_reconstruction"):
                obj,work=engine.build(docs,atoms(expr),name)
                check,n=seal(docs,obj,expr,name)
                need(check==seals[ds],"cold reconstruction changed")
                bill.fee("cold_emitted",work["emitted"])
                bill.fee("cold_certified",n)
                path=out/(ds+".cold")
                write(path,obj)
                bill.fee("cold_installation_bytes",path.stat().st_size)
        with bill.phase("read_index_and_compile_postings"):
            obj=read(path)
            idx=restore(obj,seals[ds],pins[ds],docs,name,expr)
            bill.fee("load_and_verify_bytes",path.stat().st_size)
            bill.fee("posting_entries",sum(len(c) for row in obj["rows"].values() for c in row["features"].values()))
        with bill.phase("independent_reader_setup"):
            oracle=reference.Reader(obj,atoms(expr))
        runs[ds]={}
        for q,text in sorted(packets[ds]["queries"].items()):
            start=time.perf_counter_ns()
            with bill.phase("serve"):
                channels=idx.channels(q,text)
                order,values=engine.rank(channels,expr)
            bill.latencies.append(time.perf_counter_ns()-start)
            with bill.phase("independent_score_verification"):
                ch=oracle.channels(q,text)
                need(ch==channels,"incorrect channel ordering")
                reference.certify_ranking(ch,expr,order,values)
            bill.fee("served_and_certified_channel_scores",2*len(order)*len(expr))
            bill.fee("served_and_certified_ranked_docs",2*len(order))
            ranked=[[i,values[i]] for i in order]
            runs[ds][q]={"full":hashof(ranked),"count":len(order),"top100":ranked[:100]}
        if cold:
            bill.fee("cold_retirement_bytes",path.stat().st_size)
            path.unlink()
    return runs


def measure_quality(runs,packets):
    result={}
    for ds in CORPORA:
        need(set(runs[ds])==set(packets[ds]["labels"]),"evaluation query scope")
        rows={q:metric([d for d,_ in r["top100"]],packets[ds]["labels"][q]) for q,r in runs[ds].items()}
        for q,r in runs[ds].items():
            check_metrics(rows[q],[doc for doc,_ in r["top100"]],packets[ds]["labels"][q])
        result[ds]={"queries":rows,"mean":macro(list(rows.values()))}
    return result


def run(root,work,arm,stage,task):
    need((stage in ("source","update") and task=="develop") or
         (stage=="reserved" and task in ("index","rank","quality")),"unauthorized stage/task")
    bill=Bill()
    if stage=="reserved":
        # This trusted control file is emitted by the steward. Reject out-of-order invocations before data reads.
        permit=read(root.parent/"authorized-delivery.json")
        need(permit["task"]==task and permit["freeze"]==hashof(read(HERE/"freeze.json")) and
             permit["manifest"]==hashof(read(root/"reserved-manifest.json")),"unapproved delivery")
        if task!="index":
            name="installed.json" if task=="rank" else "rankings.json"
            need(permit["previous"][arm]==hashof(read(work/arm/stage/name)),"changed sealed artifact")
    out=work/arm/stage
    out.mkdir(parents=True,exist_ok=True)
    with bill.phase("inputs"):
        parts=("docs","queries","labels") if task=="develop" else {
            "index":("docs",),"rank":("docs","queries"),"quality":("labels",)}[task]
        packets=load(root,stage,parts,bill)
    if task=="develop":
        need(stage in ("source","update"),"unreleased selection inputs")
        olddir=work/arm/"source"
        old=read(olddir/"decision.json") if stage=="update" else None
        inc=old["expr"] if old else COMPACT
        if stage=="source":
            bill.fee("installed_program_bytes",sum((HERE/f).stat().st_size for f in (
                "audit.py","feedback.py","common.py","cost.py","worker.py","metrics.py","engine.py","reference.py","retrieval.py","selection.py")))
        with bill.phase("selection_including_independent_candidate_checks"):
            decision=acquire(stage,arm,packets,inc,bill)
        expr=decision["expr"]
        seals=compile_all(out,packets,arm,stage,expr,bill,(olddir,old) if old else None)
        if old:
            # Source generation retained in research evidence, retired from this arm's serving slot.
            bill.fee("retired_live_index_bytes",sum((olddir/(ds+".index")).stat().st_size for ds in CORPORA))
        pins={k:hashof(v) for k,v in seals.items()}
        decision.update(seals=seals,pins=pins)
        bill.fee("compiled_definition_bytes",len(pack(expr)))
        runs=run_queries(out,packets,expr,seals,pins,bill)
        decision["quality"]=measure_quality(runs,packets)
        decision["rank_digest"]=hashof(runs)
        write(out/"decision.json",decision)
    elif task=="index":
        expr=read(HERE/"freeze.json")["expressions"][arm]
        seals=compile_all(out,packets,arm,stage,expr,bill)
        previous=work/arm/"update"
        bill.fee("retire_development_generation",sum((previous/(ds+".index")).stat().st_size for ds in CORPORA))
        write(out/"installed.json",dict(expr=expr,seals=seals,pins={ds:hashof(r) for ds,r in seals.items()}))
    elif task=="rank":
        release=read(out/"installed.json")
        expr=release["expr"]
        need(expr==read(HERE/"freeze.json")["expressions"][arm],"unfrozen predictor")
        opts=expr,release["seals"],release["pins"]
        runs=run_queries(out,packets,*opts,bill)
        repeat=run_queries(out,packets,*opts,bill,cold=arm=="direct-cold")
        need(runs==repeat,"repeat deployment changed ranking")
        write(out/"rankings.json",runs)
    else:
        results=measure_quality(read(out/"rankings.json"),packets)
        bill.fee("quality_judgments_consulted",sum(len(r["top100"]) for ds in
                 read(out/"rankings.json").values() for r in ds.values()))
        write(out/"quality.json",results)
    artifacts={"develop":["decision.json"],"index":["installed.json"],"rank":["rankings.json"],"quality":["quality.json"]}
    bill.fee("decision_or_evidence_bytes_written",sum((out/f).stat().st_size for f in artifacts[task]))
    if task=="quality":
        bill.fee("ranking_bytes_read",(out/"rankings.json").stat().st_size)
    write(out/(task+"-invoice.json"),bill.logical())
    write(out/(task+"-meter.json"),bill.measured())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("root","work"):
        p.add_argument(key,type=Path)
    for key in ("arm","stage","task"):
        p.add_argument(key)
    args=p.parse_args()
    run(**vars(args))
