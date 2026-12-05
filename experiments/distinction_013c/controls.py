"""Focused falsification of opportunity, acquisition, release and causal records."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from .gate import verify_block,verify_guard
from .preflight import validate
from .verify import audit,audit_source
from .wire import read,save,require,key
from .run import freeze,score


def controls(folder):
    records={}
    def reject(name,fn):
        try:
            fn()
        except ValueError as exc:
            records[name]=str(exc)
        else:
            raise AssertionError("control accepted: "+name)

    public=read(folder,"public")
    meta=read(folder,"metadata")
    proof=read(folder,"opportunities")
    reject("no_possible_profit",lambda:validate(public,meta,dict(proof,setup_upper=262144)))
    reject("missing_loss_anchor",lambda:validate(public,meta,dict(proof,anchors=proof["anchors"][:-1])))
    row=read(folder,"execution")[0]["receipts"]["learned"]
    block=bytearray.fromhex(row["block"])
    block[-1]^=1
    reject("wrong_byte_transition",lambda:verify_block(public[0]["table"],block,8))
    flags=bytearray.fromhex(row["guard"])
    flags[0]=0
    reject("false_suffix_shortcut",lambda:verify_guard(bytes.fromhex(read(folder,"execution")[0]["receipts"]["base"]["block"]),flags,4))
    changed=dict(row["model"],candidates=0)
    reject("forged_source_census",lambda:audit_source(public[0]["table"],changed))
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name in ("metadata","public","allocation","opportunities"):
            save(p,name,read(folder,name))
        freeze(p)
        require(read(p,"decisions")==read(folder,"decisions") and not (p/"execution.json").exists(),"selection visibility")
        records["no_reserved_results"]="identical decisions without execution evidence or packet generation"
        decisions=read(p,"decisions")
        decisions[0]["choices"]["adaptive"]["mode"]="learned"
        save(p,"decisions",decisions)
        reject("changed_purchase",lambda:score(p))
        seal=read(p,"freeze")
        save(p,"freeze",dict(seal,decisions=key(decisions)))
        execution=read(folder,"execution")
        save(p,"execution",execution)
        reject("resealed_hindsight_purchase",lambda:audit(p))
        for name in ("decisions","freeze"):
            save(p,name,read(folder,name))
        changed=deepcopy(execution)
        changed[0]["receipts"]["learned"]["costs"]["block_check"]=0
        save(p,"execution",changed)
        reject("free_verification",lambda:audit(p))
        save(p,"execution",execution[:-1])
        reject("missing_contract",lambda:audit(p))
        changed=deepcopy(execution)
        changed[0]["receipts"]["direct"]["answers"]="ff"
        save(p,"execution",changed)
        reject("wrong_strong_reference_answer",lambda:audit(p))
    return records
