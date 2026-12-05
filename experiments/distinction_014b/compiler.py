"""Compile only the symbolic executable. No history, class IDs or target labels."""
from experiments.distinction_014a import machine


def pack_symbolic(program):
    if program[:1] != b"P":
        raise ValueError("compiler requires a polynomial")
    outputs = [machine.code(program, x) for x in range(256)]
    return machine.pack_quotient(machine.classify(outputs))
