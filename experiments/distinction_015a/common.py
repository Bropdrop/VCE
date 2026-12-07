"""Canonical public wire format and contract pins."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACT = json.loads((HERE/"contract.json").read_bytes())
CORPORA = tuple(sorted(CONTRACT["archives"]))
ATOMS = tuple(CONTRACT["atoms"])


def pack(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def hashof(obj):
    return sha256(pack(obj)).hexdigest()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pack(obj)+b"\n")


def read(path):
    return json.loads(path.read_bytes())


def need(value, message):
    if not value:
        raise ValueError(message)


def binding(rows):
    return {key:hashof(value) for key,value in sorted(rows.items())}


def validate_expr(expr):
    allowed={"compact",*ATOMS}
    need(isinstance(expr,list) and 1<=len(expr)<=3, "expression size")
    for term in expr:
        need(isinstance(term,list) and len(term)==2 and term[0] in allowed and
             type(term[1]) is int and 1<=term[1]<=8,"ranking grammar")
    need(len({x[0] for x in expr})==len(expr),"repeated channel")


def grammar():
    return [[["compact",1]], *[[["compact",1],[a,8]] for a in ATOMS],
            *[[["compact",1],[a,8],[b,4]] for a in ATOMS for b in ATOMS if a!=b]]
