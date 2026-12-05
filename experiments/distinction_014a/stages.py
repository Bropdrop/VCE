"""File-separated stages. No oracle import in the prepare or submit paths."""
import argparse
import json
from pathlib import Path
from .trial import encode, prepare, release


def read(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def write(folder, name, value):
    (folder / (name + ".json")).write_bytes(encode(value))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["allocate", "prepare", "observe", "submit"])
    parser.add_argument("public", type=Path)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    folder, private = args.public, args.private
    if args.phase == "allocate":
        import secrets
        from .allocation import allocate
        private.mkdir(mode=0o700, parents=True, exist_ok=False)
        seed = secrets.token_hex(32)
        data, commits = allocate(seed)
        write(private, "opening", dict(seed=seed, fleets=data))
        write(folder, "commitments", commits)
        write(private, "sources", [d["source"] for d in data])
    elif args.phase == "prepare":
        # Input directory for this process contains only the panels, no opening.
        write(folder, "plans", prepare(read(private, "sources")))
    elif args.phase == "observe":
        from .allocation import disclose
        write(folder, "observations", disclose(read(folder, "plans"), read(private, "opening")["fleets"]))
    else:
        write(folder, "submissions", release(read(folder, "plans"), read(folder, "observations")))


if __name__ == "__main__":
    main()
