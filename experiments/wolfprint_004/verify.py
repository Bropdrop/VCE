"""Independent reader for both stores. No imports from the native gate, witness or campaign."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from experiments.wolfprint_003.verify import Model, digest, enc, need, sig

# The cut column is the private native sequence after the call, not a publication count.
CASES = """
empty READY 0
sibling DENIED 0
first PUBLISHED 1
ordinary-replay DENIED 1
fresh-challenge-same-id DENIED 1
initial-receipt RECORDED 1
prepare-never-arrived BLOCKED 1
empty-in-flight READY 1
absence-before-delivery NO_TERMINAL_RECORD 1
prepared-needs-reconcile BLOCKED 1
cancel-late-prepare CANCELLED 2
cancelled-replay DENIED 2
cancelled-id-new-challenge DENIED 2
crash-after-prepare KILLED 2
witness-offline BLOCKED 2
crash-reconciling-after-install KILLED 3
cancel-after-second-crash CANCELLED 3
repeated-reconcile READY 3
finish-in-transit BLOCKED 4
revoke-not-yet-admitted BLOCKED 4
race-first CANCELLED 4
race-second READY 4
cancelled-receipt RECORDED 4
terminal-reply-lost BLOCKED 5
retrieve-existing READY 5
recover-published-receipt RECORDED 5
published-replay DENIED 5
expired-at-witness CANCELLED 6
fresh-after-recovery PUBLISHED 7
sealed-rollback BLOCKED 6
rollback-receipt BLOCKED 6
fabricated-status BLOCKED 7
stale-status BLOCKED 7
interrupted-move BLOCKED 7
rollback-outside-reservation BLOCKED 6
resolve-move MOVED 8
retired-source DENIED 8
new-site PUBLISHED 9
interrupted-revocation BLOCKED 9
fenced-before-resolution BLOCKED 9
crash-after-revocation-seal KILLED 10
revocation-settled READY 10
revocation-receipt RECORDED 10
queued-after-revocation DENIED 10
fresh-after-revocation DENIED 10
historical-receipt RECORDED 10
terminal READY 10
""".strip().splitlines()


def v4(key,role,obj):
    return sig(key,"004/"+role,obj)


def native_proof(policy,tip,signature):
    body = {"state_sha256":tip[1],"policy_sha256":digest(policy)}
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(policy["resource"])).verify(
        bytes.fromhex(signature),b"quorvane/finance/history/access-state/v1\0"+enc(body))


def packet(policy,site,item,sibling=False):
    ref=policy["sites"][site]
    req=item["request"]
    grant=sig(policy["owner"],"grant",item["grant"])
    challenge=sig(policy["resource"],"challenge",req["challenge"])
    notice=sig(ref["attestor"],"peer",item["observation"])
    msg=digest(["request",req])
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(ref["holder"])).verify(
        bytes.fromhex(item["proof"]),bytes.fromhex(msg))
    need(notice["proof"]==item["proof"] and notice["request"]==msg,"request attestation")
    observed=notice["peer"]
    if sibling:
        need(observed["pid"]!=ref["peer"]["pid"] and all(observed[k]==ref["peer"][k] for k in
             ("uid","gid","boot_id","exe_sha256","source_sha256","argv_sha256")),"sibling control")
    else:
        need(observed==ref["peer"],"enrolled process")
    need(challenge["site"]==site==grant["site"] and challenge["policy"]==grant["policy"]==digest(policy)
         and challenge["grant"]==req["grant"]==digest(item["grant"]) and challenge["value"]==req["value"]
         and len(bytes.fromhex(challenge["nonce"]))==32 and challenge["operation"]==req["operation"]
         and len(bytes.fromhex(req["operation"]))==32 and grant["holder"]==ref["holder"]
         and grant["audience"]=="wolfprint-003/publication" and grant["values"]==["B","H"] and
         req["value"] in grant["values"] and 0<grant["end"]-grant["start"]<=60
         and challenge["end"]-challenge["start"]==60,"scope, stable identifier or challenge")
    return req,grant,challenge


def decisions(folder,p,archive):
    m=Model(p,folder/"current")
    history=v4(p["witness"],"history",archive["history"])
    need(history["policy"]==m.policy and archive["genesis"]==m.tip(),"genesis enrollment")
    items=history["decisions"]
    last=None
    by_operation={}
    for proposal,seal,installed in items:
        candidate=proposal["candidate"]
        c=v4(p["resource"],"candidate",candidate)
        r=v4(p["witness"],"receipt",seal)
        parent=m.tip()
        op=c["operation"]
        need(not m.revoked and op not in by_operation and c["epoch"]==m.epoch and c["policy"]==m.policy
             and c["prior"]==parent and c["prior_receipt"]==digest(last),"active predecessor or unique operation")
        kind=c["kind"]
        if kind=="publish":
            req,grant,ch=packet(p,c["route"],c["input"])
            need(c["route"]==m.active and req["operation"]==op and grant["epoch"]==m.epoch and
                 max(grant["start"],ch["start"],m.watermark)<=c["admitted"]<c["deadline"]==
                 min(grant["end"],ch["end"]),"admission time or epoch")
            m.watermark=c["admitted"]
            m.used[op]=digest(req)
            published=r["method"]=="finish" and c["admitted"]<=r["at"]<c["deadline"]
            outcome="PUBLISHED" if published else "CANCELLED"
        else:
            order=sig(p["owner"],"order",c["input"])
            need(kind==order["op"] and kind in ("move","revoke") and order["epoch"]==m.epoch and
                 order["policy"]==m.policy and op==digest(c["input"]) and c["deadline"] is None,"owner change")
            if kind=="move":
                need(m.active=="source","source of transfer")
                m.active="destination"
            else:
                m.revoked=True
            m.epoch+=1
            outcome={"move":"MOVED","revoke":"REVOKED"}[kind]
        m.events.append(candidate)
        m.recorded.append(m.tip())
        native_proof(p,m.tip(),installed)
        need(r["method"] in ("finish","resolve") and r==dict(policy=m.policy,prior=parent,prior_receipt=digest(last),
             tip=m.tip(),proposal=digest(proposal),operation=op,outcome=outcome,at=r["at"],method=r["method"])
             and proposal["after"]==m.tip(),"terminal decision or reconstructed native hash")
        if m.tip()[0]==6:
            m.disk(folder/"older")
        by_operation[op]=(proposal,seal)
        last=seal
    m.disk(folder/"current")
    need(history["state"]==dict(tip=m.tip(),last=last,pending=None),"terminal witness state")
    return m,items,by_operation


def exchanges(p,d,items):
    tip,last,pending=d["genesis"],None,None
    count=0
    nonces=set()
    known={}
    snapshots=[]
    for i,wire in enumerate(d["forwards"]):
        cmd=v4(p["resource"],"rpc",wire["msg"])
        need(cmd["policy"]==digest(p) and len(bytes.fromhex(cmd["nonce"]))==32,"rpc scope")
        need(cmd["nonce"] not in nonces,"unexpected repeated delivered RPC")
        nonces.add(cmd["nonce"])
        op,arg=cmd["op"],cmd["arg"]
        if "refusal" in wire:
            if i==d["probes"]["invalid-native-proof"]:
                need(pending is not None and op=="finish" and arg["proposal"]==digest(pending)
                     and arg["installed"]=="00"*64,"substituted installation proof")
            else:
                need(i==d["probes"]["competing-reservation"] and op=="prepare" and pending is not None
                     and pending["candidate"]==arg["candidate"] and pending!=arg,"conflicting proposal")
            continue
        reply=v4(p["witness"],"reply",wire["reply"])
        need(reply["request"]==digest(cmd),"response challenge")
        if op=="status":
            want=dict(tip=tip,last=last,pending=pending)
        elif op=="prepare":
            c=v4(p["resource"],"candidate",arg["candidate"])
            need(c["prior"]==tip and c["prior_receipt"]==digest(last) and c["policy"]==digest(p) and
                 (pending is None or pending==arg) and arg["after"][0]==tip[0]+1,"reserve exact successor")
            pending=arg
            want=digest(arg)
        elif op=="lookup":
            want=known.get(arg)
        else:
            need(op in ("finish","resolve"),"wire operation")
            if pending is not None and arg["proposal"]==digest(pending):
                proposal,seal,proof=items[count]
                need(proposal==pending and proof==arg["installed"] and seal["data"]["method"]==op
                     and arg["seq"]==tip[0]+1,"first terminal write")
                count+=1
                last,tip,pending=seal,proposal["after"],None
                known[seal["data"]["operation"]]=seal
            else:
                need(0<arg["seq"]<=count,"terminal lookup range")
            want=items[arg["seq"]-1][1]
            need(want["data"]["proposal"]==arg["proposal"],"late response conflict")
        need(reply["result"]==want,"witness transition response")
        snapshots.append(dict(tip=tip,last=last,pending=pending))
    need(count==len(items) and pending is None,"unaccounted decision")
    for restart in d["restarts"]:
        h=v4(p["witness"],"history",restart["before"])
        need(restart["exit"]==-9 and restart["before"]==restart["after"] and h["state"] in snapshots
             and h["policy"]==digest(p) and h["decisions"]==items[:h["state"]["tip"][0]],"witness restart")
    need(len(d["restarts"])==2,"restart scope")


def verify(folder, enrollment):
    d=json.loads(gzip.decompress((folder/"transcript.json.gz").read_bytes()))
    p=d["policy"]
    need(enrollment=={"policy":digest(p),"genesis":d["genesis"]} and
         p["protocol"]=="wolfprint-004/v1","trusted enrollment")
    keys=[p["resource"],p["owner"],p["witness"],*(s[k] for s in p["sites"].values() for k in ("attestor","holder"))]
    need(len(set(keys))==7 and set(p["sites"])=={"source","destination"},"separate enrolled roles")
    m,items,ops=decisions(folder,p,d)
    exchanges(p,d,items)
    cases=d["cases"]
    need(len(cases)==len(CASES),"case count")
    raced=[c for c in cases if c["label"].startswith("race-")]
    need({c["label"] for c in raced}=={"race-source","race-destination"} and
         raced[0]["calls"][0]["forward"]<raced[1]["calls"][0]["forward"],"concurrent reconcilers")
    names={}
    used=set(d["probes"].values()) | set(d["delayed"].values())
    modes={}
    for c,spec in zip(cases,CASES):
        label=c["label"]
        name=("race-first" if c is raced[0] else "race-second") if label.startswith("race-") else label
        expected,outcome,seq=spec.split()
        need(name==expected and c["native"]["tip"]==m.recorded[int(seq)],"case order or native state")
        native_proof(p,c["native"]["tip"],c["native"]["signature"])
        names[name]=c
        if name in ("sealed-rollback","rollback-outside-reservation","rollback-receipt"):
            actual=[sha256((folder/"older"/part/"state").read_bytes()).hexdigest() for part in ("resource","head")]
            need(c["restored_bytes"]==[actual,actual],"restored bytes changed during refusal")
        kind,site,val=c["action"]
        if kind=="publish":
            packet(p,site,val,sibling=label=="sibling")
        elif kind=="administer":
            sig(p["owner"],"order",val)
        for call in c["calls"]:
            cmd=v4(p["resource"],"rpc",call["msg"])
            need(cmd["policy"]==digest(p),"attempt binding")
            if call["mode"]!="normal":
                modes[label]=[cmd["op"],call["mode"]]
            if call["mode"]=="stale":
                stale=v4(p["witness"],"reply",call["delivered"])
                need(call["delivered"]==d["forwards"][0]["reply"] and stale["request"]!=digest(cmd),
                     "old signed status used as a fresh response")
            if call["mode"]=="fabricated":
                need(call["delivered"]==dict(d["forwards"][0]["reply"],signature="00"*64),"fabricated signature")
            idx=call["forward"]
            if idx is None:
                need(call["mode"] in ("offline","hold","kill-before","stale","fabricated"),"missing RPC")
            else:
                need(idx not in used and d["forwards"][idx]["msg"]==call["msg"],"exchange accounting")
                used.add(idx)
        if outcome=="KILLED":
            need(c["result"]=={"exit":-9} and c["calls"][-1]["mode"].startswith("kill-"),"abrupt exit")
            continue
        diag=v4(p["resource"],"diagnostic",c["result"]["diagnostic"])
        r=diag["result"]
        need(diag["policy"]==digest(p) and diag["action"]==digest(c["action"]) and r["outcome"]==outcome,
             "resource diagnostic or verdict")
        if outcome=="READY":
            need(r["tip"]==m.recorded[int(seq)] and r["last"]==(items[int(seq)-1][1] if int(seq) else None),
                 "ready cut")
        if "receipt" in r:
            seal=r["receipt"]
            proposal,stored=ops[seal["data"]["operation"]]
            need(seal==stored and (outcome=="RECORDED" or r["tip"]==proposal["after"] and
                 outcome==seal["data"]["outcome"]),"original receipt")
            candidate=proposal["candidate"]["data"]
            if kind=="receipt":
                need(val==candidate["operation"],"lookup operation")
            if kind in ("publish","administer"):
                need(candidate["input"]==val,"submitted input")
            if seal["data"]["outcome"]=="PUBLISHED":
                need(r.get("publication")==dict(operation=candidate["operation"],epoch=candidate["epoch"],
                     site=candidate["route"],value=candidate["input"]["request"]["value"]),"certified value")
            else:
                need("publication" not in r,"nonpublication output")
        else:
            need("publication" not in r,"uncertified value")
    need(used==set(range(len(d["forwards"]))),"wire census")
    expected_modes={"prepare-never-arrived":["prepare","hold"], "crash-after-prepare":["prepare","kill-after"],
        "witness-offline":["status","offline"], "crash-reconciling-after-install":["resolve","kill-before"],
        "finish-in-transit":["finish","hold"], "terminal-reply-lost":["finish","drop"],
        "expired-at-witness":["finish","expire"], "stale-status":["status","stale"], "fabricated-status":["status","fabricated"],
        "interrupted-move":["prepare","drop"], "interrupted-revocation":["prepare","drop"],
        "crash-after-revocation-seal":["resolve","kill-after"]}
    need(modes==expected_modes,"fault schedule")
    for delay,label in (("old-prepare","prepare-never-arrived"),("late-finish","finish-in-transit")):
        need(d["forwards"][d["delayed"][delay]]["msg"]==names[label]["calls"][-1]["msg"],"delayed envelope")
    for original,retry in (("first","fresh-challenge-same-id"),("prepare-never-arrived","cancelled-id-new-challenge")):
        a,b=[names[k]["action"][2]["request"] for k in (original,retry)]
        need(a["operation"]==b["operation"] and a["challenge"]!=b["challenge"],"stable ID with fresh challenge")
    need(names["queued-after-revocation"]["action"]==names["fenced-before-resolution"]["action"],"queued packet")
    need(names["initial-receipt"]["action"]==names["historical-receipt"]["action"],"post-revocation retrieval")
    for original,retry in (("first","ordinary-replay"),("prepare-never-arrived","cancelled-replay"),
                           ("terminal-reply-lost","published-replay")):
        need(names[original]["action"]==names[retry]["action"],"original packet replay")
    for label, source, expected in (("recover-published-receipt","terminal-reply-lost","PUBLISHED"),
                                    ("cancelled-receipt","finish-in-transit","CANCELLED")):
        op=names[source]["action"][2]["request"]["operation"]
        receipt=names[label]["result"]["diagnostic"]["data"]["result"]["receipt"]
        need(ops[op][1]==receipt and receipt["data"]["outcome"]==expected,"recover exact operation")
    need(items[5][1]["data"]["at"]>=items[5][0]["candidate"]["data"]["deadline"] and
         items[5][1]["data"]["method"]=="finish","expiry at decision")
    need(d["forwards"][d["delayed"]["late-finish"]]["reply"]["data"]["result"]==items[3][1]
         and items[3][1]["data"]["outcome"]=="CANCELLED","late finish respects cancellation")
    absent=names["absence-before-delivery"]
    need(absent["action"][2]==names["prepare-never-arrived"]["action"][2]["request"]["operation"] and
         absent["calls"][-1]["msg"]["data"]["op"]=="lookup" and
         d["forwards"][absent["calls"][-1]["forward"]]["reply"]["data"]["result"] is None,"absence before delivery")
    fresh=names["fresh-after-revocation"]["action"]
    need(fresh[1]==m.active and fresh[2]["grant"]["data"]["epoch"]==m.epoch and m.revoked,"current epoch revoked")
    tally=Counter(r["data"]["outcome"] for _,r,_ in items)
    return dict(cases=len(cases),terminal_decisions=len(items),outcomes=dict(tally),resource_kills=3,
                witness_kills=2,witness_messages=len(used),worker_uid_separated=all(
                    s["peer"]["uid"]!=d["service_uid"] for s in p["sites"].values()))
