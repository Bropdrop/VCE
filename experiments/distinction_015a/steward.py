"""Trusted data partitioner. No retrieval or representation selection code."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

from .common import CONTRACT, CORPORA, binding, hashof, need, write

STAGES=CONTRACT["stages"]


def archive(cache,name):
    path=cache/(name+".zip")
    if not path.exists():
        cache.mkdir(parents=True,exist_ok=True)
        with urlopen(CONTRACT["source"].format(name=name),timeout=60) as stream:
            raw=stream.read(16000001)
        need(sha256(raw).hexdigest()==CONTRACT["archives"][name],"download revision")
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            f.write(raw)
        Path(f.name).replace(path)
    need(sha256(path.read_bytes()).hexdigest()==CONTRACT["archives"][name],"archive pin")
    return path


def key(text):
    words=re.findall(r"[a-z0-9]+",text.lower())
    return sha256((CONTRACT["seed"]+"\0"+" ".join(words)).encode()).hexdigest(),len(words)


def stage(h):
    return (0,0,1,2,2)[int(h,16)%5]


def partition(path,name,phase):
    with ZipFile(path) as z:
        def load_file(suffix):
            member,=[n for n in z.namelist() if n.endswith("/"+suffix)]
            with z.open(member) as f:
                for line in f:
                    yield json.loads(line)
        groups=[[] for _ in STAGES]
        for obj in load_file("corpus.jsonl"):
            h,_=key(obj["text"] or obj["title"])
            groups[stage(h)].append((h,str(obj["_id"]),[obj["title"],obj["text"]]))
        chosen=[sorted(group)[:cap] for group,cap in zip(groups,CONTRACT["doc_caps"])]
        active=chosen[phase] if phase!=1 else chosen[0]+chosen[1]
        docs={did:row for _,did,row in active}
        need(len(active)==len(docs),"duplicate document ID")
        candidates=[]
        for q in load_file("queries.jsonl"):
            h,length=key(q["text"])
            if stage(h)==phase:
                candidates.append((h,str(q["_id"]),length,q["text"]))
        unique={}
        for h,qid,n,text in sorted(candidates):
            unique.setdefault(h,(qid,n,text))
        rel=defaultdict(lambda:defaultdict(set))
        qids={row[0] for row in unique.values()}
        for member in sorted(z.namelist()):
            if "/qrels/" not in member or not member.endswith(".tsv"):
                continue
            with z.open(member) as f:
                for row in csv.DictReader(io.TextIOWrapper(f,encoding="utf8"),delimiter="\t"):
                    qid,did=row["query-id"],row["corpus-id"]
                    if qid in qids and did in docs and qid!=did:
                        rel[qid][did].add(int(row["score"]))
        clean={q:{i:next(iter(v)) for i,v in pairs.items() if len(v)==1} for q,pairs in rel.items()}
        conflicts=sum(len(v)>1 for pairs in rel.values() for v in pairs.values())
        eligible=sorted(((-n if phase==1 else 0,h,qid,text) for h,(qid,n,text) in unique.items()
                         if any(v>0 for v in clean.get(qid,{}).values())))
        queries={qid:text for _,_,qid,text in eligible[:CONTRACT["query_cap_per_corpus_stage"]]}
        labels={q:clean[q] for q in queries}
        meta=dict(dataset=name,stage=STAGES[phase],revision=CONTRACT["archives"][name],
                  document_pool=len(groups[phase]),active_docs=len(docs),added_docs=len(chosen[phase]),
                  query_pool=len(candidates),unique_queries=len(unique),eligible_queries=len(eligible),
                  unsupported_queries=len(unique)-len(eligible),selected_queries=len(queries),conflicts=conflicts)
        return dict(docs=docs,queries=queries,labels=labels),meta


def release(cache,out,phase,parts=("docs","queries","labels")):
    manifest={}
    for name in CORPORA:
        data,meta=partition(archive(cache,name),name,phase)
        dest=out/STAGES[phase]/name
        manifest[name]={**meta,"parts":{}}
        for kind in parts:
            value=data[kind]
            write(dest/(kind+".json"),value)
            manifest[name]["parts"][kind]={"sha256":hashof(value),"records":binding(value)}
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("workspace",type=Path)
    args=parser.parse_args()
    for i in (0,1):
        write(args.workspace/(STAGES[i]+"-manifest.json"),release(args.cache,args.workspace,i))
