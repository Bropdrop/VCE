"""JSONL service. Send [horizon, price, remaining fleet count], then purchased replies."""
import json
import sys
import selected
from controller import emit, run


def serve(h, price, remaining):
    library = getattr(selected, "library", None)
    if library is not None:
        library.begin(remaining)
    run(h, price)
    emit(dict(kind="end", events=library.events if library else [], memory=library.size() if library else 0))


def main():
    expected = None
    for line in sys.stdin:
        h, price, remaining = json.loads(line)
        if type(remaining) is not int or not 0 <= remaining < 4096 or expected not in (None,remaining):
            raise ValueError("inconsistent remaining fleet count")
        serve(h,price,remaining)
        expected = remaining-1
    if expected not in (None,-1):
        raise ValueError("incomplete stream")
