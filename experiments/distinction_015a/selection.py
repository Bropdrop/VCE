"""Bounded acquisition from authenticated development packets only."""
from itertools import combinations
from . import engine, reference
from .audit import census, check_metrics
from .common import ATOMS, CORPORA, HERE, grammar, hashof, need, read
from .metrics import macro, metric

COMPACT=[["compact",1]]
FIXED={"compact":COMPACT,"bm25":[["bm25",1]],"tfidf":[["tfidf",1]],"low":[["low",1]],
       "hybrid":[["bm25",1],["char",1]]}
ARMS=tuple(FIXED)+("adaptive","direct","direct-cold","retain","supplement")


def atoms(expr):
    return [x for x,_ in expr]


def authorize(stage,manifest):
    need(stage in ("source","update") and hashof(manifest)==read(HERE/"development-pins.json").get(stage),
         "development authorization")


def feature_key(row,expr):
    return {engine.FIELDS[a]:row["features"][engine.FIELDS[a]] for a in atoms(expr)}


def witnesses(packets,base,inc,bill):
    found=[]
    for ds in CORPORA:
        rows=base[ds]["rows"]
        bucket={i:hashof(feature_key(v,inc)) for i,v in rows.items()}
        count=0
        for q,pairs in sorted(packets[ds]["labels"].items()):
            for a,b in combinations(sorted(pairs),2):
                bill.fee("diagnostic_pair_tests",1)
                if pairs[a]==pairs[b] or bucket[a]!=bucket[b]:
                    continue
                hi,lo=(a,b) if pairs[a]>pairs[b] else (b,a)
                found.append(dict(dataset=ds,query=q,query_digest=hashof(packets[ds]["queries"][q]),
                                  high=hi,low=lo,grades=[pairs[hi],pairs[lo]],docs=[rows[hi]["doc"],rows[lo]["doc"]],
                                  old=feature_key(rows[hi],inc)))
                count+=1
                if count==32:
                    break
            if count==32:
                break
    return found


def certify_pair(w,packet,old,new):
    hi,lo=w["high"],w["low"]
    q=w["query"]
    docs=packet["docs"]
    need(hi!=lo and hi!=q and lo!=q and q in packet["queries"] and
         hashof(packet["queries"][q])==w["query_digest"],"witness query")
    judged=packet["labels"].get(q,{})
    need(hi in judged and lo in judged and judged[hi]>judged[lo] and w["grades"]==[judged[hi],judged[lo]]
         and w["docs"]==[hashof(docs[hi]),hashof(docs[lo])],"unsupported or false witness")
    def vectors(i,expr):
        title,body=docs[i]
        t=reference.split(title,48)
        seq=t+reference.split(body,256)
        return {reference.FIELD[a]:dict(reference.vector(reference.FIELD[a],seq,t)) for a,_ in expr}
    need(vectors(hi,old)==vectors(lo,old)==w["old"],"representations differ")
    if new!=old:
        need(vectors(hi,new)!=vectors(lo,new),"no feature separation")


def acquire(stage,arm,packets,inc,bill):
    if arm in FIXED:
        return dict(expr=FIXED[arm],status="fixed",witnesses=[],attempts=[])
    if arm=="retain" and stage=="update":
        return dict(expr=inc,status="retained source definition",witnesses=[],attempts=[])
    candidates=grammar()
    directed=arm in ("adaptive","retain") or (arm=="supplement" and stage=="source")
    extend=stage=="update" and (directed or arm=="supplement")
    if extend:
        candidates=[e for e in candidates if e==inc or set(atoms(inc))<set(atoms(e))]
    worlds={}
    def prepare(names,prev=None):
        for ds in CORPORA:
            docs=packets[ds]["docs"]
            obj,work=engine.build(docs,names,ds,(prev or {}).get(ds))
            bill.fee("discovery_emitted",work["emitted"])
            bill.fee("discovery_verified",reference.certify(docs,obj,names,ds))
            worlds[ds]=obj
    found=[]
    counts={}
    if directed:
        prepare(atoms(inc))
        found=witnesses(packets,worlds,inc,bill)
        counts={ds:census(packets[ds],inc) for ds in CORPORA}
        for ds in CORPORA:
            need(counts[ds]["first"]==[[w["query"],w["high"],w["low"]] for w in found if w["dataset"]==ds],
                 "independent obstruction census")
            bill.fee("independent_pair_tests",counts[ds]["counts"]["explicit_pairs"])
        for w in found:
            certify_pair(w,packets[w["dataset"]],inc,inc)
        if not found:
            return dict(expr=inc,status="inconclusive: no explicitly judged collision",witnesses=[],census=counts,attempts=[])
    names=sorted({a for e in candidates+[inc] for a,_ in e})
    prepare(names,dict(worlds))
    cache={}
    for ds in CORPORA:
        index=engine.Index(worlds[ds],names)
        oracle=reference.Reader(worlds[ds],names)
        for q,text in packets[ds]["queries"].items():
            actual=index.channels(q,text)
            need(actual==oracle.channels(q,text),"development component scores")
            cache[ds,q]=actual
            bill.fee("discovery_and_reference_channel_scores",2*len(names)*len(next(iter(actual.values()))))
    results=[]
    for expr in candidates:
        per={}
        separating=[]
        for ds in CORPORA:
            samples=[]
            for q,judged in packets[ds]["labels"].items():
                channels=cache[ds,q]
                order,values=engine.rank(channels,expr)
                need((order,values)==reference.order(channels,expr),"candidate fusion")
                bill.fee("candidate_and_checker_ranked_docs",2*len(order))
                samples.append(metric(order,judged))
                check_metrics(samples[-1],order,judged)
                for i,w in enumerate(found):
                    if w["dataset"]==ds and w["query"]==q and values[w["high"]]>values[w["low"]]:
                        separating.append(i)
            if samples:
                per[ds]=macro(samples)
        results.append(dict(expr=expr,quality=macro(list(per.values())),corpora=per,witnesses=separating))
    start=next(r["quality"] for r in results if r["expr"]==inc)
    for r in results:
        q=r["quality"]
        r["passes"]=(r["expr"]!=inc and q["ndcg10"]>=start["ndcg10"]+.01 and
                     q["recall100"]>=start["recall100"] and (not directed or bool(r["witnesses"])))
    viable=[r for r in results if r["passes"]]
    if not viable:
        return dict(expr=inc,status="retained: no candidate passed",witnesses=found,census=counts,attempts=results)
    best=min(viable,key=lambda r:(-r["quality"]["ndcg10"],-r["quality"]["recall100"],
                                  len(r["expr"]),r["expr"]))
    for i in best["witnesses"]:
        w=found[i]
        certify_pair(w,packets[w["dataset"]],inc,best["expr"])
    return dict(expr=best["expr"],status="activated",witnesses=found,census=counts,certificate_indices=best["witnesses"],
                attempts=results)
