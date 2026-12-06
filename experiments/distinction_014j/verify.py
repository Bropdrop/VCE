"""Independent allocation, forecast, signature, calibration and invoice replay."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
import subprocess
import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .contract import HERE, IMAGE, OBSERVER, OLD, REGISTRY, read, require, wire

SCOPES = {"gate":"plain", "channel":"shallow", "always":"deep", "learned":"update", "exact":"frozen"}


def expected(price):
    # Unroll the published three completion scenarios backwards at 4, 3, then 0.
    late = min(4*420000, 175000+67*(256*price+32), 4*35*12700)
    middle = min(2*5*420000, 2*(175000+67*(256*price+32)), 35*(2*12700+5000)+late)
    wait = 3*8*420000
    buy = 3*(175000+105*(256*price+32))
    harvest = 35*(9*12700+5000)+middle
    return min(((wait, 0, "W"), (harvest, 1, "H"), (buy, 2, "B")))[2]


@lru_cache(maxsize=1)
def census():
    prices = {}
    cert = read(REGISTRY)["A-deep"]["certificate"]
    for p in range(16, 113):
        proc = subprocess.run([sys.executable, "-I", "-S", str(OBSERVER), "qualify", str(IMAGE), cert["image"]],
                              input=json.dumps([[8,p,0,""]]).encode(), capture_output=True, check=True)
        act = {"buy":"B","harvest":"H"}[json.loads(proc.stdout)[0]]
        require(act == expected(p) == ("B" if p<77 else "H"), "executable census")
        prices[p] = (act, sum(json.loads(proc.stderr)["meter"]["work"]["-1"].values()))
    return prices


def tickets(raw, blocks):
    groups = {"local":[9,1,1,1,1,2,1], "relay":[3,6,2,1,1,2,1]}
    for block in range(blocks):
        listing = []
        for ch, counts in groups.items():
            num = 0
            for freq, kind in zip(counts, ["nominal","low","high","transient","service-only","changed-image","revision"], strict=True):
                for _ in range(freq):
                    suffix = ("%d/%s/%d" % (block,ch,num)).encode()
                    order = sha256(raw+b"order/"+suffix).hexdigest()
                    p = 16 + int(sha256(raw+b"price/"+suffix).hexdigest(),16)%97
                    listing.append((order,block,ch,p,kind))
                    num += 1
        for _, *row in sorted(listing):
            yield row


def approval(signed, arm):
    cert = read(REGISTRY)["A-deep"]["certificate"]
    grant, sig = signed["permit"]
    target = dict(type="VCE014I/host", arm=SCOPES[arm], generation=1, model=cert["model"],
                  start=0, end=2, serial=1, tier="deep", image=sha256(IMAGE.read_bytes()).hexdigest(),
                  proof=sha256(wire(cert)).hexdigest())
    require(grant==target and grant["image"]==cert["image"], "grant scope")
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(signed["root"])).verify(bytes.fromhex(sig), wire(grant))


def check_row(row, signed, ticket, arm, bits):
    b, ch, price, kind = ticket
    require([row[k] for k in ("block","channel","price","mode")]==ticket, "ticket")
    approval(signed, arm)
    admitted = kind != "changed-image"
    live = admitted and kind != "revision"
    status = "authorized" if live else ("publication-denied" if admitted else "dispatch-denied")
    seen = {"low":16, "revision":16, "service-only":112, "high":112}.get(kind,price)
    checkprice = {"low":16, "revision":16, "transient":16, "high":112}.get(kind,80)
    table = census()
    intended = expected(price)
    action, work = table[seen] if admitted else (None,0)
    buy = admitted and (arm=="always" or (arm=="channel" and ch=="relay") or (arm=="learned" and bits[ch]))
    response, cost = table[checkprice] if buy else (None,0)
    alarm = (buy and response != "H") or (admitted and arm=="exact" and action!=intended)
    sink = action if live and not alarm else ""
    actual = {k:row[k] for k in ("status","intended","action","service_lines","probe","probe_lines","alarm","sink")}
    require(actual==dict(status=status, intended=intended, action=action, service_lines=work, probe=response,
                         probe_lines=cost, alarm=alarm, sink=sink), "publication, signal or disclosure")
    hashes = 3 + int(admitted)
    require(row["bill"]==dict(image_reads=hashes*IMAGE.stat().st_size+int(not admitted), signatures=hashes*256,
            authority_io=4*len(wire(signed["permit"]))+32, decision=int(admitted),
            service=work+72 if admitted else 0, probe=cost+73 if buy else 0, exact=int(admitted and arm=="exact"),
            sink=len(sink), wrong=4096*int(sink!="" and sink!=intended),
            withheld=512*int(live and alarm and action==intended)), "service bill")


def charges(arm):
    sources = [OBSERVER, OLD/"contract.py", OLD/"authority.py"]
    local = ["contract", "service", "policies"]
    if arm in {"always","channel","learned"}:
        local += ["probe"]
    if arm == "learned":
        local += ["learn"]
    if arm == "exact":
        local += ["exact"]
        sources += [OLD/"reference.py"]
    size = sum(len(path.read_bytes()) for path in sources+[HERE/(name+".py") for name in local])
    return dict(qualified_image=sum(read(REGISTRY)["A-deep"]["bill"].values()), installed_source=2*size,
                threshold_qualification=25027 if arm=="exact" else 0, installed_choice=2 if arm=="learned" else 0)


def audit(folder):
    opened = read(folder/"openings.json")
    commitments = read(folder/"commitments.json")
    require(set(opened)==set(commitments)=={"calibration","reserved"}, "split scope")
    require(opened["calibration"]!=opened["reserved"], "split reuse")
    keys = {}
    for phase, seed in opened.items():
        keys[phase] = bytes.fromhex(seed)
        require(len(keys[phase])==32 and sha256(keys[phase]).hexdigest()==commitments[phase], "allocation commitment")
    sigs = read(folder/"signatures.json")
    require(set(sigs)==set(opened), "signature scope")
    learned = {"local":0, "relay":0}
    cal = read(folder/"calibration.json")
    require(set(cal)==set(sigs["calibration"])=={"always"}, "training scope")
    roots = set()
    for r,s,t in zip(cal["always"],sigs["calibration"]["always"],tickets(keys["calibration"],1), strict=True):
        check_row(r,s,t,"always",{})
        roots.add(s["root"])
        benefit = 0
        if r["status"]=="authorized" and r["alarm"]:
            benefit = 4096 if r["intended"]!=r["action"] else -512
        learned[r["channel"]] += benefit-r["bill"]["probe"]
    bits = {c:v>0 for c,v in learned.items()}
    require(read(folder/"policy.json")=={"buy":bits,"net_calibration_value":learned}, "frozen decision")
    training = sum(sum(r["bill"].values())+260 for r in cal["always"])
    train_loss = sum(r["bill"]["withheld"]+r["bill"]["wrong"] for r in cal["always"])
    rows = read(folder/"reserved.json")
    require(set(rows)==set(sigs["reserved"])==set(SCOPES), "reserved scope")
    summary = {}
    for arm, samples in rows.items():
        total = Counter(charges(arm))
        total["calibration"] = training if arm=="learned" else 0
        stats = [dict.fromkeys(("correct","wrong","useful_withheld","intercepted","alarm_on_denial","probes",
                                "dispatch_denied","publication_denied","ticks"),0) for _ in range(4)]
        for row, signed, ticket in zip(samples,sigs["reserved"][arm],tickets(keys["reserved"],4), strict=True):
            check_row(row,signed,ticket,arm,bits)
            roots.add(signed["root"])
            total.update(row["bill"])
            s = stats[ticket[0]]
            s["ticks"] += sum(row["bill"].values())
            if row["status"]=="authorized":
                if row["action"]==row["intended"]:
                    s["correct" if row["sink"] else "useful_withheld"] += 1
                else:
                    s["wrong" if row["sink"] else "intercepted"] += 1
            else:
                s["dispatch_denied" if row["action"] is None else "publication_denied"] += 1
                s["alarm_on_denial"] += row["alarm"]
            s["probes"] += row["probe"] is not None
        cost = sum(total.values())
        summary[arm] = dict(cohorts=stats, invoice=dict(total), total=cost,
                            without_application_losses=cost-total["wrong"]-total["withheld"]-(train_loss if arm=="learned" else 0))
    require(len(roots)==672, "distinct single-use authority sessions")
    require(read(folder/"report.json")==summary, "score or invoice")
    return summary
