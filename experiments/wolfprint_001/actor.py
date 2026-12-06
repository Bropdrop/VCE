"""A synthetic credential holder. Only its public key and Ed25519 proofs leave the worker."""
import json
import os
from pathlib import Path
import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def main():
    path = Path(sys.argv[1])
    if path.exists():
        key = Ed25519PrivateKey.from_private_bytes(path.read_bytes())
    else:
        key = Ed25519PrivateKey.generate()
        with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
            f.write(key.private_bytes_raw())
    print(key.public_key().public_bytes_raw().hex(),flush=True)
    for line in sys.stdin:
        role,body = json.loads(line)
        if role not in ("holder","successor","parent"):
            raise ValueError("unknown actor role")
        raw = json.dumps(body,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
        print(key.sign(b"wolfprint-001/"+role.encode()+b"\0"+raw).hex(),flush=True)


if __name__=="__main__":
    main()
