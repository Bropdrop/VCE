"""Revisit the motivating 015B near miss using its pinned development packet only."""
import argparse
import gzip
import json
from pathlib import Path

from experiments.distinction_015a.common import hashof, need, pack, read, write
from experiments.distinction_015b.scoring import COMPACT, Invoice
from experiments.distinction_015b.steward import prepare
from ..controller import assess_fit, gate, orders, utility
from ..data import PREVIOUS


def analyze(cache):
    archive = PREVIOUS / "evidence/development.json.gz"
    published = json.loads(gzip.decompress(archive.read_bytes()))
    frozen = read(PREVIOUS / "freeze.json")
    need(hashof(published) == frozen["fits"], "wrong historical fit record")
    ds = "nfcorpus"
    record = published["dual"][ds]
    attempts = record["proposal"]["attempts"]
    old = attempts[0]["quality"]
    possible = [r for r in attempts if gate(r["quality"], old, True)]
    selected = min(possible, key=lambda r: (-utility(r["quality"]), len(r["expr"]), r["expr"]))
    need(record["release"]["expr"] == COMPACT and gate(selected["quality"], old, True) == "recall",
         "not the historical recall-only case")
    packets, _, cost = prepare(cache, True)
    packet = packets[ds]
    need(hashof(packet) == frozen["packets"][ds], "incorrect historical panel")
    panel = packet["approval"]
    bill = Invoice()
    bill["grades_delivered"] += sum(map(len, panel["labels"].values()))
    bill["approval_input_bytes"] += len(pack(panel)) + len(pack(packet["public"]["docs"]))
    menu = [COMPACT, selected["expr"]]
    rankings = orders(packet["public"]["docs"], panel["queries"], menu, "historical/approval", bill)
    compared = [assess_fit(r, panel["labels"], expr, bill) for r, expr in zip(rankings, menu)]
    return dict(scope="retrospective 015B approval only", original_release=record["release"],
                historical_fit=[old, selected["quality"]], selected=selected["expr"], approval=compared,
                approval_signal=gate(compared[1]["quality"], compared[0]["quality"], True),
                additional_panel_measurements=bill.receipt(), historical_steward=cost)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cache", type=Path, default=Path.home()/".cache/vce-015a")
    p.add_argument("--work", type=Path, help="accepted for compatibility with consolidated replay")
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    result = analyze(args.cache)
    if args.write:
        write(args.write, result)
    else:
        need(read(Path(__file__).with_name("approval.json")) == result, "historical supplement differs")
        print("Verified historical NFCorpus approval counterfactual.")
