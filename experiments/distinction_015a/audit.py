"""Independent checks on explicit judgments, obstruction census and installed rankings."""
from collections import Counter
from itertools import combinations
from math import log2

from .common import CORPORA, hashof, need
from .reference import FIELD, split, vector


def census(packet,expr):
    reps={}
    for did,(title,body) in packet["docs"].items():
        t=split(title,48)
        seq=t+split(body,256)
        reps[did]=[dict(vector(FIELD[a],seq,t)) for a,_ in expr]
    counts=Counter()
    pairs=[]
    for q,labels in sorted(packet["labels"].items()):
        counts["mixed_grade_queries"]+=len(set(labels.values()))>1
        for i,j in combinations(sorted(labels),2):
            counts["explicit_pairs"]+=1
            same=reps[i]==reps[j]
            diff=labels[i]!=labels[j]
            counts["equal_rep_pairs"]+=same
            counts["unequal_grade_pairs"]+=diff
            if same and diff:
                counts["obstructions"]+=1
                if len(pairs)<32:
                    pairs.append([q,i,j] if labels[i]>labels[j] else [q,j,i])
    return dict(counts={k:counts[k] for k in ("mixed_grade_queries","explicit_pairs","equal_rep_pairs",
                                              "unequal_grade_pairs","obstructions")},first=pairs)


def quality(ids,labels):
    need(len(set(ids))==len(ids),"duplicate ranked documents")
    positives={i for i,g in labels.items() if g>0}
    need(positives,"unscorable query")
    ideal=sorted(labels,key=lambda i:-labels[i])[:10]
    def gain(sequence):
        return sum(((1<<labels[i])-1)/log2(rank+1) for rank,i in enumerate(sequence,1)
                   if i in positives)
    hits=[len(set(ids[:k])&positives) for k in (10,100)]
    return dict(ndcg10=gain(ids[:10])/gain(ideal),recall10=hits[0]/len(positives),
                recall100=hits[1]/len(positives),miss10=int(hits[0]==0),miss100=int(hits[1]==0))


def check_metrics(observed,ids,labels):
    values=quality(ids,labels)
    need(all(abs(observed[k]-v)<1e-12 for k,v in values.items()),"quality disagrees with independent recomputation")
