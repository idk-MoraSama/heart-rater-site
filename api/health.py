import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.vercel_handler import JsonHandler


class handler(JsonHandler):
    def do_GET(self) -> None:
        self.send_json(200, {"status": "ok"})
