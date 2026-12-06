"""Local fresh-key experiment plus evidence controls, using a temporary directory."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
from cryptography.exceptions import InvalidSignature

from . import trial, verify
from .wire import read, save


def controls(src, wit, dest, run, origin, pin, key):
    @contextmanager
    def edited(path, modify):
        original = path.read_bytes()
        try:
            obj = read(path)
            modify(obj)
            save(path, obj)
            yield
        finally:
            path.write_bytes(original)
    def evidence_check():
        verify.all_stages(src, wit, dest, run, origin, pin, key)
    def rejection(label, probe):
        try:
            probe()
        except (ValueError, InvalidSignature):
            return label
        raise RuntimeError("accepted evidence mutation " + label)
    def change_pid(obj):
        peer = obj["decisions"][0]["data"]["attestation"]["data"]
        peer["pid"] = obj["trust"]["enrolled_pid"]
    cases = [(src / "stage.json", "sibling relabel", change_pid),
             (wit / "witness.json", "signed older cut substituted",
              lambda obj: obj.update(checkpoint=obj["earlier"])),
             (dest / "stage.json", "invented effect",
              lambda obj: obj["decisions"][2]["data"].update(reason="allowed")),
             (dest / "recovery.json", "omitted rollback test",
              lambda obj: obj["attempts"].pop(0))]
    rejected = []
    for path, label, mutate in cases:
        with edited(path, mutate):
            rejected.append(rejection(label, evidence_check))
    return rejected


def main():
    # A local reproduction always has the single-kernel contract, including inside CI.
    os.environ.pop("GITHUB_ACTIONS", None)
    os.environ.pop("GITHUB_OUTPUT", None)
    with tempfile.TemporaryDirectory() as tmp:
        src, wit, dest = (Path(tmp) / name for name in ("source", "witness", "destination"))
        trial.run_source(src)
        origin = verify.hashobj(read(src / "stage.json")["trust"])
        trial.run_witness(wit, src, origin)
        w = read(wit / "witness.json")
        pin, key = verify.hashobj(w["checkpoint"]), w["key"]
        trial.run_destination(dest, src, wit, origin, pin, key)
        rejected = controls(src, wit, dest, "local-reproduction", origin, pin, key)
        print(json.dumps({"evidence_controls_rejected": rejected}))


if __name__ == "__main__":
    main()
