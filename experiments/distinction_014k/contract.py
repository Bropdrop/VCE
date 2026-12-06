"""Published service domains, canonical wire format and evidence paths."""
from pathlib import Path
from experiments.distinction_014i.contract import check, digest, read, spec, wire

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
E = HERE/"evidence"
I = HERE.with_name("distinction_014i")
J = HERE.with_name("distinction_014j")
H = HERE.with_name("distinction_014h")
NATIVE = H/"evidence/native_deep.pyz"
ARMS = ("withhold", "correct", "retire", "direct")
CODES = dict(zip(ARMS, ("hold","amnd","lift","make"), strict=True))
LEASES = (("A",(8,)), ("A",(8,16)), ("A",(2,8,16)), ("B",(2,8,16)), ("B",(8,16)))


def save(path, data):
    path.write_bytes(wire(data))


def tier(arm, horizons):
    return "014K-" + CODES[arm] + "-" + ".".join(map(str,horizons))
