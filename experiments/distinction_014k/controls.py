"""Adversarial checks on qualification, authority, evidence and invoices."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from experiments.distinction_014i.authority import Gate
from .contract import check, read, save
from .qualify import certify
from .verify import audit, check_signature


def controls(folder):
    rejected = {}
    def reject(label, reason, action):
        try:
            action()
        except ValueError as exc:
            check(reason in str(exc),"unexpected control result "+label)
            rejected[label] = str(exc)
        else:
            raise ValueError("false approval: "+label)
    plans = read(folder/"plans.json")
    mixed = plans["retire-2"]["certificate"]
    fake = {int(h):v for h,v in mixed["coverage"].items()}
    fake[2] = dict(matches=97,first=None)
    img = folder/"retire-2.pyz"
    reject("claimed_complete_slice","coverage certificate",lambda:certify(img,"retire","A",(2,8,16),fake,None))
    reject("removed_required_fallback","fallback obligation",
           lambda:certify(img,"retire","A",(2,8,16),{int(k):v for k,v in mixed["coverage"].items()},None))
    sig = read(folder/"signatures.json")["retire"][0][0]
    blob = (folder/"retire-0.pyz").read_bytes()
    cert = plans["retire-0"]["certificate"]
    grant = sig["permit"]
    gate = Gate(bytes.fromhex(sig["root"]),"plain")
    gate.advance(0)
    gate.install(grant,blob,cert)
    reject("changed_installed_bytes","artifact binding",lambda:gate.dispatch(grant,blob+b"!",cert))
    reject("different_qualification","artifact binding",lambda:gate.dispatch(grant,blob,dict(cert,checked=0)))
    reject("cross_contract_grant","authority grant scope",lambda:check_signature(sig,"retire",1,plans["retire-1"]))
    ticket = gate.dispatch(grant,blob,cert)
    gate.advance(1)
    sink = BytesIO()
    reject("stale_correct_answer","stale model generation",lambda:gate.publish(ticket,grant,blob,cert,b"B",sink))
    check(sink.getvalue()==b"","denied publication effect")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for p in folder.iterdir():
            if p.is_file():
                shutil.copyfile(p,root/p.name)
        with ZipFile(root/"wrong.pyz","w") as z:
            z.writestr("__main__.py","")
            z.writestr("program.py","def act(h,p,s): return 'H'\n")
        reject("wrong_standalone_program","executable action",lambda:certify(root/"wrong.pyz","direct","A",(8,),{},None))
        original = read(folder/"records.json")
        for label,why in [("unpaid_worker","operating invoice"),("invented_release","protected result"),
                          ("missing_deployment","zip()")]:
            rows = deepcopy(original)
            sample = next(r for r in rows["withhold"][0] if r["work"])
            if label=="unpaid_worker":
                sample["bill"]["worker"] = 0
            elif label=="invented_release":
                rows["withhold"][0][0]["sink"] = "X"
            else:
                rows["withhold"][0] = []
            save(root/"records.json",rows)
            reject(label,why,lambda:audit(root))
    return rejected
