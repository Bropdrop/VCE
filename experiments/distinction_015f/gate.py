"""Admission operates on an externally bound header and never opens the fit packet."""
from .wire import need, pack


def decide(arm, value, quote, ds, bill):
    need(arm in ("always","fees","direct","certified") and type(value) is int and value>=0, "contract")
    need(quote["version"]=="015F-v1" and quote["corpus"]==ds and quote["phase"]=="fit", "quote scope")
    size, count, grades = (quote[k] for k in ("bytes","queries","grades"))
    need(all(type(n) is int and n>=0 for n in (size,count,grades)) and size>0 and grades>=count,
         "malformed quote")
    cert = None
    if arm=="always":
        enter = bool(count)
        bill["admission_ops"] += 1
    elif arm=="fees":
        enter = bool(count) and value > 32768*grades
        bill["admission_ops"] += 3
    else:
        minimum = size + 32768*grades + 4096*count
        enter = bool(count) and minimum < value
        bill["admission_ops"] += 6
        if arm=="certified":
            from .certificate import check
            cert = dict(packet=quote["packet_sha256"], corpus=ds, value=value, terms=[size,32768*grades,4096*count],
                        minimum=minimum, headroom=value-minimum, enter=enter)
            check(quote, value, cert)
            bill["proof_check_ops"] += 12
            bill["proof_check_bytes"] += len(pack(quote))+len(pack(cert))
    return enter,cert
