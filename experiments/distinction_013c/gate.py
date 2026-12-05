"""Scalar checker of every possible local and block transition."""
from .wire import require


def verify_block(table, block, width):
    require(len(table)==8 and all(type(s) is int and 0<=s<4 for s in table),"local state")
    require(width in (4,8) and len(block)==4*(1<<width),"block scope")
    for s in range(4):
        for x in range(1<<width):
            out=s
            for bit in format(x,"0"+str(width)+"b"):
                out=table[4*int(bit)+out]
            require(block[(s<<width)+x]==out,"incorrect compiled transition")


def verify_guard(block, guards, width):
    require(len(guards)==1<<width,"guard scope")
    for x,g in enumerate(guards):
        vals=set(block[x::1<<width])
        require(g==(next(iter(vals)) if len(vals)==1 else 255),"unsafe suffix shortcut")
