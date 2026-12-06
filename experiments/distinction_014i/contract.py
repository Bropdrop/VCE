"""Published deployment contract and canonical wire format."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
H = HERE.with_name("distinction_014h")
G = HERE.with_name("distinction_014g")
TIERS = ("plain", "shallow", "deep")
NAMES = dict(plain="direct", shallow="native_direct", deep="native_deep")
LEASES = (("A",1), ("B",6), ("A",1), ("A",3), ("B",1), ("A",8))
ARMS = (*TIERS, "frozen", "update")
PRIOR = {"A": (3,4,11), "B": (3,4,4,11)}


def wire(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":"))+"\n").encode()


def digest(b):
    return sha256(b).hexdigest()


def spec(v):
    return digest(wire(["014I-v1", PRIOR[v], "014H-prices-ties-shapes-and-one-host-publication"]))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())
