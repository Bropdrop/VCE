"""Common deployment meter. Benchmark serialization and custody run outside the meter."""
import sys
from collections import Counter
from pathlib import Path
from experiments.distinction_014a import gate, learned, machine
from . import compiler, policy, translation

HERE = Path(__file__).resolve().parent
MODULES = (policy, machine, gate, learned, compiler, translation)
FILES = {m.__file__ for m in MODULES}
PHASE = {
    policy.History.append: "refinement", policy.History.ids: "class_encoding",
    policy.History.snapshot: "history_encoding", policy.History.restore.__func__: "history_encoding",
    learned.construct: "synthesis", compiler.pack_symbolic: "compilation",
    translation.transport: "translation_check", gate.source: "partition_check",
    machine.fit: "target_fit", gate.release: "target_check", machine.service: "service",
    policy.Worker.request: "schedule",
}
CODES = {fn.__code__: phase for fn, phase in PHASE.items()}


def measured(bill, fn, *args):
    stack = {}

    def trace(frame, event, arg):
        if event == "call":
            if frame.f_code.co_filename not in FILES:
                return None
            stack[frame] = CODES.get(frame.f_code, stack.get(frame.f_back, "policy"))
        elif event == "line":
            bill[stack[frame]] += 1
        elif event == "return":
            stack.pop(frame, None)
        return trace

    old = sys.gettrace()
    sys.settrace(trace)
    try:
        return fn(*args)
    finally:
        sys.settrace(old)


def image_bytes(mode, lean=False):
    modules = list(MODULES)
    if lean and mode != "compiled":
        modules = [policy, machine, gate] + ([learned] if mode == "symbolic" else [])
    return 2 + sum(Path(m.__file__).stat().st_size for m in modules)


def size(artifact):
    return 0 if artifact == policy.RAW else sum(map(len, artifact))


def wire(artifact):
    return [x.hex() for x in artifact]


def unwire(record):
    return tuple(bytes.fromhex(s) for s in record)


def cold(mode, source):
    received = []

    def observe(i):
        if i != len(received):
            raise ValueError("source order")
        value = bytes.fromhex(source[i])
        received.append(value.hex())
        return value

    bill = Counter()
    artifact, temporary = measured(bill, policy.prepare, mode, observe)
    image = image_bytes(mode)
    bill.update(image_delivery=image, image_install=image, labels=43*256*len(received),
                input_bytes=32*len(received), asset_delivery=size(artifact), asset_install=size(artifact),
                intermediate_write=size(temporary), intermediate_read=size(temporary),
                intermediate_retire=int(bool(size(temporary))))
    return dict(panels=received, active=wire(artifact), intermediate=wire(temporary), bill=dict(bill))


def finish_bill(bill, mode, n, job, installed, pending, prev_pending, readout_bytes, active):
    image = image_bytes(mode)
    asset = size(active)
    bill.update(labels=43*n, input_bytes=(n+7)//8, asset_install=installed, asset_delivery=installed,
                readout_install=readout_bytes, readout_delivery=readout_bytes, history_read=prev_pending,
                history_write=pending, history_retire=int(bool(prev_pending)),
                rent=(image + asset + pending + readout_bytes + 7)//8,
                retire=1 + (1 + int(bool(asset)) + int(bool(pending))) * (job == 16))
