"""Smoke-test a running Sinan at http://127.0.0.1:8765 (for example a packaged build): the page,
static files, PDF import, figure cropping through PDFium, and export. Uses a fresh library.
  python scripts/smoke_test.py"""
import io
import sys
import time
import zipfile

import httpx
from pypdf import PdfWriter

base = "http://127.0.0.1:8765"
for _ in range(180):  # up to 90 s: antivirus may scan a new executable first
    try:
        httpx.get(base, timeout=1)
        break
    except httpx.HTTPError:
        time.sleep(0.5)
else:
    sys.exit("server did not start")
h = {"X-Sinan": "1"}
page = httpx.get(base)
assert page.status_code == 200 and "Sinan" in page.text, page.status_code
assert httpx.get(base + "/static/vendor/katex/katex.min.js").status_code == 200
assert "One-Sentence Summary" in httpx.get(base + "/static/prompt.en.md").text
w = PdfWriter(); w.add_blank_page(300, 300); buf = io.BytesIO(); w.write(buf)
r = httpx.post(base + "/api/import", headers=h, files={"pdf": ("smoke.pdf", buf.getvalue(), "application/pdf")},
               data={"title": "Smoke", "notes": "# Smoke\n\n## One-Sentence Summary\nworks\n\n[[fig:1]]", "topic": "smoke"})
assert r.status_code == 200, r.text
pid = r.json()["id"]
r = httpx.post(f"{base}/api/papers/{pid}/figures/1", headers=h, json={"page": 1, "box": [0, 0, 1, 1]})
assert r.status_code == 200, r.text
assert httpx.get(f"{base}/api/papers/{pid}/preview/1").headers["content-type"] == "image/png"
r = httpx.post(base + "/api/export", headers=h, json={"ids": [pid], "format": "zip"})
names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
assert "figures/Smoke/fig-1.png" in names, names
print("smoke test passed:", sorted(names))
