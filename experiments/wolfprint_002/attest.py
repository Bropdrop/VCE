"""Trusted local launcher. Only the measured workers receive the disposable holder seed."""
import hashlib
import json
import os
import pwd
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


def permissions(folder, credentials):
    # Open without creation, truncation or writes. Run with the workers' actual UID/GID.
    probe = """
import errno, json, os, sys
from pathlib import Path
values = []
for name in ("journal.db", "head.db"):
    for flag in (os.O_RDONLY, os.O_WRONLY):
        try:
            fd = os.open(Path(sys.argv[1]) / name, flag)
        except OSError as exc:
            values.append(errno.errorcode[exc.errno])
        else:
            os.close(fd)
            values.append("accessible")
print(json.dumps(values))
"""
    output = subprocess.check_output([sys.executable, "-I", "-c", probe, folder],
                                     env={}, text=True, **credentials)
    return json.loads(output)


def serve(image, host, folder, service_uid, mode):
    uid, gid = os.getuid(), os.getgid()
    credentials = {}
    if mode == "isolated":
        nobody = pwd.getpwnam("nobody")
        uid, gid = nobody.pw_uid, nobody.pw_gid
        if os.geteuid() != 0 or int(service_uid) in (0, uid):
            raise RuntimeError("hosted principal isolation unavailable")
        credentials = {"user": uid, "group": gid, "extra_groups": []}
    access = permissions(folder, credentials)
    if mode == "isolated" and access != ["EACCES"] * 4:
        raise RuntimeError("worker principal can access resource storage")
    authority, holder = keygen(), keygen()
    expected = measure(image)
    with ExitStack() as stack:
        directory = stack.enter_context(tempfile.TemporaryDirectory(dir="/tmp"))
        os.chmod(directory, 0o711)
        path = directory + "/attest"
        listener = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        listener.bind(path)
        os.chown(path, uid, gid)
        os.chmod(path, 0o600)
        listener.settimeout(10)
        listener.listen()
        workers = {}
        for name in ("enrolled", "sibling"):
            child = stack.enter_context(subprocess.Popen(
                [image, path], stdin=subprocess.PIPE, env={}, close_fds=True, **credentials))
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
              "enrolled_pid": enrolled, "uid": uid, "host": host, "service_uid": int(service_uid),
              "storage_probe": access})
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
