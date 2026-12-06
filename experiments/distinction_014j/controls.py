"""Try corrupted records and real denied gate publications on the harmless test sink."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from experiments.distinction_014i.authority import Gate
from .contract import IMAGE, REGISTRY, read, require, save
from .verify import audit, check_row


def controls(evidence):
    outcomes = {}
    def reject(label, operation, reason, error=ValueError):
        try:
            operation()
        except error as caught:
            require(reason in str(caught), f"unexpected control verdict {label}: {caught}")
            outcomes[label] = {"verdict":"rejected", "reason":str(caught) or type(caught).__name__}
        else:
            raise ValueError(f"control accepted: {label}")

    rows = read(evidence/"reserved.json")
    signed = read(evidence/"signatures.json")["reserved"]
    def changed(name, arm, match, update, reason):
        i = next(i for i,r in enumerate(rows[arm]) if match(r))
        r = deepcopy(rows[arm][i])
        ticket = [r[k] for k in ("block","channel","price","mode")]
        update(r)
        reject(name, lambda: check_row(r,signed[arm][i],ticket,arm,{}), reason)
    changed("invented_alarm","always",lambda r:r["mode"]=="nominal",
            lambda r:r.update(alarm=True), "publication, signal")
    changed("erased_wrong_publication","gate",lambda r:r["sink"] and r["sink"]!=r["intended"],
            lambda r:r.update(sink=r["intended"]), "publication, signal")
    changed("unpaid_probe","always",lambda r:r["probe"] is not None,
            lambda r:r["bill"].update(probe=0), "service bill")
    changed("invented_publication","gate",lambda r:r["status"]=="publication-denied",
            lambda r:r.update(sink=r["action"]), "publication, signal")

    sig = signed["gate"][0]
    blob = IMAGE.read_bytes()
    cert = read(REGISTRY)["A-deep"]["certificate"]
    gate = Gate(bytes.fromhex(sig["root"]),"plain")
    gate.advance(0)
    p = sig["permit"]
    forged = deepcopy(p)
    forged[0]["end"] += 1
    reject("changed_grant",lambda:gate.install(forged,blob,cert),"signature")
    gate.install(p,blob,cert)
    ticket = gate.dispatch(p,blob,cert)
    gate.advance(1)
    sink = BytesIO()
    reject("green_signal_stale_grant",lambda:gate.publish(ticket,p,blob,cert,b"H",sink),"stale model generation")
    require(sink.getvalue()==b"", "denied sink write")
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for name in ("calibration","signatures","commitments","openings","policy","report","reserved"):
            shutil.copyfile(evidence/(name+".json"), folder/(name+".json"))
        bits = read(folder/"policy.json")
        bits["buy"]["local"] = not bits["buy"]["local"]
        save(folder/"policy.json",bits)
        reject("edited_choice", lambda:audit(folder),"frozen decision")
        shutil.copyfile(evidence/"policy.json",folder/"policy.json")
        rows["gate"].pop()
        save(folder/"reserved.json", rows)
        reject("missing_reserved_ticket",lambda:audit(folder),"zip()")
    return outcomes
