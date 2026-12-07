"""Only unambiguous, explicitly supplied integer judgments can be used as feedback."""
from .common import need


def resolve(rows):
    grouped={}
    for q,doc,grade in rows:
        need(type(grade) is int and grade>=0,"invalid grade")
        grouped.setdefault((q,doc),set()).add(grade)
    accepted={}
    conflicts=[]
    for (q,doc),grades in sorted(grouped.items()):
        if len(grades)==1:
            accepted.setdefault(q,{})[doc]=next(iter(grades))
        else:
            conflicts.append([q,doc,sorted(grades)])
    return accepted,conflicts


def revision(rows,active_pin):
    clean,conflicts=resolve(rows)
    return dict(action="abstain" if conflicts else "eligible for evaluation",active_pin=active_pin,
                conflicts=conflicts,accepted=clean)
