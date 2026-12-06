"""Local release authority and serial client gate. The chooser has neither signing keys nor dispatch access."""
import json
from pathlib import Path
import subprocess
import sys
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiments.distinction_014i.contract import ARMS, HERE, LEASES, check, digest, read, spec, wire


def context(clock):
    tick=0
    generation=0
    last=None
    for version,length in LEASES:
        if version!=last:
            generation+=1
            last=version
        if tick<=clock<tick+length:
            return generation, version
        tick+=length
    raise ValueError("outside trial clock")


def signer(registry,arm):
    check(arm in ARMS,"arm")
    key=Ed25519PrivateKey.generate()
    print(key.public_key().public_bytes_raw().hex(),flush=True)
    previous=-1
    for serial,line in enumerate(sys.stdin,1):
        try:
            t,tier,image=json.loads(line)
            check(type(t) is int and t>=previous,"issuer clock")
            gen,v=context(t)
            cert=registry[v+"-"+tier]["certificate"]
            check(cert["model"]==spec(v) and cert["tier"]==tier and cert["image"]==image,"issuer registry")
            grant=dict(type="VCE014I/host",arm=arm,generation=gen,model=spec(v),start=t,end=t+2,
                       serial=serial,tier=tier,image=image,proof=digest(wire(cert)))
            reply=[grant,key.sign(wire(grant)).hex()]
            previous=t
        except (ValueError,KeyError,TypeError):
            reply=None
        print(json.dumps(reply,separators=(",",":")),flush=True)


class Issuer:
    def __init__(self,registry_path,arm):
        self.proc=subprocess.Popen([sys.executable,"-I",str(HERE/"authority.py"),str(registry_path),arm],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.root=bytes.fromhex(self.proc.stdout.readline().decode().strip())
        check(len(self.root)==32,"authority startup")

    def issue(self,t,tier,blob):
        self.proc.stdin.write(wire([t,tier,digest(blob)]))
        self.proc.stdin.flush()
        result=json.loads(self.proc.stdout.readline())
        check(result is not None,"issuer denied")
        return result

    def close(self):
        self.proc.stdin.close()
        self.proc.stdout.close()
        check(self.proc.wait()==0,"issuer exit")


class Gate:
    def __init__(self,public,arm):
        self.key=Ed25519PublicKey.from_public_bytes(public)
        self.arm=arm
        self.clock=-1
        self.current=None
        self.serial=0
        self.pending=None
        self.published=-1

    def advance(self,t):
        check(t>=self.clock,"clock rollback")
        self.clock=t

    def validate(self,permit,blob,cert):
        grant,signature=permit
        try:
            self.key.verify(bytes.fromhex(signature),wire(grant))
        except InvalidSignature as error:
            raise ValueError("signature") from error
        gen,v=context(self.clock)
        check(grant["type"]=="VCE014I/host" and grant["arm"]==self.arm,"authority scope")
        check(grant["generation"]==gen and grant["model"]==cert["model"]==spec(v),"stale model generation")
        check(grant["start"]<=self.clock<grant["end"]==grant["start"]+2,"expired approval")
        check(grant["image"]==digest(blob)==cert["image"] and grant["tier"]==cert["tier"]
              and grant["proof"]==digest(wire(cert)),"artifact binding")

    def install(self,permit,blob,cert):
        self.validate(permit,blob,cert)
        check(permit[0]["serial"]>self.serial,"stale sequence")
        self.serial=permit[0]["serial"]
        self.current=permit
        self.pending=None

    def dispatch(self,permit,blob,cert):
        self.validate(permit,blob,cert)
        check(self.current==permit and self.pending is None and self.published<self.clock,"inactive dispatch")
        self.pending=(self.clock,self.serial)
        return self.pending

    def publish(self,ticket,permit,blob,cert,output,sink):
        self.validate(permit,blob,cert)
        check(self.current==permit and self.pending==ticket==(self.clock,self.serial),"inactive publication")
        check(sink.write(output)==len(output),"incomplete sink write")
        self.pending=None
        self.published=self.clock
        return digest(output)


if __name__=="__main__":
    signer(read(Path(sys.argv[1])),sys.argv[2])
