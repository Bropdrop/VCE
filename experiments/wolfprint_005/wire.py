"""Public wire format and per-role enrollment. Key files never enter the mailbox."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

VERSION = "wolfprint-005/inventory-v1"
AUDIENCE = "fixture/inventory"
CAPACITY = 7


class Invalid(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def signed(key, tag, data):
    return {"data": data, "sig": key.sign(VERSION.encode()+b"\0"+tag.encode()+b"\0"+encode(data)).hex()}


def checked(public, tag, envelope):
    try:
        data = envelope["data"]
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(envelope["sig"]),
            VERSION.encode()+b"\0"+tag.encode()+b"\0"+encode(data))
    except (InvalidSignature, TypeError, ValueError, KeyError) as exc:
        raise Invalid("BAD_SIGNATURE") from exc
    return data


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(encode(value)+b"\n")
    os.replace(f.name, path)


def read(path):
    return json.loads(path.read_bytes())


def receive(path):
    limit = time.monotonic()+190
    while not path.is_file():
        require(time.monotonic()<limit, "mailbox timeout waiting for "+path.name)
        time.sleep(.1)
    return read(path)


def key_at(root):
    return Ed25519PrivateKey.from_private_bytes((root/"key").read_bytes())


def enroll(role, root, run):
    require(role in ("witness","destination") and re.fullmatch("[A-Za-z0-9_.-]{1,80}",run), "enrollment")
    root.mkdir(mode=0o700)
    key = Ed25519PrivateKey.generate()
    with os.fdopen(os.open(root/"key", os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600),"wb") as f:
        f.write(key.private_bytes_raw())
    data = dict(role=role, run=run, public=key.public_key().public_bytes_raw().hex(),
                kernel=digest([run,Path("/proc/sys/kernel/random/boot_id").read_text().strip()]))
    return signed(key,"enroll",data)


def policy(run, witness, destination):
    require(witness != destination and all(re.fullmatch("[0-9a-f]{64}",k) for k in (witness,destination)),
            "distinct pinned keys required")
    return dict(version=VERSION, audience=AUDIENCE, capacity=CAPACITY, run=run,
                witness=witness, destination=destination)
