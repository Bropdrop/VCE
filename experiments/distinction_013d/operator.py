"""Online customer; cache evidence and state are fresh and private to each arm and fleet."""
from collections import Counter
from .backend import canonical,intermediate,build,seal,run_packets
from .policy import capacity,seeded,decide
from .pricing import BUILD,RECORD,image,rent,host_image
from .storage import Store
from .wire import encode,require,digest


class Customer:
    def __init__(self,arm,folder):
        self.arm=arm
        self.learned=arm.startswith("learn")
        self.native=arm in ("hand","never")
        self.versions={}
        self.entries={}
        self.models={}
        self.store=Store(folder,capacity(arm))
        self.generation=None

    def identify(self,v,observe,bill):
        bill["registry_checks"]=12
        queries=[]
        if v not in self.versions:
            raw=[]
            for i in range(8):
                val=observe(v,i)
                require(type(val) is int and 0<=val<4,"invalid sampled state")
                raw.append(val)
                queries.append([i,val])
            t,p=canonical(raw,self.native)
            bill["observations"]=8*43
            bill["binding"]=8 if self.native else 24*8*3+8
            self.versions[v]=(t,p,bytes(raw))
        t,p,_=self.versions[v]
        if t not in self.entries:
            self.entries[t]=intermediate(t)
            bill["nibble_build_check"]=768+832+128
        return t,p,queries

    def layout(self,t,h):
        s=self.store
        write=s.capacity>0 and t not in s.central
        return tuple(map(int,(write,write and len(s.central)==s.capacity,h not in s.hosts,
                              write and len(s.central)<s.capacity,t not in s.trust,t not in self.models,s.bases.get(h)==t,h not in s.bases)))

    def purchase(self,t,h,source,stats,bill,artifacts):
        s=self.store
        if source=="build":
            if self.learned and t not in self.models:
                from .origin import discover
                self.entries[t],model,fees=discover(t,self.entries[t])
                self.models[t]=model
                bill.update({"source_"+k:v for k,v in fees.items()})
            blob=build(self.entries[t][0])
            signed=seal(t,blob)
            require(t not in s.trust or s.trust[t]==signed,"nondeterministic rebuild")
            s.trust[t]=signed
            bill["byte_build_check"]=BUILD
            artifacts[t.hex()]=dict(blob=blob.hex(),seal=signed)
        else:
            blob=s.fetch(source,t,h,stats)
        s.keep(t,blob,stats)
        if h is not None and source!="resident":
            blob=s.install(t,h,blob,stats)
        return blob

    def occupancy(self):
        s=self.store
        return dict(versions=30*len(self.versions),intermediates=88*len(self.entries),
                    provenance=sum(len(encode(m)) for m in self.models.values()),trust=40*len(s.trust),
                    central=RECORD*len(s.central),hosts=RECORD*len(s.hosts)+120*len(s.bases))

    def event(self,v,observe,job,batch,forced,artifacts,first):
        bill=Counter()
        stats=Counter()
        if first:
            bill["controller_image"]=image(self.learned)
        t,p,queries=self.identify(v,observe,bill)
        source="none"
        answer=None
        scans=None
        if job is None:
            d=dict(buy=True,samples=0,work=1)
            source="build"
            self.purchase(t,None,source,stats,bill,artifacts)
            bill["source_export"]=1280
        else:
            if self.generation!=job["generation"]:
                self.store.restart(stats)
                self.generation=job["generation"]
                bill["host_start"]=2*(128+host_image())
            h=job["host"]
            available=self.store.source(t,h)
            d=decide(self.arm,self.entries[t],job,available,self.layout(t,h),forced)
            blob=None
            if d["buy"]:
                source=available
                blob=self.purchase(t,h,source,stats,bill,artifacts)
            entry=self.entries[t] if blob is not None else self.store.nibble(t,h,self.entries[t],stats)
            if batch is not None:
                require(len(batch)==job["n"],"packet count")
                answers,scans=run_packets(batch,entry,p,blob,self.native)
                answer=digest(answers)
                bill["execution"]=5*job["n"]+256*scans*(2 if blob is not None else 6)
                bill["state_translation"]=0 if self.native else 2*job["n"]
        bill["sampling"]=44*d["samples"]
        bill["decision"]=d["work"]+len(encode(d))
        bill["io_ops"]=8*(stats["reads"]+stats["writes"]+stats["deletes"])
        bill["io_bytes"]=stats["read_bytes"]+stats["write_bytes"]+stats["auth_bytes"]+stats["shipped"]
        bill["cache_control"]=12+4*stats["evictions"]
        bill["event_receipt"]=96
        sizes=self.occupancy()
        bill["rent"]=rent(sum(sizes.values()))
        return dict(revision=v,key=t.hex(),perm=list(p),queries=queries,choice=d,source=source,
                    central=[k.hex() for k in self.store.central],
                    hosts={str(k):v.hex() for k,v in self.store.hosts.items()},
                    io=dict(stats),bytes=sizes,bill=dict(bill),answers=answer,scans=scans)
