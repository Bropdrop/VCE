"""Disposable fixture services. Each resource process handles one request, then exits."""
import json
import os
from pathlib import Path
import sys

from alibi import Signer
from wolfalibi.wolfprint_reconciliation import ReconciliationGate
from wolfalibi.wolfprint_resolution import ResolutionWitness, sign4
from wolfalibi.wolfprint_gate import hashed


def emit(value):
    print(json.dumps(value, separators=(",",":")), flush=True)


def witness(root):
    path = root/"seed"
    if not path.exists():
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),"wb") as f:
            f.write(os.urandom(32))
            f.flush()
            os.fsync(f.fileno())
    key = Signer(path.read_bytes())
    emit(key.pub.hex())
    setup = json.loads(input())
    node = ResolutionWitness(root/"cuts",setup["policy"],key,enroll=setup.get("genesis"))
    emit("ready")
    for line in sys.stdin:
        msg = json.loads(line)
        try:
            result = node.audit() if msg == "audit" else node.exchange(msg)
            emit({"reply":result})
        except ValueError as exc:
            emit({"refusal":str(exc)})


def resource(root):
    setup = json.loads(input())
    key = Signer(bytes.fromhex(setup["seed"]))
    def exchange(route, msg):
        emit({"rpc":msg, "route":route})
        wire = json.loads(input())
        if "reply" not in wire:
            raise EOFError("incomplete exchange")
        return wire["reply"]
    gate = ReconciliationGate(root,setup["policy"],key,exchange)
    kind, route, value = setup["action"]
    if kind in ("publish","administer","receipt"):
        result = getattr(gate,kind)(route,value)
    elif kind in ("recover","reconcile"):
        result = getattr(gate,kind)(route)
    else:
        raise ValueError("unknown fixture operation")
    emit({"diagnostic":sign4(key,"diagnostic",dict(policy=gate.policy_id,action=hashed(setup["action"]),
                                                    result=result))})


if __name__=="__main__":
    {"resource":resource,"witness":witness}[sys.argv[1]](Path(sys.argv[2]))
