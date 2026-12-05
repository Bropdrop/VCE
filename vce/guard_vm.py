"""VDR1: immutable, bounded interval bytecode for a purchase decision."""
from hashlib import sha256
from .guard_version import PROGRAM_SHA256

STATES = ((2,0),(8,0),(8,3),(8,4),(16,0),(16,3),(16,4))


class Guard:
    def __init__(self, code):
        if type(code) is not bytes or len(code) > 4096 or not code.startswith(b"VDR1") or (len(code)-4) % 4:
            raise ValueError("invalid VDR1 program")
        if sha256(code).hexdigest() != PROGRAM_SHA256:
            raise ValueError("unapproved guard digest")
        self.code = code

    def flags(self, h, p, j):
        if type(p) is not int or not 16 <= p <= 112 or (h,j) not in STATES:
            raise ValueError("outside guard domain")
        state = 1 << STATES.index((h,j))
        for i in range(4,len(self.code),4):
            states,low,high,flags = self.code[i:i+4]
            if states & state and low <= p <= high:
                return flags
        return 0
