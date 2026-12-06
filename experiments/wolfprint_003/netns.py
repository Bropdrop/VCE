"""Private loopback namespace for this fixture. No host-namespace filtering entry point."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
from .transport import call, encode, read, serving


def kernel(*args):
    return subprocess.check_output(args, text=True, timeout=5)


def main():
    parent, bridge = sys.argv[1:]
    private = os.readlink("/proc/self/ns/net")
    if private == parent or [x["ifname"] for x in json.loads(kernel("ip","-j","link","show"))] != ["lo"]:
        raise RuntimeError("requires a new loopback-only network namespace")
    kernel("ip","link","set","dev","lo","up")
    with ExitStack() as stack:
        tmp = stack.enter_context(tempfile.TemporaryDirectory())
        os.environ["XTABLES_LOCKFILE"] = str(Path(tmp)/"xtables.lock")
        def forward(packet):
            with socket.socket(socket.AF_UNIX) as sock:
                sock.settimeout(5)
                sock.connect(bridge)
                sock.sendall(encode(packet))
                with sock.makefile("rb") as stream:
                    return read(stream)
        ports = {s:stack.enter_context(serving(forward)) for s in ("source","destination")}
        rule = ["-d","127.0.0.1","-o","lo","-p","tcp","--dport",str(ports["source"]),
                "-j","REJECT","--reject-with","tcp-reset"]
        def snapshot():
            sockets = {}
            for line in Path("/proc/net/tcp").read_text().splitlines()[1:]:
                cols = line.split()
                port = int(cols[1].split(":")[1],16)
                if cols[3] == "0A" and port in ports.values():
                    sockets[str(port)] = int(cols[9])
            rules = [line for line in kernel("iptables-save","-c","-t","filter").splitlines()
                     if re.match(r"^\[\d+:\d+\] -A OUTPUT ",line)]
            return dict(namespace=private,parent=parent,interfaces=["lo"],ports=ports,listeners=sockets,rules=rules)
        print(json.dumps(snapshot()),flush=True)
        for line in sys.stdin:
            op, *args = json.loads(line)
            if op=="call":
                site, packet = args
                try:
                    result = {"reply":call(ports[site],packet)}
                except ConnectionRefusedError:
                    result = {"error":"ConnectionRefusedError"}
            else:
                if op=="cut":
                    kernel("iptables","-w","2","-I","OUTPUT",*rule)
                elif op=="heal":
                    kernel("iptables","-w","2","-D","OUTPUT",*rule)
                elif op!="snapshot":
                    raise ValueError("unknown control")
                result = snapshot()
            print(json.dumps(result),flush=True)


if __name__=="__main__":
    main()
