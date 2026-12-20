"""A very small web server for reviewing logs from a phone.

Serves the review page (web/index.html), a list of outings and the logged
files themselves. It handles one request at a time: call poll() often.

Pure sockets, so it also runs on a computer for working on the page:
    python3 tools/review_server.py <folder holding outing folders>
"""
import json
import os
import socket

_TYPES = {
    "html": "text/html; charset=utf-8",
    "json": "application/json",
    "csv": "text/csv",
    "txt": "text/plain",
    "bin": "application/octet-stream",
}
_LOG_FILES = ("meta.json", "events.csv", "strokes.csv", "gps.txt", "imu.bin")
_MAX_OUTINGS = 40


def _size(path):
    try:
        return os.stat(path)[6]
    except OSError:
        return None


class Server:
    def __init__(self, log_root, web_dir="web", port=80):
        self.log_root = log_root
        self.web_dir = web_dir
        self.requests = 0
        self._buf = bytearray(4096)
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("0.0.0.0", port))
        self._sock.listen(4)
        self._sock.settimeout(0)

    def stop(self):
        self._sock.close()

    def poll(self):
        """Answer one waiting request, if there is one."""
        try:
            conn, _ = self._sock.accept()
        except OSError:
            return False
        try:
            conn.settimeout(5)
            self._handle(conn)
        except OSError:
            pass  # the phone went away mid-request
        finally:
            conn.close()
        self.requests += 1
        return True

    def _handle(self, conn):
        request = b""
        while b"\r\n\r\n" not in request and len(request) < 4096:
            part = conn.recv(1024)
            if not part:
                break
            request += part
        words = request.split(b" ", 2)
        if len(words) < 3 or words[0] != b"GET":
            return self._text(conn, "405 Method Not Allowed", "GET only")
        path = words[1].decode().split("?")[0]
        if path == "/":
            return self._file(conn, self.web_dir + "/index.html")
        if path == "/api/outings":
            return self._outings(conn)
        parts = path.split("/")
        # /log/<outing number>/<file name>
        if len(parts) == 4 and parts[1] == "log" and parts[2].isdigit() and parts[3] in _LOG_FILES:
            name = "gig-%s-%s" % (parts[2], parts[3])
            return self._file(conn, "%s/%s/%s" % (self.log_root, parts[2], parts[3]), name)
        self._text(conn, "404 Not Found", "Not found")

    def _head(self, conn, status, content_type, length, extra=""):
        conn.sendall(
            (
                "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
                "Cache-Control: no-store\r\nConnection: close\r\n%s\r\n" % (status, content_type, length, extra)
            ).encode()
        )

    def _text(self, conn, status, text, content_type="text/plain"):
        body = text.encode()
        self._head(conn, status, content_type, len(body))
        conn.sendall(body)

    def _file(self, conn, path, download_name=None):
        size = _size(path)
        if size is None:
            return self._text(conn, "404 Not Found", "Not found")
        extra = ""
        if download_name and not path.endswith(".csv") and not path.endswith(".json"):
            extra = 'Content-Disposition: attachment; filename="%s"\r\n' % download_name
        self._head(conn, "200 OK", _TYPES.get(path.rsplit(".", 1)[-1], "application/octet-stream"), size, extra)
        view = memoryview(self._buf)
        with open(path, "rb") as f:
            while True:
                n = f.readinto(self._buf)
                if not n:
                    break
                conn.sendall(view[:n])

    def _outings(self, conn):
        """Newest first: number, the events file and the size of each file."""
        try:
            numbers = sorted((n for n in os.listdir(self.log_root) if n.isdigit()), reverse=True)
        except OSError:
            numbers = []
        outings = []
        for number in numbers[:_MAX_OUTINGS]:
            folder = "%s/%s" % (self.log_root, number)
            try:
                with open(folder + "/events.csv") as f:
                    events = f.read()
            except OSError:
                events = ""
            files = {}
            for name in _LOG_FILES:
                size = _size(folder + "/" + name)
                if size is not None:
                    files[name] = size
            outings.append({"n": number, "events": events, "files": files})
        self._text(conn, "200 OK", json.dumps({"outings": outings, "more": len(numbers) > _MAX_OUTINGS}), _TYPES["json"])
