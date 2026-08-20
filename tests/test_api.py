from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def available_port() -> int:
    with socket.socket() as server_socket:
        server_socket.bind(("127.0.0.1", 0))
        return server_socket.getsockname()[1]


class ApiWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = available_port()
        cls.base_url = "http://127.0.0.1:" + str(cls.port)
        cls.database_file = tempfile.mktemp(suffix=".sqlite3")

        environment = os.environ.copy()
        environment["BTC_DB_PATH"] = cls.database_file
        environment.pop("BTC_ETHICS_APPROVED", None)

        startup = None
        if sys.platform == "win32":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        cls.server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
                "--log-level",
                "warning",
            ],
            cwd=ROOT,
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            startupinfo=startup,
        )

        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                status, _body = cls.request("GET", "/api/health")
                if status == 200:
                    return
            except OSError:
                pass
            time.sleep(0.2)

        cls.server.terminate()
        raise RuntimeError("Test server did not start")

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        try:
            cls.server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            cls.server.kill()

        if os.path.exists(cls.database_file):
            os.remove(cls.database_file)

    @classmethod
    def request(cls, method: str, path: str, payload: dict | None = None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = Request(
            cls.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urlopen(request, timeout=90) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def create_session(self) -> str:
        payload = {
            "participant_code": "API_TEST",
            "record_type": "self_test",
            "local_storage_ack": True,
            "pre_answers": {},
        }
        status, body = self.request("POST", "/api/sessions", payload)
        self.assertEqual(status, 201)
        return json.loads(body)["session_id"]

    def test_prediction_is_logged_and_exported(self):
        session_id = self.create_session()
        payload = {
            "session_id": session_id,
            "image_id": "coffee",
            "transform_type": "brightness",
            "severity": 0.4,
            "parameters": {},
            "attempt_no": 1,
            "elapsed_ms": 1200,
        }
        status, body = self.request("POST", "/api/predict", payload)
        self.assertEqual(status, 200)

        prediction = json.loads(body)
        self.assertEqual(len(prediction["current"]), 3)
        self.assertTrue(
            prediction["transformed_image"].startswith("data:image/jpeg;base64,")
        )

        status, body = self.request("GET", "/api/history/" + session_id)
        self.assertEqual(status, 200)
        attempts = json.loads(body)["attempts"]
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0]["transform_type"], "brightness")

        export_path = (
            "/api/export/attempts?record_type=self_test&session_id=" + session_id
        )
        status, body = self.request("GET", export_path)
        exported = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("confidence_drop_pp", exported)
        self.assertIn("brightness", exported)

    def test_participant_mode_requires_explicit_ethics_flag(self):
        payload = {
            "participant_code": "P001",
            "record_type": "approved_participant",
            "local_storage_ack": True,
            "pre_answers": {},
        }
        status, _body = self.request("POST", "/api/sessions", payload)
        self.assertEqual(status, 403)

    def test_invalid_transform_is_rejected(self):
        session_id = self.create_session()
        payload = {
            "session_id": session_id,
            "image_id": "cat",
            "transform_type": "unknown",
            "severity": 0.5,
            "parameters": {},
            "attempt_no": 1,
            "elapsed_ms": 10,
        }
        status, _body = self.request("POST", "/api/predict", payload)
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
