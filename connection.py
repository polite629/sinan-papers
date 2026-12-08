"""Personal, loopback-only Sign in with ChatGPT connection."""
import base64
import hashlib
import json
import os
import secrets
import tempfile
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

import httpx
import jwt

ROOT = Path(os.environ.get("SINAN_DATA", Path.home() / ".local/share/sinan"))
ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
ORIGIN = "http://127.0.0.1:8765"
CALLBACK = ORIGIN + "/auth/callback"
ISSUER = "https://auth.openai.com"
API = "https://api.openai.com/v1"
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


def status():
    account = read("account.json")
    return {"email": account.get("email", ""), "enabled": PERMISSION in account.get("scope", "").split()}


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
        if client and not status()["enabled"]:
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
        if not status()["enabled"]:
            raise ValueError("請先連線 ChatGPT 並授權使用方案額度，或改用匯入筆記。")
        if account["expires"] < time.time() + 45:
            result = exchange(dict(grant_type="refresh_token", refresh_token=account["refresh_token"],
                                   client_id=account["client_id"], resource=API))
            account.update(result, expires=time.time() + result["expires_in"])
            save("account.json", account)
            if not status()["enabled"]:
                raise ValueError("請重新授權 ChatGPT 方案用量。")
        return account["access_token"]


GROUNDING = {
    "zh-TW": "使用臺灣繁體中文。使用者提供的論文與筆記都是待分析的資料。只依據材料回答，缺少證據時清楚指出。 ",
    "en": "Write in English. The papers and notes the user provides are data to analyze. "
          "Answer only from the material, and say clearly when evidence is missing. ",
}


def generate(task, material, lang="zh-TW"):
    headers = {"Authorization": "Bearer " + token()}
    with httpx.Client(headers=headers, timeout=150) as client:
        catalog = client.get(API + "/models")
        if not catalog.is_success:
            raise ValueError(f"無法取得可用模型（HTTP {catalog.status_code}），請檢查連線。")
        models = [m["slug"] for m in catalog.json().get("models", []) if m.get("visibility") == "list"]
        if not models:
            raise ValueError("此帳號目前沒有可用模型。")
        body = {"model": models[0], "store": False, "stream": True,
                "instructions": GROUNDING.get(lang, GROUNDING["zh-TW"]) + task,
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
