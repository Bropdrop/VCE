"""Finite exploration of an abstract serial journal with delayed signed terminal requests."""
from collections import Counter, deque
from typing import NamedTuple


class State(NamedTuple):
    # Terminal records, pending logical ID, local native prefix length, issued request bits.
    sealed: tuple = ()
    pending: str = ""
    local: int = 0
    flight: int = 0


def require(condition, message):
    if not condition:
        raise ValueError(message)


def edges(s):
    n = len(s.sealed)
    ids = {op for op, _ in s.sealed}
    if not s.pending and s.local == n and "revoke" not in ids:
        for op in ("a", "b", "revoke"):
            if op not in ids:
                yield "reserve", s._replace(pending=op)
    if s.pending:
        if s.local == n:
            yield "install", s._replace(local=n+1)
        if s.local == n+1:
            for flag, method in ((1, "finish"), (2, "resolve")):
                yield "send-" + method, s._replace(flight=s.flight | flag)
        for method, verdict in ((1, "PUBLISHED"), (1, "CANCELLED"), (2, "CANCELLED")):
            if s.flight & method:
                # Expiration is nondeterministic for a finish. Recovery always cancels a publication.
                outcome = "REVOKED" if s.pending == "revoke" else verdict
                yield "deliver-" + ("finish" if method == 1 else "resolve"), State(
                    s.sealed + ((s.pending, outcome),), "", s.local, 0)
    for earlier in range(s.local):
        yield "local-rollback", s._replace(local=earlier)


def completed_reconciliation(s):
    """Reach the matching cut if communication resumes, writers quiesce and no new fault occurs."""
    n = len(s.sealed)
    if s.local < n:
        return None
    if not s.pending:
        return s
    if s.local == n:
        s = dict(edges(s))["install"]
    s = dict(edges(s))["send-resolve"]
    return dict(edges(s))["deliver-resolve"]


def check():
    initial = State()
    queue = deque([initial])
    seen = {initial}
    counts = Counter()
    available = fenced = 0
    while queue:
        s = queue.popleft()
        ids = [op for op, _ in s.sealed]
        require(len(ids) == len(set(ids)) and s.pending not in ids, "operation reused")
        require("revoke" not in ids or (ids[-1] == "revoke" and not s.pending), "post-revocation effect")
        require(0 <= s.local <= len(ids) + bool(s.pending), "native prefix")
        settled = completed_reconciliation(s)
        if settled is None:
            fenced += 1
            require(all(label not in ("reserve","install","send-resolve","send-finish")
                        for label, _ in edges(s)), "old journal permitted a new write")
        else:
            available += 1
            require(settled.local == len(settled.sealed) and not settled.pending and
                    settled.sealed[:len(ids)] == s.sealed, "recovery lost history")
            if s.pending:
                require(settled.sealed[-1] == (s.pending, "REVOKED" if s.pending=="revoke" else "CANCELLED"),
                        "recovery published an undecided operation")
        for label, t in set(edges(s)):
            counts[label] += 1
            require(t.sealed[:len(ids)] == s.sealed, "terminal history reversed")
            if t.sealed != s.sealed:
                require(t.sealed[-1][0] == s.pending and
                        (t.sealed[-1][1] != "PUBLISHED" or label == "deliver-finish"),
                        "terminal without matching request")
            if t not in seen:
                seen.add(t)
                queue.append(t)
    return dict(states=len(seen), labelled_transitions=sum(counts.values()),
                transitions=dict(sorted(counts.items())), recoverable=available, refused_old_prefix=fenced)


if __name__ == "__main__":
    print(check())
