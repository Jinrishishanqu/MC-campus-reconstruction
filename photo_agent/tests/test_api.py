import base64
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import os
from threading import Thread
from unittest.mock import patch

from PIL import Image

from photo_agent.api import Client, APIError, Budget, obj, STR, INT, enum, endpoint, parse
from photo_agent.tests.test_intake import PrivateCase, picture

RULE = obj(action=enum("hold", "measure"), evidence=INT, reason=STR)
DECISION = {"action": "hold", "reason": "待补", "evidence": 1}


@contextmanager
def responder(callback):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, response = callback(self.path, payload)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(.02,))
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/v1/"
        finally:
            server.shutdown()
            thread.join()


def response(answer):
    return 200, {"status": "completed", "output": [
        {"type": "reasoning"}, {"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(answer)}]}]}


def chat(answer):
    return 200, {"choices": [{"message": {"content": json.dumps(answer)}, "finish_reason": "stop"}]}


class API(PrivateCase):
    def test_real_http_contract(self):
        path = self.folder / "test.jpg"
        picture(path, 5)
        for name, wrap in [("responses", response), ("chat", chat)]:
            requests = []
            def handle(url, body):
                requests.append(body)
                return wrap(DECISION)
            with responder(handle) as base:
                client = Client(self.s, name, share=True, model="test", url=base+name, calls=1)
                for _ in range(2):
                    self.assertEqual(client.ask("plan", RULE, "test", [("one", path.read_bytes())]), DECISION)
                with self.assertRaises(Budget):
                    client.ask("review", RULE, "different")
            self.assertEqual(len(requests), 1)
            data = requests[0]
            if name == "responses":
                self.assertIs(data["store"], False)
                self.assertEqual(data["text"]["format"]["schema"], RULE)
                url = data["input"][0]["content"][-1]["image_url"]
            else:
                url = data["messages"][1]["content"][-1]["image_url"]["url"]
            with Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))) as image:
                self.assertFalse(image.getexif())

    def test_fail_closed(self):
        for status, bad in [(200, response(dict(DECISION, action="run_shell"))[1]),
                            (200, {"status": "incomplete"}), (401, {"error": "secret"}), (302, {})]:
            with responder(lambda p, b: (status, bad)) as base:
                c = Client(self.s, "responses", share=True, model="test", url=base)
                with self.assertRaises(APIError) as ctx:
                    c.ask("review", RULE, "test")
                self.assertNotIn("secret", str(ctx.exception))
        with patch("photo_agent.api.request", side_effect=TimeoutError):
            with self.assertRaises(APIError):
                c.ask("review", RULE, "test")
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM responses").fetchone()[0], 0)

    def test_key_isolation_and_consent(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "private", "CAMPUS_API_KEY": ""}):
            with self.assertRaises(ValueError):
                Client(self.s, "responses", share=True, url="https://external.invalid/v1", model="a")
            with self.assertRaises(ValueError):
                Client(self.s, "responses", share=False, model="a")
        for bad in ["http://example.org/", "https://a:b@example.org/", "https://example.org/?key=1"]:
            with self.assertRaises(ValueError):
                endpoint(bad)
        for wrong in [dict(DECISION, extra=1), dict(DECISION, evidence=False), dict(DECISION, evidence=1.1)]:
            with self.assertRaises(ValueError):
                parse(json.dumps(wrong), RULE)
