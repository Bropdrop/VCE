"""Synthesize the local readout, check its certificate, then generate a real byte operation."""
from vce.engine import learn, compile_table
from vce.checker import check
from experiments.distinction_013a.tariff import search_price
from .gate import verify_block
from .vm import expand
from .wire import encode,require


def install(table):
    panel=dict(width=3,bits=2,observations=list(map(list,enumerate(table))))
    model=learn(panel,terms=6,fuel=247)
    checked=check(panel,model)
    require(checked==table,"uncertified transition")
    compiled=compile_table(model)
    require(compiled==checked,"incorrect intermediate instruction")
    block=expand(compiled,8)
    verify_block(table,block,8)
    bill=search_price(panel,model)
    del bill["observe"]  # all paths already bought these eight exact labels
    bill["compile_gate"]=8*sum(1+sum(2+model["atoms"][j].bit_count() for j in expr) for expr in model["outputs"])+8
    bill["source_shipping"]=len(encode(model))
    return block,model,bill
