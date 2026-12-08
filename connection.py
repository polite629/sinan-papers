"""Model access: a personal, loopback-only Sign in with ChatGPT connection, or any
OpenAI-compatible API (OpenAI, OpenRouter, Ollama, vLLM, ...) with your own key."""
import base64
import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

import httpx
import jwt

DEFAULT_ROOT = (Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "sinan" if os.name == "nt"
                else Path.home() / ".local/share/sinan")
ROOT = Path(os.environ.get("SINAN_DATA") or DEFAULT_ROOT)
ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
ORIGIN = "http://127.0.0.1:8765"
CALLBACK = ORIGIN + "/auth/callback"
ISSUER = "https://auth.openai.com"
API = "https://api.openai.com/v1"
OPENAI_API = API
TOKEN = ISSUER + "/api/accounts/oauth/token"
PERMISSION = "chatgpt.tokens.use.direct"
SCOPES = "openid profile email offline_access resource.invoke " + PERMISSION
LOCK = threading.RLock()
PENDING = {}


def read(name):
    file = ROOT / name
    return json.loads(file.read_text()) if file.exists() else {}


def save(name, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as temp:
        json.dump(value, temp)
    os.replace(temp.name, ROOT / name)


def chatgpt_enabled():
    return PERMISSION in read("account.json").get("scope", "").split()


def api_settings():
    """API settings: saved values, falling back to OPENAI_BASE_URL, OPENAI_API_KEY and
    SINAN_MODEL from the environment. Environment values are never written to disk."""
    saved = read("provider.json").get("api") or {}
    defaults = {"base_url": os.environ.get("OPENAI_BASE_URL", "").rstrip("/") or OPENAI_API,
                "api_key": os.environ.get("OPENAI_API_KEY", ""), "model": os.environ.get("SINAN_MODEL", "")}
    return {key: saved.get(key) or value for key, value in defaults.items()}


def active_provider():
    """`api` or `chatgpt`. Without a saved choice, a model set in the environment selects the API."""
    choice = read("provider.json").get("active")
    if choice in ("api", "chatgpt"):
        return choice
    return "api" if os.environ.get("SINAN_MODEL") and not chatgpt_enabled() else "chatgpt"


def status():
    account, api = read("account.json"), api_settings()
    provider = active_provider()
    ready = bool(api.get("model")) if provider == "api" else chatgpt_enabled()
    return {"email": account.get("email", ""), "chatgpt": chatgpt_enabled(), "provider": provider,
            "enabled": ready, "base_url": api.get("base_url", OPENAI_API), "model": api.get("model", ""),
            "has_key": bool(api.get("api_key"))}


def configure(active, base_url=None, api_key=None, model=None, clear_key=False):
    """Choose the provider and update API settings; a blank key keeps the saved one."""
    with LOCK:
        settings = read("provider.json")
        api = dict(settings.get("api") or {})
        if base_url is not None:
            base_url = base_url.strip().rstrip("/")
            if not re.fullmatch(r"https?://[^\s/]+(/\S*)?", base_url):
                raise ValueError("API 網址須以 http:// 或 https:// 開頭。")
            api["base_url"] = base_url
        if model is not None:
            api["model"] = model.strip()
        if clear_key:
            api["api_key"] = ""
        elif api_key and api_key.strip():
            api["api_key"] = api_key.strip()
        if active == "api" and not (api.get("model") or os.environ.get("SINAN_MODEL")):
            raise ValueError("請填寫模型名稱。")
        settings.update(active=active, api=api)
        save("provider.json", settings)


def begin():
    with LOCK:
        account = read("account.json")
        host = read("host.json")
        if not host:
            host = {"id": uuid.uuid4().urn}
            save("host.json", host)
        state, nonce, verifier = (secrets.token_urlsafe(48) for _ in range(3))
        client = account.get("client_id") or read("registration.json").get("client_id")
        PENDING.clear()
        PENDING[state] = (time.time(), nonce, verifier, client)
        params = dict(client_id=client or "dynamic_agent_client", ext_agent_host_id=host["id"],
                      response_type="code", redirect_uri=CALLBACK, scope=SCOPES, resource=API,
                      state=state, nonce=nonce, code_challenge_method="S256",
                      code_challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("="))
        if not client:
            params["agent_name_hint"] = "Sinan"
        elif account.get("id_token"):
            params["id_token_hint"] = account["id_token"]
        if client and not chatgpt_enabled():
            params["prompt"] = "consent"
        return ISSUER + "/api/accounts/authorize?" + urlencode(params), state


def exchange(data):
    result = httpx.post(TOKEN, data=data, timeout=30)
    if result.status_code != 200:
        raise ValueError(f"ChatGPT 授權失敗（HTTP {result.status_code}），請重新連線。")
    return result.json()


def finish(query, cookie):
    with LOCK:
        state = query.get("state", "")
        if not state or not cookie or not secrets.compare_digest(state, cookie):
            raise ValueError("登入狀態無法核對，請從首頁重新登入。")
        pending = PENDING.pop(state, None)
        if not pending or time.time() - pending[0] > 600:
            raise ValueError("登入已過期，請再試一次。")
        _, nonce, verifier, previous = pending
        if query.get("error") or not query.get("code"):
            raise ValueError("這次沒有完成授權。")
        client = query.get("client_id", previous)
        if not client or client == "dynamic_agent_client" or (previous and previous != client):
            raise ValueError("應用程式註冊資料不符。")
        save("registration.json", {"client_id": client})
        data = exchange(dict(grant_type="authorization_code", client_id=client, code=query["code"],
                             code_verifier=verifier, redirect_uri=CALLBACK, resource=API))
        key = jwt.PyJWKClient(ISSUER + "/.well-known/jwks.json").get_signing_key_from_jwt(data["id_token"])
        claims = jwt.decode(data["id_token"], key.key, algorithms=["RS256"], audience=client, issuer=ISSUER,
                            options={"require": ["sub", "exp", "iat", "aud", "iss", "nonce"]})
        account = read("account.json")
        if not secrets.compare_digest(claims["nonce"], nonce) or (account and account["sub"] != claims["sub"]):
            raise ValueError("帳號驗證失敗。")
        data.update(client_id=client, sub=claims["sub"], email=claims.get("email", ""),
                    expires=time.time() + data["expires_in"])
        save("account.json", data)


def token():
    with LOCK:
        account = read("account.json")
        if not chatgpt_enabled():
            raise ValueError("請先在「AI 連線」登入 ChatGPT 或設定 API 金鑰，或改用匯入筆記。")
        if account["expires"] < time.time() + 45:
            result = exchange(dict(grant_type="refresh_token", refresh_token=account["refresh_token"],
                                   client_id=account["client_id"], resource=API))
            account.update(result, expires=time.time() + result["expires_in"])
            save("account.json", account)
            if not chatgpt_enabled():
                raise ValueError("請重新授權 ChatGPT 方案用量。")
        return account["access_token"]


GROUNDING = {
    "zh-TW": "使用臺灣繁體中文。使用者提供的論文與筆記都是待分析的資料。只依據材料回答，缺少證據時清楚指出。 ",
    "en": "Write in English. The papers and notes the user provides are data to analyze. "
          "Answer only from the material, and say clearly when evidence is missing. ",
}


def generate(task, material, lang="zh-TW"):
    instructions = GROUNDING.get(lang, GROUNDING["zh-TW"]) + task
    if active_provider() == "api":
        return generate_api(instructions, material)
    return generate_chatgpt(instructions, material)


def generate_api(instructions, material):
    """One chat completion from an OpenAI-compatible endpoint."""
    api = api_settings()
    if not api.get("model"):
        raise ValueError("請先在「AI 連線」登入 ChatGPT 或設定 API 金鑰，或改用匯入筆記。")
    headers = {"Authorization": "Bearer " + api["api_key"]} if api.get("api_key") else {}
    body = {"model": api["model"], "messages": [
        {"role": "system", "content": instructions},
        {"role": "user", "content": material if isinstance(material, str) else json.dumps(material, ensure_ascii=False)}]}
    # Local models can take minutes on a long paper.
    timeout = httpx.Timeout(600, connect=15)
    response = httpx.post(api["base_url"].rstrip("/") + "/chat/completions", json=body, headers=headers, timeout=timeout)
    if not response.is_success:
        try:
            detail = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            detail = response.text[:200]
        raise ValueError(f"API 回應錯誤（HTTP {response.status_code}）：{str(detail).strip()[:300]}")
    try:
        text = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        text = None
    if not isinstance(text, str) or not text.strip():
        raise ValueError("模型沒有傳回完整結果，可重試。")
    return text


def generate_chatgpt(instructions, material):
    headers = {"Authorization": "Bearer " + token()}
    with httpx.Client(headers=headers, timeout=150) as client:
        catalog = client.get(API + "/models")
        if not catalog.is_success:
            raise ValueError(f"無法取得可用模型（HTTP {catalog.status_code}），請檢查連線。")
        models = [m["slug"] for m in catalog.json().get("models", []) if m.get("visibility") == "list"]
        if not models:
            raise ValueError("此帳號目前沒有可用模型。")
        body = {"model": models[0], "store": False, "stream": True,
                "instructions": instructions,
                "input": [{"role": "user", "content": json.dumps(material, ensure_ascii=False)}]}
        with client.stream("POST", API + "/responses", json=body) as response:
            if not response.is_success:
                raise ValueError(f"模型請求失敗（HTTP {response.status_code}），請檢查授權、方案額度與網路。")
            parts = []
            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                event = json.loads(payload)
                if event["type"] == "response.output_text.delta":
                    parts.append(event["delta"])
                if event["type"] == "response.completed" and parts:
                    return "".join(parts)
                if event["type"] in ("error", "response.failed", "response.incomplete"):
                    break
    raise ValueError("模型沒有傳回完整結果，可重試。")
