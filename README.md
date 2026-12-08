# Sinan · 論文司南

[![Tests](https://github.com/polite629/sinan-papers/actions/workflows/ci.yml/badge.svg)](https://github.com/polite629/sinan-papers/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)

[繁體中文](README.zh-TW.md)

**A local-first workspace for reading research papers and tracing how their methods relate.** Sinan (論文司南, after the ancient Chinese compass) keeps each paper's one-sentence contribution on a relation map, its notes next to the original figures, and every claim one click away from the PDF page it came from.

- **Method lineage map.** Each paper is a node labelled with its contribution. Directed relations such as *extends*, *baseline* or *cites* record why two papers connect.
- **Notes that point back to the source.** `[p.3]` opens that PDF page, `[[fig:2]]` shows the figure you cropped from the PDF, and LaTeX math, tables and Mermaid diagrams render in place.
- **No account needed.** Give the included prompt and a PDF to any AI, then paste the Markdown it writes. For in-app analysis, translation and questions across papers, connect an OpenAI-compatible API (OpenAI, OpenRouter, Ollama, vLLM) or a ChatGPT account.
- **Zero lock-in.** Everything lives in one SQLite file on your computer. Export Markdown with the cropped figures as PNG files for Obsidian or Notion, or merge several papers into one file to give another AI the context.
- **English and Traditional Chinese.** The interface, the prompt and generated notes follow your browser's language; **EN / 中文** switches at any time, and **Aa** sets the text size and the English and Chinese fonts.

## Quick start

**Windows, without Python:** download `sinan-windows-x64.zip` from the [latest release](https://github.com/polite629/sinan-papers/releases/latest), extract it and double-click `Sinan\Sinan.exe`. The program is not code-signed, so Windows SmartScreen may show **Windows protected your PC**: choose **More info → Run anyway**.

**Windows, Linux or macOS with Python 3.10 or newer:**

1. Clone or download this repository.
2. Start it. On Windows, double-click `start.bat`. On Linux, macOS or WSL 2, run `bash start.sh`.
3. Press Enter to accept the suggested data directory, or type another one. The first start installs dependencies; then your browser opens **http://127.0.0.1:8765**. Keep the terminal open while you work and press Ctrl+C to stop.

<details>
<summary><b>Data directory, WSL 2 and launch options</b></summary>

**Before the first start.** On Windows, install Python from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. On Ubuntu or WSL, install a missing venv module with `sudo apt install python3-venv`. The first start needs internet access to install dependencies into a private `.venv`.

**Choosing the data directory.** The terminal shows the suggested directory, whether it already holds a library, and the free space. Press Enter to accept it, or type an absolute path and press Enter again to confirm. Type paths with spaces as they are, without quotes. Type `q` or press Ctrl+C to cancel. The defaults are:

| Platform | Suggested directory |
| --- | --- |
| Native Windows | `D:\SinanData` when a D: drive exists, otherwise `%USERPROFILE%\SinanData` |
| WSL 2 | `D:\SinanData` (that is, `/mnt/d/SinanData`) when D: is mounted, otherwise `~/.local/share/sinan` |
| Linux and macOS | `~/.local/share/sinan` |

On WSL you can type Windows paths such as `D:\Research Papers\Sinan`; they are translated to `/mnt/d/...`, and the drive must be mounted.

**Which directory next time?** The launcher remembers the confirmed path in `~/.config/sinan/data-dir` (under `$XDG_CONFIG_HOME` if set; `%APPDATA%\sinan\data-dir` on native Windows). The suggestion order is `--data-dir`, the `SINAN_DATA` environment variable, the saved choice, then the platform default. If a library already exists at `~/.local/share/sinan` while another directory is suggested, the launcher prints its location; enter that path to keep reading those papers. Choosing an empty directory starts a separate library.

**Options** (the same for `start.sh` and `start.bat`):

```bash
# Suggest a directory but still ask in the terminal
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan'

# Start unattended, without opening a browser
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan' --yes --no-browser
```

`--yes` accepts the suggested directory immediately. With no terminal attached, an explicit path also counts as confirmation. Use the fixed address http://127.0.0.1:8765 for both the website and the ChatGPT sign-in callback.

**Building the Windows package yourself:** `pip install -r requirements.txt pyinstaller`, then `pyinstaller sinan.spec`. The result is `dist/Sinan/`. Pushing a `v*` tag builds and publishes it through GitHub Actions.

</details>

## Read your first paper

The **?** button in the header opens a short version of this guide inside the app; it also appears once when your library is empty.

1. **Import a PDF.** Choose **Import paper**, select the PDF and assign a research topic. The server stores the original and extracts numbered text pages locally. Importing a PDF makes zero model calls.
2. **Choose how to create notes.** For your own AI, open **Analysis prompt** at the bottom left; it shows the prompt for the interface language. Copy the prompt, give it to your AI with the paper, then paste its answer or choose a UTF-8 `.md` file in the import dialog. For a paper already in your library, open **Layered reading → Import or edit Markdown**. For in-app generation, open **Connect AI** in the header, then either use **Continue with ChatGPT** and authorize plan usage, or enter an API base URL, key and model (see [Connect an AI](#connect-an-ai)), and click **Generate layered notes**. This generates a replacement for the analysis notes. The prompt is also available as a file. [English prompt](static/prompt.en.md) · [Traditional Chinese prompt](static/prompt.zh-TW.md)
3. **Read at the level you need.** The graph label is the `summary:` field of YAML front matter if present, otherwise the first text under `## One-Sentence Summary` (or `## 一句話重點`), otherwise the first level-two section. Level-two Markdown headings become expandable sections. Lists, tables, code, Mermaid diagrams and LaTeX math (inline `$...$` or `\(...\)`, display `$$...$$` or `\[...\]`) keep the explanation in reading order. A citation such as `[p.3]` opens physical PDF page 3, counting from 1. To translate the original text, translate one page or resume all untranslated text pages.
4. **Keep original figures inline.** Put `[[fig:2]]` on its own line. Click the placeholder, check the suggested PDF page and drag over the diagram and caption. Save the selection once to reuse it across the same paper. A click on a saved figure opens the original page. Mermaid code blocks are for explanatory diagrams supplied in the notes.
5. **Compare papers.** Open a research topic, create a directed relationship with a reason, or ask the assistant “Which workloads and baselines did these papers use?” Select the current paper or a topic of up to 12 papers. Inspect the PDF references before applying a proposed note or graph edge. For example, “B uses A as a baseline” is recorded from B to A.
6. **Check long tasks.** Leave the page open while translating. You may switch papers while analysis runs. Completion and failure messages include the paper's title. **Notifications** shows the last 25 notifications in the same browser.
7. **Take your notes elsewhere.** **Export notes** (left column) exports one paper, several, or whole topics. The **notes package (.zip)** holds one Markdown file per paper with front matter, its cropped figures under `figures/` (each `[[fig:2]]` becomes a standard image link), its relations and an `index.md`, so Obsidian or Notion can open it directly; it can also include the original PDFs, in which case `[p.3]` links to the page. **One merged Markdown file** puts the selected papers' notes and the relations among them in a single document for writing related work or for another AI; it can be downloaded or copied.

## Connect an AI

Reading, importing Markdown, cropping figures, relations and export all work without any AI. Model actions (layered notes, page translation, questions) send the relevant text to the AI you choose under **Connect AI** in the header.

**Your own API key (any OpenAI-compatible endpoint).** Enter a base URL, an optional key and a model name, then use **Test connection**. Sinan calls `<base URL>/chat/completions`.

| Service | Base URL | Key |
| --- | --- | --- |
| OpenAI | `https://api.openai.com/v1` | required |
| OpenRouter | `https://openrouter.ai/api/v1` | required |
| Ollama (local) | `http://localhost:11434/v1` | not needed |
| vLLM (local) | `http://localhost:8000/v1` | as configured |

The settings, including a saved key, stay in `<data-dir>/provider.json` and the key is never sent back to the browser. Without saved settings the server reads `OPENAI_BASE_URL`, `OPENAI_API_KEY` and `SINAN_MODEL` from its environment (setting `SINAN_MODEL` selects the API by default); environment values are never written to disk.

**ChatGPT account (Sign in with ChatGPT).** **Continue with ChatGPT** opens OpenAI's sign-in page. After you approve, OpenAI redirects to `http://127.0.0.1:8765/auth/callback`; the local server exchanges the code for tokens (OAuth 2.0 with PKCE, ID token verified) and keeps them in `<data-dir>/account.json`. Requests then go to OpenAI's Responses API and use that account's authorized plan allowance. This needs an eligible ChatGPT plan, and it is meant for one person on their own computer: everyone signs in with their own account, and tokens are never shared or hosted for others. Sharing Sinan's source code shares no library or login. See [OpenAI's guide for open-source apps](https://developers.openai.com/siwc/token-sharing-open-source).

## How it works

| Operation | Local work | Model use |
| --- | --- | --- |
| Open the workspace, import or browse | FastAPI reads SQLite; the browser draws the graph and renders notes. PDF text extraction, PNG cropping and diagram rendering run locally. | None |
| Generate analysis or translate | The server sends page-numbered text for analysis or text from the requested page for translation. Long papers are summarized in batches. Completed translations are saved per page. | Uses the connected account; generating notes and full translation are separate actions |
| Ask about papers | A model expands the question into search terms. Python ranks overlapping passages in the selected papers by term overlap. A second request uses the retrieved text, notes and recent conversation to form the answer. | Usually two calls per question; the second can include **your personal notes** for the selected papers |
| Save an agent suggestion | The user reviews a proposed note or relationship; the app writes it to SQLite when applied. | Applying the returned proposal needs no new call |

The assistant relies on extracted text. Image-only scans need OCR for text analysis; multi-column PDFs, equations and table extraction can be imperfect. Verify numerical claims against the PDF. Keyword retrieval can miss evidence. Opening a larger collection does not trigger AI reanalysis, though it increases disk usage and can slow graph rendering.

## Data, backups and privacy

| Location | Contents |
| --- | --- |
| `<data-dir>/papers.sqlite3` | PDF bytes, source text, translations, Markdown, personal notes, cropped figures and relationships |
| `<data-dir>/account.json`, `host.json`, `registration.json` | Local sign-in, host and registration records when present. The account file contains authentication tokens. Use a personal folder with appropriate Windows or Linux permissions. |
| `<data-dir>/provider.json` | The selected AI provider and API settings, including the API key if you saved one |
| `~/.config/sinan/data-dir` (`%APPDATA%\sinan\data-dir` on Windows) | Saved directory choice, subject to `XDG_CONFIG_HOME` |
| Browser | Notification history in local storage. The current chat is transient; applied notes and relationships are persistent. |

**Back up or move a library:** stop the server with Ctrl+C and copy `papers.sqlite3` to a backup or an empty destination. If SQLite journal or WAL sidecars remain, keep the database and its sidecars together. At the next start, select the destination and verify the papers and figures. Keep your original until verification. A new location may require a fresh sign-in. Changing the launch path does not copy existing data.

## Troubleshooting

- **Empty library after an upgrade:** check the directory printed at startup. Restart and enter the path that contains your previous `papers.sqlite3`.
- **Drive unavailable or directory unwritable:** mount the intended drive or choose another writable path. A Windows drive path uses the usual WSL mount layout under `/mnt`.
- **Browser did not open:** use the URL printed after the server starts. If port 8765 is occupied, stop the other instance and try again.
- **AI is unavailable:** open **Connect AI** and use **Test connection**. For an API, check the base URL, model name and key; the error shows the provider's message. For ChatGPT, check authorization and plan usage. Importing Markdown works without any AI.
- **Windows SmartScreen blocks `Sinan.exe`:** the package is not code-signed. Choose **More info → Run anyway**, or use `start.bat` with Python.

## Source map

- `start.sh`, `start.bat` and `launcher.py` confirm the data directory, prepare the Python environment and start the server.
- `server.py` holds the local routes, database, analysis and retrieval. `connection.py` talks to the AI (ChatGPT sign-in or an OpenAI-compatible API), `exporter.py` builds the exports, `messages.py` holds the English server messages and `figures.py` renders PDF previews and crops.
- `static/` contains the browser interface, the Markdown and math renderer and the analysis prompts (`prompt.en.md`, `prompt.zh-TW.md`).
- `sinan.spec` builds the Windows package; `scripts/smoke_test.py` checks a running build. `.github/workflows/` runs the tests on Linux, macOS and Windows and publishes the package for `v*` tags.
- Run the tests from the repository root with `python3 -m unittest discover -s tests`. They use a throwaway library and need no AI account.

## License

Original Sinan code and documentation are released under the [BSD 3-Clause License](LICENSE). Frontend dependencies bundled under `static/vendor/` retain their own notices: [Marked](static/vendor/marked-LICENSE.md), [Mermaid](static/vendor/mermaid-LICENSE), [DOMPurify](static/vendor/dompurify-LICENSE), and [KaTeX](static/vendor/katex-LICENSE). Imported PDFs and user notes remain separate from the project's software license.
