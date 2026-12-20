"""Run the unit's review page on a computer.

    python3 tools/review_server.py /Volumes/CARD/gig

Then open http://localhost:8000. Uses the same server and page as the unit.
"""
import pathlib
import sys
import time

src = pathlib.Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(src))
from webserver import Server  # noqa: E402

server = Server(sys.argv[1].rstrip("/"), str(src / "web"), 8000)
print("http://localhost:8000")
while True:
    if not server.poll():
        time.sleep(0.02)
