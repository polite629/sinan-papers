import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import sqlite3
import webbrowser
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

import httpx
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, Field
from pypdf import PdfReader

import connection as ai
import exporter
from figures import render_png
from messages import language, localize

BASE = Path(__file__).resolve().parent
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@contextmanager
def db():
    con = sqlite3.connect(ai.ROOT / "papers.sqlite3", timeout=20)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


with db() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS papers(id INTEGER PRIMARY KEY, hash TEXT UNIQUE, title TEXT, topic TEXT,
      pdf BLOB, notes TEXT, personal TEXT DEFAULT '', revision INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS pages(paper INTEGER REFERENCES papers, n INTEGER, original TEXT,
      translation TEXT DEFAULT '', PRIMARY KEY(paper,n));
    CREATE TABLE IF NOT EXISTS figures(paper INTEGER REFERENCES papers, label TEXT, page INTEGER,
      box TEXT, image BLOB, PRIMARY KEY(paper,label));
    CREATE TABLE IF NOT EXISTS edges(id INTEGER PRIMARY KEY, src INTEGER REFERENCES papers,
      dst INTEGER REFERENCES papers, kind TEXT, reason TEXT, UNIQUE(src,dst,kind));
    """)


@app.middleware("http")
async def local_only(req, call):
    if req.headers.get("host") != "127.0.0.1:8765":
        return JSONResponse({"detail": localize("請使用 http://127.0.0.1:8765", language(req))}, 403)
    if req.method == "POST" and (req.headers.get("x-sinan") != "1" or
                                 req.headers.get("origin", ai.ORIGIN) != ai.ORIGIN):
        return JSONResponse({"detail": localize("請從本機工作區操作。", language(req))}, 403)
    res = await call(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["Referrer-Policy"] = "no-referrer"
    res.headers["X-Content-Type-Options"] = "nosniff"
    return res


@app.exception_handler(ValueError)
async def invalid(req, error):
    return JSONResponse({"detail": localize(str(error), language(req))}, 400)


@app.exception_handler(StarletteHTTPException)
async def http_error(req, error):
    return JSONResponse({"detail": localize(error.detail, language(req))}, error.status_code, headers=error.headers)


@app.exception_handler(httpx.HTTPError)
async def network(req, error):
    return JSONResponse({"detail": localize("無法連線至 AI 服務，請檢查網路或 API 網址後重試。", language(req))}, 502)


@app.get("/")
def home():
    return FileResponse(BASE / "static/index.html")


@app.post("/api/connect")
def connect():
    url, state = ai.begin()
    result = JSONResponse({"url": url})
    result.set_cookie("sinan_login", state, httponly=True, samesite="lax", max_age=600)
    return result


class Provider(BaseModel):
    active: Literal["api", "chatgpt"]
    base_url: str | None = Field(None, max_length=500)
    api_key: str | None = Field(None, max_length=1000)
    model: str | None = Field(None, max_length=200)
    clear_key: bool = False


@app.post("/api/provider")
def provider(p: Provider):
    ai.configure(p.active, p.base_url, p.api_key, p.model, p.clear_key)
    return ai.status()


@app.post("/api/provider/test")
def provider_test(req: Request):
    reply = ai.generate("Reply with the single word OK.", "ping", language(req))
    return {"reply": reply.strip()[:200]}


@app.get("/auth/callback")
def callback(req: Request):
    try:
        ai.finish(req.query_params, req.cookies.get("sinan_login"))
        if ai.chatgpt_enabled():
            ai.configure("chatgpt")
        message = "已完成登入。" if ai.chatgpt_enabled() else "已登入。使用 AI 需再授權方案用量。"
    except ValueError as error:
        message = str(error) if type(error) is ValueError else "登入未成功，請重新連線。"
    except Exception:
        message = "無法驗證登入，請檢查網路與電腦時間，再重新連線。"
    res = RedirectResponse("/?" + urlencode({"message": localize(message, language(req))}), status_code=303)
    res.delete_cookie("sinan_login")
    return res


class Notes(BaseModel):
    gist: str = ""
    summary: str = ""
    method: str = ""
    explanation: str = ""
    limitations: str = ""
    markdown: str = ""


def paper(c, pid):
    row = c.execute("SELECT id,title,topic,notes,personal,revision FROM papers WHERE id=?", (pid,)).fetchone()
    if not row:
        raise HTTPException(404, "找不到論文。")
    doc = dict(row)
    doc["notes"] = json.loads(doc["notes"])
    return doc


@app.get("/api/state")
def state():
    with db() as c:
        papers = [dict(r) for r in c.execute("SELECT id,title,topic,json_extract(notes,'$.gist') gist FROM papers ORDER BY id")]
        return {"papers": papers, "edges": [dict(r) for r in c.execute("SELECT * FROM edges")], "account": ai.status()}


@app.get("/api/papers/{pid}")
def detail(pid: int):
    with db() as c:
        doc = paper(c, pid)
        doc["figures"] = {r["label"]: {"page":r["page"], "box":json.loads(r["box"])}
                          for r in c.execute("SELECT label,page,box FROM figures WHERE paper=?", (pid,))}
        doc["pages"] = [dict(r) for r in c.execute("SELECT n,original,translation FROM pages WHERE paper=? ORDER BY n", (pid,))]
        return doc


@app.get("/pdf/{pid}")
def pdf(pid: int):
    with db() as c:
        r = c.execute("SELECT pdf FROM papers WHERE id=?", (pid,)).fetchone()
        if not r:
            raise HTTPException(404)
        return Response(r[0], media_type="application/pdf")


@app.post("/api/import")
def ingest(pdf: UploadFile = File(...), title: str = Form(""), topic: str = Form("未分類"), notes: str = Form("")):
    raw = pdf.file.read(64 * 1024 * 1024 + 1)
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError("單篇 PDF 上限為 64 MiB。")
    if b"%PDF-" not in raw[:1024]:
        raise ValueError("請選擇有效的 PDF。")
    try:
        reader = PdfReader(io.BytesIO(raw))
        pages = [page.extract_text() or "" for page in reader.pages]
        name = title.strip() or (reader.metadata.title if reader.metadata else None) or Path(pdf.filename or "論文.pdf").stem
        if not pages:
            raise ValueError()
    except Exception:
        raise ValueError("無法讀取 PDF。請使用可開啟、已解密的檔案。") from None
    imported = parse_notes(notes) if notes.strip() else Notes()
    with db() as c:
        try:
            pid = c.execute("INSERT INTO papers(hash,title,topic,pdf,notes) VALUES(?,?,?,?,?)",
                            (hashlib.sha256(raw).hexdigest(), name, topic.strip() or "未分類", raw, imported.model_dump_json())).lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("這份 PDF 已經匯入。可在閱讀面板更新筆記。") from None
        c.executemany("INSERT INTO pages(paper,n,original) VALUES(?,?,?)", [(pid, i, s) for i, s in enumerate(pages, 1)])
    return {"id": pid}


SUMMARY_HEADING = re.compile(r"#{1,6} +(?:一句話重點|one[- ]sentence summary)[ \t]*#*", re.I)
SUMMARY_KEYS = ("summary", "gist", "tldr")


def front_matter(source):
    """Split off a leading YAML front matter block. Only simple `key: value` fields are read;
    indented lines continue the previous value, so folded (`>`) and literal (`|`) text works."""
    lines = source.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, source
    end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
    if end is None:
        return {}, source
    fields, key = {}, None
    for line in lines[1:end]:
        match = re.match(r"([A-Za-z_][\w-]*)[ \t]*:(?:[ \t]+(.*))?$", line)
        if match:
            key, value = match[1].lower(), (match[2] or "").strip()
            fields[key] = "" if value in ("|", ">", "|-", ">-", "|+", ">+") else value
        elif key and line[:1] in (" ", "\t") and line.strip():
            fields[key] = (fields[key] + " " + line.strip()).strip()
    for name, value in fields.items():
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            fields[name] = value[1:-1]
    return fields, "\n".join(lines[end+1:])


def first_text(lines):
    return next((line.strip() for line in lines if line.strip()
                 and not line.lstrip().startswith(("#", "```", "~~~", "|", "[[fig:", "---"))), "")


def summary_of(source):
    """The graph label: front matter `summary`, then the One-Sentence Summary section,
    then the first level-two section, then the first line of text."""
    fields, body = front_matter(source)
    for name in SUMMARY_KEYS:
        if fields.get(name):
            return fields[name]
    lines = body.splitlines()
    for heading in (lambda line: SUMMARY_HEADING.fullmatch(line.strip()),
                    lambda line: re.match(r"## +\S", line.strip())):
        start = next((i for i, line in enumerate(lines) if heading(line)), None)
        if start is not None:
            text = first_text(lines[start+1:])
            if text:
                return text
    return first_text(lines)


def parse_notes(raw):
    source = raw.lstrip("\ufeff").strip()
    if not source.startswith(("{", "```json")):
        if not source:
            return Notes()
        # Keep the whole document; only the graph label is extracted.
        return Notes(gist=summary_of(source)[:200], markdown=raw)
    try:
        data = json.loads(raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
        if not isinstance(data, dict) or not any(data.get(k) for k in Notes.model_fields):
            raise ValueError()
        return Notes.model_validate(data)
    except (TypeError, ValueError):
        raise ValueError("筆記格式錯誤。舊版 JSON 各欄位須為文字；也可貼上 Markdown 筆記。") from None


class Change(BaseModel):
    revision: int
    notes: Notes | None = None
    source: str | None = None
    personal: str | None = None
    title: str | None = None
    topic: str | None = None


@app.post("/api/papers/{pid}/save")
def edit(pid: int, change: Change):
    if change.title is not None:
        change.title = " ".join(change.title.split())
        if not change.title:
            raise ValueError("論文名稱不可空白。")
        if len(change.title) > 300:
            raise ValueError("論文名稱最多 300 字。")
    if change.topic is not None:
        change.topic = " ".join(change.topic.split()) or "未分類"
        if len(change.topic) > 100:
            raise ValueError("研究主題最多 100 字。")
    with db() as c:
        doc = paper(c, pid)
        if change.source is not None:
            change.notes = parse_notes(change.source)
        result = c.execute("UPDATE papers SET personal=?, notes=?, title=?, topic=?, revision=revision+1 WHERE id=? AND revision=?",
                           (doc["personal"] if change.personal is None else change.personal,
                            json.dumps(doc["notes"]) if change.notes is None else change.notes.model_dump_json(),
                            doc["title"] if change.title is None else change.title,
                            doc["topic"] if change.topic is None else change.topic,
                            pid, change.revision))
        if not result.rowcount:
            raise HTTPException(409, "筆記已更新，請重新開啟後再試。")
    return {"id": pid}


# Instructions for model calls, in the interface language. Relation kinds stay in Chinese
# because they are stored values; the English text lists their meaning.
TASKS = {
    "zh-TW": {
        "excerpt": "摘錄本段的研究問題、方法、實驗 baseline、數據、限制與頁碼。",
        "notes": "\n本次任務為分層筆記，省略全文翻譯；如有分批摘錄，只使用可確認的資訊。",
        "translate": "逐段完整翻譯為繁體中文，保留文獻標號、數字、公式及專有名詞。只輸出譯文。",
        "keywords": "把問題與追問上下文轉成用於英文論文全文搜尋的關鍵字，最多 12 個英文字詞，以空格分隔。",
        "answer": ("依據摘錄與筆記回答。用 [P編號:頁] 引用提供的原文段落；只有筆記支持時寫「依筆記」。"
                   "若使用者要求調整筆記或圖譜，附一個可套用的提案。只輸出 JSON，"
                   "answer 為文字，proposal 為 null 或 {type:'note',id:論文整數編號,text:'新增筆記'} "
                   "或 {type:'edge',src:編號,dst:編號,kind:'共同問題／延伸方法／引用／比較基準／研究假設 擇一',reason:'證據與來源'}。"),
    },
    "en": {
        "excerpt": "Extract this part's research problem, method, experimental baselines, numbers, limitations and page numbers.",
        "notes": "\nThis task is the layered notes only; omit the full translation. If excerpts come in batches, use only information you can confirm.",
        "translate": ("Translate the text into English completely, paragraph by paragraph, keeping citation markers, "
                      "numbers, formulas and proper nouns. Output only the translation."),
        "keywords": ("Turn the question and its follow-up context into search keywords for the full text of English papers: "
                     "at most 12 English words, separated by spaces."),
        "answer": ("Answer from the excerpts and notes. Cite the provided source passages as [P<number>:<page>]; when only the "
                   "notes support a point, write \"(per notes)\". If the user asks to change the notes or the graph, attach one "
                   "proposal that can be applied. Output JSON only: answer is text; proposal is null, or "
                   "{type:'note',id:<integer paper id>,text:'note to add'}, or {type:'edge',src:<id>,dst:<id>,"
                   "kind:<exactly one of 共同問題 (shared problem), 延伸方法 (extends method), 引用 (cites), "
                   "比較基準 (baseline), 研究假設 (hypothesis), written in Chinese>,reason:'evidence and source'}."),
    },
}


def prompt_file(lang):
    return BASE / ("static/prompt.en.md" if lang == "en" else "static/prompt.zh-TW.md")


@app.post("/api/papers/{pid}/analyze")
def analyze(pid: int, req: Request):
    lang = language(req)
    task = TASKS[lang]
    doc = detail(pid)
    source = [(p["n"], p["original"]) for p in doc["pages"] if p["original"].strip()]
    if not source:
        raise ValueError("這份 PDF 沒有可擷取的文字，請先 OCR 或匯入筆記。")
    batches, batch = [], ""
    for n, source_text in source:
        for start in range(0, len(source_text), 32000):
            segment = f"\n[p.{n}] " + source_text[start:start+32000]
            if batch and len(batch) + len(segment) > 42000:
                batches.append(batch)
                batch = ""
            batch += segment
    batches.append(batch)
    material = batches if len(batches) == 1 else [
        ai.generate(task["excerpt"], b, lang) for b in batches]
    instructions = prompt_file(lang).read_text(encoding="utf-8")
    result = ai.generate(instructions + task["notes"], material, lang)
    if not result.strip():
        raise ValueError("模型沒有回傳筆記。")
    return edit(pid, Change(revision=doc["revision"], source=result))



@app.post("/api/papers/{pid}/translate/{n}")
def translate(pid: int, n: int, req: Request):
    lang = language(req)
    with db() as c:
        row = c.execute("SELECT original,translation FROM pages WHERE paper=? AND n=?", (pid,n)).fetchone()
    if not row:
        raise HTTPException(404)
    if row["translation"]:
        return {"translation": row["translation"]}
    if not row["original"].strip():
        raise ValueError("本頁沒有文字層，請開啟原始 PDF。")
    source = row["original"]
    pieces = [ai.generate(TASKS[lang]["translate"], source[i:i+9000], lang) for i in range(0, len(source), 9000)]
    translation = "\n".join(pieces)
    with db() as c:
        c.execute("UPDATE pages SET translation=? WHERE paper=? AND n=? AND translation=''", (translation,pid,n))
        return {"translation": c.execute("SELECT translation FROM pages WHERE paper=? AND n=?", (pid,n)).fetchone()[0]}


class FigureCrop(BaseModel):
    page: int = Field(ge=1)
    box: tuple[float, float, float, float]


def pdf_bytes(pid):
    with db() as c:
        row = c.execute("SELECT pdf FROM papers WHERE id=?", (pid,)).fetchone()
    if not row:
        raise HTTPException(404, "找不到論文。")
    return row[0]


@app.get("/api/papers/{pid}/preview/{n}")
def page_image(pid: int, n: int):
    return Response(render_png(pdf_bytes(pid), n), media_type="image/png")


@app.post("/api/papers/{pid}/figures/{label}")
def save_figure(pid: int, label: str, crop: FigureCrop):
    x0, y0, x1, y1 = crop.box
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", label):
        raise ValueError("圖號格式有誤。")
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError("請在頁面內框選原圖。")
    image = render_png(pdf_bytes(pid), crop.page, crop.box)
    with db() as c:
        c.execute("""INSERT INTO figures VALUES(?,?,?,?,?)
                     ON CONFLICT(paper,label) DO UPDATE SET page=excluded.page,box=excluded.box,image=excluded.image""",
                  (pid,label,crop.page,json.dumps(crop.box),image))
    return {"page": crop.page, "box": crop.box}


@app.get("/api/papers/{pid}/figures/{label}")
def figure_image(pid: int, label: str):
    with db() as c:
        row = c.execute("SELECT image FROM figures WHERE paper=? AND label=?", (pid,label)).fetchone()
    if not row:
        raise HTTPException(404)
    return Response(row[0], media_type="image/png")


class Edge(BaseModel):
    src: int
    dst: int
    kind: str
    reason: str = Field(min_length=1)


KINDS = ["共同問題", "延伸方法", "引用", "比較基準", "研究假設"]


@app.post("/api/edges")
def edge(e: Edge):
    if e.src == e.dst or e.kind not in KINDS:
        raise ValueError("請選擇不同的兩篇論文與有效關係。")
    with db() as c:
        paper(c, e.src)
        paper(c, e.dst)
        c.execute("""INSERT INTO edges(src,dst,kind,reason) VALUES(?,?,?,?)
                     ON CONFLICT(src,dst,kind) DO UPDATE SET reason=excluded.reason""",
                  (e.src, e.dst, e.kind, e.reason))
    return {"ok": True}


class ExportRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)
    format: Literal["zip", "markdown"]
    include_pdf: bool = False
    include_personal: bool = True


@app.post("/api/export")
def export(x: ExportRequest, req: Request):
    lang, ids = language(req), list(dict.fromkeys(x.ids))
    marks = ",".join("?" * len(ids))
    with db() as c:
        papers = [paper(c, pid) for pid in ids]
        if x.include_pdf and x.format == "zip":
            for doc in papers:
                doc["pdf"] = c.execute("SELECT pdf FROM papers WHERE id=?", (doc["id"],)).fetchone()[0]
        figures = {}
        for r in c.execute(f"SELECT paper,label,page,image FROM figures WHERE paper IN ({marks})", ids):
            figures.setdefault(r["paper"], {})[r["label"]] = (r["page"], r["image"])
        edges = [dict(r) for r in c.execute(f"SELECT src,dst,kind,reason FROM edges WHERE src IN ({marks}) OR dst IN ({marks})",
                                            ids + ids)]
        titles = {r["id"]: r["title"] for r in c.execute("SELECT id,title FROM papers")}
    stamp = date.today().isoformat()
    if x.format == "markdown":
        text = exporter.build_markdown(papers, figures, edges, lang, x.include_personal)
        return Response(text, media_type="text/markdown; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="sinan-context-{stamp}.md"'})
    data = exporter.build_zip(papers, figures, edges, lang, x.include_pdf, x.include_personal, titles)
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="sinan-notes-{stamp}.zip"'})


class Question(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=12)
    question: str = Field(min_length=1, max_length=8000)
    history: list[str] = Field(default_factory=list, max_length=8)


def terms(text):
    en = re.findall(r"[a-z0-9][a-z0-9_-]+", text.lower())
    zh = [s[i:i+2] for s in re.findall(r"[\u3400-\u9fff]+", text) for i in range(len(s)-1)]
    return set(en + zh)


@app.post("/api/ask")
def ask(q: Question, req: Request):
    lang = language(req)
    docs = [detail(pid) for pid in dict.fromkeys(q.ids)]
    # Translate the query into retrieval terms so Chinese questions can find English sources.
    keys = ai.generate(TASKS[lang]["keywords"], [q.history, q.question], lang)
    tokens = terms(q.question + " " + keys)
    material, sources = [], []
    for doc in docs:
        hits = []
        for p in doc["pages"]:
            for start in range(0, len(p["original"]), 1300):
                passage = p["original"][start:start+1600]
                score = len(tokens & terms(passage)) / math.sqrt(max(len(terms(passage)), 1))
                hits.append((score, p["n"], start, passage))
        sources_for_paper = []
        for _, n, _, passage in sorted(hits, key=lambda h: -h[0])[:max(2, 8 // len(docs))]:
            key = f"P{doc['id']}:{n}"
            sources_for_paper.append({"source": key, "passage": passage})
            if key not in [s["key"] for s in sources]:
                sources.append({"key": key, "title": doc["title"], "id": doc["id"], "page": n})
        notes = dict(doc["notes"])
        manuscript = notes.pop("markdown", "")
        if manuscript:
            chunks = [manuscript[i:i+1800] for i in range(0,len(manuscript),1600)]
            ranked = sorted(chunks, key=lambda chunk: -len(tokens & terms(chunk)))
            notes["markdown_excerpts"] = ranked[:max(1, 4 // len(docs))]
        material.append({"id": doc["id"], "title": doc["title"], "topic": doc["topic"], "notes": notes,
                         "personal": doc["personal"], "passages": sources_for_paper})
    raw = ai.generate(TASKS[lang]["answer"], {"question":q.question, "history":q.history, "papers":material}, lang)
    try:
        data = json.loads(raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
        if not isinstance(data["answer"], str):
            raise TypeError()
    except (ValueError, KeyError, TypeError):
        return {"answer": raw, "sources": sources, "proposal": None}
    p = data.get("proposal")
    if isinstance(p, dict) and p.get("type") == "note" and p.get("id") in q.ids and isinstance(p.get("text"), str):
        proposal = {"type":"note", "id":p["id"], "text":p["text"]}
    elif isinstance(p, dict) and p.get("type") == "edge" and p.get("src") in q.ids and p.get("dst") in q.ids and p.get("src") != p.get("dst") and p.get("kind") in KINDS and isinstance(p.get("reason"),str):
        proposal = {k:p[k] for k in ["type","src","dst","kind","reason"]}
    else:
        proposal = None
    return {"answer":data["answer"], "sources":sources, "proposal":proposal}


class LocalServer(uvicorn.Server):
    open_browser = False

    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if not self.started:
            return
        print(f"Sinan · 論文司南 is ready at {ai.ORIGIN}", flush=True)
        if not self.open_browser:
            return
        # Windows and macOS have a default browser; WSL hands the URL to the Windows browser.
        from launcher import on_wsl
        if sys.platform in ("win32", "darwin"):
            if not webbrowser.open(ai.ORIGIN):
                print("Could not open a browser. Open the URL above manually.", flush=True)
            return
        if on_wsl() and shutil.which("powershell.exe"):
            command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", f"Start-Process '{ai.ORIGIN}'"]
        elif shutil.which("xdg-open") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            command = ["xdg-open", ai.ORIGIN]
        else:
            print("Open the URL above in your browser.", flush=True)
            return
        try:
            subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            print("Could not open a browser. Open the URL above manually.", flush=True)


def run(open_browser=False):
    from launcher import safe_output
    safe_output()
    os.umask(0o077)
    server = LocalServer(uvicorn.Config(app, host="127.0.0.1", port=8765, access_log=False))
    server.open_browser = open_browser
    server.run()


if __name__ == "__main__":
    run(open_browser="--open-browser" in sys.argv)
