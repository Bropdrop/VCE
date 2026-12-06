"""Fresh-key, real-process reconciliation campaign over disposable local stores."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from alibi import Signer
from wolfalibi.wolfprint_gate import AUDIENCE, hashed, signed
from wolfalibi.wolfprint_reconciliation import ReconciliationGate
from wolfalibi.wolfprint_resolution import PROFILE, sign4
from experiments.wolfprint_003.trial import process, save


def spawn(role, path):
    return subprocess.Popen([sys.executable,"-m","experiments.wolfprint_004.services",role,str(path)],
                            env={"PATH":os.defpath,"PYTHONPATH":os.environ["PYTHONPATH"],
                                 "PYTHONDONTWRITEBYTECODE":"1"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            text=True)


def read(p):
    line = p.stdout.readline()
    if not line:
        raise RuntimeError("service closed before response")
    return json.loads(line)


def send(p, obj):
    print(json.dumps(obj,separators=(",",":")),file=p.stdin,flush=True)


class Remote:
    def __init__(self, path):
        self.path, self.transcript, self.lock = path, [], threading.Lock()
        self.worker = spawn("witness",path)
        self.key = read(self.worker)

    def start(self, policy, genesis=None):
        self.policy = policy
        send(self.worker,dict(policy=policy,genesis=genesis))
        if read(self.worker)!="ready":
            raise RuntimeError("witness not ready")

    def forward(self, msg):
        with self.lock:
            send(self.worker,msg)
            reply = read(self.worker)
            self.transcript.append({"msg":msg,**reply})
            return len(self.transcript)-1, reply

    def audit(self):
        send(self.worker,"audit")
        return read(self.worker)["reply"]

    def restart(self):
        previous = self.audit()
        self.worker.kill()
        if self.worker.wait(timeout=5) != -9:
            raise RuntimeError("expected abrupt witness exit")
        self.worker.stdin.close()
        self.worker.stdout.close()
        self.worker = spawn("witness",self.path)
        if read(self.worker)!=self.key:
            raise RuntimeError("witness key changed")
        self.start(self.policy)
        current = self.audit()
        if current != previous:
            raise RuntimeError("witness history changed at restart")
        return {"exit":-9,"before":previous,"after":current}

    def close(self):
        self.worker.stdin.close()
        self.worker.stdout.close()
        if self.worker.wait(timeout=6):
            raise RuntimeError("witness exit")


def copy_pair(root, dest):
    dest.mkdir(mode=0o700)
    for folder in ("resource","head"):
        shutil.copytree(root/folder,dest/folder)


class Campaign:
    def __init__(self, stack, root, binary):
        self.root, self.cases, self.delays, self.restarts = root, [], {}, []
        self.seed = os.urandom(32)
        self.key, self.owner = Signer(self.seed), Signer()
        wdir = root/"witness"
        wdir.mkdir(mode=0o700)
        self.remote = Remote(wdir)
        stack.callback(self.remote.close)
        run = secrets.token_hex(16)
        self.actors, sites = {}, {}
        hosted = os.environ.get("GITHUB_ACTIONS")=="true"
        for site in ("source","destination"):
            sites[site], self.actors[site] = stack.enter_context(process("attestor",
                [binary,run,"isolated" if hosted else "local"],privileged=hosted))
            if hosted and sites[site]["peer"]["uid"] in (0,os.getuid()):
                raise RuntimeError("expected isolated worker UID")
        self.p = dict(protocol=PROFILE,run=run,instance="fixture/alpha",sites=sites,owner=self.owner.pub.hex(),
                      resource=self.key.pub.hex(),witness=self.remote.key)
        self.gate = ReconciliationGate(root,self.p,self.key,None,create=True)
        self.genesis = self.gate.enrollment_tip()
        self.remote.start(self.p,self.genesis)

    def packet(self, site="source", epoch=1, actor="enrolled", ttl=60, operation=None, value=None):
        tick = int(time.time())
        grant = signed(self.owner,"grant",dict(policy=hashed(self.p),site=site,epoch=epoch,
                        holder=self.p["sites"][site]["holder"],audience=AUDIENCE,values=["B","H"],
                        start=tick,end=tick+ttl))
        value = value or ("B" if site=="source" else "H")
        ch = self.gate.challenge(site,grant,value,operation=operation or secrets.token_hex(32))
        req = dict(operation=ch["data"]["operation"],challenge=ch,grant=hashed(grant),value=value)
        obs = self.actors[site]({"actor":actor,"request":req})
        return dict(request=req,grant=grant,observation=obs,proof=obs["data"]["proof"])

    def order(self, op, epoch):
        return signed(self.owner,"order",dict(policy=hashed(self.p),op=op,epoch=epoch))

    def local(self, path):
        gate = ReconciliationGate(path,self.p,self.key,None)
        with gate.store._transaction() as db:
            return {"tip":gate._tip(db), "signature":db.execute("SELECT signature FROM retained.head").fetchone()[0]}

    def invoke(self, label, kind, value=None, site="source", *, fault=None, path=None):
        path = path or self.root
        action = [kind,site,value]
        calls, result = [], None
        with spawn("resource",path) as child:
            send(child,dict(policy=self.p,seed=self.seed.hex(),action=action))
            while True:
                out = read(child)
                if "diagnostic" in out:
                    result = out
                    break
                msg = out["rpc"]
                op = msg["data"]["op"]
                mode = fault[1] if fault and fault[0]==op else None
                entry = {"msg":msg,"mode":mode or "normal","forward":None}
                calls.append(entry)
                if mode == "expire":
                    end = value["grant"]["data"]["end"]
                    time.sleep(max(0,end-time.time()+0.04))
                if mode in ("hold","kill-before","offline"):
                    if mode=="hold":
                        self.delays[label]=msg
                    reply = {}
                elif mode in ("stale","fabricated"):
                    reply = {"reply":self.remote.transcript[0]["reply"]}
                    if mode=="fabricated":
                        reply = {"reply":dict(reply["reply"],signature="00"*64)}
                    entry["delivered"] = reply["reply"]
                else:
                    entry["forward"], reply = self.remote.forward(msg)
                if mode in ("kill-before","kill-after"):
                    child.kill()
                    result = {"exit":child.wait(timeout=8)}
                    break
                if mode in ("drop","offline","hold"):
                    reply = {}
                send(child,reply)
            child.stdin.close()
        return dict(label=label,action=action,calls=calls,result=result)

    def case(self,*args,**kw):
        path = kw.get("path")
        def native_bytes():
            return [sha256((path/part/"state").read_bytes()).hexdigest() for part in ("resource","head")]
        before = native_bytes() if path else None
        case = self.invoke(*args,**kw)
        if path:
            case["restored_bytes"] = [before, native_bytes()]
        case["native"] = self.local(kw.get("path",self.root))
        self.cases.append(case)
        return case

    def delayed(self,label):
        msg = self.delays[label]
        return self.remote.forward(msg)[0]


def run(out, enrollment):
    out.mkdir()
    with tempfile.TemporaryDirectory() as private, tempfile.TemporaryDirectory(dir="/tmp") as build, ExitStack() as stack:
        os.chmod(build,0o711)
        binary = Path(build)/"worker"
        subprocess.run(["cc","-O2","-Wall","-Wextra","-Werror",str(Path(__file__).resolve().parents[1]/
                        "wolfprint_002/worker.c"),"-lcrypto","-o",str(binary)],check=True)
        f = Campaign(stack,Path(private),binary)
        save(enrollment, {"policy":hashed(f.p),"genesis":f.genesis})
        c=f.case
        c("empty","recover")
        c("sibling","publish",f.packet(actor="sibling"))
        a=f.packet()
        c("first","publish",a)
        c("ordinary-replay","publish",a)
        c("fresh-challenge-same-id","publish",f.packet(operation=a["request"]["operation"],value="H"))
        c("initial-receipt","receipt",a["request"]["operation"])

        late=f.packet()
        c("prepare-never-arrived","publish",late,fault=("prepare","hold"))
        c("empty-in-flight","reconcile")
        c("absence-before-delivery","receipt",late["request"]["operation"])
        delayed = {"old-prepare":f.delayed("prepare-never-arrived")}
        c("prepared-needs-reconcile","recover")
        c("cancel-late-prepare","reconcile",site="destination")
        c("cancelled-replay","publish",late)
        c("cancelled-id-new-challenge","publish",f.packet(operation=late["request"]["operation"]))

        b=f.packet()
        crashed=c("crash-after-prepare","publish",b,fault=("prepare","kill-after"))
        f.restarts.append(f.remote.restart())
        c("witness-offline","reconcile",fault=("status","offline"))
        pending=crashed["calls"][-1]["msg"]["data"]["arg"]
        bad=dict(seq=pending["after"][0],proposal=hashed(pending),installed="00"*64)
        probes = {}
        def probe(name,op,arg):
            msg=sign4(f.key,"rpc",dict(op=op,arg=arg,policy=hashed(f.p),nonce=secrets.token_hex(32)))
            probes[name]=f.remote.forward(msg)[0]
        probe("invalid-native-proof","finish",bad)
        probe("competing-reservation","prepare",dict(pending,after=[pending["after"][0],"01"*32]))
        c("crash-reconciling-after-install","reconcile",fault=("resolve","kill-before"))
        c("cancel-after-second-crash","reconcile")
        c("repeated-reconcile","reconcile")

        d=f.packet()
        c("finish-in-transit","publish",d,fault=("finish","hold"))
        c("revoke-not-yet-admitted","administer",f.order("revoke",1))
        barrier=threading.Barrier(2)
        def racer(site):
            barrier.wait(timeout=8)
            return f.invoke("race-"+site,"reconcile",site=site)
        with ThreadPoolExecutor(2) as pool:
            raced=list(pool.map(racer,("source","destination")))
        for case in sorted(raced,key=lambda case:case["calls"][0]["forward"]):
            case["native"]=f.local(f.root)
            f.cases.append(case)
        delayed["late-finish"]=f.delayed("finish-in-transit")
        c("cancelled-receipt","receipt",d["request"]["operation"])

        e=f.packet()
        c("terminal-reply-lost","publish",e,fault=("finish","drop"))
        f.restarts.append(f.remote.restart())
        c("retrieve-existing","reconcile")
        c("recover-published-receipt","receipt",e["request"]["operation"])
        c("published-replay","publish",e)
        c("expired-at-witness","publish",f.packet(ttl=5),fault=("finish","expire"))

        older=out/"older"
        copy_pair(f.root,older)
        c("fresh-after-recovery","publish",f.packet())
        c("sealed-rollback","reconcile",path=older)
        c("rollback-receipt","receipt",a["request"]["operation"],path=older)
        c("fabricated-status","reconcile",fault=("status","fabricated"))
        c("stale-status","reconcile",fault=("status","stale"))

        c("interrupted-move","administer",f.order("move",1),fault=("prepare","drop"))
        c("rollback-outside-reservation","reconcile",path=older)
        c("resolve-move","reconcile",site="destination")
        c("retired-source","publish",f.packet())
        c("new-site","publish",f.packet("destination",2),site="destination")
        waiting=f.packet("destination",2)
        revoke=f.order("revoke",2)
        c("interrupted-revocation","administer",revoke,fault=("prepare","drop"))
        c("fenced-before-resolution","publish",waiting,site="destination")
        c("crash-after-revocation-seal","reconcile",site="destination",fault=("resolve","kill-after"))
        c("revocation-settled","reconcile")
        c("revocation-receipt","receipt",hashed(revoke))
        c("queued-after-revocation","publish",waiting,site="destination")
        c("fresh-after-revocation","publish",f.packet("destination",3),site="destination")
        c("historical-receipt","receipt",a["request"]["operation"])
        c("terminal","recover",site="destination")
        copy_pair(f.root,out/"current")
        data=dict(policy=f.p, genesis=f.genesis, cases=f.cases, forwards=f.remote.transcript, delayed=delayed,
                  probes=probes,restarts=f.restarts,history=f.remote.audit(),service_uid=os.getuid())
        (out/"transcript.json.gz").write_bytes(gzip.compress(json.dumps(data,sort_keys=True,
             separators=(",",":")).encode(),mtime=0))
