"""Run a sequence of public initial-checkpoint offers on the actual packaged library."""
import argparse
import json
import os
from pathlib import Path
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon",type=int,choices=(2,8,16),default=16)
    parser.add_argument("--prices",nargs="+",type=int,help="one integer price per fleet, in order")
    args=parser.parse_args()
    prices=args.prices or [80,80,80,81]+[80,81,82,83]*9
    if len(prices)>4096 or any(not 16<=p<=112 for p in prices):
        parser.error("supply at most 4096 prices in [16,112]")
    from hashlib import sha256
    folder=Path(__file__).resolve().parent/"evidence"
    image=folder/"carry.pyz"
    expected=json.loads((folder/"images.json").read_bytes())["carry"]["sha256"]
    if sha256(image.read_bytes()).hexdigest()!=expected:
        raise ValueError("changed approved image")
    sys.path.insert(0,str(image))
    from controller import controller
    from selected import library
    for i,p in enumerate(prices):
        library.begin(len(prices)-i-1)
        result=controller(args.horizon,p).decide(0)
        e=library.events[0]
        _,_,lo,hi,_=bytes.fromhex(e["rule"])
        print(f"{i+1:2}  price {p:3}  {result['action']:7}  {e['kind']:7}  interval [{lo},{hi}]")


if __name__=="__main__":
    if not sys.flags.isolated or not sys.flags.no_site or __package__:
        os.execv(sys.executable,[sys.executable,"-I","-S",str(Path(__file__).resolve()),*sys.argv[1:]])
    main()
