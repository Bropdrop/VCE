"""Run the frozen, synthetic WolfPrint lifecycle with fresh keys."""
from contextlib import ExitStack
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
import alibi
from .catalog import enroll
from .gate import Registry
from .wire import ACTION, CASE, HERE, ZERO, hash_of, need, signed, wire


class Actor:
    def __init__(self,stack,path):
        self.proc = subprocess.Popen([sys.executable,"-I",str(HERE/"actor.py"),str(path)],
                                     stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        stack.callback(self.close)
        self.pub = self.proc.stdout.readline().decode().strip()
        need(len(self.pub)==64,"actor startup")

    def sign(self,role,body):
        self.proc.stdin.write(wire([role,body])+b"\n")
        self.proc.stdin.flush()
        return self.proc.stdout.readline().decode().strip()

    def close(self):
        if not self.proc.stdin.closed:
            self.proc.stdin.close()
            self.proc.stdout.close()
            need(self.proc.wait(timeout=8)==0,"actor exit")


def collect(root,stack):
    run = uuid4().hex
    roles = {r:alibi.Signer() for r in ("issuer","owner","resource","publisher","witness")}
    trust = dict(run=run,**{r:k.pub.hex() for r,k in roles.items()})
    catalog,paths = enroll(roles["publisher"],run)
    first,second = catalog
    def registry(create=False):
        return Registry(root,trust,roles["resource"],catalog,paths,create)
    store = registry(True)
    ids = {k:f"spiffe://wolfprint.test/agent/{run}/{k}" for k in ("alpha","beta","gamma")}
    actors = {n:Actor(stack,root/(n+".key")) for n in ids}
    current,denials = {},[]
    def state(n):
        return current[n]["record"]["request"]
    def next_index():
        return len(store.records())+1
    def transition(n,kind,*,parent=None,new=None,build=None,site=None,ttl=64):
        old = current.get(n)
        agent = actors[n]
        base = state(n) if old else {}
        at = next_index()
        parent_ref = [ids[parent],hash_of(current[parent])] if parent else base.get("parent")
        body = dict(run=run,kind=kind,agent=ids[n],state=hash_of(old) if old else ZERO,
                    key=(new or agent).pub,build=build or base.get("build",first),
                    site=site or base.get("site","east"),parent=parent_ref,until=at+ttl,at=at)
        ps = {"issuer":signed(roles["issuer"],"issuer",body)}
        if old and kind!="revoke":
            ps["holder"] = agent.sign("holder",body)
        if not old or new:
            ps["successor"] = (new or agent).sign("successor",body)
        if parent:
            ps["parent"] = actors[parent].sign("parent",body)
        return body,ps
    def change(n,kind,**kwargs):
        current[n] = store.lifecycle(*transition(n,kind,**kwargs))
        if kwargs.get("new"):
            actors[n] = kwargs["new"]
    def request(n,*,holder=None,override=None):
        c = state(n)
        b = dict(run=run,kind="publish",agent=ids[n],state=hash_of(current[n]),site=c["site"],build=c["build"],
                 scope=ACTION,case=CASE,operation=uuid4().hex,start=next_index(),end=next_index()+3)
        b.update(override or {})
        return b,{"owner":signed(roles["owner"],"owner",b),"holder":(holder or actors[n]).sign("holder",b)}
    def publish(n):
        packet = request(n)
        result = store.publish(*packet,state(n)["site"])
        need(result["outcome"]=="COMMITTED","expected publication")
        return packet
    def denied(label,packet,site=None):
        before = store.records()
        try:
            if site is None:
                store.lifecycle(*packet)
                result = "COMMITTED"
            else:
                result = store.publish(*packet,site)["outcome"]
        except ValueError:
            result = "DENIED"
        after = store.records()
        need(result=="DENIED" and before==after,"unexpected control outcome: "+label)
        observed = dict(run=run,label=label,site=site,index=len(before),head=hash_of(before[-1]),
                        after=hash_of(after[-1]),body=packet[0],proofs=packet[1],result=result)
        denials.append(dict(body=observed,signature=signed(roles["resource"],"denial",observed)))

    change("alpha","register")
    change("beta","register")
    denied("copied-build-wrong-holder",request("alpha",holder=actors["beta"]),"east")
    b,ps = request("alpha")
    ps["owner"] = ps["holder"]
    denied("missing-owner-approval",(b,ps),"east")
    first_op = publish("alpha")
    publish("beta")
    denied("replayed-operation",first_op,"east")
    old = actors["alpha"]
    old.close()
    actors["alpha"] = Actor(stack,root/"alpha.key")
    need(actors["alpha"].pub==old.pub and actors["alpha"].proc.pid!=old.proc.pid,"actual restart")
    store = registry()
    change("alpha","restart")
    publish("alpha")
    old_key = actors["alpha"]
    delayed = request("alpha")
    change("alpha","rotate",new=Actor(stack,root/"alpha-next.key"))
    denied("superseded-credential",delayed,"east")
    denied("old-key-current-grant",request("alpha",holder=old_key),"east")
    change("alpha","update",build=second)
    denied("old-build-current-grant",request("alpha",override={"build":first}),"east")
    publish("alpha")
    change("alpha","migrate",site="west")
    denied("previous-site",request("alpha"),"east")
    publish("alpha")
    forged,ps = transition("gamma","descend",parent="alpha",build=second,site="west")
    ps["parent"] = actors["beta"].sign("parent",forged)
    denied("unconfirmed-parent",(forged,ps))
    archived = dict(forged,parent=[ids["alpha"],delayed[0]["state"]])
    approvals = dict(issuer=signed(roles["issuer"],"issuer",archived),successor=actors["gamma"].sign("successor",archived),
                     parent=actors["alpha"].sign("parent",archived))
    denied("outdated-parent-state",(archived,approvals))
    change("gamma","descend",parent="alpha",build=second,site="west",ttl=4)
    denied("out-of-scope-effect",request("gamma",override={"scope":"other.synthetic"}),"west")
    denied("expired-owner-grant",request("gamma",override={"start":next_index()-1,"end":next_index()}),"west")
    publish("gamma")
    publish("gamma")
    publish("gamma")
    denied("expired-credential",request("gamma"),"west")
    pending = request("beta")
    change("beta","revoke")
    store = registry()
    denied("pending-before-revocation",pending,"east")
    denied("revoked-instance",request("beta"),"east")
    publish("alpha")
    records = store.records()
    checkpoint = dict(run=run,count=len(records),head=hash_of(records[-1]),catalog=hash_of(catalog),
                      denials=hash_of(denials),trust=hash_of(trust))
    terminal = dict(body=checkpoint,signature=signed(roles["witness"],"checkpoint",checkpoint))
    return trust,terminal,dict(catalog=catalog,events=records,denials=denials,native=store.native_checkpoint())


def run():
    with TemporaryDirectory() as folder, ExitStack() as stack:
        return collect(Path(folder),stack)
