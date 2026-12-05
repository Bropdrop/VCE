"""Counterfactuals, independent probability census and adversarial rejections."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from io import BytesIO
from itertools import permutations
from .stages import session
from .verify import audit_session,require


def controls(worlds,runs):
    results={}
    def reject(name,why,fn):
        try:
            fn()
        except ValueError as exc:
            if str(exc)!=why:
                raise
            results[name]=why
        else:
            raise AssertionError("control unexpectedly accepted "+name)

    # Count every source labeling, without analytic survival probabilities.
    needed=Counter()
    for perm in permutations(range(8)):
        for k in (1,2,3):
            mask=(1<<k)-1
            if all((perm[a]&mask)!=(perm[b]&mask) for a,b in ((0,4),(1,5))):
                needed[k]+=1
                break
    mean=Fraction(sum(k*v for k,v in needed.items()),sum(needed.values()))
    require(mean==Fraction(67,35),"expected source work")
    results["source_permutation_census"]=dict(n=sum(needed.values()),panels={str(k):v for k,v in sorted(needed.items())},
                                               mean=str(mean))
    # Select the first predeclared long/expensive delayed cell without consulting costs.
    i=next(i for i,w in enumerate(worlds) if (w["price"],w["horizon"],w["time"])==(90,16,11))
    w=worlds[i]
    factual=runs[i]["planner"]
    alternate=deepcopy(w)
    alternate["target"][3],alternate["target"][10]=alternate["target"][10],alternate["target"][3]
    counter=session("planner",alternate,BytesIO())
    require(counter[:3]==factual[:3] and counter[3]["events"][0]["request"]==
            factual[3]["events"][0]["request"],"future disclosure")
    require(counter[3]["events"][0]["answer"]!=factual[3]["events"][0]["answer"],"unchanged intervention")
    require(counter[4]["events"][0]["request"]["kind"]=="target" and len(counter[4]["events"][0]["answer"])==8 and
            factual[4]["events"][0]["request"]["kind"]=="source","unresponsive policy")
    audit_session(alternate,"planner",counter)
    results["reactive_fork"]=dict(fleet=i,identical_completed_prefix=3,identical_fourth_request=True,
                                    factual_fifth="buy",counterfactual_fifth="certified eight-label release")
    require(session("planner",w,BytesIO())==factual,"renamed investigator changed protocol")
    results["role_replay"]="same policy, same inputs, identical full transcript and bill"

    outside=deepcopy(w)
    outside["target"][:3]=["00"*32]*3
    alt=session("planner",outside,BytesIO())
    audit_session(outside,"planner",alt)
    response=alt[3]["events"][0]["request"]
    require(response["decision"]["status"]=="outside_forecast" and response["decision"]["action"]=="wait" and
            len(response["xs"])==256,"false confidence")
    results["outside_timing_model"]="forecast withheld after three constant targets; exact raw release"
    bad=deepcopy(factual)
    bad[0]["events"][0]["request"]["decision"]["times"]=[w["time"]]
    reject("privileged_forecast","decision or coverage",lambda:audit_session(w,"planner",bad))
    bad=deepcopy(factual)
    bad[4]["events"][0]["answer"]="00"*32
    reject("unearned_source_information","source disclosure",lambda:audit_session(w,"planner",bad))
    bad=deepcopy(factual)
    bad[0]["release"]["bill"]["image_install"]=0
    reject("free_controller","material invoice",lambda:audit_session(w,"planner",bad))
    bad=deepcopy(factual)
    bad[0]["release"]["bill"]["forecast"]=0
    reject("unpriced_decision","missing forecast charge",lambda:audit_session(w,"planner",bad))
    bad=deepcopy(factual)
    bad[-1]["events"][-1]["request"]["xs"]=list(range(8))
    reject("unrestricted_shortcut","decision or coverage",lambda:audit_session(w,"planner",bad))
    bad=deepcopy(factual)
    readout=bytearray.fromhex(bad[0]["release"]["readout"])
    readout[0]^=1
    bad[0]["release"]["readout"]=readout.hex()
    reject("false_release","false release",lambda:audit_session(w,"planner",bad))
    return results
