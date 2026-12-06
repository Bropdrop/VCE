"""Trusted local launcher. Only the measured workers receive the disposable holder seed."""
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
from contextlib import ExitStack

from .wire import digest, keygen, pub, sign


def measure(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def emit(value):
    print(json.dumps(value), flush=True)


def serve(image, host):
    authority, holder = keygen(), keygen()
    expected = measure(image)
    with ExitStack() as stack:
        path = stack.enter_context(tempfile.TemporaryDirectory()) + "/attest"
        listener = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        listener.bind(path)
        listener.settimeout(10)
        listener.listen()
        workers = {}
        for name in ("enrolled", "sibling"):
            child = stack.enter_context(subprocess.Popen(
                [image, path], stdin=subprocess.PIPE, env={}, close_fds=True))
            # Register cleanup before accepting so a failed startup cannot hang wait().
            stack.callback(child.kill)
            child.stdin.write(holder.private_bytes_raw())
            child.stdin.close()
            peer, _ = listener.accept()
            stack.enter_context(peer)
            peer.settimeout(10)
            workers[name] = (child, peer)
        enrolled = workers["enrolled"][0].pid
        emit({"attestor": pub(authority), "holder": pub(holder), "image": expected,
              "enrolled_pid": enrolled, "uid": os.getuid(), "host": host})
        for line in sys.stdin:
            item = json.loads(line)
            child, peer = workers[item["worker"]]
            if child.poll() is not None:
                raise RuntimeError("measured worker exited")
            pid, uid, gid = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            measured = measure(f"/proc/{pid}/exe")
            challenge = digest(["request", item["request"]])
            peer.sendall(bytes.fromhex(challenge))
            response = peer.recv(65)
            if len(response) != 64 or child.poll() is not None or pid != child.pid:
                raise RuntimeError("lost live worker binding")
            evidence = {"request": challenge, "pid": pid, "uid": uid, "gid": gid,
                        "host": host, "image": measured, "proof": response.hex()}
            emit({"attestation": sign(authority, "peer", evidence), "proof": response.hex()})


if __name__ == "__main__":
    serve(*sys.argv[1:])
