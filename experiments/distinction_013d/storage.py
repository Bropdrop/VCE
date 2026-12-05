"""Two actual destination slots and a central file cache with content verification."""
from collections import OrderedDict
from pathlib import Path
from .backend import seal
from .wire import require
from .pricing import PACKED


class Store:
    def __init__(self,folder,capacity):
        self.folder=Path(folder)
        self.folder.mkdir()
        self.capacity=capacity
        self.central=OrderedDict()
        self.hosts={}
        self.trust={}
        self.bases={}

    def central_path(self,t):
        return self.folder/("c-"+t.hex())

    def host_path(self,h):
        return self.folder/("h-"+str(h))

    def restart(self,stats):
        for h in self.hosts:
            self.host_path(h).unlink()
            stats["deletes"]+=1
        self.hosts.clear()
        for h in self.bases:
            (self.folder/("n-"+str(h))).unlink()
            stats["deletes"]+=1
        self.bases.clear()

    def nibble(self,t,h,entry,stats):
        path=self.folder/("n-"+str(h))
        expected=seal(t,b"nibble"+b"".join(entry))
        if self.bases.get(h)!=t:
            self.put(path,b"".join(entry),stats)
            stats["shipped"]+=80
            self.bases[h]=t
        data=path.read_bytes()
        stats["reads"]+=1
        stats["read_bytes"]+=len(data)
        stats["auth_bytes"]+=120
        require(len(data)==80 and seal(t,b"nibble"+data)==expected,"invalid base deployment")
        return data[:64],data[64:]

    def close(self):
        files=list(self.folder.iterdir())
        for p in files:
            p.unlink()
        self.folder.rmdir()
        return len(files)

    def source(self,t,h):
        if self.hosts.get(h)==t:
            return "resident"
        if t in self.hosts.values():
            return "peer"
        if t in self.central:
            return "central"
        return "build"

    def get(self,path,t,stats):
        blob=path.read_bytes()
        stats["reads"]+=1
        stats["read_bytes"]+=len(blob)
        require(len(blob)==PACKED and seal(t,blob)==self.trust[t],"stale or corrupt executable")
        stats["auth_bytes"]+=len(blob)+8+32
        return blob

    def put(self,path,blob,stats):
        path.write_bytes(blob)
        stats["writes"]+=1
        stats["write_bytes"]+=len(blob)

    def fetch(self,source,t,h,stats):
        if source=="central":
            return self.get(self.central_path(t),t,stats)
        slot=h if source=="resident" else next(k for k,v in self.hosts.items() if v==t)
        return self.get(self.host_path(slot),t,stats)

    def keep(self,t,blob,stats):
        if self.capacity==0:
            return
        if t in self.central:
            self.central.move_to_end(t)
            return
        if len(self.central)==self.capacity:
            evicted,_=self.central.popitem(last=False)
            self.central_path(evicted).unlink()
            stats["evictions"]+=1
            stats["deletes"]+=1
        self.put(self.central_path(t),blob,stats)
        self.central[t]=True

    def install(self,t,h,blob,stats):
        self.put(self.host_path(h),blob,stats)
        self.hosts[h]=t
        stats["shipped"]+=len(blob)
        # Reopen destination bytes; all paths execute the verified resident copy.
        return self.get(self.host_path(h),t,stats)
