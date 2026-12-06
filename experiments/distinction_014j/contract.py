"""Public serialization, historical assets and study tariff."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name("distinction_014i")
OBSERVER = HERE.with_name("distinction_014g") / "isolated.py"
IMAGE = HERE.with_name("distinction_014h") / "evidence/native_deep.pyz"
REGISTRY = OLD / "evidence/registry.json"
ARMS = {"gate": "plain", "always": "deep", "channel": "shallow", "learned": "update", "exact": "frozen"}


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def save(path, value):
    path.write_bytes(wire(value))


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def preparation(arm):
    files = [OLD / "authority.py", OLD / "contract.py", HERE / "contract.py",
             HERE / "service.py", HERE / "policies.py", OBSERVER]
    if arm in ("always", "learned", "channel"):
        files.append(HERE / "probe.py")
    if arm == "learned":
        files.append(HERE / "learn.py")
    if arm == "exact":
        files.extend([HERE / "exact.py", OLD / "reference.py"])
    return {"qualified_image": sum(read(REGISTRY)["A-deep"]["bill"].values()),
            "installed_source": 2 * sum(f.stat().st_size for f in files),
            "threshold_qualification": 97 * 258 + 1 if arm == "exact" else 0,
            "installed_choice": 2 if arm == "learned" else 0}
