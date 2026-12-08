"""
MIDNIGHT - Personal Music Player with Email/Password + Google & GitHub OAuth
Setup:  pip install flask requests ytmusicapi yt-dlp authlib
Run:    python app.py      (opens http://127.0.0.1:5055 in your browser)
"""
import functools
import json
import os
import re
import sqlite3
import threading
import time
import webbrowser

import requests
import yt_dlp
from authlib.integrations.flask_client import OAuth
from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    request,
    send_from_directory,
    session,
    stream_with_context,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from ytmusicapi import YTMusic

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "midnight.db")

app = Flask(__name__)
app.secret_key = os.environ.get("MIDNIGHT_SECRET") or os.urandom(24)

oauth = OAuth(app)
google_enabled = bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"))
github_enabled = bool(os.environ.get("GITHUB_CLIENT_ID") and os.environ.get("GITHUB_CLIENT_SECRET"))

if google_enabled:
    oauth.register(
        name="google",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

if github_enabled:
    oauth.register(
        name="github",
        client_id=os.environ["GITHUB_CLIENT_ID"],
        client_secret=os.environ["GITHUB_CLIENT_SECRET"],
        access_token_url="https://github.com/login/oauth/access_token",
        authorize_url="https://github.com/login/oauth/authorize",
        api_base_url="https://api.github.com/",
        client_kwargs={"scope": "read:user user:email"},
    )

ytm = YTMusic()
search_cache, url_cache = {}, {}
DEFAULT_STATE = {"playlists": {}, "liked": [], "recent": []}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                provider TEXT NOT NULL DEFAULT 'local',
                provider_id TEXT,
                password_hash TEXT,
                state_json TEXT NOT NULL,
                UNIQUE(provider, provider_id)
            )
        """)


init_db()


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify(error="Unauthorized"), 401
        return fn(*args, **kwargs)
    return wrapper


def unique_username(base_name):
    clean = re.sub(r"[^a-zA-Z0-9_.-]", "", (base_name or "user").strip())[:24] or "listener"
    with get_db() as conn:
        candidate = clean
        n = 1
        while conn.execute("SELECT 1 FROM users WHERE username = ?", (candidate,)).fetchone():
            n += 1
            candidate = f"{clean[:20]}_{n}"
    return candidate


def get_or_create_oauth_user(provider, provider_id, suggested_name):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username FROM users WHERE provider = ? AND provider_id = ?",
            (provider, str(provider_id)),
        ).fetchone()
        if row:
            return {"id": row["id"], "username": row["username"]}

        uname = unique_username(suggested_name)
        cur = conn.execute(
            "INSERT INTO users (username, provider, provider_id, password_hash, state_json) VALUES (?, ?, ?, NULL, ?)",
            (uname, provider, str(provider_id), json.dumps(DEFAULT_STATE)),
        )
        return {"id": cur.lastrowid, "username": uname}


@app.errorhandler(Exception)
def on_error(e):
    return jsonify(error=str(e)), 500


@app.route("/")
def index():
    return send_from_directory(BASE, "index.html")


# ---------- Auth Routes ----------
@app.route("/api/auth/providers")
def auth_providers():
    return jsonify(google=google_enabled, github=github_enabled)


@app.route("/api/me")
def me():
    uid = session.get("user_id")
    if not uid:
        return jsonify(user=None)
    with get_db() as conn:
        row = conn.execute("SELECT id, username FROM users WHERE id = ?", (uid,)).fetchone()
    if not row:
        session.clear()
        return jsonify(user=None)
    return jsonify(user={"id": row["id"], "username": row["username"]})


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if len(username) < 2 or len(password) < 4:
        return jsonify(error="Username (min 2 chars) and password (min 4 chars) required."), 400
    try:
        with get_db() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, provider, provider_id, password_hash, state_json) VALUES (?, 'local', NULL, ?, ?)",
                (username, generate_password_hash(password), json.dumps(DEFAULT_STATE)),
            )
            uid = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify(error="Username already taken."), 409

    session["user_id"] = uid
    return jsonify(user={"id": uid, "username": username})


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ? AND provider = 'local'", (username,)).fetchone()
    if not row or not row["password_hash"] or not check_password_hash(row["password_hash"], password):
        return jsonify(error="Invalid username or password."), 401

    session["user_id"] = row["id"]
    return jsonify(user={"id": row["id"], "username": row["username"]})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify(ok=True)


@app.route("/auth/google")
def auth_google():
    if not google_enabled:
        return redirect("/?auth_error=Google+OAuth+not+configured")
    redirect_uri = url_for("auth_google_callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@app.route("/auth/google/callback")
def auth_google_callback():
    if not google_enabled:
        return redirect("/?auth_error=Google+OAuth+not+configured")
    token = oauth.google.authorize_access_token()
    info = token.get("userinfo") or oauth.google.userinfo()
    sub = info.get("sub") or info.get("email")
    name = info.get("name") or (info.get("email") or "").split("@")[0] or "google_user"
    user = get_or_create_oauth_user("google", sub, name)
    session["user_id"] = user["id"]
    return redirect("/")


@app.route("/auth/github")
def auth_github():
    if not github_enabled:
        return redirect("/?auth_error=GitHub+OAuth+not+configured")
    redirect_uri = url_for("auth_github_callback", _external=True)
    return oauth.github.authorize_redirect(redirect_uri)


@app.route("/auth/github/callback")
def auth_github_callback():
    if not github_enabled:
        return redirect("/?auth_error=GitHub+OAuth+not+configured")
    oauth.github.authorize_access_token()
    prof = oauth.github.get("user").json()
    gh_id = prof.get("id")
    name = prof.get("login") or prof.get("name") or "github_user"
    user = get_or_create_oauth_user("github", gh_id, name)
    session["user_id"] = user["id"]
    return redirect("/")


# ---------- Music Routes ----------
@app.route("/api/search")
@login_required
def search():
    q = request.args.get("q", "").strip()
    limit = int(request.args.get("limit", 20))
    if not q:
        return jsonify([])
    key = (q.lower(), limit)
    if key not in search_cache:
        out = []
        for r in ytm.search(q, filter="songs", limit=limit):
            if not r.get("videoId"):
                continue
            art = (r.get("thumbnails") or [{}])[-1].get("url", "")
            out.append({
                "id": r["videoId"],
                "title": r["title"],
                "artist": ", ".join(a["name"] for a in r.get("artists") or []) or "Unknown",
                "album": (r.get("album") or {}).get("name", ""),
                "dur": r.get("duration", ""),
                "art": re.sub(r"=w\d+-h\d+", "=w544-h544", art),
            })
        search_cache[key] = out
    return jsonify(search_cache[key])


def stream_info(vid, force_refresh=False):
    hit = url_cache.get(vid)
    if not force_refresh and hit and time.time() - hit[2] < 3600:
        return hit
    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"https://music.youtube.com/watch?v={vid}", download=False)
    url_cache[vid] = (info["url"], info.get("http_headers") or {}, time.time())
    return url_cache[vid]


@app.route("/api/stream/<vid>")
@login_required
def stream(vid):
    url, headers, _ = stream_info(vid)
    h = dict(headers)
    if request.headers.get("Range"):
        h["Range"] = request.headers["Range"]
    r = requests.get(url, headers=h, stream=True, timeout=20)
    if r.status_code == 403:
        url, headers, _ = stream_info(vid, force_refresh=True)
        h = dict(headers)
        if request.headers.get("Range"):
            h["Range"] = request.headers["Range"]
        r = requests.get(url, headers=h, stream=True, timeout=20)

    resp = Response(
        stream_with_context(r.iter_content(65536)),
        status=r.status_code,
        content_type=r.headers.get("Content-Type", "audio/mp4"),
    )
    for k in ("Content-Length", "Content-Range", "Accept-Ranges"):
        if k in r.headers:
            resp.headers[k] = r.headers[k]
    return resp


@app.route("/api/state", methods=["GET", "POST"])
@login_required
def state():
    uid = session["user_id"]
    if request.method == "POST":
        payload = json.dumps(request.get_json() or DEFAULT_STATE, ensure_ascii=False)
        with get_db() as conn:
            conn.execute("UPDATE users SET state_json = ? WHERE id = ?", (payload, uid))
        return jsonify(ok=True)

    with get_db() as conn:
        row = conn.execute("SELECT state_json FROM users WHERE id = ?", (uid,)).fetchone()
    if not row:
        return jsonify(DEFAULT_STATE)
    return jsonify(json.loads(row["state_json"]))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5055))
    if not os.environ.get("RENDER") and not os.environ.get("RAILWAY_ENVIRONMENT"):
        threading.Timer(1, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(host="0.0.0.0", port=port)