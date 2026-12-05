"""Post-opening audit over every four-input truth function under the frozen 013B tariff."""
from itertools import permutations
from .verify import invert


def census():
    # A subset of the 16 monomials identifies one Boolean function bijectively.
    fc=[1]*65536
    for p in range(1,65536):
        lowest=p&-p
        m=lowest.bit_length()-1
        rest=p^lowest
        fc[p]=2*max(1,m.bit_count())+(fc[rest] if rest else -1)
    keep=[sum(1<<m for m in range(16) if not m>>i&1) for i in range(4)]
    base=[min(120,fc[p],*(3+fc[p&k]+fc[(p&~k)>>(1<<i)] for i,k in enumerate(keep))) for p in range(65536)]
    results=[]
    for truth in (232,216,150):
        body=invert(truth,3)
        body_price=fc[sum(1<<m for m in body)]
        minimum=1000
        tested=0
        for order in permutations(range(4)):
            # Compute the truth column from the release function, then invert it.
            for gated in (False,True):
                column=0
                for state in range(16):
                    sub=sum((state>>w&1)<<b for b,w in enumerate(order[:3]))
                    column|=((truth>>sub&1)*((state>>order[3]&1) if gated else 1))<<state
                sig=sum(1<<m for m in invert(column,4))
                call=4+body_price+2*gated
                delta=min(call+(1+fc[p^sig] if p!=sig else 0)-v for p,v in enumerate(base))
                minimum=min(minimum,delta)
                tested+=len(base)
        results.append(dict(local_truth=truth,bindings_times_functions=tested,minimum_call_minus_best_base_word_ticks=minimum))
    return dict(functions=len(base),all_wired_candidates=sum(r["bindings_times_functions"] for r in results),
                source_results=results,positive_word_advantages_possible=any(
                    r["minimum_call_minus_best_base_word_ticks"]<0 for r in results))


if __name__=="__main__":
    import json
    print(json.dumps(census(),indent=2))
