import os
import time
import secrets
import requests
import psycopg2
from fastapi import FastAPI
from fastapi.responses import RedirectResponse, HTMLResponse

APP = FastAPI()

PG_DSN = os.environ["PG_DSN"]

VK_CLIENT_ID = os.environ["VK_CLIENT_ID"]
VK_CLIENT_SECRET = os.environ["VK_CLIENT_SECRET"]
VK_REDIRECT_URI = os.environ["VK_REDIRECT_URI"]

AUTH_URL = "https://id.vk.com/authorize"
TOKEN_URL = "https://id.vk.com/oauth2/auth"

STATE_STORE = set()

def pg_conn():
    return psycopg2.connect(PG_DSN)

def save_tokens(access_token: str, refresh_token: str, expires_in: int, scope: str = None, token_type: str = None):
    expires_at = int(time.time()) + int(expires_in) - 30
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO vk_tokens (id, access_token, refresh_token, expires_at, scope, token_type)
                VALUES (1, %s, %s, to_timestamp(%s), %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                  access_token=EXCLUDED.access_token,
                  refresh_token=EXCLUDED.refresh_token,
                  expires_at=EXCLUDED.expires_at,
                  scope=EXCLUDED.scope,
                  token_type=EXCLUDED.token_type
            """, (access_token, refresh_token, expires_at, scope, token_type))

def exchange_code_for_tokens(code: str):
    data = {
        "grant_type": "authorization_code",
        "client_id": VK_CLIENT_ID,
        "client_secret": VK_CLIENT_SECRET,
        "redirect_uri": VK_REDIRECT_URI,
        "code": code,
    }
    r = requests.post(TOKEN_URL, data=data, timeout=30)
    r.raise_for_status()
    return r.json()

@APP.get("/auth/vk/login")
def vk_login():
    state = secrets.token_urlsafe(24)
    STATE_STORE.add(state)

    params = {
        "response_type": "code",
        "client_id": VK_CLIENT_ID,
        "redirect_uri": VK_REDIRECT_URI,
        "state": state,
        "scope": "wall,groups,offline",
    }
    url = requests.Request("GET", AUTH_URL, params=params).prepare().url
    return RedirectResponse(url)

@APP.get("/auth/vk/callback")
def vk_callback(code: str = None, state: str = None, error: str = None, error_description: str = None):
    if error:
        return HTMLResponse(f"<h3>VK OAuth error</h3><pre>{error}: {error_description}</pre>", status_code=400)

    if not code or not state or state not in STATE_STORE:
        return HTMLResponse("<h3>Invalid state/code</h3>", status_code=400)

    STATE_STORE.remove(state)

    tok = exchange_code_for_tokens(code)
    save_tokens(
        access_token=tok["access_token"],
        refresh_token=tok["refresh_token"],
        expires_in=tok.get("expires_in", 3600),
        scope=tok.get("scope"),
        token_type=tok.get("token_type"),
    )

    return HTMLResponse("<h3>OK</h3><p>Tokens saved to Postgres. You can close this tab.</p>")

@APP.get("/health")
def health():
    return {"ok": True}
