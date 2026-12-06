"""Canonical JSON for the bounded WolfPrint lab profile."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
K = HERE.with_name("distinction_014k")/"evidence"
PIN = "5b0319e141dfc83b32a232399578096165b302af"
ZERO = "0"*64
ACTION = "publish.forecast"
CASE = "synthetic-h8-price75"


def wire(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def hash_of(obj):
    return sha256(wire(obj)).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path,obj):
    path.write_bytes(wire(obj)+b"\n")


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def signed(key,purpose,body):
    return key.sign(("wolfprint-001/"+purpose).encode(),wire(body)).hex()
