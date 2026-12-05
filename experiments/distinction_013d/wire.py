"""Shared serialization and finite interface."""
from hashlib import sha256
from pathlib import Path
import json
from vce.contract import encode, key, require
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EVID=HERE/"evidence"
ARMS=("learn_keep","learn_rebuild_locked","direct_locked","direct_seed","direct_demand",
      "direct_roomy","learn_demand","direct_rebuild","hand","never")
PHASES=("AABABAAB","CDEBCEDA","ABADABCA")
HORIZONS=(128,1,64,16,256,4,64,128)
ABI=b"013D/byte-v1/MSB/state-major/"


def digest(blob):
    return sha256(blob).hexdigest()


def read(folder,name):
    return json.loads((folder/(name+".json")).read_bytes())


def save(folder,name,value):
    (folder/(name+".json")).write_bytes(encode(value))
