# Sinan · 論文司南

[![Tests](https://github.com/polite629/sinan-papers/actions/workflows/ci.yml/badge.svg)](https://github.com/polite629/sinan-papers/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)

[English](README.md)

**在自己電腦上閱讀論文、追蹤方法脈絡的研究工作區。** 論文司南（Sinan，取名自古代指南工具「司南」）把每篇論文的一句話貢獻放上關聯圖譜，把筆記放在原始架構圖旁邊，每個重要主張都能一鍵回到 PDF 的出處頁面。

- **方法脈絡圖。** 每篇論文是一個節點，標示它的貢獻；「延伸方法」「比較基準」「引用」等有方向的關係，記錄兩篇論文為什麼相連。
- **能回到原文的筆記。** `[p.3]` 開啟 PDF 第 3 頁，`[[fig:2]]` 顯示你從 PDF 框選的原圖，LaTeX 數學式、表格與 Mermaid 圖都直接呈現。
- **不需要帳號。** 把內附的 Prompt 和 PDF 交給任何 AI，再貼上它寫出的 Markdown 即可。若要在站內分析、翻譯或跨篇提問，可連線 OpenAI 相容 API（OpenAI、OpenRouter、Ollama、vLLM）或 ChatGPT 帳號。
- **資料不被綁住。** 所有內容存在你電腦上的單一 SQLite 檔。可匯出 Markdown 與 PNG 裁切原圖，直接放進 Obsidian 或 Notion；也能把多篇合併成一份檔案，交給其他 AI 當作上下文。
- **英文與繁體中文。** 介面、Prompt 與產生的筆記跟隨瀏覽器語言；右上角 **EN / 中文** 可隨時切換，**Aa** 可調整字體大小及中英文字體。

## 快速開始

**Windows（不需 Python）：** 從[最新版本](https://github.com/polite629/sinan-papers/releases/latest)下載 `sinan-windows-x64.zip`，解壓縮後雙擊 `Sinan\Sinan.exe`。程式沒有數位簽章，Windows SmartScreen 可能顯示「**Windows 已保護您的電腦**」：點「**其他資訊 → 仍要執行**」。

**Windows、Linux 或 macOS（Python 3.10 以上）：**

1. Clone 或下載本專案。
2. 啟動：Windows 雙擊 `start.bat`；Linux、macOS 或 WSL 2 執行 `bash start.sh`。
3. 按 Enter 接受建議的資料目錄，或輸入其他路徑。首次啟動會安裝套件，完成後瀏覽器會開啟 **http://127.0.0.1:8765**。使用期間保留終端機，結束時按 Ctrl+C。

<details>
<summary><b>資料目錄、WSL 2 與啟動參數</b></summary>

**第一次啟動前。** Windows 請從 [python.org](https://www.python.org/downloads/) 安裝 Python，並勾選 **Add python.exe to PATH**。Ubuntu 或 WSL 若缺少 venv，可執行 `sudo apt install python3-venv`。首次啟動需要網路，套件會安裝到專案內的 `.venv`。

**選擇資料目錄。** 終端機會顯示建議目錄、是否已有論文庫及磁碟可用空間。按 Enter 接受；或輸入絕對路徑，確認畫面顯示新位置後再按一次 Enter。有空格的路徑直接輸入，無須加引號。輸入 `q` 或按 Ctrl+C 可取消。預設位置如下：

| 平台 | 建議目錄 |
| --- | --- |
| 原生 Windows | 有 D 槽時為 `D:\SinanData`，否則為 `%USERPROFILE%\SinanData` |
| WSL 2 | D 槽已掛載時為 `D:\SinanData`（即 `/mnt/d/SinanData`），否則為 `~/.local/share/sinan` |
| Linux 與 macOS | `~/.local/share/sinan` |

在 WSL 可以輸入 `D:\研究資料\Sinan` 這類 Windows 路徑，程式會轉換成 `/mnt/d/...`，該磁碟必須已掛載。

**下次會開啟哪個資料夾？** 確認過的路徑記在 `~/.config/sinan/data-dir`（有設定 `XDG_CONFIG_HOME` 時使用該位置；原生 Windows 為 `%APPDATA%\sinan\data-dir`）。建議順序依次為 `--data-dir`、環境變數 `SINAN_DATA`、上次選擇、平台預設。若 `~/.local/share/sinan` 已有論文庫而建議的是其他位置，終端機會列出它；輸入該路徑即可繼續使用。選擇空目錄會建立另一個論文庫。

**啟動參數**（`start.sh` 與 `start.bat` 相同）：

```bash
# 預填路徑，在終端機仍可確認或更改
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan'

# 明確指定目錄並略過互動，不自動開瀏覽器
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan' --yes --no-browser
```

`--yes` 直接接受建議位置。無互動終端機時，明確指定路徑也視為確認。網站與 ChatGPT 登入回呼都使用固定位址 http://127.0.0.1:8765。

**自行打包 Windows 版：** `pip install -r requirements.txt pyinstaller`，再執行 `pyinstaller sinan.spec`，結果在 `dist/Sinan/`。推送 `v*` tag 時，GitHub Actions 會自動打包並發佈。

</details>

## 第一次整理論文

右上角的 **?** 按鈕會在網站內開啟這份流程的精簡版；論文庫還是空的時候，第一次開啟也會自動顯示一次。

1. **匯入 PDF。** 點「匯入論文」，選取原始 PDF 並指定研究主題。網站在本機儲存 PDF，逐頁擷取文字。單純匯入不消耗模型額度。
2. **選擇筆記來源。** 若使用自己的 AI，點左下角「論文分析 Prompt」，將 Prompt 和論文一起交給 AI，再於匯入視窗貼上 Markdown 或選取 UTF-8 的 `.md` 檔。既有論文可從「分層閱讀 → 匯入或編輯 Markdown」更新。若要網站產生筆記，點右上角「連線 AI」，選擇「Continue with ChatGPT」並授權方案額度，或填入 API 網址、金鑰與模型（見[連線 AI](#連線-ai)），再點「產生分層筆記」。重新產生會替換原有分析正文。固定 Prompt 也可以獨立開啟。[論文分析 Prompt](static/prompt.zh-TW.md)（[英文版](static/prompt.en.md)）
3. **按需要深入閱讀。** 圖譜上的一句話說明依序取自 YAML frontmatter 的 `summary:`、`## 一句話重點`（或 `## One-Sentence Summary`）的第一段文字，或第一個二級標題下的文字。Markdown 二級標題成為可展開的區段，可保留清單、表格、程式碼、Mermaid 圖及 LaTeX 數學式（行內 `$...$` 或 `\(...\)`，獨立 `$$...$$` 或 `\[...\]`）。像 `[p.3]` 的標記可跳到 PDF 實體第 3 頁，第一頁從 1 開始。全文對照可選擇翻譯一頁或續譯剩餘文字頁。
4. **把架構圖放回講解旁。** 在筆記中單獨寫 `[[fig:2]]`，點「框選 PDF 原圖 2」，核對候選頁或手動換頁。拖曳選取架構圖與圖說並儲存，同一篇論文的相同圖號即可重複使用。點已存的原圖可回到 PDF 頁面。AI 額外繪製的教學流程圖則使用 Mermaid 程式碼區塊。
5. **比較研究方法。** 進入同一個主題後，可手動建立有方向的連線並寫下原因，或在研究對話選擇目前論文／目前圖譜（最多 12 篇），問「各篇使用哪些 workload 和 baseline？」先查核回答引用的頁面，再套用 AI 的筆記或關係提案。例如 B 採用 A 當 baseline，連線起點是 B、終點是 A。
6. **查看任務結果。** 翻譯期間保留網站分頁。分析時可以切換到別篇論文。成功或失敗都會顯示含論文名稱的通知，右上角「任務通知」可查看同一瀏覽器最近 25 則紀錄。
7. **把筆記帶走。** 左欄的「匯出筆記」可匯出單篇、多篇或整個研究主題。**筆記包（.zip）** 為每篇論文產生一個含 frontmatter 的 Markdown 檔，裁切原圖放在 `figures/`（`[[fig:2]]` 會轉成標準圖片連結），並附上論文關係與 `index.md`，可直接用 Obsidian 或 Notion 開啟；也可以附上原始 PDF，此時 `[p.3]` 會連到該頁。**合併為單一 Markdown** 把選取論文的筆記和彼此的關係集中在一份文件，方便寫 Related Work 或交給其他 AI，可下載或直接複製。

## 連線 AI

閱讀、匯入 Markdown、框選原圖、建立關係與匯出都不需要 AI。分層筆記、頁面翻譯與提問等功能，會把相關文字送到你在右上角「連線 AI」選擇的服務。

**使用自己的 API 金鑰（任何 OpenAI 相容端點）。** 填入 API 網址、金鑰（可留白）與模型名稱，再按「測試連線」。Sinan 會呼叫 `<API 網址>/chat/completions`。

| 服務 | API 網址 | 金鑰 |
| --- | --- | --- |
| OpenAI | `https://api.openai.com/v1` | 需要 |
| OpenRouter | `https://openrouter.ai/api/v1` | 需要 |
| Ollama（本機） | `http://localhost:11434/v1` | 不需要 |
| vLLM（本機） | `http://localhost:8000/v1` | 依你的設定 |

設定（含存下的金鑰）保存在 `<資料目錄>/provider.json`，金鑰不會再傳回瀏覽器。沒有存過設定時，伺服器會讀取環境變數 `OPENAI_BASE_URL`、`OPENAI_API_KEY` 與 `SINAN_MODEL`（設定 `SINAN_MODEL` 時預設使用 API），環境變數的值不會寫入檔案。

**使用 ChatGPT 帳號（Sign in with ChatGPT）。** 點「Continue with ChatGPT」會開啟 OpenAI 的登入頁。同意授權後，OpenAI 會導回 `http://127.0.0.1:8765/auth/callback`，本機伺服器以授權碼換取憑證（OAuth 2.0 + PKCE，並驗證 ID token），存放在 `<資料目錄>/account.json`。之後的請求送往 OpenAI Responses API，使用該帳號已授權的方案額度。前提是符合資格的 ChatGPT 方案，並且僅供本人在自己的電腦使用：每個人用自己的帳號登入，不分享憑證，也不架設給他人使用。分享 Sinan 原始碼不會連帶分享論文庫或登入資料。詳見 [OpenAI 開源應用整合說明](https://developers.openai.com/siwc/token-sharing-open-source)。

## 運作原理

| 操作 | 本機做的事 | 使用模型的時機 |
| --- | --- | --- |
| 開網站、匯入、瀏覽 | FastAPI 讀取 SQLite，瀏覽器畫圖譜與筆記。PDF 文字擷取、原圖裁切與流程圖繪製都在本機執行。 | 不呼叫模型 |
| 分析或翻譯 | 送出附頁碼的原文，較長論文先分批摘錄再整合。翻譯逐頁保存，可接續尚未翻譯的頁面。 | 點「產生分層筆記」或「翻譯」時，使用已授權帳號的額度 |
| 論文問答 | 模型先產生搜尋詞；Python 將所選論文切成有重疊的片段，按詞彙匹配程度排序。第二次請求使用摘錄、筆記與近期對話回答。 | 每題通常兩次；第二次請求可能包含**所選論文的個人筆記** |
| 套用提案 | 你確認 AI 建議的筆記或關係後，網站寫回 SQLite。 | 套用本身不需再呼叫模型 |

AI 分析目前使用 PDF 文字層。掃描文件需要先 OCR；雙欄文章、數學式及表格可能有擷取順序問題。研究數據仍應回 PDF 核對。關鍵詞檢索可能漏掉不同術語描述的證據。論文增加後，開站不會重跑 AI，但資料庫會占用更多磁碟空間，顯示整張圖譜也可能變慢。

## 儲存位置、備份與隱私

| 位置 | 內容 |
| --- | --- |
| `<資料目錄>/papers.sqlite3` | PDF、逐頁文字、翻譯、Markdown、個人筆記、原圖與論文關係 |
| 資料目錄內的 `account.json`、`host.json`、`registration.json` | 登入後可能產生的授權與註冊資料。帳號檔含有憑證，請使用權限適當的個人資料夾。 |
| `<資料目錄>/provider.json` | 選用的 AI 服務與 API 設定；若存過金鑰，也包含金鑰 |
| `~/.config/sinan/data-dir`（Windows 為 `%APPDATA%\sinan\data-dir`） | 上次確認的位置，亦受 `XDG_CONFIG_HOME` 設定影響 |
| 瀏覽器 | 通知存在本機瀏覽器。當前聊天暫存在分頁，套用過的筆記和關係保存在資料庫。 |

**把論文庫搬到 D 槽：** 先按 Ctrl+C 停止服務，將舊目錄裡的 `papers.sqlite3` 複製到新的空目錄，例如 `D:\SinanData`。若資料庫旁仍有 SQLite journal 或 WAL 相關檔案，請連同資料庫一起保留。重新執行啟動指令，選新位置並確認舊論文和原圖能打開。核對前保留原件。新位置可能需要重新登入。平常備份也採用同一方式。

## 常見問題

- **更新後清單空白：** 檢查啟動時列出的路徑，重新啟動並輸入原本存放 `papers.sqlite3` 的目錄。
- **磁碟未掛載或無法寫入：** 掛載目標磁碟，或選擇有寫入權限的位置。Windows 路徑以 WSL 常用的 `/mnt` 磁碟配置轉換。
- **瀏覽器沒有自動開啟：** 使用終端機顯示的網址。若連接埠 8765 已被占用，先停止舊實例再啟動。
- **AI 暫時無法使用：** 打開「連線 AI」按「測試連線」。使用 API 時檢查網址、模型名稱與金鑰，錯誤訊息會附上服務端的說明；使用 ChatGPT 時確認授權與方案額度。不連線 AI 也能匯入 Markdown。
- **Windows SmartScreen 擋下 `Sinan.exe`：** 免安裝版沒有數位簽章。點「其他資訊 → 仍要執行」，或安裝 Python 後改用 `start.bat`。

## 原始碼導覽

- `start.sh`、`start.bat` 與 `launcher.py` 處理資料目錄確認、Python 環境準備與啟動。
- `server.py` 包含本機路由、資料庫、分析與檢索。`connection.py` 負責連線 AI（ChatGPT 登入或 OpenAI 相容 API），`exporter.py` 產生匯出檔，`messages.py` 存放伺服器訊息的英文版，`figures.py` 負責 PDF 預覽與裁圖。
- `static/` 包含前端介面、Markdown 與數學式呈現，以及分析 Prompt（`prompt.en.md`、`prompt.zh-TW.md`）。
- `sinan.spec` 用來打包 Windows 版，`scripts/smoke_test.py` 檢查執行中的打包版。`.github/workflows/` 在 Linux、macOS、Windows 上跑測試，並在推送 `v*` tag 時發佈打包版。
- 在專案根目錄執行 `python3 -m unittest discover -s tests` 可跑測試；測試使用暫時的論文庫，不需要 AI 帳號。

## 授權

Sinan 自有程式及文件採用 [BSD 3-Clause License](LICENSE)。隨附的前端套件保留各自的授權文件：[Marked](static/vendor/marked-LICENSE.md)、[Mermaid](static/vendor/mermaid-LICENSE)、[DOMPurify](static/vendor/dompurify-LICENSE)、[KaTeX](static/vendor/katex-LICENSE)。匯入的論文與使用者筆記不適用專案的軟體授權。
