"""Run a public initial-checkpoint sequence in the actual image; no study imports."""
import argparse
import json
import os
from shutil import copyfile
from tempfile import TemporaryDirectory
from pathlib import Path
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image",type=Path)
    parser.add_argument("prices",nargs="+",type=int)
    parser.add_argument("--horizon",type=int,default=16)
    parser.add_argument("--remove-backing-after-first",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    archive=args.image.resolve()
    if args.remove_backing_after_first:
        with TemporaryDirectory() as tmp:
            local=Path(tmp)/archive.name
            copyfile(archive,local)
            copyfile(archive.parent/"worker.py",local.parent/"worker.py")
            run(local,args)
    else:
        run(archive,args)


def run(archive,args):
    sys.path.insert(0,str(archive))
    from controller import controller
    import router
    launches=0
    def audit(event,details):
        nonlocal launches
        if event=="subprocess.Popen":
            launches+=1
    sys.addaudithook(audit)
    for i,p in enumerate(args.prices):
        start=launches
        state={}
        def watch(frame,event,arg):
            if frame.f_code is not router.dispatch.__code__:
                return None
            if event=="return":
                state["reason"]=frame.f_locals["reason"]
            return watch
        sys.settrace(watch)
        try:
            a=controller(args.horizon,p).decide(0)["action"]
        finally:
            sys.settrace(None)
        try:
            os.waitid(os.P_ALL,0,os.WEXITED|os.WNOHANG|os.WNOWAIT)
            reaped=False
        except ChildProcessError:
            reaped=True
        print(json.dumps(dict(action=a,price=p,launches=launches-start,reaped=reaped,
                              rules=router.rules.hex(),parent_has_planner="paid" in sys.modules or
                              "experiments.distinction_014c.planning" in sys.modules,**state)))
        if i==0 and args.remove_backing_after_first:
            (archive.parent/"worker.py").unlink()


if __name__=="__main__":
    main()
