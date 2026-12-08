"""Server tests against a throwaway library. Run: python3 -m unittest discover -s tests"""
import io
import os
import tempfile
import unittest

DATA = tempfile.TemporaryDirectory()
os.environ["SINAN_DATA"] = DATA.name

from fastapi.testclient import TestClient  # noqa: E402
from pypdf import PdfWriter  # noqa: E402

import server  # noqa: E402

HEADERS = {"X-Sinan": "1"}


def blank_pdf(width=200):
    writer = PdfWriter()
    writer.add_blank_page(width, 200)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(server.app, base_url="http://127.0.0.1:8765")

    def importing(self, notes="", width=200, **form):
        response = self.client.post("/api/import", headers=HEADERS, data={"notes": notes, **form},
                                    files={"pdf": ("2310.10537v3.pdf", blank_pdf(width), "application/pdf")})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["id"]

    def test_rename_and_retopic(self):
        pid = self.importing(width=201, topic="quant")
        doc = self.client.get(f"/api/papers/{pid}").json()
        self.assertEqual(doc["title"], "2310.10537v3")
        saved = self.client.post(f"/api/papers/{pid}/save", headers=HEADERS,
                                 json={"revision": doc["revision"], "title": "  Micro   scaling ", "topic": " "})
        self.assertEqual(saved.status_code, 200)
        doc = self.client.get(f"/api/papers/{pid}").json()
        self.assertEqual((doc["title"], doc["topic"]), ("Micro scaling", "未分類"))
        empty = self.client.post(f"/api/papers/{pid}/save", headers=HEADERS, json={"revision": doc["revision"], "title": " "})
        self.assertEqual(empty.status_code, 400)
        stale = self.client.post(f"/api/papers/{pid}/save", headers=HEADERS, json={"revision": 0, "title": "X"})
        self.assertEqual(stale.status_code, 409)

    def test_messages_follow_interface_language(self):
        missing = self.client.get("/api/papers/999")
        self.assertEqual(missing.json()["detail"], "找不到論文。")
        self.client.cookies.set("sinan_lang", "en")
        try:
            self.assertEqual(self.client.get("/api/papers/999").json()["detail"], "Paper not found.")
            bad = self.client.post("/api/import", headers=HEADERS, files={"pdf": ("x.pdf", b"nope", "application/pdf")})
            self.assertEqual(bad.json()["detail"], "Choose a valid PDF.")
            forbidden = self.client.post("/api/edges", json={})
            self.assertEqual(forbidden.json()["detail"], "Use the local workspace for this action.")
        finally:
            self.client.cookies.clear()

    def test_summary_sources(self):
        gist = lambda text: server.parse_notes(text).gist  # noqa: E731
        self.assertEqual(gist("# T\n\n## 一句話重點\n中文重點。\n\n## 其他\nx"), "中文重點。")
        self.assertEqual(gist("# T\n\n## Background\nfirst\n\n## One-Sentence Summary ##\nEnglish gist."), "English gist.")
        self.assertEqual(gist("# T\n\n## one sentence summary\n\nlower case works"), "lower case works")
        self.assertEqual(gist('---\ntitle: T\nsummary: "From front matter."\n---\n## One-Sentence Summary\nignored'),
                         "From front matter.")
        self.assertEqual(gist("---\nsummary: >\n  Folded\n  summary.\ntags: [a]\n---\n# T"), "Folded summary.")
        self.assertEqual(gist("# Title\n\nIntro line\n\n## Method\nUses X."), "Uses X.")
        self.assertEqual(gist("Just one line."), "Just one line.")
        self.assertEqual(gist("---\ntitle: only\n---\n\nBody text."), "Body text.")
        self.assertEqual(gist("---\nnot closed\n# T\n\n## A\nx"), "x")

    def test_localize_templates(self):
        from messages import localize
        self.assertEqual(localize("模型請求失敗（HTTP 429），請檢查授權、方案額度與網路。", "en"),
                         "The model request failed (HTTP 429). Check authorization, plan usage and network.")
        self.assertEqual(localize("unknown text", "en"), "unknown text")
        self.assertEqual(localize("找不到論文。", "zh-TW"), "找不到論文。")


if __name__ == "__main__":
    unittest.main()
