"""Independent extensional check. No compiler, guard VM or live planner imports."""
from pathlib import Path
from experiments.distinction_014c.verify import forecast, require


def certify(code):
    require(code[:4]==b"VDR1" and len(code)<=4096 and len(code)%4==0, "encoding")
    rows = [tuple(code[i:i+4]) for i in range(4,len(code),4)]
    require(all(0<m<128 and 16<=lo<=hi<=112 and f in (1,5,7) for m,lo,hi,f in rows), "instruction")
    cases=0
    size=(Path(__file__).resolve().parent.parent/"distinction_014c"/"planning.py").stat().st_size
    require(size==779,"unexpected optional planner")
    for idx,(h,j) in enumerate(((2,0),(8,0),(8,3),(8,4),(16,0),(16,3),(16,4))):
        for p in range(16,113):
            base,times,_=forecast(h,p,j,j,6 if j else 1,"direct")
            deep,_,values=forecast(h,p,j,j,6 if j else 1,"planner")
            gain=values[base]-values[deep]
            unit=35*len(times)
            fee=256+2*size+1+((size+7)//8)*(h-j+1)
            match=[f for mask,l,r,f in rows if mask>>idx & 1 and l<=p<=r]
            require(len(match)<=1,"overlapping instructions")
            f=match[0] if match else 0
            require(bool(f&1)==(deep!=base) and (deep==base or deep=="harvest"),"inlined action")
            require(bool(f&2)==(gain>fee*unit) and bool(f&4)==(gain>256*unit),"cost guard")
            cases+=1
    return {"cases":cases,"instructions":len(rows),"bytes":len(code)}
