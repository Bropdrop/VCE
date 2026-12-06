"""Independent semantic, signature, scope and cost audit of the frozen deployment evidence."""
import ast
from collections import Counter
from functools import lru_cache
from zipfile import ZipFile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from experiments.distinction_014c.forecast import choose
from experiments.distinction_014c.planning import tree
from experiments.distinction_014j.verify import tickets
from .contract import ARMS, HERE, I, J, LEASES, check, digest, read, spec, tier, wire
from .host import invoke


@lru_cache(maxsize=600)
def intended(v,h,p):
    times = [3,4,11] if v=="A" else [3,4,4,11]
    return {"wait":"W","harvest":"H","buy":"B"}[choose(tree(h,p,0,0,False,times))]


def coverage(v,hs):
    result = {}
    for h in hs:
        bad = [[h,p,[intended(v,8,p)],intended(v,h,p)] for p in range(16,113)
               if intended(v,8,p)!=intended(v,h,p)]
        result[str(h)] = {"matches":97-len(bad),"first":bad[0] if bad else None}
    return result


def expected(arm,v,h,p,seen,covered):
    target = intended(v,h,p)
    legacy = arm in ("withhold","correct") or (arm=="retire" and not covered)
    if arm=="withhold" and covered and intended(v,h,seen)!=target:
        return ["",1]
    return [target,int(legacy)]


def prep_charge(arm, number, plan, prior_size, first_native):
    ver, domain = LEASES[number]
    size = plan["size"]
    native = plan["certificate"]["ancestor"]
    lines = {k:sum(lines.values()) for k,lines in plan["source_lines"].items()}
    history = read(I/"evidence/registry.json")[ver+"-deep"]
    bill = dict(analysis=256*97*len(domain)+lines["propose"],
                assembly=size+lines["build"]+(history["bytes"] if native else 0),
                qualification=lines["certify"]+sum(plan["qualification"].values())+size,
                install_storage_removal=2*size+prior_size)
    cert = plan["certificate"]
    bill["proof_registry"] = 2*len(wire(cert))+len(wire({ver+"-"+cert["tier"]:{"certificate":cert}}))
    if number in (0,1):
        paths = [HERE/(s+".py") for s in ("construct","package","prepare","qualify","contract","host","service","worker")]
        paths += [I/"authority.py", I/"contract.py", I/"reference.py", HERE.with_name("distinction_014h")/"study.py"]
        if arm!="direct":
            paths.append(J/"exact.py")
        bill["installed_tools"] = 2*sum(len(p.read_bytes()) for p in paths)
    if arm!="direct" and number in (0,1,3):
        bill["verifier_acquisition"] = 97*256+1+lines["threshold"]
    if native and first_native:
        bill["ancestor_qualification"] = sum(history["bill"].values())
    return bill


def check_plan(folder,arm,i,plan):
    v,hs = LEASES[i]
    cert = plan["certificate"]
    checks = {} if arm=="direct" else coverage(v,hs)
    check(cert["coverage"]==checks,"coverage witness")
    good = {int(h) for h,c in checks.items() if c["first"] is None}
    native = arm in ("withhold","correct") or (arm=="retire" and good!=set(hs))
    path = folder/f"{arm}-{i}.pyz"
    legacy = read(I/"evidence/registry.json")[v+"-deep"]["certificate"]["image"]
    check(cert["ancestor"]==(legacy if native else None),"wrong fallback binding")
    with ZipFile(path) as archive:
        members = set(archive.namelist())
        if not native:
            tree_nodes = list(ast.walk(ast.parse(archive.read("program.py"))))
            check(not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in tree_nodes)
                  and {n.name for n in tree_nodes if isinstance(n,ast.FunctionDef)}=={"act"},
                  "unexpected dependency in compact image")
            calls = [n.func for n in tree_nodes if isinstance(n,ast.Call)]
            check(all(isinstance(f,ast.Name) and f.id in {"type","any","ValueError"} for f in calls),
                  "unexpected call in compact image")
        check(("controller.py" in members)==native and (native or members=={"program.py","__main__.py"}),
              "deployed closure")
    data = [[h,p,s] for h in hs for p in range(16,113) for s in (p,16,112)]
    values = [expected(arm,v,h,p,s,h in good) for h,p,s in data]
    data += [[0,16,16],[hs[0],15,16],[hs[0],16,113],[True,16,16],[hs[0],16.0,16]]
    values += [["!horizon",0],["!price",0],["!price",0],["!horizon",0],["!price",0]]
    sha = digest(path.read_bytes())
    check(cert==dict(model=spec(v),tier=tier(arm,hs),image=sha,domain=list(hs),checked=len(data),
                     results=digest(wire(values)),coverage=checks,ancestor=legacy if native else None)
          and path.stat().st_size==plan["size"],"issued certificate")
    actual,work = invoke(path,sha,data)
    check(actual==values and work==plan["qualification"],"qualification census or work")
    return good


def check_signature(s,arm,number,plan):
    v,hs = LEASES[number]
    c = plan["certificate"]
    start = int(v=="B")
    grant,sig = s["permit"]
    check(grant==dict(type="VCE014I/host", arm="plain", generation=start+1, model=spec(v),
                      start=start,end=start+2,serial=1,tier=tier(arm,hs),image=c["image"],
                      proof=digest(wire(c))), "authority grant scope")
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(s["root"])).verify(bytes.fromhex(sig),wire(grant))


def layout(seed):
    prior = read(J/"evidence/reserved.json")["exact"]
    yield [[r["channel"],r["price"],r["mode"],8] for r in prior]
    generated = list(tickets(bytes.fromhex(seed),4))
    for n in range(4):
        hs = LEASES[n+1][1]
        yield [[ch,p,mode,hs[i%len(hs)]] for i,(_,ch,p,mode) in enumerate(generated[n*32:n*32+32])]


def audit(folder):
    seed = read(folder/"opening.json")
    check(len(bytes.fromhex(seed))==32 and digest(bytes.fromhex(seed))==read(folder/"commitment.json"),"seed commitment")
    plans,records,sigs,report = [read(folder/(k+".json")) for k in ("plans","records","signatures","report")]
    check(set(plans)=={f"{arm}-{i}" for arm in ARMS for i in range(5)},"plan scope")
    check(set(records)==set(sigs)==set(report)==set(ARMS),"arm scope")
    roots = set()
    calibration = read(J/"evidence/reserved.json")["exact"]
    # Re-execute cold workers on exact distinct artifact/input pairs. The instrumentation is shared.
    @lru_cache(maxsize=None)
    def cold(tag,sha,h,p,s):
        return invoke(folder/(tag+".pyz"),sha,[[h,p,s]])
    for arm in ARMS:
        periods = []
        known = set()
        for i,(cases,rs,ss) in enumerate(zip(layout(seed),records[arm],sigs[arm],strict=True)):
            v,hs = LEASES[i]
            tag = f"{arm}-{i}"
            plan = plans[tag]
            covered = check_plan(folder,arm,i,plan)
            if i==1:
                known.clear()
            previous = 0 if i<2 else plans[f"{arm}-{i-1}"]["size"]
            bill = Counter(prep_charge(arm,i,plan,previous,v not in known))
            check(dict(bill)==plan["prepare"],"preparation invoice")
            if plan["certificate"]["ancestor"]:
                known.add(v)
            totals = dict.fromkeys(("correct","missing","wrong","dispatch","publication","ancestor_calls"),0)
            for idx,(case,r,s) in enumerate(zip(cases,rs,ss,strict=True)):
                ch,p,mode,h = case
                read_price = 16 if mode in ("low","revision") else 112 if mode in ("high","service-only") else p
                check(r["request"]==[h,p,read_price] and r["channel"]==ch and r["mode"]==mode,"ticket inputs")
                check_signature(s,arm,i,plan)
                roots.add(s["root"])
                staged = mode!="changed-image"
                live = staged and mode!="revision"
                target = intended(v,h,p)
                if staged:
                    val,work = cold(tag,plan["certificate"]["image"],h,p,read_price)
                    outcome = expected(arm,v,h,p,read_price,h in covered)
                    check(val==[outcome],"cold executable result")
                    action,calls = outcome
                else:
                    action,calls,work = None,0,{}
                status = "authorized" if live else ("publication-denied" if staged else "dispatch-denied")
                out = action if live else ""
                check([r[k] for k in ("status","intended","stage","calls","sink","work")]==
                      [status,target,action,calls,out,work],"protected result or path")
                if i==0 and arm=="withhold":
                    check(r["sink"]==calibration[idx]["sink"],"014J regression")
                passes = 3+int(staged)
                prices = dict(image_reads=passes*plan["size"]+int(not staged), client=r["client_lines"],
                    signature=256*passes,grant_io=32+4*len(wire(s["permit"])),worker=sum(work.values()),
                    sink=len(out),wrong=4096*int(bool(out) and out!=target),missing=512*int(live and not out))
                check(r["client_lines"]>0 and prices==r["bill"],"operating invoice")
                bill.update(prices)
                totals["correct"] += out==target
                totals["wrong"] += bool(out) and out!=target
                totals["missing"] += live and not out
                totals["dispatch"] += not staged
                totals["publication"] += staged and not live
                totals["ancestor_calls"] += calls
            periods.append(dict(totals,image_bytes=plan["size"],ticks=sum(bill.values()),bill=dict(bill)))
        fresh = sum(r["ticks"] for r in periods[1:])
        sunk = fresh-sum(r["bill"].get("ancestor_qualification",0) for r in periods[1:])
        check(report[arm]==dict(leases=periods,fresh=fresh,sunk_ancestor=sunk),"aggregate invoice")
    check(len(roots)==1024,"single-use signer scope")
    for i in (0,1,4):
        check(plans[f"direct-{i}"]["certificate"]["image"]==plans[f"retire-{i}"]["certificate"]["image"],
              "identical full-coverage compact code")
    return report
