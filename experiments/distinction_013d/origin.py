"""Derive the actual executable source before handing it to the shared compiler."""
from vce.engine import learn,compile_table
from vce.checker import check
from experiments.distinction_013a.tariff import search_price
from .backend import intermediate
from .wire import encode,require


def discover(t,entry):
    panel=dict(width=3,bits=2,observations=[[i,v] for i,v in enumerate(t)])
    model=learn(panel,terms=6,fuel=247)
    require(check(panel,model)==list(t),"source certificate failed")
    decoded=compile_table(model)
    require(decoded==list(t),"source execution failed")
    produced=intermediate(decoded)
    require(produced==entry,"learned intermediate differs")
    fees=search_price(panel,model)
    del fees["observe"]
    fees["ast_compile"]=8+8*sum(1+sum(2+i.bit_count() for i in expr) for expr in model["outputs"])
    fees["nibble_replay"]=768+832+128
    fees["proof_write"]=len(encode(model))
    return produced,model,fees
