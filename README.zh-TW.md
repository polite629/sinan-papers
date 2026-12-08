# Sinan · 論文司南

[English](README.md)

論文司南（Sinan，取名自古代指南工具「司南」）幫你記住一個研究主題裡，每篇論文解決什麼問題、方法如何運作，以及前後作之間有什麼關係。圖譜上的節點顯示論文名稱與一句話貢獻。點進一篇，可以展開技術講解、對照原始架構圖，或從頁碼回到 PDF 核對實驗條件。

程式在自己的電腦上運行。你可以匯入慣用 AI 整理的 Markdown，也可以連線 AI 在站內產生筆記與問答：使用符合資格的 ChatGPT 帳號，或填入自己的 OpenAI 相容 API 金鑰（OpenAI、OpenRouter、本機的 Ollama 或 vLLM）。介面語言跟隨瀏覽器：中文瀏覽器開啟繁體中文，其他語言開啟英文。點右上角 **EN / 中文** 可切換，瀏覽器會記住選擇；站內產生的筆記、頁面翻譯與問答也會使用目前介面語言。**Aa** 按鈕可調整字體大小，並分別選擇中文字體（微軟正黑體或標楷體）與英文字體（Times New Roman 或系統字體），瀏覽器會記住設定。

## 安裝與啟動

1. 準備 WSL 2（例如 Ubuntu）或 Linux、Bash、Python 3.10 以上及 venv。Ubuntu 若缺少 venv，可執行 `sudo apt install python3-venv`。
2. 解壓縮或 clone 專案。在有 `start.sh` 的目錄執行：

   ```bash
   bash start.sh
   ```

3. 終端機會顯示**建議資料目錄、是否已有論文庫、磁碟可用空間**。第一次在 WSL 啟動，且 D 槽已掛載在 `/mnt/d` 時，預設為 **`D:\SinanData`**。直接按 Enter 接受。想更換路徑，可輸入 `D:\研究資料\Sinan`、`/mnt/e/Papers` 或 `~/papers`。確認畫面顯示新位置後，再按 Enter 啟動。在互動提示輸入有空格的路徑時無須加引號。輸入 `q` 或按 Ctrl+C 可取消。
4. 確認後，程式會建立 Python 虛擬環境，按需要安裝套件並啟動服務；首次安裝需要網路。服務開始監聽後會嘗試開啟預設瀏覽器，亦可手動開啟 **http://127.0.0.1:8765**。使用期間保留終端機，結束時按 Ctrl+C。

### 原生 Windows

從 [python.org](https://www.python.org/downloads/) 安裝 Python 3.10 以上（勾選 **Add python.exe to PATH**），再雙擊解壓縮資料夾裡的 `start.bat`。流程與 `start.sh` 相同：確認資料目錄（有 D 槽時預設 `D:\SinanData`，否則為 `%USERPROFILE%\SinanData`），等待首次安裝完成後會自動開啟瀏覽器。參數用法相同，例如 `start.bat --data-dir "E:\Papers\Sinan" --yes`。WSL 2 仍可繼續使用。

### Windows 免安裝版（不需 Python）

從 [Releases](https://github.com/polite629/sinan-papers/releases) 下載 `sinan-windows-x64.zip`，解壓縮後雙擊 `Sinan` 資料夾裡的 `Sinan.exe`。主控台視窗會像上面一樣詢問資料目錄，使用期間請保持開啟。程式沒有數位簽章，Windows SmartScreen 可能顯示「**Windows 已保護您的電腦**」：點「**其他資訊 → 仍要執行**」，或改用安裝 Python 後的 `start.bat`。若要自行打包：`pip install -r requirements.txt pyinstaller`，再執行 `pyinstaller sinan.spec`，結果在 `dist/Sinan/`。

### 下次會開啟哪個資料夾？

程式會將確認過的路徑記在 `~/.config/sinan/data-dir`（設定 `XDG_CONFIG_HOME` 時使用該位置；原生 Windows 為 `%APPDATA%\sinan\data-dir`）。建議順序依次為 `--data-dir`、環境變數 `SINAN_DATA`、上次選擇、平台預設。原生 Linux 或首次啟動時沒有掛載 D 槽的 WSL，會建議 `~/.local/share/sinan`。若已記住的 Windows 磁碟暫時沒有掛載，終端機會提示你掛載或改選目錄。

若 `~/.local/share/sinan` 裡已有論文庫，而啟動流程建議的是其他位置，終端機會列出這個路徑。想接著讀那裡的論文，輸入該路徑即可。若以前用過自訂資料夾，直接輸入原位置。選擇空目錄會建立另一個論文庫。

```bash
# 預填路徑，在終端機仍可確認或更改
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan'

# 明確指定目錄並略過互動，不自動開瀏覽器
bash start.sh --data-dir '/mnt/d/Research Papers/Sinan' --yes --no-browser
```

`--yes` 直接接受建議位置。無互動終端機時，明確指定路徑也視為確認。啟動網址與登入回呼均使用上面的固定位址。

## 第一次整理論文

1. **匯入 PDF。** 點「匯入論文」，選取原始 PDF 並指定研究主題。網站在本機儲存 PDF，逐頁擷取文字。單純匯入不消耗模型額度。
2. **選擇筆記來源。** 若使用自己的 AI，點左下角「論文分析 Prompt」，將 Prompt 和論文一起交給 AI，再於匯入視窗貼上 Markdown 或選取 UTF-8 的 `.md` 檔。既有論文可從「分層閱讀 → 匯入或編輯 Markdown」更新。若要網站產生筆記，點右上角「連線 AI」，選擇「Continue with ChatGPT」並授權方案額度，或填入 API 網址、金鑰與模型（見下方），再點「產生分層筆記」。重新產生會替換原有分析正文。固定 Prompt 也可以獨立開啟。[論文分析 Prompt](static/prompt.zh-TW.md)（[英文版](static/prompt.en.md)）
3. **按需要深入閱讀。** 圖譜上的一句話說明依序取自 YAML frontmatter 的 `summary:`、`## 一句話重點`（或 `## One-Sentence Summary`）的第一段文字，或第一個二級標題下的文字。Markdown 二級標題成為可展開的區段，可保留清單、表格、程式碼、Mermaid 圖及 LaTeX 數學式（行內 `$...$` 或 `\(...\)`，獨立 `$$...$$` 或 `\[...\]`）。像 `[p.3]` 的標記可跳到 PDF 實體第 3 頁，第一頁從 1 開始。全文對照可選擇翻譯一頁或續譯剩餘文字頁。
4. **把架構圖放回講解旁。** 在筆記中單獨寫 `[[fig:2]]`，點「框選 PDF 原圖 2」，核對候選頁或手動換頁。拖曳選取架構圖與圖說並儲存，同一篇論文的相同圖號即可重複使用。點已存的原圖可回到 PDF 頁面。AI 額外繪製的教學流程圖則使用 Mermaid 程式碼區塊。
5. **比較研究方法。** 進入同一個主題後，可手動建立有方向的連線並寫下原因，或在研究對話選擇目前論文／目前圖譜（最多 12 篇），問「各篇使用哪些 workload 和 baseline？」先查核回答引用的頁面，再套用 AI 的筆記或關係提案。例如 B 採用 A 當 baseline，連線起點是 B、終點是 A。
6. **查看任務結果。** 翻譯期間保留網站分頁。分析時可以切換到別篇論文。成功或失敗都會顯示含論文名稱的通知，右上角「任務通知」可查看同一瀏覽器最近 25 則紀錄。
7. **把筆記帶走。** 左欄的「匯出筆記」可匯出單篇、多篇或整個研究主題。**筆記包（.zip）** 為每篇論文產生一個含 frontmatter 的 Markdown 檔，裁切原圖放在 `figures/`（`[[fig:2]]` 會轉成標準圖片連結），並附上論文關係與 `index.md`，可直接用 Obsidian 或 Notion 開啟；也可以附上原始 PDF，此時 `[p.3]` 會連到該頁。**合併為單一 Markdown** 把選取論文的筆記和彼此的關係集中在一份文件，方便寫 Related Work 或交給其他 AI，可下載或直接複製。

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
| `~/.config/sinan/data-dir` | 上次確認的位置，亦受 `XDG_CONFIG_HOME` 設定影響 |
| 瀏覽器 | 通知存在本機瀏覽器。當前聊天暫存在分頁，套用過的筆記和關係保存在資料庫。 |

**把論文庫搬到 D 槽：** 先按 Ctrl+C 停止服務，將舊目錄裡的 `papers.sqlite3` 複製到新的空目錄，例如 `D:\SinanData`。若資料庫旁仍有 SQLite journal 或 WAL 相關檔案，請連同資料庫一起保留。重新執行啟動指令，選新位置並確認舊論文和原圖能打開。核對前保留原件。新位置可能需要重新登入。平常備份也採用同一方式。

本機閱讀和 Markdown 匯入無需登入。按下 AI 功能時，才會將對應文字送給你在「連線 AI」設定的服務。

**使用自己的 API 金鑰：** 填入 API 網址、金鑰（可留白）與模型名稱，再按「測試連線」。Sinan 會呼叫 OpenAI 相容的 `/chat/completions`。範例：`https://api.openai.com/v1`、`https://openrouter.ai/api/v1`、`http://localhost:11434/v1`（Ollama，不需金鑰）、`http://localhost:8000/v1`（vLLM）。設定存在 `<資料目錄>/provider.json`。沒有存過設定時，伺服器會讀取環境變數 `OPENAI_BASE_URL`、`OPENAI_API_KEY` 與 `SINAN_MODEL`；設定 `SINAN_MODEL` 時預設使用 API。環境變數的值不會寫入檔案。

**使用 ChatGPT 帳號：** 符合資格的請求使用本人授權的 ChatGPT 額度。此版本供單人本機使用。分享原始碼時，只需提供程式與文件，個人資料庫及登入憑證應留在自己的電腦。[OpenAI 整合說明](https://developers.openai.com/siwc/token-sharing-open-source)

## 常見問題

- **更新後清單空白：** 檢查啟動時列出的路徑，重新啟動並輸入原本存放 `papers.sqlite3` 的目錄。
- **磁碟未掛載或無法寫入：** 掛載目標磁碟，或選擇有寫入權限的位置。Windows 路徑以 WSL 常用的 `/mnt` 磁碟配置轉換。
- **瀏覽器沒有自動開啟：** 使用終端機顯示的網址。若連接埠 8765 已被占用，先停止舊實例再啟動。
- **AI 暫時無法使用：** 確認帳號授權、網路與方案額度；自己的 AI 筆記仍可透過 Markdown 匯入。

## 原始碼導覽

- `start.sh` 與 `launcher.py` 處理資料目錄確認、環境安裝與啟動。
- `server.py` 包含本機路由、資料庫、分析與檢索邏輯。`connection.py` 處理帳號授權和模型請求，`figures.py` 負責 PDF 預覽與裁圖。
- `static/` 包含前端介面、Markdown 呈現與固定 Prompt。在專案根目錄執行 `python3 -m unittest discover -s tests` 可測試目錄選擇流程，無需 ChatGPT 帳號。

## 授權

Sinan 自有程式及文件採用 [BSD 3-Clause License](LICENSE)。隨附的前端套件保留各自的授權文件：[Marked](static/vendor/marked-LICENSE.md)、[Mermaid](static/vendor/mermaid-LICENSE)、[DOMPurify](static/vendor/dompurify-LICENSE)、[KaTeX](static/vendor/katex-LICENSE)。匯入的論文與使用者筆記不適用專案的軟體授權。
