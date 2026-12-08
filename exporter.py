"""Portable exports: a .zip of Markdown files with cropped figures, or one merged Markdown
document for writing related work or giving context to another AI."""
import io
import json
import re
import zipfile
from datetime import date

FIGURE = re.compile(r"\[\[fig:([A-Za-z0-9][A-Za-z0-9._-]{0,31})\]\]")
PAGE = re.compile(r"\[p\.\s*(\d+)\]", re.I)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
LEGACY_SECTIONS = {"gist": "一句話重點", "summary": "研究重點與結果", "method": "技術特點",
                   "explanation": "完整解釋", "limitations": "限制與未解問題"}
KINDS_EN = {"共同問題": "shared problem", "延伸方法": "extends method", "引用": "cites",
            "比較基準": "baseline", "研究假設": "hypothesis"}
WORDS = {
    "zh-TW": {"personal": "個人筆記", "relations": "論文關係", "figure": "圖", "page": "PDF 第 {} 頁",
              "uncropped": "尚未框選原圖", "exported": "匯出自 Sinan · 論文司南，{}",
              "merged": "Sinan 匯出：{} 篇論文", "none": "（無）", "topic": "研究主題"},
    "en": {"personal": "Personal notes", "relations": "Relations", "figure": "Figure", "page": "PDF p.{}",
           "uncropped": "figure not cropped yet", "exported": "Exported from Sinan on {}",
           "merged": "Sinan export: {} papers", "none": "(none)", "topic": "Topic"},
}


def kind_label(kind, lang):
    return f"{kind} ({KINDS_EN[kind]})" if lang == "en" and kind in KINDS_EN else kind


def topic_label(topic, lang):
    return "Uncategorized" if lang == "en" and topic == "未分類" else topic


def filename(title, used):
    """A file name that is safe on Windows, macOS and Linux and unique within the export."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f#^\[\]]+', " ", title)
    name = re.sub(r"\s+", " ", name).strip(" .")[:80].strip(" .") or "paper"
    if name.upper().split(".")[0] in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                                      *(f"LPT{i}" for i in range(1, 10))}:
        name = "_" + name
    candidate, n = name, 2
    while candidate.lower() in used:
        candidate, n = f"{name} ({n})", n + 1
    used.add(candidate.lower())
    return candidate


def notes_markdown(notes):
    """The paper's Markdown notes, building it from legacy JSON sections when needed."""
    if notes.get("markdown"):
        return notes["markdown"]
    return "\n\n".join(f"## {title}\n\n{notes[key]}" for key, title in LEGACY_SECTIONS.items() if notes.get(key))


def strip_front_matter(text):
    lines = text.lstrip("﻿").splitlines()
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
        if end is not None:
            return "\n".join(lines[end+1:]).lstrip("\n")
    return text


def strip_title(text, title):
    """Drop a leading level-one heading that repeats the title."""
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is not None:
        match = re.fullmatch(r" {0,3}# +(.+?)(?: +#+)? *", lines[first])
        if match and " ".join(match[1].split()).lower() == " ".join(title.split()).lower():
            return "\n".join(lines[first+1:]).lstrip("\n")
    return text


def outside_code(text, change):
    """Apply `change` to lines outside fenced code blocks."""
    out, fence = [], None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not line[match.end():].strip():
                fence = None
            out.append(line)
        elif match:
            fence = match[1]
            out.append(line)
        else:
            out.append(change(line))
    return "\n".join(out)


def yaml_string(value):
    return json.dumps(value, ensure_ascii=False)


def relation_lines(paper, edges, lang, link):
    """One line per relation of `paper`; → points to the other paper, ← comes from it."""
    lines = []
    for e in edges:
        if paper["id"] not in (e["src"], e["dst"]):
            continue
        outgoing = e["src"] == paper["id"]
        other = e["dst"] if outgoing else e["src"]
        lines.append(f"- {'→' if outgoing else '←'} {link(other)} · {kind_label(e['kind'], lang)}: {e['reason']}")
    return lines or [WORDS[lang]["none"]]


def build_zip(papers, figures, edges, lang, include_pdf=False, include_personal=True, all_titles=None):
    """papers: list of dicts with id, title, topic, notes, personal (and pdf when include_pdf).
    figures: {paper id: {label: (page, png bytes)}}. edges: rows touching the papers."""
    words, used, names = WORDS[lang], set(), {}
    for p in papers:
        names[p["id"]] = filename(p["title"], used)
    by_id = {p["id"]: p for p in papers}
    titles = {**(all_titles or {}), **{pid: p["title"] for pid, p in by_id.items()}}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for p in papers:
            name, paper_figures = names[p["id"]], figures.get(p["id"], {})

            def change(line, name=name, paper_figures=paper_figures):
                def figure(match):
                    label = match[1]
                    if label in paper_figures:
                        page = paper_figures[label][0]
                        return f"![{words['figure']} {label} · {words['page'].format(page)}](figures/{quote(name)}/fig-{quote(label)}.png)"
                    return f"*{words['figure']} {label} ({words['uncropped']})*"
                line = FIGURE.sub(figure, line)
                if include_pdf:
                    line = PAGE.sub(lambda m: f"[{m[0][1:-1]}](pdfs/{quote(name)}.pdf#page={m[1]})", line)
                return line
            body = outside_code(strip_front_matter(notes_markdown(p["notes"])), change).strip()
            front = ["---", f"title: {yaml_string(p['title'])}", f"topic: {yaml_string(p['topic'])}"]
            if p["notes"].get("gist"):
                front.append(f"summary: {yaml_string(p['notes']['gist'])}")
            front += ["source: Sinan", "---"]
            parts = ["\n".join(front), body or f"# {p['title']}"]
            if include_personal and p.get("personal", "").strip():
                parts.append(f"## {words['personal']}\n\n{p['personal'].strip()}")
            link = lambda pid: f"[{titles[pid]}]({quote(names[pid])}.md)" if pid in names else titles.get(pid, f"#{pid}")  # noqa: E731
            parts.append(f"## {words['relations']}\n\n" + "\n".join(relation_lines(p, edges, lang, link)))
            archive.writestr(f"{name}.md", "\n\n".join(parts) + "\n")
            for label, (page, image) in paper_figures.items():
                archive.writestr(f"figures/{name}/fig-{label}.png", image)
            if include_pdf and p.get("pdf"):
                archive.writestr(f"pdfs/{name}.pdf", p["pdf"])
        index = [f"# {words['merged'].format(len(papers))}", "", words["exported"].format(date.today().isoformat()), ""]
        for topic in dict.fromkeys(p["topic"] for p in papers):
            index.append(f"## {topic_label(topic, lang)}\n")
            for p in papers:
                if p["topic"] == topic:
                    gist = p["notes"].get("gist", "")
                    index.append(f"- [{p['title']}]({quote(names[p['id']])}.md)" + (f": {gist}" if gist else ""))
            index.append("")
        archive.writestr("index.md", "\n".join(index))
    return buffer.getvalue()


def quote(name):
    """Percent-encode a file name for a Markdown link target."""
    return re.sub(r"[ ()<>%]", lambda m: "%{:02X}".format(ord(m[0])), name)


def build_markdown(papers, figures, edges, lang, include_personal=True):
    """One Markdown document with every selected paper's notes and the relations among them."""
    words = WORDS[lang]
    titles = {p["id"]: p["title"] for p in papers}
    out = [f"# {words['merged'].format(len(papers))}", "", words["exported"].format(date.today().isoformat()), ""]
    inside = [e for e in edges if e["src"] in titles and e["dst"] in titles]
    out.append(f"## {words['relations']}\n")
    out += [f"- {titles[e['src']]} → {titles[e['dst']]} · {kind_label(e['kind'], lang)}: {e['reason']}" for e in inside] or [words["none"]]
    for p in papers:
        paper_figures = figures.get(p["id"], {})

        def change(line, paper_figures=paper_figures):
            def figure(match):
                label = match[1]
                if label in paper_figures:
                    return f"*[{words['figure']} {label} · {words['page'].format(paper_figures[label][0])}]*"
                return f"*[{words['figure']} {label}]*"
            return FIGURE.sub(figure, line)
        body = outside_code(strip_title(strip_front_matter(notes_markdown(p["notes"])), p["title"]), change).strip()
        out += ["", "---", "", f"# {p['title']}", "", f"**{words['topic']}:** {topic_label(p['topic'], lang)}", ""]
        if body:
            out.append(body)
        if include_personal and p.get("personal", "").strip():
            out += ["", f"## {words['personal']}", "", p["personal"].strip()]
    return "\n".join(out) + "\n"
