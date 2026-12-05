"""Independent scalar release semantics and strict admission of the registered instruction."""
from vce.contract import integer, require


def product(terms, mask, width):
    require(isinstance(terms,list) and all(integer(t,0,(1<<width)-1) for t in terms)
            and terms==sorted(set(terms)), "invalid polynomial")
    return sum((mask&t)==t for t in terms)%2


def certify(program, table, library):
    require(integer(table,0,65535) and isinstance(program,list) and program,"invalid release")
    kind,*args = program
    result = 0
    for x in range(16):
        if kind=="raw" and len(args)==1:
            require(integer(args[0],0,65535),"invalid memory")
            bit = args[0]>>x&1
        elif kind=="flat" and len(args)==1:
            bit = product(args[0],x,4)
        elif kind=="split" and len(args)==3:
            wire,left,right = args
            require(integer(wire,0,3),"invalid split")
            bit = product(left,x,4) ^ ((x>>wire&1)*product(right,x,4))
        elif kind=="call" and len(args)==4:
            tag,perm,gated,tail = args
            require(isinstance(tag,str) and tag in library and type(gated) is bool,"uninstalled operation")
            require(isinstance(perm,list) and len(perm)==4 and all(integer(i,0,3) for i in perm)
                    and len(set(perm))==4,"bad call binding")
            address = sum((x>>wire&1)<<j for j,wire in enumerate(perm[:3]))
            value = product(library[tag],address,3)
            bit = product(tail,x,4) ^ (value if not gated else value*(x>>perm[3]&1))
        else:
            raise ValueError("unsupported instruction")
        result |= bit<<x
    require(result==table,"release disagrees with observations")
    return result
