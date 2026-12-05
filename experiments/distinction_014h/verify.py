"""Independently reconstruct every acquisition, protected release and deployment invoice."""
from collections import Counter
from experiments.distinction_014c.verify import require
from experiments.distinction_014f.verify import verify_worlds
from experiments.distinction_014g.verify import Host, census_index

POLICY = dict(direct="direct", history="history", deep="deep", embedded="embedded", split="split",
              native_deep="embedded", native_direct="direct", fused="embedded")
STATIC = ("native_deep", "native_direct", "fused")


def one_host(name, img, host, arm, index):
    fleets, meter = arm["fleets"], arm["meter"]
    require(len(fleets) == len(host) == 72, "host coverage")
    require(set(meter["work"]) == {str(i) for i in range(-1, 72)}, "missing code measurement")
    require(all(set(work) <= set(img["members"]) for work in meter["work"].values()), "external policy execution")
    if name in STATIC:
        require(not meter["dispatch"] and not meter["launches"], "runtime routing or worker execution")
        require(all(row["heavy_imported"] == row["live_children"] == 0 for row in meter["snapshots"].values()),
                "compiler residency")
    memory = Host(POLICY[name], img, index)
    invoice, stats = Counter(), Counter()
    size = img["bytes"]
    invoice.update(delivery=size, install=size, digest_read=size, initialization=sum(meter["work"]["-1"].values()))
    for f, (world, row) in enumerate(zip(host, fleets, strict=True)):
        memory.fleet(f, world, row, meter, invoice, stats)
    invoice["retire"] += 1 + len(memory.rules)
    return invoice, stats


def assess(opening, commitments, runs, images, census):
    verify_worlds(opening, commitments)
    require(len(runs) == 2 and set(images) == set(POLICY), "scope")
    index = census_index(census)
    arms = {}
    for mode in POLICY:
        img = images[mode]
        invoice, stats = Counter(), Counter()
        for host, all_runs in zip(opening["hosts"], runs, strict=True):
            require(set(all_runs) == set(images), "missing arm")
            inv, scores = one_host(mode, img, host, all_runs[mode], index)
            invoice.update(inv)
            stats.update(scores)
            if mode in STATIC:
                target = "direct" if mode == "native_direct" else "deep"
                require(all_runs[mode]["fleets"] == all_runs[target]["fleets"], "different protected transcript")
        if img["worker_bytes"]:
            invoice.update(backing_registration=3*img["worker_bytes"], backing_retire=1)
        prep = sum(img["bill"].values())
        arms[mode] = dict(image_bytes=img["bytes"], preparation=prep, deployment=sum(invoice.values()),
                          total=prep+sum(invoice.values()), invoice=invoice, stats=stats)
    direct, split, native = (arms[k] for k in ("direct", "split", "native_deep"))
    base = split["invoice"]
    free_load = sum(v for k, v in base.items() if k.startswith("worker_") and k != "worker_work")
    free_split = split["total"] - base["backing_rent"] - free_load - images["split"]["bill"]["qualification_loads"]
    releases = sum(w["horizon"] + 1 for h in opening["hosts"] for w in h)
    require(all(a["stats"]["release_samples"] == releases for a in arms.values()), "incomplete releases")
    return dict(arms=arms, fleets=144, releases_per_arm=releases, checked_per_arm=256*releases,
                split_excess_after_both_discounts=free_split-direct["total"],
                native_saving_vs_discounted_split=free_split-native["total"],
                native_saving_vs_direct=direct["total"]-native["total"],
                native_saving_vs_matched=arms["native_direct"]["total"]-native["total"],
                native_beats_direct=native["total"] < direct["total"],
                native_cheapest=all(native["total"] < v["total"] for k, v in arms.items() if k != "native_deep"))


def confirm_report(rebuilt, submitted):
    require(submitted.keys() == rebuilt.keys() and submitted["arms"].keys() == rebuilt["arms"].keys(),
            "report scope")
    for name, actual in rebuilt["arms"].items():
        arm = submitted["arms"][name]
        require(arm["invoice"] == actual["invoice"] and sum(arm["invoice"].values()) == arm["deployment"],
                "incomplete deployment bill")
    require(submitted == rebuilt, "assessment drift")
