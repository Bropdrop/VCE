"""Read-only relying party. No import of the gate, issuer, actor or WolfAlibi numerical code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
ASSETS = HERE.with_name("distinction_014k")/"evidence"
ZERO = "0"*64


def require(ok,why):
    if not ok:
        raise ValueError(why)


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()


def fingerprint(obj):
    return sha256(encode(obj)).hexdigest()


def fields(obj,names):
    require(type(obj) is dict and set(obj)==set(names.split()),"wire fields")


def load(path):
    def mapping(pairs):
        result = dict(pairs)
        require(len(result)==len(pairs),"duplicate field")
        return result
    require(path.stat().st_size<=4_000_000,"evidence size")
    return json.loads(path.read_bytes(),object_pairs_hook=mapping)


def signature(key,role,body,proof):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
            bytes.fromhex(proof),b"wolfprint-001/"+role.encode()+b"\0"+encode(body))
    except (TypeError,ValueError,InvalidSignature) as err:
        raise ValueError(role+" signature") from err


def builds(trust,catalog):
    """Verify pinned VCE certificates and predict the fixture byte by an independent forecast."""
    from experiments.distinction_014k.qualify import reference
    result = {}
    plans = load(ASSETS/"plans.json")
    for tag,version in [("retire-1","A"),("retire-4","B")]:
        cert = plans[tag]["certificate"]
        artifact = sha256((ASSETS/(tag+".pyz")).read_bytes()).hexdigest()
        require(cert["image"]==artifact and cert["domain"]==[8,16],"VCE enrollment")
        manifest = dict(code=artifact,configuration=fingerprint([[8,16],"checkpoint-zero",16,112]),
                        model=cert["model"],qualification=fingerprint(cert))
        identifier = fingerprint(manifest)
        require(identifier in catalog,"qualified build missing")
        att = catalog[identifier]
        fields(att,"body signature")
        require(att["body"]=={"run":trust["run"],"build":manifest},"unqualified build")
        signature(trust["publisher"],"build",att["body"],att["signature"])
        result[identifier] = [version,reference(version,8,75)]
    require(set(result)==set(catalog),"unexpected build")
    return result


class RelyingParty:
    def __init__(self,trust,known):
        self.trust,self.known = trust,known
        self.states,self.operations,self.ever_keys = {},set(),set()

    def change(self,b,ps,index,apply):
        fields(b,"run kind agent state key build site parent until at")
        op,aid = b["kind"],b["agent"]
        require(b["run"]==self.trust["run"] and type(b["at"]) is int and b["at"]==index,"credential order")
        require(re.fullmatch(r"spiffe://wolfprint\.test/agent/"+self.trust["run"]+r"/[a-z]{1,16}",aid),
                "unknown trust domain")
        require(type(b["until"]) is int and index < b["until"] <= index+64 and b["site"] in {"east","west"}
                and b["build"] in self.known and re.fullmatch("[a-f0-9]{64}",b["key"]),"credential profile")
        required = {"issuer":self.trust["issuer"]}
        if op in ("register","descend"):
            require(aid not in self.states and b["state"]==ZERO,"duplicate registration")
            if op=="descend":
                parent = b["parent"]
                require(isinstance(parent,list) and len(parent)==2 and parent[0] in self.states,"unknown parent")
                parent_ref,old = self.states[parent[0]]
                require(parent_ref==parent[1] and old["kind"]!="revoke" and index<old["until"]
                        and [old["build"],old["site"]]==[b["build"],b["site"]],"parent evidence")
                required["parent"] = old["key"]
            else:
                require(b["parent"] is None,"unexpected parent")
            required["successor"] = b["key"]
        else:
            require(op in {"restart","rotate","migrate","update","revoke"} and aid in self.states,"unknown transition")
            ref,old = self.states[aid]
            require(ref==b["state"] and old["kind"]!="revoke" and old["parent"]==b["parent"],"credential continuity")
            changes = {k for k in ("key","site","build") if old[k]!=b[k]}
            allowed = {"rotate":{"key"},"migrate":{"site"},"update":{"build"}}.get(op,set())
            require(changes==allowed,"unauthorized field change")
            if op!="revoke":
                require(index<old["until"],"expired predecessor")
                required["holder"] = old["key"]
            if op=="rotate":
                required["successor"] = b["key"]
        if "successor" in required:
            require(b["key"] not in self.ever_keys and b["key"] not in self.trust.values(),"reused credential")
        require(set(ps)==set(required),"missing lifecycle proof")
        for role,key in required.items():
            signature(key,role,b,ps[role])
        if apply is not None:
            self.states[aid] = (apply,b)
            self.ever_keys.add(b["key"])

    def effect(self,b,ps,index,site,apply):
        fields(b,"run kind agent state site build scope case operation start end")
        require(b["run"]==self.trust["run"] and b["kind"]=="publish" and b["agent"] in self.states,"unknown identity")
        ref,current = self.states[b["agent"]]
        require(current["kind"]!="revoke","revoked instance")
        require(index<current["until"],"expired credential")
        require(b["state"]==ref,"superseded credential")
        require(current["site"]==site==b["site"],"wrong site")
        require(b["build"]==current["build"],"wrong build")
        require(b["scope"]=="publish.forecast" and b["case"]=="synthetic-h8-price75","unauthorized action")
        require(type(b["start"]) is int and type(b["end"]) is int and
                0<b["start"]<=index<b["end"]<=b["start"]+4,"expired or invalid grant")
        require(re.fullmatch("[0-9a-f]{32}",b["operation"]),"operation identifier")
        require(b["operation"] not in self.operations,"replayed operation")
        fields(ps,"holder owner")
        signature(self.trust["owner"],"owner",b,ps["owner"])
        signature(current["key"],"holder",b,ps["holder"])
        if apply:
            self.operations.add(b["operation"])
        return self.known[b["build"]][1]


def verify(trust,terminal,bundle):
    fields(trust,"run issuer owner resource publisher witness")
    require(re.fullmatch("[a-f0-9]{32}",trust["run"]) and len(set(trust.values()))==6,"trust anchors")
    for k,v in trust.items():
        if k!="run":
            require(re.fullmatch("[0-9a-f]{64}",v),"public key")
    fields(bundle,"catalog events denials native")
    fields(terminal,"body signature")
    signature(trust["witness"],"checkpoint",terminal["body"],terminal["signature"])
    known = builds(trust,bundle["catalog"])
    events,denials = bundle["events"],bundle["denials"]
    require(0<len(events)<=1024 and len(denials)<=1024,"trial bounds")
    last = fingerprint(events[-1])
    require(terminal["body"]==dict(run=trust["run"],count=len(events),head=last,
            catalog=fingerprint(bundle["catalog"]),denials=fingerprint(denials),trust=fingerprint(trust)),
            "terminal commitment")

    party = RelyingParty(trust,known)
    pending = {}
    for obs in denials:
        fields(obs,"body signature")
        d = obs["body"]
        fields(d,"run label site index head after body proofs result")
        signature(trust["resource"],"denial",d,obs["signature"])
        require(d["run"]==trust["run"] and type(d["index"]) is int and 0<=d["index"]<=len(events),"denial position")
        pending.setdefault(d["index"],[]).append(d)
    refusals,trail = {},[]
    previous = ZERO
    actions = []
    for count in range(len(events)+1):
        for d in pending.get(count,[]):
            require(d["label"] not in refusals and d["head"]==previous==d["after"] and d["result"]=="DENIED",
                    "denied journal changed")
            try:
                if d["site"] is None:
                    party.change(d["body"],d["proofs"],count+1,None)
                else:
                    party.effect(d["body"],d["proofs"],count+1,d["site"],False)
            except ValueError as reason:
                refusals[d["label"]] = str(reason)
            else:
                raise ValueError("unjustified denial")
        if count==len(events):
            break
        env = events[count]
        fields(env,"record signature")
        row = env["record"]
        fields(row,"run index previous request proofs output")
        signature(trust["resource"],"record",row,env["signature"])
        require(type(row["index"]) is int and row["index"]==count+1 and row["run"]==trust["run"]
                and row["previous"]==previous,"journal sequence")
        b,ps = row["request"],row["proofs"]
        aid = b["agent"]
        op = b["kind"]
        address = fingerprint(env)
        if op=="publish":
            require(row["output"]==party.effect(b,ps,count+1,b["site"],True),"incorrect protected output")
            actions.append(aid)
        else:
            require(row["output"] is None,"lifecycle effect")
            party.change(b,ps,count+1,address)
        previous = address
        ref,c = party.states[aid]
        trail.append(dict(index=count+1,agent=aid,kind=op,site=c["site"],model=known[c["build"]][0],
                          build=c["build"],credential=ref,key=c["key"],parent=c["parent"],output=row["output"],
                          authority=trust["owner" if op=="publish" else "issuer"],scope=b.get("scope","credential."+op),
                          valid_until=c["until"],authorization=fingerprint({"request":b,"proofs":ps}),receipt=address,
                          alert=op=="publish" and len(actions)>=3 and actions[-3:]==[aid]*3))
    # Reconstruct the actual upstream two-database checkpoint, including its revocation view.
    from experiments.distinction_008e.verify import SCHEMA
    policy = fingerprint(["WolfPrint/001",trust,bundle["catalog"]])
    rows = [["event",f"{i:08d}",encode(env).decode()] for i,env in enumerate(events,1)]
    rows += [["revoked",aid,""] for aid,(_,c) in sorted(party.states.items()) if c["kind"]=="revoke"]
    data = [["QUORVANE_HISTORY_ACCESS_STATE_V1",policy,0],*SCHEMA,*rows]
    native_body = dict(state_sha256=sha256(b"\n".join(map(encode,data))).hexdigest(),policy_sha256=policy)
    native = bundle["native"]
    fields(native,"body signature")
    require(native["body"]==native_body,"native state checkpoint")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust["resource"])).verify(
            bytes.fromhex(native["signature"]),b"quorvane/finance/history/access-state/v1\0"+encode(native_body))
    except InvalidSignature as err:
        raise ValueError("native checkpoint signature") from err
    return trail,refusals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trust",type=Path,required=True)
    parser.add_argument("--checkpoint",type=Path,required=True)
    parser.add_argument("--bundle",type=Path,required=True)
    parser.add_argument("--agent",help="Optional synthetic name or full issuer-scoped identifier")
    parser.add_argument("--json",action="store_true",help="Print full verified identifiers, lineage and receipt hashes")
    args = parser.parse_args()
    trail,refusals = verify(load(args.trust),load(args.checkpoint),load(args.bundle))
    names = {r["agent"] for r in trail}
    rows = [r for r in trail if args.agent is None or args.agent in (r["agent"],r["agent"].rsplit("/",1)[1])]
    require(bool(rows),"unknown agent")
    if args.json:
        print(json.dumps(rows,indent=2))
        return
    for name in sorted({r["agent"] for r in rows}):
        print(name)
    for r in rows:
        parent = f' parent={r["parent"][0].split("/")[-1]}@{r["parent"][1][:12]}' if r["kind"]=="descend" else ""
        print(f'{r["index"]:02d} {r["agent"].split("/")[-1]:6s} {r["kind"]:8s} {r["site"]:4s} '
              f'model={r["model"]} key={r["key"][:10]} output={r["output"] or "-"} '
              f'build={r["build"][:10]} approval={r["authorization"][:10]} receipt={r["receipt"][:12]}' + parent + ("  repeated-use signal" if r["alert"] else ""))
    print(f"Verified {len(names)} identities, {len(trail)} records and {len(refusals)} denied attempts.")


if __name__=="__main__":
    main()
