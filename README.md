# Sinan · 論文司南

[繁體中文](README.zh-TW.md)

Sinan (論文司南, after the ancient Chinese compass) is a personal workspace for reading research papers and tracing how their methods relate. A graph shows each paper's title and one-sentence contribution. Open a paper to read its technical explanation, follow a page reference, or see the original architecture figure next to the paragraph that explains it.

The server runs on your own computer. You can import notes from any AI that produces Markdown, or connect an AI for in-app analysis: an eligible ChatGPT account, or your own key for any OpenAI-compatible API (OpenAI, OpenRouter, a local Ollama or vLLM server). The interface follows your browser's language: Chinese browsers open in Traditional Chinese and all others in English. The **中文 / EN** button in the header switches languages, and the choice is remembered. Generated notes, page translations and chat answers follow the interface language. The **Aa** button sets the text size and chooses the English font (Times New Roman or the system font) and the font for Chinese text (Microsoft JhengHei or DFKai-SB); the browser remembers these choices.

## Quick start

1. Use WSL 2 (for example, Ubuntu) or Linux with Bash, Python 3.10 or newer, and Python's venv module. On Ubuntu, install a missing venv module with `sudo apt install python3-venv`.
2. Extract the release or clone this repository. In the directory containing `start.sh`, run:

   ```bash
   bash start.sh
   ```

3. The terminal shows the suggested **data directory**, whether it already contains a library, and available space. For a first run on WSL with D: mounted at `/mnt/d`, the suggestion is **`D:\SinanData`**. Press Enter to accept it. To change it, type an absolute path such as `D:\Research Papers\Sinan`, `/mnt/e/Papers`, or `~/papers`, then press Enter again to confirm the displayed choice. Type paths with spaces directly at the prompt, without quotes. Type `q` or press Ctrl+C to cancel.
4. After confirmation the launcher prepares a private Python environment, installs dependencies if needed and starts the server. The first install needs internet access. Once the server is listening, it tries to open your default browser. You can also open **http://127.0.0.1:8765** manually. Keep the terminal open and press Ctrl+C to stop.

### Native Windows

Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/) (tick **Add python.exe to PATH**), then double-click `start.bat` in the extracted folder. It works like `start.sh`: confirm the data directory (default `D:\SinanData`, or `%USERPROFILE%\SinanData` when there is no D: drive), wait for the first install, and the browser opens. Options are the same, for example `start.bat --data-dir "E:\Papers\Sinan" --yes`. WSL 2 remains supported.

### Windows package (no Python needed)

Download `sinan-windows-x64.zip` from the [Releases](https://github.com/polite629/sinan-papers/releases) page, extract it, and double-click `Sinan.exe` in the `Sinan` folder. A console window asks for the data directory as above; keep it open while you work. The program is not code-signed, so Windows SmartScreen may show **Windows protected your PC**: choose **More info → Run anyway**, or use `start.bat` with Python instead. To build the package yourself: `pip install -r requirements.txt pyinstaller`, then `pyinstaller sinan.spec`; the result is `dist/Sinan/`.

### Which directory will it use next time?

The launcher remembers the confirmed path in `~/.config/sinan/data-dir` (or under `$XDG_CONFIG_HOME`; on native Windows, `%APPDATA%\sinan\data-dir`). Suggestions follow this order: `--data-dir`, `SINAN_DATA`, saved choice, then the platform default. Native Linux and WSL without a mounted D: suggest `~/.local/share/sinan` on a fresh install. A saved or explicitly supplied Windows drive must be mounted before use. You can choose a different directory in the terminal.

If a library already exists at `~/.local/share/sinan` while the launcher suggests another directory, it prints that location. Enter that path to keep reading those papers. Choosing an empty directory opens a separate library. For an old custom directory, enter its actual path.

```bash
# Suggest a directory but still ask in an interactive terminal
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan'

# Start unattended, without opening a browser
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan' --yes --no-browser
```

`--yes` accepts the proposed directory immediately. With no terminal attached, an explicit path also counts as confirmation. Use the fixed loopback address above for both the website and its sign-in callback.

## Read your first paper

1. **Import a PDF.** Choose **Import paper**, select the PDF and assign a research topic. The server stores the original and extracts numbered text pages locally. Importing a PDF makes zero model calls.
2. **Choose how to create notes.** For your own AI, open **Analysis prompt** at the bottom left; it shows the prompt for the interface language. Copy the prompt, give it to your AI with the paper, then paste its answer or choose a UTF-8 `.md` file in the import dialog. For a paper already in your library, open **Layered reading → Import or edit Markdown**. For in-app generation, open **Connect AI** in the header, then either use **Continue with ChatGPT** and authorize plan usage, or enter an API base URL, key and model (see below), and click **Generate layered notes**. This generates a replacement for the analysis notes. The prompt is also available as a file. [English prompt](static/prompt.en.md) · [Traditional Chinese prompt](static/prompt.zh-TW.md)
3. **Read at the level you need.** The graph label is the `summary:` field of YAML front matter if present, otherwise the first text under `## One-Sentence Summary` (or `## 一句話重點`), otherwise the first level-two section. Level-two Markdown headings become expandable sections. Lists, tables, code, Mermaid diagrams and LaTeX math (inline `$...$` or `\(...\)`, display `$$...$$` or `\[...\]`) keep the explanation in reading order. A citation such as `[p.3]` opens physical PDF page 3, counting from 1. To translate the original text, translate one page or resume all untranslated text pages.
4. **Keep original figures inline.** Put `[[fig:2]]` on its own line. Click the placeholder, check the suggested PDF page and drag over the diagram and caption. Save the selection once to reuse it across the same paper. A click on a saved figure opens the original page. Mermaid code blocks are for explanatory diagrams supplied in the notes.
5. **Compare papers.** Open a research topic, create a directed relationship with a reason, or ask the assistant “Which workloads and baselines did these papers use?” Select the current paper or a topic of up to 12 papers. Inspect the PDF references before applying a proposed note or graph edge. For example, “B uses A as a baseline” is recorded from B to A.
6. **Check long tasks.** Leave the page open while translating. You may switch papers while analysis runs. Completion and failure messages include the paper's title. **Notifications** shows the last 25 notifications in the same browser.
7. **Take your notes elsewhere.** **Export notes** (left column) exports one paper, several, or whole topics. The **notes package (.zip)** holds one Markdown file per paper with front matter, its cropped figures under `figures/` (each `[[fig:2]]` becomes a standard image link), its relations and an `index.md`, so Obsidian or Notion can open it directly; it can also include the original PDFs, in which case `[p.3]` links to the page. **One merged Markdown file** puts the selected papers' notes and the relations among them in a single document for writing related work or for another AI; it can be downloaded or copied.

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
| `~/.config/sinan/data-dir` | Saved directory choice, subject to `XDG_CONFIG_HOME` |
| Browser | Notification history in local storage. The current chat is transient; applied notes and relationships are persistent. |

**Back up or move a library:** stop the server with Ctrl+C and copy `papers.sqlite3` to a backup or an empty destination. If SQLite journal or WAL sidecars remain, keep the database and its sidecars together. At the next start, select the destination and verify the papers and figures. Keep your original until verification. A new location may require a fresh sign-in. Changing the launch path does not copy existing data.

Opening papers and importing Markdown work without signing in. Model actions send the relevant text to the AI you connected under **Connect AI**.

**Your own API key.** Enter a base URL, an optional key and a model name, then use **Test connection**. Sinan calls the OpenAI-compatible `/chat/completions` endpoint. Examples: `https://api.openai.com/v1`, `https://openrouter.ai/api/v1`, `http://localhost:11434/v1` (Ollama, no key needed) and `http://localhost:8000/v1` (vLLM). The settings are saved in `<data-dir>/provider.json`. Without saved settings, the server reads `OPENAI_BASE_URL`, `OPENAI_API_KEY` and `SINAN_MODEL` from its environment; setting `SINAN_MODEL` selects the API by default. Environment values are never written to disk.

**ChatGPT account.** The server uses the connected account's OAuth token and OpenAI's Responses API. Eligible requests use that account's authorized plan allowance. This is a single-user loopback service; anyone distributing it can share the source without distributing their library or login. [OpenAI integration guide](https://developers.openai.com/siwc/token-sharing-open-source)

## Troubleshooting

- **Empty library after an upgrade:** check the directory printed at startup. Restart and enter the path that contains your previous `papers.sqlite3`.
- **Drive unavailable or directory unwritable:** mount the intended drive or choose another writable path. A Windows drive path uses the usual WSL mount layout under `/mnt`.
- **Browser did not open:** use the URL printed after the server starts. If port 8765 is occupied, stop the other instance and try again.
- **AI is unavailable:** verify authorization, network access and available plan usage. The Markdown import path works independently.

## Source map

- `start.sh` and `launcher.py` handle storage selection, environment setup and startup.
- `server.py` contains the local routes, database operations, analysis and retrieval. `connection.py` handles account authorization and model requests. `figures.py` renders PDF previews and crops.
- `static/` contains the browser interface, Markdown renderer and reusable prompt. Run the storage-selection tests from the repository root with `python3 -m unittest discover -s tests`. These tests do not need a ChatGPT account.

## License

Original Sinan code and documentation are released under the [BSD 3-Clause License](LICENSE). Frontend dependencies bundled under `static/vendor/` retain their own notices: [Marked](static/vendor/marked-LICENSE.md), [Mermaid](static/vendor/mermaid-LICENSE), [DOMPurify](static/vendor/dompurify-LICENSE), and [KaTeX](static/vendor/katex-LICENSE). Imported PDFs and user notes remain separate from the project's software license.
