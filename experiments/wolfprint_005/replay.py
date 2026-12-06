"""Fresh two-process rehearsal, independent check and negative evidence controls."""
import argparse
import base64
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .verify import verify
from .wire import key_at, read, save, signed


def local(root):
    mail=root/"mail"
    run="local-"+secrets.token_hex(16)
    pins={"run":run}
    base=[sys.executable,"-m","experiments.wolfprint_005.campaign"]
    roles=("witness","destination")
    args={role:["--role",role,"--run",run,"--private",str(root/role),"--mail",str(mail)] for role in roles}
    for role in roles:
        pins[role]=subprocess.check_output([*base,"enroll",*args[role]],text=True).strip()
    children=[]
    try:
        for role,peer in zip(roles,reversed(roles)):
            children.append(subprocess.Popen([*base,"run",*args[role],"--peer-key",pins[peer]]))
        for proc in children:
            if proc.wait(timeout=90):
                raise RuntimeError("participant failed")
    finally:
        for proc in children:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    return mail,pins


def controls(mail,pins,root):
    labels=[]
    def reject(name,trust=pins):
        try:
            verify(mail,trust)
        except (ValueError,InvalidSignature):
            labels.append(name)
        else:
            raise RuntimeError("accepted "+name)
    wrong=Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()
    reject("substituted witness root",dict(pins,witness=wrong))
    path=mail/"destination-audit.json"
    original=path.read_bytes()
    for name in ("unverified effect total","omitted old history","self-asserted independent custody"):
        body=json.loads(original)["data"]
        if name=="unverified effect total":
            file=root/"changed-public-export"
            file.write_bytes(base64.b64decode(body["database"]))
            db=sqlite3.connect(file)
            with db:
                db.execute("UPDATE inventory SET balance=5")
            db.close()
            body["database"]=base64.b64encode(file.read_bytes()).decode()
        elif name=="omitted old history":
            del body["messages"]["d2"]
        else:
            body["independent_operator_custody"]="PASS"
        # Deliberately dishonest signed export, using ONLY the disposable local fixture key.
        save(path,signed(key_at(root/"destination"),"audit",body))
        reject(name)
    path.write_bytes(original)
    return labels


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,help="also check an independently pinned hosted rehearsal")
    p.add_argument("--pins",type=Path)
    a=p.parse_args()
    if a.archive:
        if not a.pins:
            p.error("--archive requires --pins")
        print("Hosted archive", json.dumps(verify(a.archive,read(a.pins),distinct=True),sort_keys=True))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        mail,pins=local(root)
        print("Fresh local run",json.dumps(verify(mail,pins),sort_keys=True))
        print("Rejected",json.dumps(controls(mail,pins,root)))


if __name__=="__main__":
    main()
