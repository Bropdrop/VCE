"""Actual packed-state service loops. State evolution uses the original bit order."""
from .gate import verify_block, verify_guard


def expand(table,width):
    code=bytearray()
    for s in range(4):
        for x in range(1<<width):
            y=s
            for shift in reversed(range(width)):
                y=table[((x>>shift&1)<<2)|y]
            code.append(y)
    return bytes(code)


def guard(block,width):
    stride=1<<width
    return bytes(block[x] if all(block[s*stride+x]==block[x] for s in (1,2,3)) else 255
                 for x in range(stride))


def baseline(table):
    nib=expand(table,4)
    verify_block(table,nib,4)
    last=guard(nib,4)
    verify_guard(nib,last,4)
    return nib,last


def serve(batch,block,guards,mode):
    answers=bytearray()
    scans=0
    byte_mode=mode!="base"
    mask=255 if mode=="direct" else 15
    for state,payload in batch:
        saved=guards[payload[-1]&mask]
        if saved!=255:
            answers.append(saved)
            continue
        scans+=1
        if byte_mode:
            for b in payload:
                state=block[(state<<8)|b]
        else:
            for b in payload:
                state=block[(state<<4)|(b>>4)]
                state=block[(state<<4)|(b&15)]
        answers.append(state)
    return bytes(answers),scans
