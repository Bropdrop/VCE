"""Wire encoding and public-key operations shared by the launcher and resource."""
from hashlib import sha256
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return sha256(encode(value)).hexdigest()


def pub(key):
    return key.public_key().public_bytes_raw().hex()


def sign(key, tag, data):
    return {"data": data, "signature": key.sign(bytes.fromhex(digest([tag, data]))).hex()}


def check(public, tag, envelope):
    data = envelope["data"]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(
        bytes.fromhex(envelope["signature"]), bytes.fromhex(digest([tag, data])))
    return data


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, obj):
    Path(path).write_bytes(encode(obj) + b"\n")


def keygen():
    return Ed25519PrivateKey.generate()
