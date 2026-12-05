"""Build a certified acquisition guard or run it on public purchase decisions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from .acquisition import Advisor


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    build=commands.add_parser("build",help="synthesize and certify a VDR1 executable")
    build.add_argument("--output",required=True,type=Path)
    for command in ("decide","serve"):
        sub=commands.add_parser(command)
        sub.add_argument("--mode",choices=("guard","inline","hand"),default="guard")
        sub.add_argument("--horizon",type=int,required=True)
        sub.add_argument("--price",type=int,required=True)
        sub.add_argument("--budget",type=int,default=3)
        sub.add_argument("--guard",type=Path,default=Path(__file__).with_name("acquisition.vdr"))
        if command=="decide":
            sub.add_argument("--completed",type=int,default=0)
            sub.add_argument("--retained",type=int,default=0)
            sub.add_argument("--groups",type=int,nargs="+",default=[256])
    args=parser.parse_args()
    try:
        if args.command=="build":
            from experiments.distinction_014d.build import build as compile_guard
            from .guard_vm import Guard
            code,proof=compile_guard()
            Guard(code)
            with NamedTemporaryFile(dir=args.output.parent,delete=False) as tmp:
                tmp.write(code)
                path=Path(tmp.name)
            try:
                path.replace(args.output)
            finally:
                path.unlink(missing_ok=True)
            print(json.dumps(proof,sort_keys=True))
            return
        code=args.guard.read_bytes() if args.mode in ("guard","inline") else None
        advisor=Advisor(args.mode,args.horizon,args.price,args.budget,code)
        requests=([dict(completed=args.completed,retained=args.retained,groups=args.groups)]
                  if args.command=="decide" else (json.loads(line) for line in sys.stdin))
        for r in requests:
            action,reason,quote=advisor.decide(r["completed"],r["retained"],r["groups"])
            print(json.dumps(dict(action=action,reason=reason,call_quote=quote,deep_calls=advisor.calls,
                planner_loaded="experiments.distinction_014c.planning" in sys.modules,
                program=sha256(code).hexdigest() if code else None)),flush=True)
    except (KeyError,TypeError,OSError,ValueError) as error:
        parser.exit(2,f"{error}\n")


if __name__=="__main__":
    main()
