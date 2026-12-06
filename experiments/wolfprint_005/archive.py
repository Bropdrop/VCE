"""Bind an offline signed replay to a specific provider run and its original ZIP bytes."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import tempfile
from zipfile import ZipFile

from .verify import need, verify

HERE=Path(__file__).resolve().parent


def audit():
    record=json.loads((HERE/"provider.json").read_bytes())
    run,jobs,artifact=record["run"],record["jobs"],record["artifact"]
    need(run["path"]==".github/workflows/wolfprint-005.yml" and run["event"]=="push" and
         run["conclusion"]=="success" and set(jobs)=={"destination","witness","audit"},"provider run scope")
    need(all(j["conclusion"]=="success" and j["runner_id"]>0 and "ubuntu-latest" in j["labels"]
             for j in jobs.values()) and len({j["runner_id"] for j in jobs.values()})==3,"runner allocation")
    producers=[jobs[key] for key in ("witness","destination")]
    need(max(j["started_at"] for j in producers)<min(j["completed_at"] for j in producers)
         and max(j["completed_at"] for j in producers)<=jobs["audit"]["started_at"],"overlap and audit order")
    raw=(HERE/"evidence.zip").read_bytes()
    need(artifact["name"]==f"wp005-verified-{run['run_attempt']}" and len(raw)==artifact["size_in_bytes"]
         and "sha256:"+sha256(raw).hexdigest()==artifact["digest"],"provider object digest")
    pins=record["pins"]
    need(pins["run"]==f"{run['id']}-{run['run_attempt']}","provider and run pin")
    with tempfile.TemporaryDirectory() as tmp, ZipFile(BytesIO(raw)) as z:
        path=Path(tmp)
        names=["destination-audit.json","witness-audit.json","pins.json"]
        need(sorted(z.namelist())==sorted(names),"archive files")
        for name in names:
            need(z.getinfo(name).file_size<=1048576,"public export size")
            (path/name).write_bytes(z.read(name))
        need(json.loads((path/"pins.json").read_bytes())==pins,"separately collected enrollment pins")
        return verify(path,pins,distinct=True)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True))
