"""Independent wire, native SQLite, transition and witness checker. No gate or trial imports."""
from collections import Counter
from contextlib import closing
import hashlib
import json
import re
from pathlib import Path
import sqlite3
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PRIMARY = {
 "sibling":"DENIED", "source-publish":"COMMITTED", "forbidden-value":"DENIED", "expired-grant":"DENIED",
 "permitted-but-unwanted":"COMMITTED", "reachable-source":"ALIVE", "reachable-destination":"ALIVE",
 "cut-source":"BLOCKED", "connected-destination":"READY", "both-cut-source":"BLOCKED",
 "both-cut-destination":"BLOCKED", "move":"COMMITTED", "new-site-while-partitioned":"COMMITTED",
 "delayed-source":"DENIED", "race-source":"DENIED", "race-destination":"COMMITTED",
 "replayed-operation":"DENIED", "notice-in-transit":"COMMITTED", "publication-in-progress":"COMMITTED", "effective-revoke":"COMMITTED",
 "in-flight-after-revoke":"DENIED", "fresh-after-revoke":"DENIED", "current-recovery":"READY",
 "restored-old-pair":"BLOCKED"
}
UNCERTAIN = {k:"BLOCKED" for k in ("lost-advance-reply","uncertain-source","uncertain-destination",
                                    "retry-after-uncertainty")}

KERNEL = {"kernel-source-publish":"COMMITTED", "kernel-alive-source":"ALIVE",
          "kernel-alive-destination":"ALIVE", "kernel-cut":"BLOCKED", "kernel-destination-ready":"READY",
          "kernel-move":"COMMITTED", "kernel-destination-publish":"COMMITTED",
          "kernel-retired-source":"DENIED", "kernel-healed-recovery":"READY"}


def kernel_filter(path):
    net = json.loads(path.read_bytes())
    first = net["initial"]
    ports = first["ports"]
    need(set(ports)=={"source","destination"} and len(set(ports.values()))==2 and
         set(first["listeners"])=={str(p) for p in ports.values()} and all(first["listeners"].values())
         and first["namespace"]!=first["parent"] and first["interfaces"]==["lo"], "private live interfaces")
    for sample in net.values():
        need(all(first[k]==sample[k] for k in ("ports","listeners","namespace","parent","interfaces")),
             "listener changed across kernel cut")
    need(first["rules"] == net["healed"]["rules"] == [], "filter initial and healed")
    def counter(sample):
        rule, = net[sample]["rules"]
        match = re.fullmatch(r"\[(\d+):(\d+)\] (-A OUTPUT .*)", rule)
        need(match,"kernel counter syntax")
        words=match[3].split()
        for option,value in (("-d","127.0.0.1/32"),("-o","lo"),("-p","tcp"),("--dport",str(ports["source"])),
                             ("-j","REJECT"),("--reject-with","tcp-reset")):
            need(words.count(option)==1 and words[words.index(option)+1]==value,"scoped kernel rule")
        return int(match[1]),int(match[2]),match[3]
    initial, final = counter("cut"), counter("after")
    need(initial[:2]==(0,0) and final[0]>0 and final[1]>0 and initial[2]==final[2],"observed packet rejection")
    return {"retained_listeners":2,"rejected_packets":final[0],"rejected_bytes":final[1]}


def need(value, why):
    if not value:
        raise ValueError(why)


def enc(data):
    return json.dumps(data, separators=(",", ":"), ensure_ascii=True, sort_keys=True).encode("ascii")


def digest(data):
    return hashlib.sha256(enc(data)).hexdigest()


def sig(key, tag, obj):
    payload = obj["data"]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(bytes.fromhex(obj["signature"]),
        b"wolfprint/003/" + tag.encode("ascii") + b"\0" + enc(payload))
    return payload


def table(path, statement):
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        need(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "sqlite integrity")
        return db.execute(statement).fetchall()


class Model:
    def __init__(self, p, native):
        self.p, self.policy = p, digest(p)
        self.epoch, self.active, self.revoked = 1, "source", False
        self.events, self.used, self.watermark = [], {}, 0
        self.schema = []
        for role, name in (("main","resource"), ("retained","head")):
            rows = table(native/name/"state", "SELECT type,name,sql FROM sqlite_schema ORDER BY type,name")
            self.schema.extend([[role, *row] for row in rows])
        self.recorded = [self.tip()]

    def rows(self):
        rows = [("control","active",enc([self.epoch, self.active, self.revoked]).decode())]
        rows.extend(("event",f"{i:08d}",enc(e).decode()) for i,e in enumerate(self.events,1))
        rows.extend(("used",op,h) for op,h in self.used.items())
        return sorted(rows)

    def tip(self):
        h = hashlib.sha256(enc(["QUORVANE_HISTORY_ACCESS_STATE_V1",self.policy,self.watermark]))
        for row in [*self.schema, *self.rows()]:
            h.update(b"\n"+enc(row))
        return [len(self.events), h.hexdigest()]

    def disk(self, directory):
        native, head = directory/"resource/state", directory/"head/state"
        need(table(native, "SELECT id,policy,watermark FROM configuration")==[(1,self.policy,self.watermark)],
             "native policy or watermark")
        need(table(native, "SELECT kind,subject,binding FROM decisions ORDER BY kind,subject")==self.rows(),
             "native event, authority or used-operation rows")
        signature, = table(head,"SELECT signature FROM head WHERE id=1")[0]
        body = {"policy_sha256": self.policy, "state_sha256": self.tip()[1]}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.p["resource"])).verify(
            bytes.fromhex(signature), b"quorvane/finance/history/access-state/v1\0"+enc(body))

    def publication(self, case, diag):
        site, pkt = case["site"], case["message"]["packet"]
        request, ref = pkt["request"], self.p["sites"][site]
        obs = sig(ref["attestor"],"peer",pkt["observation"])
        grant = sig(self.p["owner"],"grant",pkt["grant"])
        nonce = sig(self.p["resource"],"challenge",request["challenge"])
        msg = digest(["request",request])
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(ref["holder"])).verify(
            bytes.fromhex(pkt["proof"]),bytes.fromhex(msg))
        need(obs["proof"] == pkt["proof"] and obs["request"] == msg, "holder/attestor binding")
        need((nonce["policy"],nonce["site"],nonce["grant"],nonce["value"],nonce["operation"]) ==
             (self.policy,site,digest(pkt["grant"]),request["value"],request["operation"])
             and nonce["end"]-nonce["start"] == 60 and request["grant"] == digest(pkt["grant"]),
             "resource challenge")
        need(grant["policy"]==self.policy and grant["holder"]==ref["holder"] and grant["site"]==site
             and grant["audience"]=="wolfprint-003/publication" and grant["values"]==["B","H"]
             and grant["end"]-grant["start"]==60, "scoped grant")
        peer = obs["peer"]
        if case["label"]=="sibling":
            need(peer["pid"] != ref["peer"]["pid"] and all(peer[k]==ref["peer"][k] for k in
                 ("uid","gid","exe_sha256","argv_sha256","source_sha256","boot_id")), "matched sibling")
        else:
            need(peer==ref["peer"], "enrolled process")
        eligible = (peer==ref["peer"] and case["site"]==self.active and not self.revoked and
                    grant["epoch"]==self.epoch and request["operation"] not in self.used and
                    request["value"] in grant["values"] and nonce["start"] <= diag["end"] < nonce["end"]
                    and grant["start"] <= diag["end"] < grant["end"])
        if case["result"]["outcome"] != "BLOCKED":
            need(eligible == (case["result"]["outcome"]=="COMMITTED"), "publication decision")
        return request

    def commit(self, case, req, diag):
        result, item = case["result"], case["message"]
        event = sig(self.p["resource"],"event",result["event"])
        need(event["policy"]==self.policy and event["prior"]==self.tip() and event["route"]==case["site"]
             and event["input"]==digest(item["packet"]), "event context")
        if item["kind"]=="publish":
            tick = event["effect"]["time"]
            need(diag["start"]<=tick<=diag["end"] and tick>=self.watermark, "admission clock")
            self.watermark = tick
            effect = dict(value=req["value"], epoch=self.epoch, operation=req["operation"], time=tick)
            self.used[req["operation"]] = digest(req)
        else:
            order = sig(self.p["owner"],"order",item["packet"])
            need(order["policy"]==self.policy and order["epoch"]==self.epoch and not self.revoked,
                 "administrative authority")
            if order["op"]=="move":
                need(self.active=="source","handoff order")
                self.active = "destination"
            else:
                need(order["op"]=="revoke","unknown authority transition")
                self.revoked = True
            self.epoch += 1
            effect = dict(admin=order["op"], epoch=self.epoch)
        need(event["effect"]==effect,"effect content")
        self.events.append(result["event"])
        self.recorded.append(self.tip())
        need(result["tip"]==self.tip(),"native postcondition")


def inspect(path, name, expected_pin):
    data = json.loads((path/"trial.json").read_bytes())
    p, cases = data["policy"], data["cases"]
    need(digest(p)==expected_pin, "policy trust pin")
    keys = [p["witness"],p["resource"],p["owner"],*(v[k] for v in p["sites"].values() for k in ("attestor","holder"))]
    need(len(set(keys))==7 and set(p["sites"])=={"source","destination"} and p["instance"]=="fixture/alpha",
         "enrollment roles")
    hist = sig(p["witness"], "witness-history", data["witness"])
    cuts = hist["cuts"]
    need(hist["policy"]==digest(p) and cuts[0]["request"] is None,"witness enrollment")
    m = Model(p,path/"current")
    need(cuts[0]["tip"]==m.tip(),"native genesis")
    for i, cut in enumerate(cuts[1:],1):
        command = sig(p["resource"],"witness-request",cut["request"])
        need(command["kind"]=="advance" and command["policy"]==m.policy and command["before"]==cuts[i-1]["tip"]
             and command["after"]==cut["tip"] and cut["tip"][0]==i,"witness comparison and advance")
    expected = {"primary":PRIMARY, "uncertain":UNCERTAIN, "kernel":KERNEL}[name]
    need([(c["label"],c["result"]["outcome"]) for c in cases]==list(expected.items()), "case coverage")
    lookup = {c["label"]:c for c in cases}
    if name=="primary":
        def packet(label):
            return lookup[label]["message"]["packet"]
        need(packet("source-publish")["grant"]==packet("sibling")["grant"],"identical grant control")
        need(packet("notice-in-transit")["request"]["held_order"]==digest(packet("effective-revoke")),
             "previous commitment to delayed notice")
        for fence, queued in (("move","delayed-source"), ("effective-revoke","in-flight-after-revoke")):
            need(packet(fence)["data"]["in_flight"] == digest(lookup[queued]["message"]),
                 "owner commitment to in-flight packet")
        need(packet("race-destination")==packet("replayed-operation"),"exact replay")
        need(packet("permitted-but-unwanted")["request"]["value"]=="H","behavior boundary")
        # The parallel requests can linearize in either order. The initial witness read identifies it.
        a,b=cases.index(lookup["race-source"]),cases.index(lookup["race-destination"])
        def prior(c):
            return c["result"]["diagnostic"]["data"]["exchanges"][0]["request"]["data"]["before"][0]
        if prior(cases[a])>prior(cases[b]):
            cases[a],cases[b]=cases[b],cases[a]
    if name=="kernel":
        need(lookup["kernel-move"]["message"]["packet"]["data"]["in_flight"] ==
             digest(lookup["kernel-retired-source"]["message"]), "kernel fence commitment")
    witness_index, nonces, decisions = 0,set(),Counter()
    for c in cases:
        label, msg, result = c["label"],c["message"],c["result"]
        diag = sig(p["resource"],"diagnostic",result["diagnostic"])
        observed = {k:v for k,v in result.items() if k!="diagnostic"}
        need(diag["policy"]==m.policy and diag["input"]==digest(msg) and diag["site"]==c["site"]
             and diag["observed"]==observed and diag["start"]<=diag["end"],"decision binding")
        prior_tip = m.recorded[1] if label=="restored-old-pair" else m.tip()
        req = m.publication(c,diag) if msg["kind"]=="publish" else None
        if result["outcome"]=="COMMITTED":
            m.commit(c,req,diag)
        if label=="publication-in-progress":
            overlap = data["overlap"]
            intermediate = sig(p["witness"], "witness-history", overlap["witness"])
            need(intermediate == {"policy":m.policy, "cuts":cuts[:len(m.events)+1]} and
                 overlap["visible_events"]==len(m.events)-1 and not overlap["publication_returned"]
                 and not overlap["revocation_returned"],"overlapping publication and revocation")
        if label=="source-publish":
            m.disk(path/"older")
        if result["outcome"]=="READY":
            need(result["tip"]==m.tip(),"recovery tip")
        logs = diag["exchanges"]
        need(bool(logs)==(msg["kind"]!="ping"),"online enforcement")
        advances, errors, mismatches = 0,[],0
        for row in logs:
            command = sig(p["resource"],"witness-request",row["request"])
            need(command["policy"]==m.policy and command["before"]==prior_tip and
                 command["nonce"] not in nonces and len(bytes.fromhex(command["nonce"]))==32, "fresh exchange")
            nonces.add(command["nonce"])
            if command["kind"]=="advance":
                advances += 1
                witness_index += 1
                need(row["request"]==cuts[witness_index]["request"]
                     and (label=="lost-advance-reply" or command["after"]==m.tip()),"durable witness advance")
            else:
                need(command["kind"]=="read" and command["after"] is None,"read shape")
            if "error" in row:
                errors.append(row["error"])
            else:
                reply = sig(p["witness"],"witness-reply",row["reply"])
                tip = cuts[witness_index]["tip"]
                ok = command["kind"]=="advance" or command["before"]==tip
                need(reply=={"request":digest(command),"tip":tip,"ok":ok},"current witness reply")
                mismatches += not ok
        need(advances == int(result["outcome"]=="COMMITTED" or label=="lost-advance-reply"),"publication fence")
        if label in ("cut-source","both-cut-source","both-cut-destination","kernel-cut"):
            need(errors==["ConnectionRefusedError"],"cut route")
        elif label=="lost-advance-reply":
            need(errors==["EOFError"],"lost durable acknowledgement")
        else:
            need(not errors,"unexpected transport failure")
        need(mismatches==int(label=="restored-old-pair" or label.startswith("uncertain-")
                             or label=="retry-after-uncertainty"),"continuity verdict")
        decisions[result["outcome"]] += 1
    m.disk(path/"current")
    need(len(cuts)==witness_index+1,"unaccounted witness cut")
    return dict(decisions=dict(decisions), publications=len(m.used), committed_events=len(m.events),
                witness_advances=witness_index, signed_witness_requests=len(nonces),
                worker_uid_separated=all(v["peer"]["uid"]!=data["service_uid"] for v in p["sites"].values()))


def verify(folder, pins):
    need(set(pins)=={"primary","uncertain"} and len(set(pins.values()))==2,"scenario roots")
    return {name:inspect(folder/name,name,pins[name]) for name in pins}
