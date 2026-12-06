"""Exercise stale approvals and an actual interrupted publication on public development data."""
from copy import deepcopy
from io import BytesIO
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from experiments.distinction_014g.study import session
from .authority import Gate,Issuer
from .contract import H,check,digest,read,wire
from .reference import qualify
from .hostaudit import audit
from .verify import verify_charges


def controls(folder,registry):
    path=folder/"A-shallow.pyz"
    blob=path.read_bytes()
    cert=registry["A-shallow"]["certificate"]
    results={}
    def reject(name,reason,fn,*args):
        try:
            fn(*args)
        except ValueError as e:
            check(str(e)==reason,f"{name}: unrelated rejection {e}")
            results[name]=reason
        else:
            raise ValueError("accepted "+name)
    issuer=Issuer(folder/"registry.json","update")
    try:
        gate=Gate(issuer.root,"update")
        gate.advance(0)
        first=issuer.issue(0,"shallow",blob)
        gate.install(first,blob,cert)
        gate.dispatch(first,blob,cert)
        sink=BytesIO()
        host=read(H/"evidence/opening.json")["hosts"][0]
        record,_=session(path,cert["image"],host)
        output=wire([[e for e in f["events"] if e.get("kind")=="release"] for f in record["fleets"]])
        gate.advance(1)
        reject("revision_before_publication","stale model generation",gate.publish,(0,1),first,blob,cert,output,sink)
        check(not sink.getvalue(),"stale protected output escaped")
        results["withheld_bundle"]=dict(bytes=len(output),digest=digest(output),published_bytes=0)
        gate.advance(7)
        reject("return_to_A","stale model generation",gate.dispatch,first,blob,cert)
        gate.advance(8)
        current=issuer.issue(8,"shallow",blob)
        gate.install(current,blob,cert)
        reject("corrupt_image","artifact binding",gate.dispatch,current,blob+b"x",cert)
        reject("wrong_policy","artifact binding",gate.dispatch,current,blob,dict(cert,tier="deep"))
        other=Gate(Ed25519PrivateKey.generate().public_key().public_bytes_raw(),"update")
        other.advance(8)
        reject("wrong_issuer","signature",other.install,current,blob,cert)
        changed=deepcopy(current)
        changed[0]["end"]+=1
        reject("tampered_expiry","signature",gate.install,changed,blob,cert)
        second_blob=(folder/"A-deep.pyz").read_bytes()
        second_cert=registry["A-deep"]["certificate"]
        nxt=issuer.issue(8,"deep",second_blob)
        gate.install(nxt,second_blob,second_cert)
        reject("superseded","inactive dispatch",gate.dispatch,current,blob,cert)
        reject("reinstall_superseded","stale sequence",gate.install,current,blob,cert)
        gate.advance(10)
        reject("expiry","expired approval",gate.dispatch,nxt,second_blob,second_cert)
        base=(folder/"A-plain.pyz").read_bytes()
        reject("unmodified_image_claiming_B","incorrect installed policy for version",qualify,"B","deep",
               folder/"A-deep.pyz",base,digest(base))
        damaged=deepcopy(record)
        damaged["fleets"][0]["events"].pop()
        reject("missing_release","missing release",audit,host,damaged,registry["A-shallow"],"A","shallow")
    finally:
        issuer.close()
    first_period=read(folder/"transcripts.json")["arms"]["update"]["periods"][0]["overlay"]
    altered=dict(first_period,signature_checks=0)
    reject("waived_boundary_verification","governance invoice",verify_charges,altered,first_period)
    return results
