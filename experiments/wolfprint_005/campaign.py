"""Two role programs. Exchange only the named public JSON documents."""
import argparse
import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys

from .protocol import Destination, Witness
from .wire import checked, digest, enroll, key_at, policy, read, receive, require, save, signed

HERE = Path(__file__).resolve().parent


def snapshot(src, dst):
    with sqlite3.connect(src) as source, sqlite3.connect(dst) as target:
        source.backup(target)


def worker(a):
    db=Destination(a.private/"inventory.db",read(a.private/"contract.json"),key_at(a.private),create=a.create)
    print(json.dumps(db.snapshot()),flush=True)
    for line in sys.stdin:
        method,grant=json.loads(line)
        if method=="snapshot":
            value=db.snapshot()
        else:
            require(method in ("apply","apply-and-interrupt"),"worker action")
            value=db.apply(grant)
            if method=="apply-and-interrupt":
                require(value["outcome"]=="APPLIED","expected commit before interruption")
                os.kill(os.getpid(),signal.SIGKILL)
        print(json.dumps(value),flush=True)


@contextmanager
def running(root, create=False):
    cmd=[sys.executable,"-m","experiments.wolfprint_005.campaign","worker","--private",str(root)]
    if create:
        cmd.append("--create")
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        try:
            first=json.loads(proc.stdout.readline())
            def request(method, value=None):
                print(json.dumps([method,value]),file=proc.stdin,flush=True)
                answer=proc.stdout.readline()
                if answer:
                    return json.loads(answer)
                require(method=="apply-and-interrupt" and proc.wait(timeout=5)==-9,"unexpected worker exit")
                return {"exit":-9}
            yield first,request
        finally:
            proc.stdin.close()


class Party:
    def __init__(self,a):
        self.role,self.root,self.mail=a.role,a.private,a.mail
        self.key=key_at(self.root)
        own=self.key.public_key().public_bytes_raw().hex()
        peer="destination" if a.role=="witness" else "witness"
        pins={a.role:own,peer:a.peer_key}
        self.contract=policy(a.run,pins["witness"],pins["destination"])
        self.roots={}
        for role, public in pins.items():
            obj=read(a.mail/(role+"-enrollment.json"))
            en=checked(public,"enroll",obj)
            require(en["role"]==role and en["run"]==a.run and en["public"]==public,"wrong enrollment")
            self.roots[role]=obj
        self.scope=digest(self.contract)
        self.debit=digest([self.scope,"redeem-1"])
        self.fence=digest([self.scope,"revoke"])
        self.messages={}
        save(self.root/"contract.json",self.contract)

    def post(self,name,payload):
        obj=signed(self.key,"message",dict(scope=self.scope,name=name,payload=payload))
        self.messages[name]=obj
        save(self.mail/(name+".json"),obj)

    def get(self,name):
        obj=receive(self.mail/(name+".json"))
        who="witness" if name.startswith("w") else "destination"
        body=checked(self.contract[who],"message",obj)
        require(body["name"]==name and body["scope"]==self.scope,"wrong message")
        self.messages[name]=obj
        return body["payload"]

    def destination(self):
        path=self.root/"inventory.db"
        older=self.root/"disposable-old-copy"
        older.mkdir(mode=0o700)
        # Copies stay on this destination machine. Use a separate path to protect the live file.
        for name in ("key","contract.json"):
            shutil.copyfile(self.root/name,older/name)
        with running(self.root,True) as (first,call):
            snapshot(path,older/"inventory.db")
            self.post("d1",{"fresh":first})
            w1=self.get("w1")
            permit=w1["issue"]["data"]["grant"]
            altered=dict(permit,data=dict(permit["data"],action="revoke"))
            missing=call("apply",None)
            invalid=call("apply",altered)
            exit_result=call("apply-and-interrupt",permit)
        with running(older) as (old,call):
            previous=call("apply",permit)
            old_after=call("snapshot")
        with running(self.root) as (child,call):
            recovered=call("apply",permit)
            self.post("d2",dict(old=old,old_after=old_after,restored_attempt=previous,child=child,
                                returned=recovered,interruption=exit_result,missing=missing,altered=invalid))
            w2=self.get("w2")
            fence=w2["fence"]["data"]["grant"]
            applied=call("apply",fence)
            duplicate=call("apply",fence)
            historical=call("apply",permit)
            self.post("d3",dict(current=call("snapshot"),applied=applied,duplicate=duplicate,historical=historical))
            final=self.get("w3")
            require(final["fresh"]["data"]["grant"] is None,"new grant after fence")
            require(call("apply",None)=={"outcome":"BAD_SIGNATURE"},"fresh unauthorized effect")
        return path

    def witness(self):
        path=self.root/"witness.db"
        node=Witness(path,self.contract,self.key,create=True)
        first=self.get("d1")["fresh"]
        issue=node.decide(first,"redeem",self.debit)
        self.post("w1",dict(issue=issue,repeat=node.decide(first,"redeem",self.debit),
                            waiting_fence=node.decide(first,"revoke",self.fence)))
        d2=self.get("d2")
        node.db.close()
        node=Witness(path,self.contract,self.key)
        old,child=d2["old"],d2["child"]
        self.post("w2",dict(uncertain=node.decide(old,"redeem",self.debit),
                        settle=node.decide(child),again=node.decide(child),
                        conflict=node.decide(child,"revoke",self.debit),
                        stale=node.decide(old),fence=node.decide(child,"revoke",self.fence)))
        end=self.get("d3")["current"]
        self.post("w3",dict(settle=node.decide(end),stale=node.decide(child),
                            fresh=node.decide(end,"redeem",digest([self.scope,"redeem-2"])),final=node.decide(end)))
        node.db.close()
        return path

    def run(self):
        path=self.witness() if self.role=="witness" else self.destination()
        # Public tables only. Role signing keys are separate from these databases.
        export=self.root/"audit.db"
        snapshot(path,export)
        final=dict(role=self.role,scope=self.scope,enrollments=self.roots,messages=self.messages,
                   database=base64.b64encode(export.read_bytes()).decode("ascii"))
        save(self.mail/(self.role+"-audit.json"),signed(self.key,"audit",final))


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("enroll","run","worker"):
        opt=sub.add_parser(name)
        opt.add_argument("--private",type=Path,required=True)
        if name=="worker":
            opt.add_argument("--create",action="store_true")
        else:
            opt.add_argument("--role",choices=("witness","destination"),required=True)
            opt.add_argument("--run",required=True)
            opt.add_argument("--mail",type=Path,required=True)
        if name=="run":
            opt.add_argument("--peer-key",required=True)
    a=parser.parse_args()
    if a.command=="worker":
        worker(a)
    elif a.command=="enroll":
        a.mail.mkdir(exist_ok=True,parents=True)
        obj=enroll(a.role,a.private,a.run)
        save(a.mail/(a.role+"-enrollment.json"),obj)
        print(obj["data"]["public"])
    else:
        Party(a).run()


if __name__=="__main__":
    main()
