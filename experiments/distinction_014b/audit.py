"""Post-freeze audit. Imports only independent 014A decoding and polynomial census."""
import hashlib
from pathlib import Path
from experiments.distinction_014a.audit import bits, optimal, require, sha, values

ARMS = ("symbolic", "compiled", "direct", "paid_raw", "cold_raw", "bootstrap")
RAW = ["52", ""]
HERE = Path(__file__).resolve().parent
OLD = HERE.with_name("distinction_014a")
PHASES = {"policy","class_encoding","refinement","synthesis","compilation",
          "translation_check","partition_check","target_check","history_encoding","target_fit","service","schedule"}


def image(mode, lean):
    files = [HERE/"policy.py", OLD/"machine.py", OLD/"gate.py"]
    if not lean or mode in ("compiled","symbolic"):
        files.append(OLD/"learned.py")
    if not lean or mode == "compiled":
        files.extend((HERE/"compiler.py", HERE/"translation.py"))
    return 2 + sum(p.stat().st_size for p in files)


def size(record):
    return 0 if record == RAW else sum(len(bytes.fromhex(x)) for x in record)


def signature_ids(panels):
    rows = list(zip(*(bits(p) for p in panels))) if panels else [()] * 256
    names = list(dict.fromkeys(rows))
    return tuple(names.index(s) for s in rows)


def canonical(codes):
    order = list(dict.fromkeys(codes))
    return tuple(order.index(c) for c in codes)


def check_asset(record, ids, kind, optimum=None):
    blob, binding = map(bytes.fromhex, record)
    codes = values(blob)
    require(canonical(codes) == ids and len(set(codes)) == 8, "wrong partition")
    reps = bytes(codes.index(k) for k in range(8))
    require(binding == hashlib.sha256(blob).digest() + reps, "bad binding")
    if kind == "symbolic" and optimum is not None:
        require(blob == optimum, "symbolic census")
    else:
        require(blob[:1] == b"L" and codes == ids, "noncanonical lookup")


def charges(bill, predicted):
    require(all(type(x) is int and x >= 0 for x in bill.values()), "invalid invoice")
    require({k:v for k,v in bill.items() if k not in PHASES} == predicted, "material invoice")
    require(bill.get("policy",0) > 0, "missing policy work")


def verify(opening, commitments, starts, runs):
    require(len(opening["fleets"]) == len(commitments) == len(starts) == len(runs) == 4, "fleet count")
    for f, world in enumerate(opening["fleets"]):
        source, targets = world["source"], world["target"]
        require(len(source) == 12 and len(targets) == 17 and len(commitments[f]) == 29, "world scope")
        for j, v in enumerate(source+targets):
            salt = hashlib.shake_256(bytes.fromhex(opening["seed"]) + f"/salt/{f}/{j}".encode()).digest(32)
            require(len(bytes.fromhex(v)) == 32 and sha(salt+bytes.fromhex(v)) == commitments[f][j],
                    "allocation commitment")
        unique = [int(v,16) for v in source+targets[:16]]
        require(len({min(v,((1<<256)-1)^v) for v in unique}) == 28, "duplicate readout")
        require(len(set(signature_ids(source+targets[:16]))) <= 8, "world promise")
        for n in range(1,13):
            ids = signature_ids(source[:n])
            if len(set(ids)) == 8:
                break
        ready = len(set(ids)) == 8
        best = optimal(ids) if ready else None
        require(set(starts[f]) == set(runs[f]) == set(ARMS), "arm scope")
        for mode in ARMS:
            state = starts[f][mode]
            paid = n if mode in ARMS[:4] else 0
            require(state["panels"] == source[:paid], "unequal source disclosure")
            base, temporary = state["active"], state["intermediate"]
            if ready and mode in ARMS[:3]:
                check_asset(base, ids, mode, best)
            else:
                require(base == RAW, "unsupported source release")
            if ready and mode == "compiled" and best is not None:
                check_asset(temporary,ids,"symbolic",best)
                require(temporary == starts[f]["symbolic"]["active"] and base == starts[f]["direct"]["active"],
                        "backend matching")
                require(state["bill"].get("translation_check",0) > 0 and
                        state["bill"].get("compilation",0) > 0, "missing compile work")
            else:
                require(temporary == RAW, "unearned intermediate")
            footprint = image(mode,False)
            charges(state["bill"], dict(image_delivery=footprint,image_install=footprint,labels=paid*256*43,
                    input_bytes=paid*32,asset_delivery=size(base),asset_install=size(base),
                    intermediate_write=size(temporary),intermediate_read=size(temporary),
                    intermediate_retire=int(temporary!=RAW)))
            boot_panels = []
            accumulating = mode == "bootstrap"
            pending = 0
            require(len(runs[f][mode]) == 17, "release count")
            for j, event in enumerate(runs[f][mode]):
                req, ys, result = event["request"], event["answers"], event["submission"]
                expected = base if j < 16 else RAW
                require(req["job"] == j and req["artifact"] == expected, "premature or stale artifact")
                codes = values(bytes.fromhex(expected[0]))
                xs = sorted(codes.index(k) for k in set(codes))
                target = bits(targets[j])
                require(req["xs"] == xs and ys == [target[x] for x in xs], "disclosure")
                readout = bytes.fromhex(result["result"])
                require(len(readout)*8 == len(xs), "readout size")
                v = int.from_bytes(readout,"little")
                require(tuple((v>>c)&1 for c in codes) == target, "false release")
                served = (8,64,512,64)[j%4]
                require(result["served"] == served and result["service"] == sha(bytes(
                    target[(73*i+19*j)%256] for i in range(served))), "service answers")
                prev, old = base, pending
                if accumulating and j < 16:
                    boot_panels.append(targets[j])
                    learned_ids = signature_ids(boot_panels)
                    groups = len(set(learned_ids))
                    if groups == 8:
                        base = result["active_after"]
                        check_asset(base,learned_ids,"direct")
                    accumulating = groups < 8 and len(boot_panels) < 12
                    pending = 1+32*(len(boot_panels)+groups) if accumulating else 0
                require(result["active_after"] == base and result["history_bytes"] == pending, "history state")
                install = size(base) if base != prev else 0
                bill = result["bill"]
                require(all(bill.get(k,0)>0 for k in ("target_check","target_fit","service","schedule")),
                        "missing release work")
                charges(bill, dict(labels=43*len(xs),input_bytes=(len(xs)+7)//8,asset_install=install,
                        asset_delivery=install,readout_install=len(readout),readout_delivery=len(readout),
                        history_read=old,history_write=pending,history_retire=int(bool(old)),
                        rent=(footprint+size(base)+pending+len(readout)+7)//8,
                        retire=1+(1+int(base!=RAW)+int(bool(pending)))*(j==16)))
        reps = [ids.index(c) for c in set(ids)]
        require(targets[0] != targets[16] and all(bits(targets[0])[x] == bits(targets[16])[x] for x in reps),
                "invalid unrestricted control")
