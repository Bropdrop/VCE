"""Bounded JSON wire format shared by learner and checker."""
from hashlib import sha256
import json
from pathlib import Path

FORMAT = "vce.xor-library/1"
MAX_BYTES = 262144
MAX_FUEL = 50000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def key(value):
    return sha256(encode(value)).hexdigest()


def load(path):
    with Path(path).open("rb") as stream:
        blob = stream.read(MAX_BYTES+1)
    require(len(blob) <= MAX_BYTES, "input exceeds size limit")
    def unique(items):
        result = dict(items)
        require(len(result)==len(items), "duplicate JSON key")
        return result
    try:
        return json.loads(blob, object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds limit") from exc


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def panel_spec(panel):
    require(type(panel) is dict and set(panel)=={"width","bits","observations"}, "invalid panel fields")
    width, bits = panel["width"], panel["bits"]
    require(integer(width,1,4) and integer(bits,1,3), "invalid panel dimensions")
    rows = panel["observations"]
    require(type(rows) is list and len(rows)<=1<<width, "invalid observation count")
    values = {}
    for row in rows:
        require(type(row) is list and len(row)==2, "invalid observation")
        x,y = row
        require(integer(x,0,(1<<width)-1) and integer(y,0,(1<<bits)-1), "out-of-domain observation")
        require(x not in values, "duplicate observation")
        values[x] = y
    return width, bits, values


def limits(mode, terms, fuel):
    require(mode in ("base","carry","sham"), "unsupported library")
    require(integer(terms,1,6) and integer(fuel,0,MAX_FUEL), "invalid search budget")
