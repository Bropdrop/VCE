"""Canonical offline evidence records."""
import json
from pathlib import Path
from vce.contract import encode, key, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVID = HERE/"evidence"
ARMS = ("adaptive","always","never","volume","uniform","rotated","hand","source_free")
LENGTH = 256


def read(folder, name):
    return json.loads((folder/(name+".json")).read_bytes())


def save(folder, name, data):
    (folder/(name+".json")).write_bytes(encode(data))
