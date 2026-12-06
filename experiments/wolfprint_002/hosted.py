"""Verify a handed-off archive using the trust values delivered by job dependencies."""
import json
import os
from pathlib import Path
import sys
import tempfile
import shutil

from . import verify
from .reproduce import controls


def examine(folder, pins):
    src, wit, dest = [folder / item for item in ("source", "witness", "destination")]
    args = (pins["run"], pins["origin"], pins["pin"], pins["witness_key"])
    result = verify.all_stages(src, wit, dest, *args)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "trial"
        shutil.copytree(folder, copy)
        result["rejected_controls"] = controls(*(copy / n for n in ("source", "witness", "destination")), *args)
    return result


def main():
    folder = Path(sys.argv[1])
    if len(sys.argv) == 3 and sys.argv[2] == "--archive":
        record = verify.load(folder / "verified.json")
        verify.require(examine(folder, record["pins"]) == record["results"], "archived results")
    else:
        run = "/".join(os.environ[k] for k in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID",
                                               "GITHUB_RUN_ATTEMPT", "GITHUB_SHA"))
        pins = {k: os.environ[k.upper()] for k in ("origin", "pin", "witness_key")}
        pins["run"] = run
        record = {"pins": pins, "results": examine(folder, pins)}
        (folder / "verified.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    print(json.dumps(record["results"], sort_keys=True))


if __name__ == "__main__":
    main()
