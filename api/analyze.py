import sys
from pathlib import Path

from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import AnalysisRequest, build_results
from backend.vercel_handler import JsonHandler


class handler(JsonHandler):
    def do_POST(self) -> None:
        content_length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(content_length)
        try:
            request = AnalysisRequest.model_validate_json(body)
        except ValidationError as error:
            self.send_json(422, {"detail": jsonable_encoder(error.errors())})
            return

        self.send_json(200, build_results(request.profile))
