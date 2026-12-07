"""Independent purchase replay from raw fit documents, official grades and receipts."""
from fractions import Fraction
from statistics import mean

from experiments.distinction_015a import reference
from experiments.distinction_015a.audit import quality
from experiments.distinction_015a.common import hashof, need

ATOMS = ("bm25", "tfidf", "char", "low")


def fit_orders(public, bill):
    rows = {}
    for doc, (title, text) in public["docs"].items():
        t = reference.split(title, 48)
        words = t + reference.split(text, 256)
        fields = {f: dict(reference.vector(f, words, t)) for f in ("words", "grams", "sketch")}
        bill["audit_feature_units"] += len(words) + sum(sum(abs(v) for v in vec.values()) for vec in fields.values())
        rows[doc] = {"features": fields}
    oracle = reference.Reader({"rows": rows}, ATOMS)
    result = {}
    for q, text in public["queries"].items():
        channels = oracle.channels(q, text)
        result[q] = [reference.order(channels, [[a, 1]])[0] for a in ATOMS]
        bill["audit_score_units"] += sum(2 * len(v) for v in result[q])
        bill["retrieval_queries"] += len(ATOMS)
    return result


def audit_purchase(arm, packet, prop, receipts, bill):
    public = packet["public"]
    observed = {q: {d: g} for q, (d, g) in public["anchor"].items()}
    need(all(packet["bank"][q][d] == g for q, (d, g) in public["anchor"].items()), "invalid anchor")
    pending = {(q, d) for q, ds in public["offers"].items() for d in ds}
    if arm in ("no-buy", "direct-no-buy"):
        need(not receipts and not prop["decisions"] and observed == prop["observed"], "unauthorized purchase")
        return
    orders = fit_orders(public, bill) if pending else {}
    requests = []
    steps = 0
    stop = "four-request cap"
    for _ in range(4):
        if not pending:
            stop = "no offers remaining"
            break
        def key(pair):
            q, d = pair
            positions = [r.index(d) + 1 for r in orders[q]]
            bill["audit_rank_positions"] += sum(positions)
            return Fraction(1, max(positions)) - Fraction(1, min(positions)), q, d
        choices = sorted(pending, key=key)[:8]
        step = prop["decisions"][steps]
        steps += 1
        need([tuple(v) for v in step["shortlist"]] == choices, "incorrect offer priority")
        q, d = choices[0]
        if arm != "always-buy":
            vals = []
            for q, d in choices:
                matrix = []
                for g in range(3):
                    panel = {**observed, q: {**observed[q], d: g}}
                    utilities = []
                    for a in range(4):
                        values = []
                        for query, labels in panel.items():
                            order = orders[query][a]
                            m = quality(order[:100], labels)
                            values.append((m["ndcg10"] + m["recall100"]) / 2)
                            bill["audit_metric_steps"] += 4 * (min(100, len(order)) + len(labels))
                        utilities.append(round(mean(values) * 1_000_000))
                    matrix.append(utilities)
                value = min(sum(max(row) - row[i] for row in matrix) for i in range(4)) * 4
                vals.append(dict(query=q, doc=d, utility_millionths=matrix, value_ticks_times_three=value))
            need(vals == step["valuations"], "incorrect contingent value of information")
            v = sorted(vals, key=lambda x: (-x["value_ticks_times_three"], x["query"], x["doc"]))[0]
            if v["value_ticks_times_three"] <= 104448:
                need(step["buy"] is None, "unjustified purchase")
                stop = "price meets or exceeds modeled value"
                break
            q, d = v["query"], v["doc"]
        need(step["buy"] == [q, d], "wrong purchase")
        pending.remove((q, d))
        grade = packet["bank"][q].get(d)
        requests.append(dict(query=q, document=d, grade=grade, query_hash=hashof(public["queries"][q]),
                             document_hash=hashof(public["docs"][d])))
        if grade is not None:
            observed[q][d] = grade
    need(receipts == requests and prop["observed"] == observed and steps == len(prop["decisions"])
         and stop == prop["stop"], "incorrect receipt, stopping rule or acquired labels")


def verify_release(proposal, release, ndcg_only):
    def reason(candidate, baseline):
        n, r = (candidate[k] - baseline[k] for k in ("ndcg10", "recall100"))
        if n + 1e-12 >= 0.01 and r >= -1e-12:
            return "ndcg"
        if not ndcg_only and r + 1e-12 >= 0.05 and n >= -1e-12:
            return "recall"
    bm = [["bm25", 1]]
    trials = proposal["trials"]
    need(trials[0]["expr"] == bm, "unsafe comparator")
    eligible = []
    for row in trials:
        signal = reason(row["quality"], trials[0]["quality"])
        need(signal == row["trigger"], "invalid admission")
        if signal and row["expr"] != [["compact", 1]]:
            eligible.append(row)
    choice = sorted(eligible, key=lambda row: (-row["quality"]["ndcg10"] - row["quality"]["recall100"],
                                               len(row["expr"]), row["expr"]))
    need(proposal["expr"] == (choice[0]["expr"] if choice else bm), "invalid nomination")
    if "trials" in release:
        prior, alternative = release["trials"]
        signal = reason(alternative["quality"], prior["quality"])
        need(prior["expr"] == bm and alternative["expr"] == proposal["expr"] and
             release["reason"] == (signal or "approval failed") and
             release["expr"] == (alternative["expr"] if signal else bm), "invalid approval")
    else:
        need(release["expr"] == bm, "unapproved deployment")
