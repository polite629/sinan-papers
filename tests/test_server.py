"""Server tests against a throwaway library. Run: python3 -m unittest discover -s tests"""
import io
import os
import tempfile
import unittest

# Windows keeps the SQLite file locked until exit, so cleanup may fail there.
DATA = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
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

    def test_model_calls_follow_interface_language(self):
        from unittest.mock import patch
        pid = self.importing(width=202)
        server.edit(pid, server.Change(revision=0, source="x"))
        with server.db() as c:
            c.execute("UPDATE pages SET original='Some text' WHERE paper=?", (pid,))
        calls = []

        def fake(task, material, lang="zh-TW"):
            calls.append((task, lang))
            return "# T\n\n## One-Sentence Summary\nok"
        with patch.object(server.ai, "generate", fake):
            self.client.cookies.set("sinan_lang", "en")
            try:
                self.assertEqual(self.client.post(f"/api/papers/{pid}/analyze", headers=HEADERS).status_code, 200)
                self.assertEqual(self.client.post(f"/api/papers/{pid}/translate/1", headers=HEADERS).status_code, 200)
            finally:
                self.client.cookies.clear()
            self.assertEqual(self.client.post("/api/ask", headers=HEADERS, json={"ids": [pid], "question": "q"}).status_code, 200)
        self.assertTrue(calls[0][0].startswith(server.prompt_file("en").read_text(encoding="utf-8")[:40]))
        self.assertEqual([lang for _, lang in calls], ["en", "en", "zh-TW", "zh-TW"])
        self.assertIn("into English", calls[1][0])
        self.assertEqual(self.client.get(f"/api/papers/{pid}").json()["notes"]["gist"], "ok")

    def test_export_zip_and_markdown(self):
        import zipfile
        notes = ("---\nsummary: front\n---\n# Paper: A/B?\n\n## One-Sentence Summary\nGist A [p.2].\n\n"
                 "[[fig:2]]\n\n[[fig:9]]\n\n```\n[[fig:2]] stays in code\n```\n")
        a = self.importing(notes, width=210, title="Paper: A/B?", topic="T")
        b = self.importing("# B\n\n## 一句話重點\nGist B", width=211, title="CON", topic="T")
        outside = self.importing("x", width=212, title="Outside", topic="Other")
        self.assertEqual(self.client.post(f"/api/papers/{a}/figures/2", headers=HEADERS,
                                          json={"page": 1, "box": [0, 0, 0.5, 0.5]}).status_code, 200)
        self.client.post(f"/api/papers/{a}/save", headers=HEADERS, json={"revision": 0, "personal": "my view"})
        for src, dst, kind in ((b, a, "延伸方法"), (a, outside, "引用")):
            self.client.post("/api/edges", headers=HEADERS, json={"src": src, "dst": dst, "kind": kind, "reason": "because"})
        self.client.cookies.set("sinan_lang", "en")
        try:
            response = self.client.post("/api/export", headers=HEADERS,
                                        json={"ids": [a, b], "format": "zip", "include_pdf": True})
            merged = self.client.post("/api/export", headers=HEADERS, json={"ids": [a, b], "format": "markdown",
                                                                               "include_personal": False})
        finally:
            self.client.cookies.clear()
        self.assertEqual(response.headers["content-type"], "application/zip")
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        names = set(archive.namelist())
        self.assertTrue({"index.md", "Paper A B.md", "_CON.md", "figures/Paper A B/fig-2.png",
                         "pdfs/Paper A B.pdf", "pdfs/_CON.pdf"} <= names, names)
        text = archive.read("Paper A B.md").decode()
        self.assertTrue(text.startswith('---\ntitle: "Paper: A/B?"\ntopic: "T"\nsummary: "front"'), text[:80])
        self.assertEqual(text.count("---\n"), 2, "original front matter replaced")
        self.assertIn("![Figure 2 · PDF p.1](figures/Paper%20A%20B/fig-2.png)", text)
        self.assertIn("*Figure 9 (figure not cropped yet)*", text)
        self.assertIn("[[fig:2]] stays in code", text)
        self.assertIn("[p.2](pdfs/Paper%20A%20B.pdf#page=2)", text)
        self.assertIn("## Personal notes\n\nmy view", text)
        self.assertIn("- ← [CON](_CON.md) · 延伸方法 (extends method): because", text)
        self.assertIn("- → Outside · 引用 (cites): because", text)
        index = archive.read("index.md").decode()
        self.assertIn("- [Paper: A/B?](Paper%20A%20B.md): front", index)
        body = merged.text
        self.assertIn("- CON → Paper: A/B? · 延伸方法 (extends method): because", body)
        self.assertNotIn("Outside", body)
        self.assertEqual(body.count("# Paper: A/B?"), 1, "duplicate title removed")
        self.assertIn("*[Figure 2 · PDF p.1]*", body)
        self.assertNotIn("my view", body)
        self.assertEqual(self.client.post("/api/export", headers=HEADERS, json={"ids": [9999], "format": "zip"}).status_code, 404)

    def test_localize_templates(self):
        from messages import localize
        self.assertEqual(localize("模型請求失敗（HTTP 429），請檢查授權、方案額度與網路。", "en"),
                         "The model request failed (HTTP 429). Check authorization, plan usage and network.")
        self.assertEqual(localize("unknown text", "en"), "unknown text")
        self.assertEqual(localize("找不到論文。", "zh-TW"), "找不到論文。")


if __name__ == "__main__":
    unittest.main()
