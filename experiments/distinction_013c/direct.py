"""Hand-written two-nibble composition with a separately certified last-byte shortcut."""
from .gate import verify_block,verify_guard
from .vm import guard


def install(table,nib):
    code=bytes(nib[(nib[(s<<4)|(x>>4)]<<4)|(x&15)] for s in range(4) for x in range(256))
    verify_block(table,code,8)
    last=guard(code,8)
    verify_guard(code,last,8)
    return code,last
