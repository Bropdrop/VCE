"""Independent contract semantics and exhaustive qualification prior to registry enrollment."""
from io import BytesIO
from zipfile import ZipFile
from .contract import check, digest, spec, tier, wire
from .host import invoke


def reference(v,h,p):
    # Backward values for the unresolved scenarios at day 4, day 3 and the initial request.
    mid = 1 if v=="A" else 2
    panel = 256*p+32
    def buy(n, rate):
        return n*(175000+rate*panel)
    def wait(n, days):
        return n*days*420000
    if h==2:
        count = mid+2
        offers = [wait(count,2), count*2*444500, buy(count,105)]
    else:
        after4 = min(wait(1,h-4), buy(1,67), 35*(12700*(min(11,h)-4)+5000*(11<=h)))
        after3 = min(wait(mid+1,h-3), buy(mid+1,67), 35*((mid+1)*12700+mid*5000)+after4)
        count = mid+2
        offers = [wait(count,h), 35*(count*3*12700+5000)+after3, buy(count,105)]
    return "WHB"[offers.index(min(offers))]


def analyze(v,domain):
    anchor = {p:reference(v,8,p) for p in range(16,113)}
    evidence = {}
    for h in domain:
        errors = [[h,p,[anchor[p]],reference(v,h,p)] for p in anchor if anchor[p]!=reference(v,h,p)]
        evidence[h] = dict(matches=97-len(errors),first=errors[0] if errors else None)
    return evidence


def disposition(arm, covered, v,h,p,seen):
    intended = reference(v,h,p)
    if arm=="direct" or (arm=="retire" and covered):
        return [intended,0]
    if not covered:
        return [intended,1]
    tentative = reference(v,h,seen)
    return ["" if arm=="withhold" and tentative!=intended else intended,1]


def certify(path,arm,v,domain,proposal,ancestor):
    checks = analyze(v,domain) if arm!="direct" else {}
    check(proposal==checks,"coverage certificate")
    covered = [h for h,e in checks.items() if e["first"] is None]
    needs_old = arm in ("withhold","correct") or (arm=="retire" and len(covered)!=len(domain))
    check(needs_old==(ancestor is not None),"fallback obligation")
    with ZipFile(path) as z:
        members = {"__main__.py","program.py"}
        if needs_old:
            with ZipFile(BytesIO(ancestor)) as other:
                for old_name in other.namelist():
                    name = "legacy_main.py" if old_name=="__main__.py" else old_name
                    members.add(name)
                    check(z.read(name)==other.read(old_name),"ancestor closure")
        check(sorted(z.namelist())==sorted(members),"unexpected package closure")
    sha = digest(path.read_bytes())
    rows = [[h,p,q] for h in domain for p in range(16,113) for q in (p,16,112)]
    targets = [disposition(arm,h in covered,v,h,p,q) for h,p,q in rows]
    invalid = [[0,16,16],[domain[0],15,16],[domain[0],16,113],[True,16,16],[domain[0],16.0,16]]
    targets.extend([["!horizon",0],["!price",0],["!price",0],["!horizon",0],["!price",0]])
    observed, meter = invoke(path,sha,rows+invalid)
    check(observed==targets,"executable action or routing")
    cert = dict(model=spec(v),tier=tier(arm,domain),image=sha,domain=list(domain),checked=len(observed),
                results=digest(wire(observed)),coverage={str(h):c for h,c in checks.items()},ancestor=digest(ancestor) if needs_old else None)
    return cert,meter
