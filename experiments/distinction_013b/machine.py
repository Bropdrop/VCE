"""Eight-lane readout VM. All installed call bodies are ordinary, billed programs."""
from vce.contract import require

WORDS = tuple(tuple(sum(((x>>i)&1)<<(x%8) for x in range(lo,lo+8)) for i in range(4))
              for lo in (0,8))


def flat(terms, wires):
    result = 0
    for mask in terms:
        value = 255
        for i in range(len(wires)):
            if mask & (1<<i):
                value &= wires[i]
        result ^= value
    return result


def evaluate(program, wires, bodies):
    kind = program[0]
    if kind == "raw":
        result = 0
        for lane in range(8):
            address = sum(((word>>lane)&1)<<i for i,word in enumerate(wires))
            result |= ((program[1]>>address)&1)<<lane
        return result
    if kind == "flat":
        return flat(program[1],wires)
    if kind == "split":
        _, bit, rest, derivative = program
        return flat(rest,wires) ^ (wires[bit] & flat(derivative,wires))
    require(kind=="call","unknown opcode")
    _, src, order, gated, rest = program
    v = flat(bodies[src], [wires[i] for i in order[:3]])
    if gated:
        v &= wires[order[3]]
    return v ^ flat(rest,wires) if rest else v


def flat_ticks(terms):
    return max(1,len(terms)-1+sum(max(1,2*t.bit_count()-1) for t in terms))


def word_ticks(program, bodies):
    kind = program[0]
    if kind == "raw":
        # Each lane gathers four bits, indexes the table and scatters one bit.
        return 8*(4*3+3)
    if kind == "flat":
        return flat_ticks(program[1])
    if kind == "split":
        return 3+flat_ticks(program[2])+flat_ticks(program[3])
    _,src,_,gated,rest = program
    return 4+flat_ticks(bodies[src])+2*int(gated)+(1+flat_ticks(rest) if rest else 0)
