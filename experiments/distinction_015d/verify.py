"""Independent finite-state verifier. No imports from the audit or any retrieval engine."""
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction
from math import isclose

from .inputs import ARMS, require


def close(actual, expected):
    require(isclose(float(actual), float(expected), rel_tol=1e-11, abs_tol=1e-12), "numeric certificate mismatch")


def direct(order, labels, discount):
    # The denominator is the best gain attainable over the complete eligible collection.
    ideal = sum(a*b for a,b in zip(discount, sorted((2**v-1 for v in labels.values()), reverse=True)))
    pos = {i for i,v in labels.items() if v}
    dcg = sum(w*(2**labels.get(i,0)-1) for w,i in zip(discount,order))
    return dcg, dcg/ideal, Fraction(len(pos.intersection(order)),len(pos))


def extrema(coeff, labels, docs, disc, work):
    # State=(capped number of grade twos, capped total positives), sufficient for IDCG.
    p = sum(v>0 for v in labels.values())
    known = sum(coeff[d]*(2**g-1) for d,g in labels.items())
    free = [coeff[i] for i in docs if i not in labels]
    k = len(disc)
    state = {(min(k,sum(v==2 for v in labels.values())),min(k,p)): (known, known)}
    active = [w for w in free if w]
    for w in active + [D(0)] * min(k, len(free)-len(active)):
        after = {}
        for (t,h),(lo,hi) in state.items():
            for g in range(3):
                key = min(k,t+(g==2)), min(k,h+(g>0))
                gain = w*(2**g-1)
                a,b = lo+gain, hi+gain
                if key in after:
                    x,y = after[key]
                    a,b = min(a,x),max(b,y)
                after[key] = a,b
                work["verifier_dp_transitions"] += 1
        state = after
    lows, highs = [], []
    for (twos,hits),(a,b) in state.items():
        denominator = sum(3*w for w in disc[:twos])+sum(disc[twos:hits])
        lows.append(a/denominator)
        highs.append(b/denominator)
    return dict(dcg10=(min(a for a,b in state.values()),max(b for a,b in state.values())),
                ndcg10=(min(lows),max(highs)))


def verify(cases, historic, report, priority, work):
    with localcontext() as ctx:
        ctx.prec = 44
        disc = [D(2).ln()/D(i+2).ln() for i in range(10)]
        _verify(cases, historic, report, priority, work, disc)


def _verify(cases, historic, report, priority, work, disc):
    index = {(r["corpus"],r["query"],r["document"]):r for r in priority}
    require(len(index)==len(priority), "duplicate priority entry")
    require(priority == sorted(priority,key=lambda r:(-float(r["macro_dcg_width_removed"]),r["corpus"],r["query"],
                                                       r["document"])), "wrong priority order")
    example = report["joint_example"]
    edits = {(ds,q,d):g for ds,q,d,g in example["exceptions"]}
    require(len(edits)==len(example["exceptions"]), "duplicate exception")
    groups = Counter(ds for ds,*_ in cases)
    sums, paired_example = Counter(), Counter()
    corpora = {ds:Counter() for ds in groups}
    counts = Counter()
    names = ("dcg10","ndcg10","recall100")
    seen_edits = set()
    require({(ds,q) for ds,qs in report["queries"].items() for q in qs} == {(c[0],c[1]) for c in cases},
            "missing query certificate")
    singles = wins = 0
    listed = {(row["corpus"], row["query"], row["document"], row["grade"]): row["deltas"]
              for row in example["qualifying_changes"]}
    require(len(listed) == len(example["qualifying_changes"]), "duplicate qualifying change")
    for ds,q,docs,labels,left,right in cases:
        work["verifier_domain_rows"] += len(docs)
        unit = 1/(len(groups)*groups[ds])
        ranked = [{d:r for r,d in enumerate(order,1)} for order in (left,right)]
        certificate = report["queries"][ds][q]
        coeff, membership, zeros = {}, {}, set()
        cap10 = set(left[:10]+right[:10])
        for d in docs:
            ranks = [rs.get(d,0) for rs in ranked]
            w = [disc[r-1] if 0 < r <= 10 else D(0) for r in ranks]
            coeff[d] = w[0]-w[1]
            membership[d] = int(ranks[0]>0)-int(ranks[1]>0)
            if not coeff[d]:
                zeros.add(d)
            if coeff[d] or membership[d]:
                row = index.pop((ds,q,d))
                require([int(row[k] or 0) for k in ("governed_rank","bm25_rank")] == ranks and
                        (int(row["grade"]) if row["grade"] != "" else None) == labels.get(d) and
                        int(row["recall_hit_delta"]) == membership[d], "incorrect disagreement record")
                close(row["discount_delta"],coeff[d])
                close(row["macro_dcg_width_removed"],float(3*abs(coeff[d]))*unit if d not in labels else 0)
        unknown = set(docs)-labels.keys()
        local = dict(eligible=len(docs),known=len(labels),unknown=len(unknown),union10=len(cap10),
                     unknown_union10=len(unknown & cap10),active_unknown10=len(unknown-zeros),
                     active_known10=len(labels.keys()-zeros),
                     unknown_plus100=sum(membership[d]==1 for d in unknown),
                     unknown_minus100=sum(membership[d]==-1 for d in unknown))
        require(certificate["counts"] == local, "incorrect contrasts or scope")
        counts.update(local)
        def delta(completion):
            a,b = [direct(r,completion,disc) for r in (left,right)]
            return dict(zip(names,(a[i]-b[i] for i in range(3))))
        obs = delta(labels)
        bounds = extrema(coeff,labels,docs,disc,work)
        # For each number j of additional positives, sort signed memberships.
        # Their denominator is fixed; smallest/largest j coefficients attain extremes.
        values = sorted(membership[d] for d in unknown)
        npos = sum(v>0 for v in labels.values())
        low = high = sum(membership[d] for d,v in labels.items() if v)
        minr = maxr = Fraction(low,npos)
        for j,(a,b) in enumerate(zip(values,reversed(values)),1):
            low += a
            high += b
            minr = min(minr,Fraction(low,npos+j))
            maxr = max(maxr,Fraction(high,npos+j))
            work["verifier_recall_histograms"] += 1
        bounds["recall100"] = minr,maxr
        for m in names:
            close(certificate["observed"][m],obs[m])
            vals = certificate["bounds"][m]
            for i in (0,1):
                close(vals[i],bounds[m][i])
            for key,val in (("observed",obs[m]),("lo",bounds[m][0]),("hi",bounds[m][1])):
                corpora[ds][m,key] += float(val)/groups[ds]
                sums[m,key] += unit*float(val)
        require(len(certificate["normalized_witnesses"]) == 2, "missing normalized endpoint")
        for i,wit in enumerate(certificate["normalized_witnesses"]):
            nz = wit["active_grades"]
            require(wit["neutral_grade"] in (0,2) and nz.keys() <= unknown-zeros and
                    all(type(g) is int and g in (1,2) for g in nz.values()), "invalid extremal completion")
            filled = {**labels, **{d:wit["neutral_grade"] for d in unknown & zeros}, **nz}
            close(delta(filled)["ndcg10"], bounds["ndcg10"][i])
        chosen = {d:g for (c,k,d),g in edits.items() if c==ds and k==q}
        require(chosen.keys() <= unknown and all(type(g) is int and g in (1,2) for g in chosen.values()),
                "changed a frozen grade or foreign document")
        seen_edits.update((ds,q,d) for d in chosen)
        for m,v in delta({**labels,**chosen}).items():
            paired_example[m] += float(v)*unit
        # Independently count one-change joint reversals, grouping identical effects.
        historic_gap = {m:historic["governed"]["quality"][m]-historic["bm25"]["quality"][m]
                        for m in ("ndcg10","recall100")}
        known_gains = sorted((2**g-1 for g in labels.values()), reverse=True)
        classes = {}
        for d in sorted(unknown):
            classes.setdefault((coeff[d],membership[d]), []).append(d)
        for g in (1,2):
            gain = 2**g-1
            idcg = sum(a*b for a,b in zip(disc,sorted(known_gains+[gain],reverse=True)))
            for (w,hit),members in classes.items():
                n = len(members)
                nd = float((obs["dcg10"]+w*gain)/idcg-obs["ndcg10"])
                rr = float((obs["recall100"]*npos+hit)/(npos+1)-obs["recall100"])
                singles += n
                if historic_gap["ndcg10"]+unit*nd>1e-12 and historic_gap["recall100"]+unit*rr>=-1e-12:
                    wins += n
                    for d in members:
                        values = listed.pop((ds,q,d,g))
                        for m,shift in (("ndcg10",nd),("recall100",rr)):
                            close(values[m], historic_gap[m]+unit*shift)
                        close(values["dcg10"], report["macro"]["observed"]["dcg10"]+unit*float(w*gain))
                work["verifier_single_change_classes"] += 1
    require(not listed and not index and set(edits)==seen_edits, "foreign evidence row")
    require(dict(counts)==report["counts"], "incorrect total counts")
    require(not wins or len(example["exceptions"])==1, "missing single witness")
    require((singles,wins)==(example["single_tests"],example["single_reversals"]), "wrong single-grade search")
    for m,v in paired_example.items():
        close(v,example["deltas"][m])
    require(set(report["corpora"]) == set(groups), "corpus mismatch")
    for row,values in [(report["macro"],sums)]+[(report["corpora"][d],v) for d,v in corpora.items()]:
        for m in names:
            close(row["observed"][m],values[m,"observed"])
            for i,k in enumerate(("lo","hi")):
                close(row["bounds"][m][i],values[m,k])
    require(report["historic_costs"] == {a:historic[a]["ticks"] for a in ARMS}, "altered historical comparison")
