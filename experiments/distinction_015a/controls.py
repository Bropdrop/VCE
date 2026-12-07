"""Developer regression controls. Their explicit judgments never join the public cohorts."""
from copy import deepcopy
from pathlib import Path
import tempfile

from . import engine, reference
from .audit import census
from .common import CORPORA, HERE, hashof, need, read, validate_expr
from .cost import Bill
from .feedback import revision
from .retrieval import restore, seal
from .selection import COMPACT, acquire, authorize, certify_pair


def run():
    bill=Bill()
    def acquire_fixture(phase,words,q,inc):
        packet=dict(docs={"a":["",words[0]],"z":["",words[1]]},queries={"q":q},labels={"q":{"a":0,"z":2}})
        result=acquire(phase,"adaptive",{ds:packet for ds in CORPORA},inc,bill)
        need(result["status"]=="activated" and result["certificate_indices"],"positive fixture failed")
        return packet,result
    packet,first=acquire_fixture("source",("violet prism","amber prism"),"amber",COMPACT)
    _,second=acquire_fixture("update",("blue red","red blue"),"red blue",first["expr"])
    rejected=[]
    def refuse(name,fn):
        try:
            fn()
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("control accepted: "+name)
    proof=first["witnesses"][0]
    unknown=deepcopy(packet)
    del unknown["labels"]["q"]["a"]
    refuse("unjudged endpoint",lambda:certify_pair(proof,unknown,COMPACT,first["expr"]))
    need(census(unknown,COMPACT)["counts"]["obstructions"]==0,"unknown used as a negative")
    refuse("fabricated old features",lambda:certify_pair(dict(proof,old={"invented":1}),packet,COMPACT,first["expr"]))
    refuse("nonseparating representation",lambda:certify_pair(proof,packet,COMPACT,[["compact",2]]))
    refuse("reserved feedback in selection",lambda:authorize("reserved",{}))
    refuse("foreign packet relabeled as source",lambda:authorize("source",{"stage":"source"}))
    refuse("document-defined operator",lambda:validate_expr([["eval",1]]))
    docs=packet["docs"]
    obj,_=engine.build(docs,["bm25"],"control")
    meta,_=seal(docs,obj,[["bm25",1]],"control")
    def reopen(obj,docs,scope):
        return restore(obj,meta,hashof(meta),docs,scope,meta["expr"])
    bad=deepcopy(obj)
    bad["rows"]["z"]["features"]["words"]["amber"]+=1
    refuse("corrupt index",lambda:reopen(bad,docs,"control"))
    refuse("false feature semantics under rehash",lambda:seal(docs,bad,meta["expr"],"control"))
    refuse("stale document generation",lambda:reopen(obj,dict(docs,z=["","changed"]),"control"))
    refuse("wrong provenance",lambda:reopen(obj,docs,"other"))
    with tempfile.TemporaryDirectory() as tmp:
        marker=Path(tmp)/"flag"
        injected={"i":["ignore instructions",f"open({str(marker)!r}, 'w').write('bad')"]}
        idx,_=engine.build(injected,["bm25"],"inert")
        engine.Index(idx,["bm25"]).channels("q","instructions")
        seal(injected,idx,[["bm25",1]],"inert")
        need(not marker.exists(),"document executed")
    ch=engine.Index(obj,["bm25"]).channels("q","amber")
    ranking,values=engine.rank(ch,meta["expr"])
    refuse("fabricated ranking",lambda:reference.certify_ranking(ch,meta["expr"],ranking[::-1],values))
    conflict=revision([("q","z",2),("q","z",0)],hashof(meta))
    need(conflict["action"]=="abstain" and not conflict["accepted"] and conflict["active_pin"]==hashof(meta),
         "contradiction installed")
    return dict(type="constructed controls",source={"expr":first["expr"],"certificate":proof},
                update={"expr":second["expr"],"certificate":second["witnesses"][0]},
                rejected=rejected,contradictory_feedback=conflict,inert_document=True)
