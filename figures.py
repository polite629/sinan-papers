"""Render PDF pages locally. PDFium calls must be serialized within a process."""
from io import BytesIO
from threading import Lock

import pypdfium2 as pdfium

_render_lock = Lock()


def render_png(pdf, page_number, box=None):
    with _render_lock:
        with pdfium.PdfDocument(pdf) as document:
            if not 1 <= page_number <= len(document):
                raise ValueError("PDF 頁碼超出範圍。")
            page = document[page_number - 1]
            try:
                w, h = page.get_size()
                scale = min(3, (2200 if box else 1250) / max(w, h))
                bitmap = page.render(scale=scale)
                try:
                    picture = bitmap.to_pil().copy()
                finally:
                    bitmap.close()
            finally:
                page.close()
    if box:
        x0, y0, x1, y1 = box
        w, h = picture.size
        picture = picture.crop((int(w*x0), int(h*y0), min(w, max(int(w*x0)+1, round(w*x1))),
                                min(h, max(int(h*y0)+1, round(h*y1)))))
    file = BytesIO()
    picture.save(file, format="PNG")
    return file.getvalue()
