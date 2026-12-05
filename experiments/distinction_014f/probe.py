"""Exercise the deployed rule compiler and adversarial installer in a clean interpreter."""
import json
from pathlib import Path
import sys


def main():
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    from proof import certify
    from tracefit import episode,specialize
    output = []
    failures = {}
    for h in (2,8,16):
        for j in (0,3,4):
            if j>=h:
                continue
            for p in range(16,113):
                trace=episode(h,p,j)
                rule,choices=specialize(h,p,j,trace)
                certify(rule,p,choices)
                output.append([h,j,p,rule.hex(),trace])
                if "overbroad" not in failures:
                    wide=bytes((h,j,16,112,rule[-1]))
                    try:
                        certify(wide,p,choices)
                    except ValueError as err:
                        failures["overbroad"]=str(err)
    bad_cases={"malformed":(b"",p,choices),"wrong_action":(rule[:-1]+bytes([(rule[-1]+1)%3]),p,choices),
               "anchor_outside":(rule,113,choices)}
    for name,args in bad_cases.items():
        try:
            certify(*args)
        except ValueError as err:
            failures[name]=str(err)
    print(json.dumps(dict(cases=output,rejections=failures)))


if __name__=="__main__":
    main()
