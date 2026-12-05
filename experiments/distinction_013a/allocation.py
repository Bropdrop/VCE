"""Public allocation before any performance observations."""
from pathlib import Path
from ..distinction_012d.wire import ROOT, digest, enc, need, read, save
from ..distinction_012e.allocation import canonical, device, historical

HERE = Path(__file__).resolve().parent
EVID = HERE / "evidence"
GROUPS = ("ordinary", "reset", "product")


def allocate(folder):
    prior = historical()
    earlier = read(HERE.parent / "distinction_012e/evidence", "roster.json")
    prior += [rec["rows"] for batch in earlier.values() for rec in batch]
    need(len(prior) == 56, "historical roster")
    seen = {canonical(rows) for rows in prior}
    devices, draws = [], []
    for group in GROUPS:
        accepted = 0
        for i in range(64, 96):
            rec = device(group, i)
            key = canonical(rec["rows"])
            fresh = key not in seen
            draws.append([group, i, fresh])
            if fresh:
                seen.add(key)
                devices.append({"group": group, "device": rec})
                accepted += 1
            if accepted == 6:
                break
        need(accepted == 6, "allocation exhausted")
    for width in (3, 4):
        # This instrument is owned by the evaluator. The generator receives only these records.
        save(folder, f"panel{width}.json", dict(width=width, bits=width.bit_length(),
              observations=[[x, sum((x>>i)&1 for i in range(width))] for x in range(1<<width)]))
    save(folder, "roster.json", devices)
    files = ("roster.json", "panel3.json", "panel4.json")
    save(folder, "allocation.json", dict(draws=draws, previous=len(prior),
         hashes={k:digest((folder/k).read_bytes()) for k in files}))


if __name__ == "__main__":
    allocate(EVID)
