"""Witness process. The signing key never crosses the private enrollment pipe."""
import json
from pathlib import Path
import sys
from alibi import Signer
from wolfalibi.wolfprint_witness import Witness
from wolfalibi.wolfprint_gate import hashed, signed
from .transport import serving


def main():
    key = Signer()
    print(json.dumps(key.pub.hex()), flush=True)
    enrollment = json.loads(input())
    witness = Witness(Path(sys.argv[1]), enrollment["policy"], key, enroll=enrollment["tip"])
    with serving(witness.exchange) as port:
        print(json.dumps(port), flush=True)
        for line in sys.stdin:
            if json.loads(line) != "history":
                raise ValueError("unknown control request")
            print(json.dumps(signed(key, "witness-history", dict(policy=hashed(enrollment["policy"]),
                                                                 cuts=witness.history()))), flush=True)


if __name__ == "__main__":
    main()
