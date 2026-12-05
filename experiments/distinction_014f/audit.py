"""Audit archived receipts and independently derive the economic result without serving new fleets."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.stages import read
from experiments.distinction_014a.trial import encode
from .images import pack
from .controls import controls
from .verify import HERE, assess, require


def main():
    evidence=HERE/"evidence"
    inventory=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(inventory=={"evidence/"+p.name for p in evidence.iterdir()},"inventory scope")
    opening=read(evidence,"opening")
    images=read(evidence,"images")
    runs=json.loads(lzma.decompress((evidence/"runs.json.xz").read_bytes()))
    s=assess(opening,read(evidence,"commitments"),runs,images)
    require(encode(s)==(evidence/"assessment.json").read_bytes(),"archived bill or scientific claim")
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        for mode,record in images.items():
            image,_=pack(mode)
            require(sha256(image).hexdigest()==record["sha256"],"published image identity")
            (folder/(mode+".pyz")).write_bytes(image)
        require(controls(folder,images,opening["hosts"],runs)==read(evidence,"controls"),"fault controls")
    print(f"Archive audit passed: {s['checked_cases_per_arm']:,} cases per arm; cheapest control {s['cheapest_control']}.")
    print(f"Carry premium {s['excess_vs_cheapest']:,} ticks. Run replay to remeasure line events.")


if __name__=="__main__":
    main()
