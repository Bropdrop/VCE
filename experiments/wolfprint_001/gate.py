"""WolfPrint resource profile over pinned WolfAlibi admission and atomic checkpointing."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import alibi
from wolfalibi.education_target import _DurableTarget
from wolfalibi.history_authority import HistoryAuthority
from wolfalibi.voidcell002 import _file_id
from experiments.distinction_008e.profile import PEER
from .wire import ACTION, CASE, ZERO, hash_of, need, signed, wire


def proof(public,role,body,signature):
    need(alibi.verify_sig(bytes.fromhex(public),("wolfprint-001/"+role).encode(),wire(body),
                          bytes.fromhex(signature)),role+" signature")


def journal(db):
    return [json.loads(row[0]) for row in db.execute("SELECT binding FROM decisions WHERE kind='event' ORDER BY subject")]


def snapshot(records):
    states, used, keys = {},set(),set()
    for event in records:
        data = event["record"]["request"]
        if data["kind"]=="publish":
            used.add(data["operation"])
        else:
            states[data["agent"]] = (hash_of(event),data)
            keys.add(data["key"])
    return states,used,keys


class Registry(HistoryAuthority):
    def __init__(self,root,trust,signer,catalog,paths,create=False):
        self.trust,self.catalog,self.paths = trust,catalog,paths
        self._signer = signer
        need(signer.pub.hex()==trust["resource"] and len(set(trust.values()))==len(trust),"trust roles")
        self._policy = hash_of(["WolfPrint/001",trust,catalog])
        self._db,self._head = [root/name/"ledger" for name in ("resource","head")]
        if create:
            for p in (self._db,self._head):
                p.parent.mkdir(mode=0o700)
                os.close(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600))
        self._file_ids = (_file_id(self._db),_file_id(self._head))
        with self._transaction(initialize=create) as db:
            if create:
                db.execute("CREATE VIEW revoked AS SELECT subject AS grant_id FROM decisions WHERE kind='revoked'")
        for key,item in catalog.items():
            body = item["body"]
            proof(trust["publisher"],"build",body,item["signature"])
            need(body["run"]==trust["run"] and key==hash_of(body["build"]),"build catalog")

    def records(self):
        with self._transaction() as db:
            return journal(db)

    def native_checkpoint(self):
        with self._transaction() as db:
            head, = db.execute("SELECT signature FROM retained.head WHERE id=1").fetchone()
            return dict(body=self._checkpoint(db),signature=head)

    def append(self,db,records,body,proofs,output=None):
        record = dict(run=self.trust["run"],index=len(records)+1,previous=hash_of(records[-1]) if records else ZERO,
                      request=body,proofs=proofs,output=output)
        event = dict(record=record,signature=signed(self._signer,"record",record))
        db.execute("INSERT INTO decisions VALUES('event',?,?)",(f"{record['index']:08d}",wire(event).decode()))
        return event

    def lifecycle(self,body,proofs):
        with self._transaction() as db:
            records = journal(db)
            states,_,keys = snapshot(records)
            n = len(records)+1
            need(set(body)==set("run kind agent state key build site parent until at".split()),"credential schema")
            agent,op = body["agent"],body["kind"]
            need(body["run"]==self.trust["run"] and type(body["at"]) is int and body["at"]==n,"credential order")
            prefix = f'spiffe://wolfprint.test/agent/{self.trust["run"]}/'
            need(agent.startswith(prefix) and re.fullmatch("[a-z]{1,16}",agent[len(prefix):]),"instance namespace")
            need(type(body["until"]) is int and n<body["until"]<=n+64 and body["site"] in ("east","west")
                 and body["build"] in self.catalog and re.fullmatch("[0-9a-f]{64}",body["key"]),"credential scope")
            roles = {"issuer":self.trust["issuer"]}
            if op in ("register","descend"):
                need(agent not in states and body["key"] not in keys and body["key"] not in self.trust.values()
                     and body["state"]==ZERO,"identity already used")
                roles["successor"] = body["key"]
                if op=="descend":
                    need(isinstance(body["parent"],list) and len(body["parent"])==2,"parent binding")
                    parent,ref = body["parent"]
                    need(parent in states,"parent absent")
                    prev,p = states[parent]
                    need(ref==prev and p["kind"]!="revoke" and n<p["until"] and
                         (p["site"],p["build"])==(body["site"],body["build"]),"parent state")
                    roles["parent"] = p["key"]
                else:
                    need(body["parent"] is None,"founder ancestry")
            else:
                need(op in ("restart","rotate","update","migrate","revoke") and agent in states,"transition")
                prev,old = states[agent]
                need(body["state"]==prev and old["kind"]!="revoke" and body["parent"]==old["parent"],"continuity")
                for attr,change in (("site","migrate"),("build","update"),("key","rotate")):
                    need((body[attr]!=old[attr])==(op==change),"transition "+attr)
                if op!="revoke":
                    need(n<old["until"],"expired credential")
                    roles["holder"] = old["key"]
                if op=="rotate":
                    need(body["key"] not in keys and body["key"] not in self.trust.values(),"key reuse")
                    roles["successor"] = body["key"]
            need(set(proofs)==set(roles),"credential proofs")
            for role,key in roles.items():
                proof(key,role,body,proofs[role])
            if op=="revoke":
                db.execute("INSERT INTO decisions VALUES('revoked',?,'')",(agent,))
            return self.append(db,records,body,proofs)

    def publish(self,body,proofs,site):
        with self._transaction() as db:
            records = journal(db)
            target = Admission(self,db,records,site)
            return target._access(ACTION,(body,proofs),PEER,len(records)+1)


class Admission(_DurableTarget):
    _actions = (ACTION,)
    _snapshot_packet = staticmethod(lambda packet: json.loads(wire(packet)))

    def __init__(self,registry,db,records,site):
        self.registry,self._db,self.records = registry,db,records
        self._scope,self._peer,self._keys = site,PEER,{}
        self.now = len(records)+1

    def _witness_head(self):
        return hash_of({key:sha256(path.read_bytes()).hexdigest() for key,path in self.registry.paths.items()})

    def _checked_now(self):
        return self.now

    def _observe_time(self,now):
        return now==self.now

    def _check_packet(self,packet,*,expected_scope,peer,now,witness_head):
        b,ps = packet
        need(set(b)==set("run kind agent state site build scope case operation start end".split()),"grant schema")
        need(b["kind"]=="publish" and b["run"]==self.registry.trust["run"] and b["scope"]==ACTION and
             b["case"]==CASE and re.fullmatch("[0-9a-f]{32}",b["operation"]),"grant intent")
        states,used,_ = snapshot(self.records)
        need(b["agent"] in states,"unknown instance")
        ref,c = states[b["agent"]]
        need((b["state"],b["build"],b["site"])==(ref,c["build"],c["site"]) and b["site"]==expected_scope
             and now<c["until"] and b["operation"] not in used,"current credential or operation")
        need(set(ps)=={"owner","holder"},"grant signatures")
        proof(self.registry.trust["owner"],"owner",b,ps["owner"])
        proof(c["key"],"holder",b,ps["holder"])
        self._check_admission_time(packet,now)
        return b["agent"]

    def _check_admission_time(self,packet,now):
        b = packet[0]
        need(type(b["start"]) is type(b["end"]) is int and 0<b["start"]<=now<b["end"]<=b["start"]+4,"grant validity")
        return b["end"]

    def _apply(self,action,packet,peer,now,deadline,head):
        b,ps = packet
        asset = self.registry.paths[b["build"]]
        expected = self.registry.catalog[b["build"]]["body"]["build"]["code"]
        need(sha256(asset.read_bytes()).hexdigest()==expected,"running image")
        proc = subprocess.run([sys.executable,"-I","-S",str(asset)],input=b"[8,75,75]",
                              capture_output=True,timeout=10,check=True)
        output = proc.stdout.decode().strip()
        need(output in ("B","H"),"invalid staged action")
        event = self.registry.append(self._db,self.records,b,ps,output)
        return {"outcome":"COMMITTED","receipt":event}
