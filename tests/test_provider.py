"""AI provider settings and the OpenAI-compatible client. Run: python3 -m unittest discover -s tests"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Never touch a real library, even when SINAN_DATA is set in the shell.
os.environ["SINAN_DATA"] = tempfile.mkdtemp(prefix="sinan-test-")

import httpx  # noqa: E402

import connection  # noqa: E402

CLEAN_ENV = {"OPENAI_API_KEY": "", "OPENAI_BASE_URL": "", "SINAN_MODEL": ""}


class ProviderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for target in (patch.object(connection, "ROOT", self.root), patch.dict(os.environ, CLEAN_ENV)):
            target.start()
            self.addCleanup(target.stop)
        self.requests = []

    def reply(self, status=200, payload=None):
        def fake_post(url, json=None, headers=None, timeout=None):
            self.requests.append({"url": url, "json": json, "headers": headers})
            body = payload if payload is not None else {"choices": [{"message": {"content": "OK"}}]}
            return httpx.Response(status, json=body, request=httpx.Request("POST", url))
        return patch.object(connection.httpx, "post", fake_post)

    def test_defaults_to_chatgpt_without_settings(self):
        status = connection.status()
        self.assertEqual((status["provider"], status["enabled"]), ("chatgpt", False))
        with self.assertRaisesRegex(ValueError, "AI 連線"):
            connection.generate("task", "material")

    def test_api_settings_round_trip(self):
        connection.configure("api", "https://openrouter.ai/api/v1/", "sk-secret", "openai/gpt-4o")
        status = connection.status()
        self.assertEqual((status["provider"], status["enabled"], status["model"], status["has_key"]),
                         ("api", True, "openai/gpt-4o", True))
        self.assertEqual(status["base_url"], "https://openrouter.ai/api/v1")
        self.assertNotIn("sk-secret", json.dumps(status))
        # A blank key keeps the saved one; clear_key removes it.
        connection.configure("api", "https://openrouter.ai/api/v1", "", "other")
        self.assertEqual(connection.api_settings()["api_key"], "sk-secret")
        connection.configure("api", clear_key=True)
        self.assertEqual(connection.api_settings()["api_key"], "")

    def test_rejects_bad_settings(self):
        with self.assertRaisesRegex(ValueError, "http"):
            connection.configure("api", "ftp://x", "", "m")
        with self.assertRaisesRegex(ValueError, "模型"):
            connection.configure("api", "https://api.openai.com/v1", "k", "")

    def test_environment_is_used_but_not_saved(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-env", "SINAN_MODEL": "gpt-env",
                                     "OPENAI_BASE_URL": "http://localhost:11434/v1/"}):
            self.assertEqual(connection.active_provider(), "api")
            self.assertEqual(connection.api_settings(), {"base_url": "http://localhost:11434/v1",
                                                         "api_key": "sk-env", "model": "gpt-env"})
            connection.configure("api", model="saved-model")
            saved = (self.root / "provider.json").read_text()
            self.assertNotIn("sk-env", saved)
            self.assertEqual(connection.api_settings()["model"], "saved-model")
            self.assertEqual(connection.api_settings()["api_key"], "sk-env")

    def test_chat_completion_request(self):
        connection.configure("api", "http://localhost:11434/v1", "", "llama3.1")
        with self.reply():
            self.assertEqual(connection.generate("Summarize.", {"a": "論文"}, "en"), "OK")
        request = self.requests[0]
        self.assertEqual(request["url"], "http://localhost:11434/v1/chat/completions")
        self.assertEqual(request["headers"], {})
        self.assertEqual(request["json"]["model"], "llama3.1")
        system, user = request["json"]["messages"]
        self.assertTrue(system["content"].startswith("Write in English.") and system["content"].endswith("Summarize."))
        self.assertEqual(json.loads(user["content"]), {"a": "論文"})
        connection.configure("api", api_key="sk-1")
        with self.reply():
            connection.generate("t", "plain text")
        self.assertEqual(self.requests[1]["headers"], {"Authorization": "Bearer sk-1"})
        self.assertEqual(self.requests[1]["json"]["messages"][1]["content"], "plain text")

    def test_api_errors_are_readable(self):
        connection.configure("api", "https://api.openai.com/v1", "k", "nope")
        with self.reply(404, {"error": {"message": "The model `nope` does not exist"}}):
            with self.assertRaisesRegex(ValueError, r"HTTP 404.*nope"):
                connection.generate("t", "m")
        with self.reply(200, {"choices": [{"message": {"content": None}}]}):
            with self.assertRaisesRegex(ValueError, "完整結果"):
                connection.generate("t", "m")


if __name__ == "__main__":
    unittest.main()
