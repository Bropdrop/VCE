"""Bounded loopback-only experiment transport. All security decisions use signed messages."""
from contextlib import contextmanager
import json
import socket
import socketserver
import threading

LIMIT = 64 * 1024


def read(stream):
    data = stream.readline(LIMIT + 1)
    if not data or len(data) > LIMIT or not data.endswith(b"\n"):
        raise EOFError("incomplete frame")
    return json.loads(data)


def encode(value):
    data = json.dumps(value, separators=(",", ":")).encode() + b"\n"
    if len(data) > LIMIT:
        raise ValueError("oversized frame")
    return data


def call(port, message):
    with socket.create_connection(("127.0.0.1", port), timeout=6) as sock:
        sock.settimeout(6)
        sock.sendall(encode(message))
        with sock.makefile("rb") as stream:
            return read(stream)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = False
    def __init__(self, handler, port=0):
        class Handle(socketserver.StreamRequestHandler):
            def handle(self):
                self.connection.settimeout(5)
                try:
                    reply = handler(read(self.rfile))
                    if reply is not None:
                        self.wfile.write(encode(reply))
                except (OSError, EOFError, ValueError, KeyError, TypeError):
                    return
        super().__init__(("127.0.0.1", port), Handle)


@contextmanager
def serving(handler, port=0):
    with Server(handler, port) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield server.server_address[1]
        finally:
            server.shutdown()
            thread.join()


class Link:
    def __init__(self, upstream):
        self.upstream, self.port, self.listener = upstream, 0, None
        self.lose_advance_reply = False
        self.hold_advance = None

    def forward(self, packet):
        response = call(self.upstream, packet)
        if self.hold_advance and packet["data"]["kind"] == "advance":
            arrived, release = self.hold_advance
            arrived.set()
            if not release.wait(timeout=4):
                return None
        if self.lose_advance_reply and packet["data"]["kind"] == "advance":
            return None
        return response

    def connect(self):
        self.listener = serving(self.forward, self.port)
        self.port = self.listener.__enter__()

    def disconnect(self):
        if self.listener:
            self.listener.__exit__(None, None, None)
            self.listener = None
