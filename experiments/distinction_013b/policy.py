"""The public decision receives only a context, horizon and completed historical bills."""
ACTIONS = ("none","0","1","2")
ARMS = ("select","pooled","rotate","never","always0","always1","always2","catalogue","raw")


def decide(context, horizon, history, arm, contexts):
    if arm == "never":
        return "none", {}, 1
    if arm.startswith("always"):
        return arm[-1], {}, 1
    if arm in ("raw","catalogue"):
        return arm, {}, 1
    if arm == "rotate":
        context = contexts[(contexts.index(context)+1)%len(contexts)]
    rows = [row for row in history if arm=="pooled" or row["context"]==context]
    if not rows:
        return "none", {}, len(history)+1
    scores = {action:sum(r["quotes"][action][str(horizon)] for r in rows) for action in ACTIONS}
    return min(ACTIONS,key=scores.get), scores, len(history)+len(rows)*4+4
