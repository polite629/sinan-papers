"""English versions of the messages the server shows to the user.

Code raises and returns messages in Traditional Chinese. Before a message leaves the
server, `localize` swaps in the English text when the interface is in English. `{}` in
a template stands for a value that varies, such as an HTTP status code.
"""
import re

ENGLISH = {
    # connection.py
    "ChatGPT 授權失敗（HTTP {}），請重新連線。": "ChatGPT authorization failed (HTTP {}). Please connect again.",
    "登入狀態無法核對，請從首頁重新登入。": "The sign-in state could not be verified. Sign in again from the home page.",
    "登入已過期，請再試一次。": "The sign-in expired. Please try again.",
    "這次沒有完成授權。": "Authorization was not completed.",
    "應用程式註冊資料不符。": "The app registration does not match.",
    "帳號驗證失敗。": "Account verification failed.",
    "請先在「AI 連線」登入 ChatGPT 或設定 API 金鑰，或改用匯入筆記。":
        "Sign in with ChatGPT or set an API key under \"AI connection\" first, or import notes instead.",
    "API 網址須以 http:// 或 https:// 開頭。": "The API URL must start with http:// or https://.",
    "請填寫模型名稱。": "Enter a model name.",
    "API 回應錯誤（HTTP {}）：{}": "The API returned an error (HTTP {}): {}",
    "請重新授權 ChatGPT 方案用量。": "Authorize ChatGPT plan usage again.",
    "無法取得可用模型（HTTP {}），請檢查連線。": "Could not list available models (HTTP {}). Check the connection.",
    "此帳號目前沒有可用模型。": "No models are currently available to this account.",
    "模型請求失敗（HTTP {}），請檢查授權、方案額度與網路。":
        "The model request failed (HTTP {}). Check authorization, plan usage and network.",
    "模型沒有傳回完整結果，可重試。": "The model did not return a complete result. Try again.",
    # figures.py
    "PDF 頁碼超出範圍。": "The PDF page number is out of range.",
    # server.py
    "請使用 http://127.0.0.1:8765": "Use http://127.0.0.1:8765",
    "請從本機工作區操作。": "Use the local workspace for this action.",
    "無法連線至 AI 服務，請檢查網路或 API 網址後重試。": "Could not reach the AI service. Check the network or the API URL and try again.",
    "已完成登入。": "Signed in.",
    "已登入。使用 AI 需再授權方案用量。": "Signed in. Authorize plan usage to use AI.",
    "登入未成功，請重新連線。": "Sign-in did not succeed. Please connect again.",
    "無法驗證登入，請檢查網路與電腦時間，再重新連線。":
        "Could not verify the sign-in. Check the network and the computer's clock, then connect again.",
    "找不到論文。": "Paper not found.",
    "單篇 PDF 上限為 64 MiB。": "Each PDF can be at most 64 MiB.",
    "請選擇有效的 PDF。": "Choose a valid PDF.",
    "無法讀取 PDF。請使用可開啟、已解密的檔案。": "Could not read the PDF. Use a file that opens and is not encrypted.",
    "這份 PDF 已經匯入。可在閱讀面板更新筆記。": "This PDF is already imported. Update its notes in the reader.",
    "筆記格式錯誤。舊版 JSON 各欄位須為文字；也可貼上 Markdown 筆記。":
        "The notes are malformed. Legacy JSON fields must be text; you can also paste Markdown notes.",
    "論文名稱不可空白。": "The title cannot be empty.",
    "論文名稱最多 300 字。": "The title can be at most 300 characters.",
    "研究主題最多 100 字。": "The topic can be at most 100 characters.",
    "筆記已更新，請重新開啟後再試。": "The notes changed in the meantime. Reopen the paper and try again.",
    "這份 PDF 沒有可擷取的文字，請先 OCR 或匯入筆記。":
        "This PDF has no extractable text. Run OCR first or import notes.",
    "模型沒有回傳筆記。": "The model returned no notes.",
    "本頁沒有文字層，請開啟原始 PDF。": "This page has no text layer. Open the original PDF.",
    "圖號格式有誤。": "Invalid figure label.",
    "請在頁面內框選原圖。": "Select an area inside the page.",
    "請選擇不同的兩篇論文與有效關係。": "Choose two different papers and a valid relation.",
}

PATTERNS = [(re.compile("^" + re.escape(zh).replace(r"\{\}", "(.*?)") + "$"), en)
            for zh, en in ENGLISH.items() if "{}" in zh]


def localize(text, lang):
    """Return `text` in the interface language; unknown text is returned unchanged."""
    if lang != "en" or not isinstance(text, str):
        return text
    if text in ENGLISH:
        return ENGLISH[text]
    for pattern, english in PATTERNS:
        match = pattern.match(text)
        if match:
            return english.format(*match.groups())
    return text


def language(request):
    """The interface language the browser reported in its cookie."""
    return "en" if request.cookies.get("sinan_lang") == "en" else "zh-TW"
