"""Offline independent inventory/witness checker. No participant or wire implementation imports."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PROFILE="wolfprint-005/inventory-v1"


def need(test,msg):
    if not test:
        raise ValueError(msg)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def opened(key,tag,env):
    need(set(env)=={"data","sig"},"envelope fields")
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(bytes.fromhex(env["sig"]),
        PROFILE.encode()+b"\0"+tag.encode()+b"\0"+canonical(env["data"]))
    return env["data"]


def database(role, encoded, scope, expected):
    raw=base64.b64decode(encoded,validate=True)
    need(len(raw)<=1048576 and raw.startswith(b"SQLite format 3\0"),"audit database")
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/"audit.db"
        file.write_bytes(raw)
        db=sqlite3.connect(file.as_uri()+"?immutable=1&mode=ro",uri=True)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            need(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"sqlite integrity")
            extra="inventory" if role=="destination" else "pending"
            need(set(db.execute("SELECT name,type FROM sqlite_schema WHERE type!='index'"))==
                 {(n,"table") for n in ("anchor","log",extra)},"database scope")
            need(db.execute("SELECT * FROM anchor").fetchall()==[(scope,role)],"store anchor")
            rows=[(i,op,json.loads(g),json.loads(r)) for i,op,g,r in
                  db.execute("SELECT seq,op,grant,receipt FROM log ORDER BY seq")]
            need(rows==expected,"durable operation, grant or receipt")
            if role=="destination":
                need(db.execute("SELECT id,balance,revoked FROM inventory").fetchall()==[(1,6,1)],
                     "durable destination balance or fence")
            else:
                need(db.execute("SELECT * FROM pending").fetchall()==[],"outstanding witness grant")
        finally:
            db.close()


def verify(folder,pins,*,distinct=False):
    run,w,d=pins["run"],pins["witness"],pins["destination"]
    need(isinstance(run,str) and run and w!=d and len(bytes.fromhex(w))==len(bytes.fromhex(d))==32,
         "external run and distinct public roots")
    scope=sha(dict(version=PROFILE,audience="fixture/inventory",capacity=7,run=run,witness=w,destination=d))
    records={}
    for role in ("witness","destination"):
        env=json.loads((folder/(role+"-audit.json")).read_bytes())
        body=opened(pins[role],"audit",env)
        need(set(body)=={"role","scope","enrollments","messages","database"},"unsupported audit claim")
        need(body["role"]==role and body["scope"]==scope,"role and enrollment")
        records[role]=body
    a,b=records.values()
    need(a["enrollments"]==b["enrollments"] and a["messages"]==b["messages"],"independent role exports differ")
    kernels=[]
    for role in records:
        e=opened(pins[role],"enroll",a["enrollments"][role])
        need(e["run"]==run and e["public"]==pins[role] and e["role"]==role and len(bytes.fromhex(e["kernel"]))==32,
             "role enrollment")
        kernels.append(e["kernel"])
    split=len(set(kernels))==2
    need(not distinct or split,"separate kernel requirement")
    msgs=a["messages"]
    need(set(msgs)=={"d1","w1","d2","w2","d3","w3"},"campaign completeness")
    contents={}
    for tag,msg in msgs.items():
        m=opened(d if tag[0]=="d" else w,"message",msg)
        need(m["scope"]==scope and m["name"]==tag,"message substitution")
        contents[tag]=m["payload"]
    d1,w1,d2,w2,d3,w3=(contents[k] for k in ("d1","w1","d2","w2","d3","w3"))
    for obj,fields in ((w1,("issue","repeat","waiting_fence")),
                       (w2,("uncertain","settle","again","conflict","stale","fence")),
                       (w3,("settle","stale","fresh","final"))):
        need(set(obj)==set(fields),"missing witness decision")
    genesis=sha(["genesis",scope])
    debit,fence=(sha([scope,operation]) for operation in ("redeem-1","revoke"))
    first,old,child,end=(d1["fresh"],d2["old"],d2["child"],d3["current"])
    challenges=[opened(d,"challenge",msg) for msg in (first,old,child,end)]
    sessions=[c["session"] for c in challenges]
    need(all(len(bytes.fromhex(n))==32 for n in sessions) and len(set(sessions[:3]))==3
         and sessions[2]==sessions[3],"fresh process sessions")
    g1=w1["issue"]["data"]["grant"]
    g2=w2["fence"]["data"]["grant"]
    chain=[(genesis,None)]
    expected=[]
    for seq,op,action,session,grant,receipt in (
            (1,debit,"redeem",sessions[0],g1,challenges[2]["last"]),
            (2,fence,"revoke",sessions[2],g2,challenges[3]["last"])):
        g=opened(w,"grant",grant)
        tick=g["issued"]
        need(type(tick) is int and g==dict(scope=scope,seq=seq,prior=chain[-1][0],session=session,
                                          action=action,op=op,issued=tick,expires=tick+180),"scoped grant")
        r=opened(d,"receipt",receipt)
        tip=sha([chain[-1][0],sha(grant)])
        need(type(r["at"]) is int and tick<=r["at"]<tick+180 and r==dict(scope=scope,seq=seq,
             prior=chain[-1][0],op=op,grant=sha(grant),tip=tip,balance=6,revoked=seq==2,at=r["at"]),
             "transaction receipt or validity interval")
        expected.append((seq,op,grant,receipt))
        chain.append((tip,receipt))
    for c,seq in zip(challenges,(0,0,1,2)):
        tip,last=chain[seq]
        need(c==dict(scope=scope,seq=seq,tip=tip,last=last,session=c["session"]),"native cut")
    need(d2["interruption"]=={"exit":-9} and d2["missing"]==d2["altered"]=={"outcome":"BAD_SIGNATURE"},
         "post-commit crash and missing/changed permit")
    need(d2["old"]==d2["old_after"] and d2["restored_attempt"]=={"outcome":"LOST_SESSION"},
         "restored store or delayed grant")
    retrieved=dict(outcome="RECORDED",receipt=chain[1][1])
    need(d2["returned"]==d3["historical"]==retrieved and d3["applied"]==dict(outcome="APPLIED",receipt=chain[2][1])
         and d3["duplicate"]==dict(outcome="RECORDED",receipt=chain[2][1]),"stable receipt or duplicate effect")
    calls=[
        (w1["issue"],first,"redeem",debit,"ISSUED",0,g1),(w1["repeat"],first,"redeem",debit,"ISSUED",0,g1),
        (w1["waiting_fence"],first,"revoke",fence,"OUTSTANDING",0,None),
        (w2["uncertain"],old,"redeem",debit,"UNCERTAIN",0,None),
        (w2["settle"],child,None,None,"SETTLED",1,None),(w2["again"],child,None,None,"CURRENT",1,None),
        (w2["conflict"],child,"revoke",debit,"SPENT",1,None),(w2["stale"],old,None,None,"STALE_CUT",1,None),
        (w2["fence"],child,"revoke",fence,"ISSUED",1,g2),(w3["settle"],end,None,None,"SETTLED",2,None),
        (w3["stale"],child,None,None,"STALE_CUT",2,None),
        (w3["fresh"],end,"redeem",sha([scope,"redeem-2"]),"REVOKED",2,None),
        (w3["final"],end,None,None,"CURRENT",2,None)]
    for ans,c,act,op,outcome,seq,grant in calls:
        need(opened(w,"answer",ans)==dict(scope=scope,request=sha([c,act,op]),outcome=outcome,
             tip=chain[seq][0],seq=seq,last=chain[seq][1],grant=grant),"witness decision")
    for role,record in records.items():
        database(role,record["database"],scope,expected)
    return dict(technical_replay="PASS",distinct_linux_kernels=split,witness_decisions=len(calls),
                initial_units=7,final_units=6,redemptions=1,revocations=1,independent_operator_custody="NOT_RUN",
                independently_writable_consensus="NOT_RUN")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("evidence",type=Path)
    p.add_argument("--pins",required=True,type=Path)
    p.add_argument("--require-distinct-kernels",action="store_true")
    a=p.parse_args()
    print(json.dumps(verify(a.evidence,json.loads(a.pins.read_bytes()),distinct=a.require_distinct_kernels),sort_keys=True))


if __name__=="__main__":
    main()
