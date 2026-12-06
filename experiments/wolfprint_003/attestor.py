"""Measure direct Linux child processes and sign per-request evidence on a private pipe."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import pwd
import socket
import struct
import subprocess
import sys
import tempfile
import uuid

from alibi import Signer
from wolfalibi.wolfprint_gate import hashed, signed
from experiments.wolfprint_002.wire import keygen, pub


def sha(data):
    return hashlib.sha256(data).hexdigest()


def observe(peer, proc, source_hash, boot):
    pid, uid, gid = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    if pid != proc.pid or proc.poll() is not None:
        raise RuntimeError("dead or unexpected peer")
    base = Path("/proc") / str(pid)
    start_ticks = int((base/"stat").read_text().rsplit(")", 1)[1].split()[19])
    return dict(pid=pid, uid=uid, gid=gid, boot_id=boot, start_ticks=start_ticks,
                exe_sha256=sha((base/"exe").read_bytes()), argv_sha256=sha((base/"cmdline").read_bytes()),
                source_sha256=source_hash)


def main():
    binary, run, mode = sys.argv[1:]
    source = Path(__file__).resolve().parents[1] / "wolfprint_002" / "worker.c"
    source_hash, exe = sha(source.read_bytes()), sha(Path(binary).read_bytes())
    boot = str(uuid.UUID(hex=sha((run + Path("/proc/sys/kernel/random/boot_id").read_text()).encode())[:32]))
    authority, holder = Signer(), keygen()
    credentials = {}
    uid, gid = os.getuid(), os.getgid()
    if mode == "isolated":
        account = pwd.getpwnam("nobody")
        uid, gid = account.pw_uid, account.pw_gid
        if os.geteuid() != 0:
            raise RuntimeError("privileged UID drop unavailable")
        credentials = dict(user=uid, group=gid, extra_groups=[])
    with ExitStack() as stack:
        directory = stack.enter_context(tempfile.TemporaryDirectory(dir="/tmp"))
        os.chmod(directory, 0o711)
        address = directory + "/peer"
        listener = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        listener.bind(address)
        os.chown(address, uid, gid)
        os.chmod(address, 0o600)
        listener.listen()
        listener.settimeout(8)
        workers = {}
        for role in ("enrolled", "sibling"):
            child = stack.enter_context(subprocess.Popen([binary, address], stdin=subprocess.PIPE,
                                                         env={}, close_fds=True, **credentials))
            stack.callback(child.kill)
            child.stdin.write(holder.private_bytes_raw())
            child.stdin.close()
            conn, _ = listener.accept()
            stack.enter_context(conn)
            conn.settimeout(8)
            peer = observe(conn, child, source_hash, boot)
            if (peer["exe_sha256"], peer["uid"], peer["gid"]) != (exe, uid, gid):
                raise RuntimeError("launch measurement")
            workers[role] = child, conn, peer
        print(json.dumps(dict(peer=workers["enrolled"][2], holder=pub(holder),
                              attestor=authority.pub.hex())), flush=True)
        for line in sys.stdin:
            item = json.loads(line)
            child, conn, enrolled = workers[item["actor"]]
            peer = observe(conn, child, source_hash, boot)
            message = hashed(["request", item["request"]])
            conn.sendall(bytes.fromhex(message))
            proof = conn.recv(65)
            if len(proof) != 64 or peer != enrolled or observe(conn, child, source_hash, boot) != peer:
                raise RuntimeError("live peer changed")
            body = dict(request=message, peer=peer, proof=proof.hex())
            print(json.dumps(signed(authority, "peer", body)), flush=True)


if __name__ == "__main__":
    main()
