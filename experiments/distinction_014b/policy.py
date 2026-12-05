"""One role-free executable library. Callers choose a recipe and pay for its actions."""
from experiments.distinction_014a import gate, machine

MODES = ("symbolic", "compiled", "direct", "paid_raw", "cold_raw", "bootstrap")
BUY = ("symbolic", "compiled", "direct", "paid_raw")
RAW = (b"R", b"")
ALL = (1 << 256) - 1


class History:
    def __init__(self):
        self.panels = []
        self.groups = [ALL]

    def append(self, panel):
        gate.demand(len(panel) == 32, "panel size")
        mask = int.from_bytes(panel, "little")
        self.groups = [part for g in self.groups for part in (g & mask, g & ~mask) if part]
        gate.demand(len(self.groups) <= 8, "violated partition bound")
        self.panels.append(panel)
        return len(self.groups) == 8

    def ids(self):
        result = [0] * 256
        for code, group in enumerate(sorted(self.groups, key=lambda g: g & -g)):
            while group:
                low = group & -group
                result[low.bit_length()-1] = code
                group ^= low
        return result

    def snapshot(self):
        return bytes([len(self.panels)]) + b"".join(self.panels) + b"".join(
            group.to_bytes(32, "little") for group in self.groups)

    @classmethod
    def restore(cls, payload):
        history = cls()
        if payload:
            parts = [payload[i:i+32] for i in range(1, len(payload), 32)]
            count = payload[0]
            history.panels = parts[:count]
            history.groups = [int.from_bytes(p, "little") for p in parts[count:]]
        return history


def make_artifact(mode, history):
    ids = history.ids()
    if mode in ("compiled", "symbolic"):
        from experiments.distinction_014a.learned import construct
        symbolic = construct(ids)
        binding = gate.source(symbolic, history.panels)
        if mode == "compiled" and symbolic[:1] == b"P":
            from .compiler import pack_symbolic
            from .translation import transport
            packed = pack_symbolic(symbolic)
            return (packed, transport(symbolic, binding, packed)), (symbolic, binding)
        return (symbolic, binding), RAW
    packed = machine.pack_quotient(ids)
    return (packed, gate.source(packed, history.panels)), RAW


def prepare(mode, observe):
    gate.demand(mode in MODES, "unknown intervention")
    if mode in BUY:
        history = History()
        for i in range(12):
            if history.append(observe(i)):
                if mode != "paid_raw":
                    return make_artifact(mode, history)
                break
    return RAW, RAW


class Worker:
    def __init__(self, mode, artifact):
        self.mode = mode
        self.active = artifact
        self.pending = b""
        self.learning = mode == "bootstrap"

    def request(self, job):
        artifact = self.active if job < 16 else RAW
        xs = list(range(256)) if artifact == RAW else sorted(artifact[1][32:])
        return artifact, xs

    def complete(self, job, artifact, xs, ys):
        blob, proof = artifact
        readout = machine.fit(blob, xs, ys)
        gate.release(blob, proof, readout, xs, ys, job < 16)
        service = machine.service(blob, readout, job)
        if self.learning and job < 16:
            history = History.restore(self.pending)
            ready = history.append(readout)
            if ready:
                self.active, _ = make_artifact("direct", history)
            self.learning = not ready and len(history.panels) < 12
            self.pending = history.snapshot() if self.learning else b""
        return readout, service
