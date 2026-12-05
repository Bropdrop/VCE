"""Offline command line for learning, independently checking and using VCE meters."""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .checker import check
from .contract import encode, integer, load, require
from .engine import learn
from .profile import decision, install


def solver(device, model, parent):
    from experiments.distinction_012d.market import Services, TARGET_CAP, prepare
    require(type(device) is dict and set(device) == {"rows", "cal", "val"}, "expected rows, cal and val")
    def vectors(value):
        return (type(value) is list and len(value) == 4 and
                all(type(row) is list and len(row) == 6 and all(integer(x, 0, 5) for x in row) for row in value))
    require(all(vectors(device[k]) for k in device), "expected four six-state vectors per field")
    rec = dict(rows=device["rows"])
    for name in ("val", "cal"):
        rec[name] = dict(goals=device[name], draws=[1]*4, repeats=0)
    kernel = install(model, parent)
    with TemporaryDirectory() as tmp:
        service = Services(rec["rows"], Path(tmp))
        root = prepare(rec, service, TARGET_CAP)
        result = decision(service, Path(tmp), root, rec["val"]["goals"], "learned", kernel)
    return dict(rules=result["selected"]["rules"], certificate=result["selected"], stop=result["stop"],
                service_bill=result["bill"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("learn", "check"):
        cmd = commands.add_parser(name)
        cmd.add_argument("panel")
        if name == "check":
            cmd.add_argument("artifact")
        else:
            cmd.add_argument("--mode", choices=("base", "carry", "sham"), default="base")
            cmd.add_argument("--terms", default=4, type=int)
            cmd.add_argument("--fuel", default=50000, type=int)
        cmd.add_argument("--parent")
        cmd.add_argument("--parent-panel")
    cmd = commands.add_parser("optimize")
    cmd.add_argument("device")
    cmd.add_argument("artifact")
    cmd.add_argument("--parent")
    commands.add_parser("replay")
    args = parser.parse_args()
    if args.command == "replay":
        from experiments.distinction_013a.replay import replay
        replay()
        return
    parent = load(args.parent) if args.parent else None
    if args.command == "optimize":
        out = solver(load(args.device), load(args.artifact), parent)
    else:
        panel = load(args.panel)
        source = dict(parent=parent, parent_panel=load(args.parent_panel) if args.parent_panel else None)
        if args.command == "learn":
            out = learn(panel, mode=args.mode, terms=args.terms, fuel=args.fuel, **source)
        else:
            artifact = load(args.artifact)
            values = check(panel, artifact, **source)
            out = dict(valid_record=True, installable=values is not None, status=artifact["status"], values=values)
    sys.stdout.buffer.write(encode(out))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError) as exc:
        sys.exit("VCE refused: " + str(exc))
