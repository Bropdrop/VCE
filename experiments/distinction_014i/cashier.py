"""Price the executing client's purchased messages. No supplier, hidden truth or other clients."""
from collections import Counter
from .contract import check,wire


def invoice(contracts,record,size):
    meter=record["meter"]
    bill=Counter(delivery=size,install=size,digest_read=size,initialization=sum(meter["work"]["-1"].values()))
    for f,((h,p),row) in enumerate(zip(contracts,record["fleets"],strict=True)):
        bill["wire"]+=len(wire([h,p,len(contracts)-1-f]))
        raw,pending,signatures,panels=True,0,[0]*256,0
        last="wait"
        def retain(hex_panel):
            nonlocal signatures,panels,pending,raw
            old=pending
            bits=int.from_bytes(bytes.fromhex(hex_panel),"little")
            signatures=[2*s+((bits>>i)&1) for i,s in enumerate(signatures)]
            panels+=1
            k=len(set(signatures))
            if k==8:
                raw,pending=False,0
                bill.update(asset_install=137,asset_delivery=137)
            else:
                pending=1+32*(panels+k)
            bill.update(history_read=old,history_write=pending,history_retire=int(bool(old)))
        iterator=iter(row["events"])
        for j in range(h+1):
            if raw and j<h and j in (0,3,4):
                bill["decision_read"]+=pending
            while True:
                item=next(iterator)
                q,a=item["request"],item["answer"]
                bill["wire"]+=len(wire(q))+len(wire(a))
                if q["action"] is not None:
                    last=q["action"]
                if q["kind"]=="target":
                    break
                check(q["kind"]=="source","cashier request")
                bill.update(source_labels=256*p,source_input=32)
                retain(a)
            out=next(iterator)
            width=len(out["readout"])//2
            if raw and j<h and last=="harvest":
                retain(out["readout"])
            live=size+pending+137*(not raw)+width
            bill.update(wire=len(wire(out)),target_input=len(a)//8,target_labels=43*len(a),readout_install=width,
                        readout_delivery=width,rent=(live+7)//8,retire=1+(int(not raw)+bool(pending))*(j==h))
        bill.update(wire=len(wire(row["end"])),execution=sum(meter["work"][str(f)].values()))
    bill["retire"]+=1
    return dict(bill)
