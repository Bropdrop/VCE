"""Independent image, action, release and economic checks. No production imports."""
import ast
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from experiments.distinction_014c.verify import forecast, require
from experiments.distinction_014d.verify import verify as original_audit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.with_name("distinction_014d")
MODES = ("direct", "deep", "history", "separate", "embedded")
REFERENCE = dict(direct="direct", deep="deep", history="history", separate="inline", embedded="deep")
APPROVED = "b9b359dd6ee0a14e7e9436038203d76d115c60f33711ac60a5e4001266f7c2a2"


def inspect_image(path, mode):
    a, b, c, d = [f"experiments/distinction_014{x}/" for x in "abcd"]
    common = [a+"gate.py", a+"machine.py", b+"policy.py", c+"engine.py", c+"forecast.py"]
    extra = {"deep":[c+"planning.py"], "separate":[d+"bridge.py", "vce/acquisition.py",
             "vce/guard_vm.py", "vce/guard_version.py", "vce/acquisition.vdr"]}
    originals = common + extra.get(mode, [])
    expected = set(originals) | {"__main__.py","controller.py","selected.py"}
    for name in originals:
        expected.update(str(p/"__init__.py") for p in Path(name).parents if p != Path("."))
    with ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(expected) and set(names) == expected, "image closure")
        require(all(archive.read(n) == b"" for n in names if n.endswith("__init__.py")), "package initializer")
        for name in originals:
            data = archive.read(name)
            if mode == "embedded" and name == c+"engine.py":
                def methods(source):
                    engine = next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=="Engine")
                    return {m.name:ast.dump(m) for m in engine.body if isinstance(m,ast.FunctionDef) and m.name!="decide"}
                require(methods(data)==methods((ROOT/name).read_bytes()),"protected engine methods")
                values = [ast.literal_eval(node.value) for node in ast.parse(data).body
                          if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PROGRAM" for t in node.targets)]
                require(len(values) == 1 and type(values[0]) is bytes and len(values[0]) == 40
                        and sha256(values[0]).hexdigest() == APPROVED, "embedded program identity")
            else:
                require(data == (ROOT/name).read_bytes(), "production dependency bytes")
        require(archive.read("controller.py") == (HERE/"host.py").read_bytes(), "host bytes")
        if mode == "history":
            require(archive.read("selected.py") == (OLD/"shortcut.py").read_bytes(), "history implementation")
    return sorted(names)


def snapshot(count, groups, balanced=False):
    # Serialize genuine ordered binary splits, independently of the production History.
    ids = [([0,1,2,3,4,4,5,5][x%8] if balanced else x%groups) for x in range(256)]
    rows = [sum(((v>>k)&1)<<x for x,v in enumerate(ids)) for k in range(count)]
    parts = [(1<<256)-1]
    for row in rows:
        parts = [piece for mask in parts for piece in (mask & row, mask & ~row) if piece]
    encoded = bytes([count]) + b"".join(v.to_bytes(32,"little") for v in rows+parts)
    return encoded.hex() if count else ""


def qualification(mode):
    inputs, expected = [], []
    counts = Counter()
    for h in (2,8,16):
        for j in (0,3,4):
            if j >= h:
                continue
            shapes = [(j, 6 if j else 1, bool(j), "full")]
            if j:
                shapes += [(n,k,False,"missing") for n in range(j) for k in range(1,min(7,2**n)+1)]
                shapes += [(j,1,False,"invalid_shape"), (j,6,False,"invalid_shape")]
            packed = [snapshot(n,k,bal) for n,k,bal,_ in shapes]
            for p in range(16,113):
                for (n,k,_,kind), payload in zip(shapes,packed,strict=True):
                    if mode == "history" and h >= 16 and p >= 90:
                        answer = "buy" if j >= 4 else "harvest"
                    elif kind == "invalid_shape":
                        answer = "wait"
                    else:
                        model = "planner" if mode in ("deep","separate","embedded") else "direct"
                        answer = forecast(h,p,j,n,k,model)[0]
                    inputs.append([h,p,j,payload])
                    expected.append(answer)
                    counts[kind] += 1
    return inputs, expected, dict(counts)


def require_actions(actual, expected):
    require(actual == expected, "integrated action certificate")


def normalized(step):
    events = []
    for event in step["events"]:
        q = dict(event["request"])
        d = q.pop("decision")
        events.append(dict(request=dict(q,action=d["action"] if d else None), answer=event["answer"]))
    out = step["release"]
    return dict(events=events,release={k:out[k] for k in ("kind","job","readout","service","served","active","pending")})


def check_run(mode, world, run, reference, image):
    steps, meter = run["steps"], run["meter"]
    require(len(steps) == world["horizon"]+1 and steps == [normalized(x) for x in reference],
            "purchase, target or protected release")
    # The reference must first pass original_audit, which decodes every released
    # quotient on all 256 inputs against the opened truth and reconstructs its bill.
    expected_calls = sum(s["release"]["deep_calls"] for s in reference) if mode == "deep" else 0
    require(meter["deep_calls"] == expected_calls, "planner call count")
    require(set(meter["executed"]) <= set(image["members"]), "unshipped code")
    require("controller.py" in meter["executed"] and "__main__.py" in meter["executed"], "unused entry")
    work = meter["work"]
    require(set(work) == {str(j) for j in range(-1,world["horizon"]+1)}
            and all(type(v) is int and v > 0 for v in work.values()), "incomplete execution work")
    fees = Counter()
    before_sentinel = 0
    image_bytes = image["bytes"]
    for j, (old, actual) in enumerate(zip(reference,steps,strict=True)):
        known = old["release"]["bill"]
        bill = {k:v for k,v in known.items() if k in {
            "decision_read","history_read","history_write","history_retire","asset_install","asset_delivery",
            "source_labels","source_input","target_labels","target_input","readout_install","readout_delivery"}}
        out = actual["release"]
        readout = len(bytes.fromhex(out["readout"]))
        active = out["active"] != ["52",""]
        live = image_bytes + (137 if active else 0) + out["pending"] + readout
        bill.update(rent=(live+7)//8,retire=1+(1+int(active)+int(bool(out["pending"])))*(j==world["horizon"]),
                    execution=work[str(j)])
        if j == 0:
            bill.update(image_delivery=image_bytes,image_install=image_bytes,image_verification_read=image_bytes,
                        initialization=work["-1"])
        fees.update(bill)
        if j < world["horizon"]:
            before_sentinel += sum(bill.values())
    return dict(phases=dict(fees), total=sum(fees.values()), promised=before_sentinel)


def assess(opening, commitments, prior, runs, images):
    original_audit(opening, commitments, prior)
    worlds = opening["worlds"]
    require(len(runs) == len(worlds) == 54 and all(set(row)==set(MODES) for row in runs), "fleet coverage")
    arms = {}
    for mode in MODES:
        fees = Counter()
        fleet, calls, promised = [], 0, 0
        image = images[mode]
        prep = sum(image["preparation"].values())
        for w,old,new in zip(worlds,prior,runs,strict=True):
            bill = check_run(mode,w,new[mode],old[REFERENCE[mode]],image)
            fees.update(bill["phases"])
            fleet.append(bill["total"])
            promised += bill["promised"]
            calls += new[mode]["meter"]["deep_calls"]
        arms[mode] = dict(fleet=fleet,phases=dict(fees),image_bytes=image["bytes"],calls=calls,
                          preparation=prep,recurring=sum(fleet),total=sum(fleet)+prep,promised_with_prep=promised+prep)
    winner = min((m for m in MODES if m != "embedded"),key=lambda m:arms[m]["total"])
    embedded = arms["embedded"]
    comparisons = {}
    for m,row in arms.items():
        if m == "embedded":
            continue
        saving = row["recurring"]-embedded["recurring"]
        diff = embedded["preparation"]-row["preparation"]
        comparisons[m] = dict(net_saving=row["total"]-embedded["total"],recurring_saving=saving,
                              preparation_premium=diff,first_strict_win_if_recurring_cheaper=
                              max(1,diff//saving+1) if saving>0 else None)
    return dict(arms=arms,comparisons=comparisons,cheapest_alternative=winner,
                economic_success=embedded["total"]<arms[winner]["total"],fleets=54,
                releases_per_arm=sum(w["horizon"]+1 for w in worlds),checked_inputs_per_arm=522*256)
