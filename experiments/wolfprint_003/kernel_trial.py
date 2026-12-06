"""Exercise the real native gate through two still-listening, kernel-partitioned routes."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import socketserver
import subprocess
import sys
import tempfile
import threading

from wolfalibi.wolfprint_gate import hashed
from .transport import call, encode, read
from .trial import Fixture, save


@contextmanager
def bridge_server(path, upstream):
    class Bridge(socketserver.StreamRequestHandler):
        def handle(self):
            self.request.settimeout(5)
            self.wfile.write(encode(call(upstream,read(self.rfile))))
    with socketserver.ThreadingUnixStreamServer(str(path), Bridge) as server:
        t=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.02})
        t.start()
        try:
            yield
        finally:
            server.shutdown()
            t.join()


@contextmanager
def namespace(bridge):
    # Only the router changes namespaces. Issuer, resource, witness and workers keep their UIDs.
    hosted = os.environ.get("GITHUB_ACTIONS")=="true"
    command = (["sudo","-n","--","unshare","--net"] if hosted else
               ["unshare","--user","--map-current-user","--keep-caps","--net"])
    command += [sys.executable,"-m","experiments.wolfprint_003.netns",
                os.readlink("/proc/self/ns/net"),str(bridge)]
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        def receive():
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("kernel partition facility unavailable")
            return json.loads(line)
        def issue(*msg):
            print(json.dumps(msg),file=proc.stdin,flush=True)
            return receive()
        try:
            yield receive(),issue
        finally:
            proc.stdin.close()
            if proc.wait(timeout=10):
                raise RuntimeError("kernel partition fixture failed")


def generate_kernel(output,pin_path):
    output.mkdir()
    with tempfile.TemporaryDirectory(dir="/tmp") as build, tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        os.chmod(build,0o711)
        binary=Path(build)/"worker"
        source=Path(__file__).resolve().parents[1]/"wolfprint_002"/"worker.c"
        subprocess.run(["cc","-O2","-Wall","-Wextra","-Werror",str(source),"-lcrypto","-o",str(binary)],check=True)
        root=Path(tmp)
        f=Fixture(stack,root,binary)
        save(pin_path,hashed(f.policy))
        bridge=root/"witness.sock"
        stack.enter_context(bridge_server(bridge,f.links["source"].upstream))
        first,issue=stack.enter_context(namespace(bridge))
        def exchange(site,msg):
            entry = dict(request=msg)
            f.trace.exchanges.append(entry)
            result=issue("call",site,msg)
            entry.update(result)
            if "error" in result:
                raise ConnectionRefusedError("kernel cut")
            return result["reply"]
        f.gate.exchange=exchange
        f.case("kernel-source-publish","source",f.request("source",1))
        pending=f.request("source",1)
        before=issue("cut")
        for site in ("source","destination"):
            f.case("kernel-alive-"+site,site,{"kind":"ping"})
        f.case("kernel-cut","source",f.request("source",1))
        after=issue("snapshot")
        f.case("kernel-destination-ready","destination",{"kind":"recover"})
        f.case("kernel-move","destination",f.order("move",1,in_flight=hashed(pending)))
        f.case("kernel-destination-publish","destination",f.request("destination",2))
        healed=issue("heal")
        f.case("kernel-retired-source","source",pending)
        f.case("kernel-healed-recovery","source",{"kind":"recover"})
        f.report(output)
        save(output/"network.json",dict(initial=first,cut=before,after=after,healed=healed))
