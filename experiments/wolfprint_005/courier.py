"""Hosted rehearsal courier. Moves bounded public files in this workflow run only."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile


def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode", choices=("await-local","download"))
    p.add_argument("name",choices=("destination-enrollment","witness-enrollment","d1","w1","d2","w2","d3","w3",
                                  "destination-audit","witness-audit"))
    a=p.parse_args()
    path=Path("handoff")/(a.name+".json")
    repo=os.environ["GITHUB_REPOSITORY"]
    run=os.environ["GITHUB_RUN_ID"]
    artifact=f"wp005-{a.name}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    deadline=time.monotonic()+(480 if "enrollment" in a.name else 160)
    while time.monotonic()<deadline:
        if Path("participant.failed").exists():
            raise SystemExit("participant failed, see its log")
        if a.mode=="await-local":
            if path.is_file():
                return
        else:
            response=subprocess.run(["gh","api",f"repos/{repo}/actions/runs/{run}/artifacts?name={artifact}"],
                                    capture_output=True,timeout=20)
            if response.returncode==0:
                rows=[r for r in json.loads(response.stdout)["artifacts"] if r["name"]==artifact and not r["expired"]]
                if len(rows)>1:
                    raise ValueError("ambiguous artifact")
                if rows:
                    item=rows[0]
                    if not 0<item["size_in_bytes"]<1048576:
                        raise ValueError("artifact size")
                    archive=subprocess.run(["gh","api",f"repos/{repo}/actions/artifacts/{item['id']}/zip"],
                                           capture_output=True,timeout=30)
                    if archive.returncode==0:
                        blob=archive.stdout
                        if "sha256:"+sha256(blob).hexdigest()!=item["digest"]:
                            raise ValueError("artifact digest")
                        with ZipFile(BytesIO(blob)) as z:
                            if z.namelist()!=[path.name] or z.getinfo(path.name).file_size>1048576:
                                raise ValueError("unexpected public document")
                            temp=path.with_suffix(".part")
                            temp.write_bytes(z.read(path.name))
                            os.replace(temp,path)
                        return
        time.sleep(2)
    raise SystemExit("timed out waiting for "+artifact)


if __name__=="__main__":
    main()
