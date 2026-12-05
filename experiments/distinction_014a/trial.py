"""Offline instrument. Preparation and fitting run from distinct, label-limited inputs."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from . import deployment, direct, gate, learned, machine  # Preload both compiler images before metering.

HERE = Path(__file__).resolve().parent
MODULES = ("deployment", "machine", "gate", "learned", "direct")
METERED = {str(HERE / (m + ".py")) for m in MODULES}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def measured(bill, phase, fn, *args):
    ticks = 0

    def trace(frame, event, arg):
        nonlocal ticks
        if frame.f_code.co_filename not in METERED:
            return None
        if event == "line":
            ticks += 1
        return trace

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        return fn(*args)
    finally:
        sys.settrace(previous)
        bill[phase] += ticks


def image_size(arm):
    names = list(MODULES[:3])
    if arm in ("learned", "direct"):
        names.append(arm)
    return sum((HERE / (n + ".py")).stat().st_size for n in names)


def prepare_arm(arm, reader):
    cold = Counter()
    panels, ids = measured(cold, "source_processing", deployment.history, arm, reader)
    shape, proof = machine.RAW, b""
    retained = ids is not None and arm != "rebuild"
    if retained:
        shape = measured(cold, "construction", deployment.construct, arm, ids, panels)
        proof = measured(cold, "source_certificate", gate.source, shape, panels)
    cold["source_labels"] = 43 * 256 * len(panels)
    cold["source_panel_ingress"] = 32 * len(panels)
    image = image_size(arm)
    cold["image_delivery"] = image
    cold["image_install"] = image
    asset = len(shape) + len(proof) if retained else 0
    archive = 32 * len(panels) if arm == "rebuild" else 0
    cold["asset_install"] = asset + archive
    cold["asset_delivery"] = asset
    plans = []
    for job in range(17):
        bill = Counter()
        blob, binding = (shape, proof) if job < 16 else (machine.RAW, b"")
        transient = 0
        if arm == "rebuild" and ids is not None and job < 16:
            bill["history_read"] = archive
            blob = measured(bill, "construction", deployment.construct, arm, ids, panels)
            binding = measured(bill, "source_certificate", gate.source, blob, panels)
            transient = len(blob) + len(binding)
            bill["asset_install"] = bill["asset_delivery"] = transient
        xs = measured(bill, "schedule", deployment.plan, blob, binding)
        plans.append(dict(blob=blob.hex(), proof=binding.hex(), xs=xs, bill=dict(bill),
                          transient=transient))
    return dict(panels=len(panels), available=ids is not None, cold=dict(cold),
                resident=image + archive + asset, plans=plans)


def prepare(sources):
    all_fleets = []
    for source in sources:
        # Trusted supplier. A callback returns only the requested complete panel.
        def read(i):
            return bytes.fromhex(source[i])
        all_fleets.append({arm: prepare_arm(arm, read) for arm in deployment.ARMS})
    return all_fleets


def release(plans, receipts):
    fleets = []
    for fleet, evidence in zip(plans, receipts, strict=True):
        records = {}
        for arm in deployment.ARMS:
            state = fleet[arm]
            total = sum(state["cold"].values())
            jobs = []
            for j, (plan, ys) in enumerate(zip(state["plans"], evidence[arm], strict=True)):
                bill = Counter(plan["bill"])
                blob, binding = bytes.fromhex(plan["blob"]), bytes.fromhex(plan["proof"])
                xs = plan["xs"]
                readout = measured(bill, "fit", machine.fit, blob, xs, ys)
                measured(bill, "target_certificate", gate.release, blob, binding, readout, xs, ys, j < 16)
                service = measured(bill, "execution", machine.service, blob, readout, j)
                bill["new_labels"] = 43 * len(ys)
                bill["readout_delivery"] = bill["readout_install"] = len(readout)
                live = state["resident"] + plan["transient"] + len(readout)
                bill["storage_rent"] = (live + 7) // 8
                # One unlink per retiring object. Source image and resident archive close at fleet end.
                bill["retirement"] = 1 + int(bool(plan["transient"])) + (1 + int(
                    state["resident"] > image_size(arm))) * (j == 16)
                total += sum(bill.values())
                jobs.append(dict(readout=readout.hex(), receipt=digest(bytes(ys)),
                                 service=digest(service), served=len(service), bill=dict(bill), cumulative=total))
            records[arm] = jobs
        fleets.append(records)
    return fleets
