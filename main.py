# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import os
import re
import json
import subprocess
import tempfile
import shutil
import threading
import time
import queue
from pathlib import Path
from datetime import datetime, timedelta
import pytz
from flask import Flask, request, jsonify, send_file, redirect, render_template_string
from flask_cors import CORS
import yt_dlp
from concurrent.futures import ThreadPoolExecutor

# ============ ENVIRONMENT VARIABLES ============
os.environ["BGUTIL_PROVIDER_URL"] = "http://localhost:4416"
os.environ["YTDLP_POT_PROVIDER"] = "bgutil:http"

app = Flask(__name__)

# ============ IST TIMEZONE ============
IST = pytz.timezone('Asia/Kolkata')

def get_ist_now():
    return datetime.now(IST)

def get_ist_date():
    return datetime.now(IST).strftime('%Y-%m-%d')

def get_ist_iso():
    return datetime.now(IST).isoformat()

# ============ SERVER OPTIMIZATION ============
MAX_WORKERS = 80
THREAD_POOL = 100
REQUEST_QUEUE_MAX = 1000

# ============ WARP PROXY ============
WARP_PROXY = "socks5h://127.0.0.1:1080"

# ============ FULL CORS ============
CORS(app,
     origins="*",
     allow_headers=["*"],
     expose_headers=["*"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
     supports_credentials=True)

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', '*')
    response.headers.add('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE')
    response.headers.add('Access-Control-Expose-Headers', 'Content-Type, Content-Disposition, Content-Length, X-Cache, X-Response-Time')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Cache-Control', 'no-cache, no-store, must-revalidate')
    return response

# ============ THREAD POOLS ============
download_executor = ThreadPoolExecutor(max_workers=THREAD_POOL)
cache_executor = ThreadPoolExecutor(max_workers=20)

# ============ FILE LOCK ============
_file_lock = threading.Lock()

# ============ DIRECTORIES ============
DOWNLOAD_DIR = Path("downloads")
COOKIE_DIR = Path("cookies")
SONG_DIR = Path("SONG")
DOWNLOAD_DIR.mkdir(exist_ok=True)
COOKIE_DIR.mkdir(exist_ok=True)
SONG_DIR.mkdir(exist_ok=True)

# ============ URL CACHE FOR REDIRECT ============
URL_CACHE_FILE = "url_cache.json"
_url_cache = {}
_url_cache_lock = threading.Lock()

def load_url_cache():
    global _url_cache
    if os.path.exists(URL_CACHE_FILE):
        try:
            with open(URL_CACHE_FILE, 'r') as f:
                _url_cache = json.load(f)
        except:
            _url_cache = {}
    else:
        _url_cache = {}

def save_url_cache():
    with _url_cache_lock:
        try:
            with open(URL_CACHE_FILE, 'w') as f:
                json.dump(_url_cache, f, indent=2)
        except:
            pass

def get_cached_url(video_id, media_type):
    key = f"{video_id}_{media_type}"
    entry = _url_cache.get(key)
    if entry and time.time() - entry.get('timestamp', 0) < 21600:
        return entry.get('url')
    return None

def save_cached_url(video_id, media_type, url):
    key = f"{video_id}_{media_type}"
    with _url_cache_lock:
        _url_cache[key] = {'url': url, 'timestamp': time.time()}
        save_url_cache()

load_url_cache()

# ============ DATABASE FILES ============
KEYS_FILE = "keys.json"
USERS_FILE = "users.json"
LOGS_FILE = "logs.json"

# ============ BRANDING ============
BRAND_NAME = "VIP_X_OFFICIAL"
BRAND_PREFIX = "vipx"

# ============ HTML PAGE ============
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VIP X OFFICIAL - YouTube Download API</title>
    <link rel="icon" href="https://i.ytimg.com/vi/fuVej8opx6o/hqdefault.jpg">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        :root {
            --gold: #C9A227;
            --gold-dark: #A88B1C;
            --gold-light: #E8D48B;
            --gold-soft: rgba(201, 162, 39, 0.1);
            --text-dark: #1a1a1a;
            --text-muted: #5a5a5a;
            --bg: #F7F5F0;
            --white: #FFFFFF;
            --border: rgba(201, 162, 39, 0.16);
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif;
            background: var(--bg);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 40px 20px;
            color: var(--text-dark);
            position: relative;
            overflow-x: hidden;
        }
        .bg-shape {
            position: fixed;
            border-radius: 50%;
            filter: blur(100px);
            opacity: 0.45;
            z-index: 0;
            pointer-events: none;
        }
        .shape-1 {
            width: 520px;
            height: 520px;
            background: radial-gradient(circle, rgba(201, 162, 39, 0.22), transparent 70%);
            top: -200px;
            right: -140px;
        }
        .shape-2 {
            width: 420px;
            height: 420px;
            background: radial-gradient(circle, rgba(201, 162, 39, 0.14), transparent 70%);
            bottom: -160px;
            left: -120px;
        }
        .particle {
            position: fixed;
            width: 6px;
            height: 6px;
            background: var(--gold);
            border-radius: 50%;
            opacity: 0.25;
            z-index: 0;
            pointer-events: none;
            animation: floatParticle 14s ease-in-out infinite;
        }
        .p1 { top: 15%; left: 10%; animation-delay: 0s; }
        .p2 { top: 35%; right: 12%; animation-delay: -3s; width: 4px; height: 4px; }
        .p3 { bottom: 25%; left: 18%; animation-delay: -6s; width: 5px; height: 5px; }
        .p4 { top: 60%; right: 8%; animation-delay: -9s; }
        @keyframes floatParticle {
            0%, 100% { transform: translateY(0) translateX(0); opacity: 0.2; }
            50% { transform: translateY(-25px) translateX(12px); opacity: 0.4; }
        }
        .container {
            position: relative;
            z-index: 1;
            max-width: 920px;
            width: 100%;
            background: var(--white);
            border-radius: 28px;
            padding: 0;
            box-shadow: 0 4px 6px rgba(0,0,0,0.02), 0 25px 60px rgba(0,0,0,0.07), 0 0 0 1px rgba(201,162,39,0.1);
            overflow: hidden;
            animation: containerIn 0.8s cubic-bezier(0.16,1,0.3,1);
        }
        @keyframes containerIn {
            from { opacity: 0; transform: translateY(28px) scale(0.98); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        .top-bar {
            height: 4px;
            background: linear-gradient(90deg, #D4AF37, #C9A227, #E8D48B, #C9A227, #D4AF37);
            background-size: 200% 100%;
            animation: shine 6s linear infinite;
        }
        @keyframes shine {
            0% { background-position: 0% 0%; }
            100% { background-position: 200% 0%; }
        }
        .content { padding: 48px 48px 44px; }
        .logo { display: flex; align-items: center; gap: 16px; margin-bottom: 8px; }
        .logo-icon {
            width: 54px; height: 54px;
            background: linear-gradient(145deg, #D4AF37, #B8860B);
            border-radius: 16px;
            display: flex; align-items: center; justify-content: center;
            font-size: 20px; font-weight: 800; color: #fff;
            box-shadow: 0 8px 24px rgba(184,134,11,0.35);
            letter-spacing: 0.5px; position: relative;
        }
        .logo-icon::after {
            content: ''; position: absolute; inset: 0; border-radius: 16px;
            background: linear-gradient(145deg, rgba(255,255,255,0.25), transparent 60%);
        }
        .brand { font-size: 29px; font-weight: 800; color: var(--text-dark); letter-spacing: -0.5px; line-height: 1.1; }
        .brand span { color: var(--gold); }
        .subtitle {
            color: var(--text-muted); font-size: 15.5px; margin-bottom: 26px; font-weight: 500;
            margin-left: 70px; margin-top: -4px;
        }
        .status-badge {
            display: inline-flex; align-items: center; gap: 9px;
            background: rgba(34,197,94,0.09); color: #15803d;
            padding: 8px 18px; border-radius: 50px; font-size: 13.5px; font-weight: 600;
            border: 1px solid rgba(34,197,94,0.18); margin-bottom: 28px;
        }
        .status-dot {
            width: 9px; height: 9px; background: #22c55e; border-radius: 50%;
            box-shadow: 0 0 0 0 rgba(34,197,94,0.5);
            animation: pulse 2.2s infinite;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(34,197,94,0.5); }
            70% { box-shadow: 0 0 0 9px rgba(34,197,94,0); }
            100% { box-shadow: 0 0 0 0 rgba(34,197,94,0); }
        }
        .desc {
            color: var(--text-muted); font-size: 15.8px; line-height: 1.75;
            margin-bottom: 6px; max-width: 720px;
        }
        .desc strong { color: var(--gold-dark); font-weight: 650; }
        .section-title {
            margin: 44px 0 20px 0; font-weight: 700; font-size: 17px;
            color: var(--text-dark); display: flex; align-items: center; gap: 12px;
        }
        .section-title::after {
            content: ''; flex: 1; height: 1px;
            background: linear-gradient(90deg, rgba(201,162,39,0.4), transparent);
        }
        .grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
        }
        .card {
            background: #FDFCFA; border-radius: 18px; padding: 24px 22px;
            border: 1px solid var(--border);
            transition: all 0.35s cubic-bezier(0.4,0,0.2,1);
            position: relative; overflow: hidden; opacity: 0;
            animation: cardIn 0.6s ease forwards;
        }
        .card:nth-child(1) { animation-delay: 0.15s; }
        .card:nth-child(2) { animation-delay: 0.25s; }
        .card:nth-child(3) { animation-delay: 0.35s; }
        .card:nth-child(4) { animation-delay: 0.45s; }
        @keyframes cardIn {
            from { opacity: 0; transform: translateY(18px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .card::before {
            content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 3px;
            background: linear-gradient(90deg, transparent, var(--gold), transparent);
            opacity: 0; transition: opacity 0.3s ease;
        }
        .card:hover {
            transform: translateY(-6px);
            border-color: rgba(201,162,39,0.4);
            box-shadow: 0 16px 36px rgba(201,162,39,0.13);
            background: #fff;
        }
        .card:hover::before { opacity: 1; }
        .card .method {
            font-size: 11px; font-weight: 700; text-transform: uppercase;
            letter-spacing: 1.2px; color: var(--gold); margin-bottom: 10px;
        }
        .card .endpoint {
            font-size: 17px; font-weight: 700; color: var(--text-dark); margin-bottom: 7px;
        }
        .card .card-desc {
            font-size: 13.5px; color: var(--text-muted); line-height: 1.45;
        }
        .code-box {
            background: #1A1A1A; border-radius: 16px; padding: 20px 24px;
            margin: 14px 0; border: 1px solid rgba(201,162,39,0.22);
            font-family: 'SF Mono','Fira Code','Courier New',monospace;
            font-size: 13.5px; color: #E8D48B; word-break: break-all;
            transition: all 0.3s ease;
        }
        .code-box:hover {
            border-color: rgba(201,162,39,0.45);
            box-shadow: 0 8px 24px rgba(0,0,0,0.15);
        }
        .code-box .label {
            display: block; color: rgba(255,255,255,0.38); font-size: 12px;
            margin-bottom: 8px; font-weight: 500;
        }
        .btn-group {
            margin: 42px 0 8px 0; display: flex; flex-wrap: wrap; gap: 14px;
        }
        .btn-main {
            display: inline-flex; align-items: center; justify-content: center; gap: 10px;
            padding: 16px 30px;
            background: linear-gradient(145deg, #D4AF37, #B8860B);
            color: #fff; font-weight: 700; border-radius: 14px;
            text-decoration: none; transition: all 0.3s ease;
            font-size: 15.5px;
            box-shadow: 0 10px 28px rgba(184,134,11,0.4);
            border: none; cursor: pointer; position: relative; overflow: hidden;
        }
        .btn-main::after {
            content: ''; position: absolute; top: 0; left: -80%; width: 60%; height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.35), transparent);
            transition: left 0.5s ease;
        }
        .btn-main:hover {
            transform: translateY(-3px) scale(1.02);
            box-shadow: 0 14px 36px rgba(184,134,11,0.5);
            background: linear-gradient(145deg, #E0BC45, #C99A1A);
        }
        .btn-main:hover::after { left: 130%; }
        .btn {
            display: inline-flex; align-items: center; justify-content: center; gap: 8px;
            padding: 14px 24px; background: transparent;
            color: var(--gold-dark); font-weight: 650; border-radius: 14px;
            text-decoration: none; transition: all 0.3s ease;
            font-size: 14.5px; border: 1.5px solid rgba(201,162,39,0.4);
            cursor: pointer;
        }
        .btn:hover {
            background: var(--gold-soft); border-color: var(--gold);
            transform: translateY(-2px);
        }
        .btn-secondary {
            color: var(--text-dark);
            border-color: rgba(201,162,39,0.3);
        }
        .btn-secondary:hover {
            background: rgba(0,0,0,0.03);
            border-color: rgba(201,162,39,0.5);
        }
        .footer {
            margin-top: 48px; padding-top: 28px;
            border-top: 1px solid rgba(201,162,39,0.14);
            display: flex; justify-content: space-between; align-items: center;
            flex-wrap: wrap; gap: 16px;
        }
        .footer-text {
            color: var(--text-muted); font-size: 13.5px;
        }
        .footer-text a {
            color: var(--gold-dark); text-decoration: none; font-weight: 650;
            transition: color 0.2s;
        }
        .footer-text a:hover { color: var(--gold); }
        .badge-group { display: flex; gap: 10px; flex-wrap: wrap; }
        .badge {
            background: var(--gold-soft); padding: 6px 15px; border-radius: 50px;
            font-size: 12.5px; color: var(--gold-dark); font-weight: 600;
            border: 1px solid rgba(201,162,39,0.18);
        }
        @media (max-width: 680px) {
            .content { padding: 36px 24px 32px; }
            .brand { font-size: 24px; }
            .logo-icon { width: 48px; height: 48px; font-size: 17px; }
            .subtitle { margin-left: 0; margin-top: 6px; }
            .grid { grid-template-columns: 1fr; }
            .footer { flex-direction: column; text-align: center; }
            .btn-group { flex-direction: column; }
            .btn-main, .btn { width: 100%; }
        }
    </style>
</head>
<body>
    <div class="bg-shape shape-1"></div>
    <div class="bg-shape shape-2"></div>
    <div class="particle p1"></div>
    <div class="particle p2"></div>
    <div class="particle p3"></div>
    <div class="particle p4"></div>
    <div class="container">
        <div class="top-bar"></div>
        <div class="content">
            <div class="logo">
                <div class="logo-icon">VIP</div>
                <div class="brand">VIP X <span>OFFICIAL</span></div>
            </div>
            <div class="subtitle">⚡ High-Speed YouTube Download API</div>
            <div class="status-badge">
                <span class="status-dot"></span>
                API Status: Online
            </div>
            <p class="desc">
                Welcome to the official <strong>VIP X OFFICIAL</strong> YouTube Download API. 
                This powerful API allows you to download high-quality audio and video from YouTube with just one click.
                Get your API key and start building your applications today!
            </p>
            <h3 class="section-title">📡 API Endpoints</h3>
            <div class="grid">
                <div class="card">
                    <div class="method">GET</div>
                    <div class="endpoint">/download</div>
                    <div class="card-desc">Download audio / video with API key</div>
                </div>
                <div class="card">
                    <div class="method">GET</div>
                    <div class="endpoint">/info</div>
                    <div class="card-desc">Get full video metadata</div>
                </div>
                <div class="card">
                    <div class="method">GET</div>
                    <div class="endpoint">/key/info</div>
                    <div class="card-desc">Get your API key details</div>
                </div>
                <div class="card">
                    <div class="method">GET</div>
                    <div class="endpoint">/key/stats</div>
                    <div class="card-desc">Check usage statistics</div>
                </div>
            </div>
            <h3 class="section-title">🎯 Quick Example</h3>
            <div class="code-box">
                <span class="label"># Download Audio (MP3)</span>
                https://vipytapi.site/download?url=https://youtu.be/fuVej8opx6o&type=audio&api_key=YOUR_KEY
            </div>
            <div class="code-box">
                <span class="label"># Download Video (MP4)</span>
                https://vipytapi.site/download?url=https://youtu.be/fuVej8opx6o&type=video&api_key=YOUR_KEY
            </div>
            <div class="btn-group">
                <a href="https://vipmusic.pro/" class="btn-main" target="_blank">🎵 VIP Music Official Website</a>
                <a href="https://t.me/VIP_X_YT_API_BOT" class="btn-main" target="_blank">🚀 Get API Key</a>
                <a href="https://t.me/VIP_X_OFFICIAL" class="btn" target="_blank">👤 Contact Owner</a>
                <a href="https://t.me/VIP_X_MUSIC" class="btn btn-secondary" target="_blank">💬 Need Help?</a>
            </div>
            <div class="footer">
                <div class="footer-text">© 2026 <a href="#">VIP X OFFICIAL</a> — All Rights Reserved</div>
                <div class="badge-group">
                    <span class="badge">⚡ Fast</span>
                    <span class="badge">🔒 Secure</span>
                    <span class="badge">🎵 High Quality</span>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""

# ============ DATABASE FUNCTIONS ============

def load_json(file_path):
    if not os.path.exists(file_path):
        return {}
    try:
        with _file_lock:
            with open(file_path, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"⚠️ load_json error ({file_path}): {e}")
        return {}

def save_json(file_path, data):
    try:
        with _file_lock:
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
    except Exception as e:
        print(f"❌ save_json error ({file_path}): {e}")

def get_key(api_key):
    if not api_key:
        return None
    keys = load_json(KEYS_FILE)
    for k in keys.get("keys", []):
        if k.get("api_key") == api_key:
            return k
    return None

def update_key_status(api_key, status):
    keys = load_json(KEYS_FILE)
    for k in keys.get("keys", []):
        if k.get("api_key") == api_key:
            k["status"] = status
            save_json(KEYS_FILE, keys)
            return True
    return False

def update_usage(api_key, media_type="audio"):
    """Update usage - ALWAYS CALLED after successful download"""
    try:
        keys = load_json(KEYS_FILE)
        today = get_ist_date()
        
        for k in keys.get("keys", []):
            if k.get("api_key") == api_key:
                # Ensure usage structure
                if "usage" not in k:
                    k["usage"] = {}
                if "today" not in k["usage"]:
                    k["usage"]["today"] = {"requests": 0, "audio": 0, "video": 0}
                if "total" not in k["usage"]:
                    k["usage"]["total"] = {"requests": 0, "audio": 0, "video": 0}
                if "last_reset" not in k["usage"]:
                    k["usage"]["last_reset"] = today
                
                # Check if date changed -> reset today's counter
                if k["usage"]["last_reset"] != today:
                    print(f"🔄 Date changed: {k['usage']['last_reset']} → {today}, resetting counters")
                    k["usage"]["today"] = {"requests": 0, "audio": 0, "video": 0}
                    k["usage"]["last_reset"] = today
                
                # Increment today
                k["usage"]["today"]["requests"] = k["usage"]["today"].get("requests", 0) + 1
                k["usage"]["today"][media_type] = k["usage"]["today"].get(media_type, 0) + 1
                
                # Increment total
                k["usage"]["total"]["requests"] = k["usage"]["total"].get("requests", 0) + 1
                k["usage"]["total"][media_type] = k["usage"]["total"].get(media_type, 0) + 1
                
                save_json(KEYS_FILE, keys)
                print(f"✅ USAGE UPDATED | Key: {api_key[:20]}... | Type: {media_type} | Today: {k['usage']['today']} | Total: {k['usage']['total']}")
                return True
        
        print(f"⚠️ Key not found for usage: {api_key[:20]}...")
        return False
    except Exception as e:
        print(f"❌ update_usage ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

def is_user_banned(user_id):
    users = load_json(USERS_FILE)
    if str(user_id) in users:
        return users[str(user_id)].get("is_banned", False)
    return False

# ============ API KEY VALIDATION ============

def validate_api_key(api_key):
    if not api_key:
        return None, "Missing API key"
    
    key = get_key(api_key)
    if not key:
        return None, "Invalid API key"
    
    if key.get("status") != "active":
        return None, f"Key is {key.get('status')}"
    
    user_id = key.get("user_id")
    if user_id and is_user_banned(user_id):
        return None, "User is banned"
    
    expires_at = key.get("expires_at")
    if expires_at:
        try:
            exp_date = datetime.fromisoformat(expires_at)
            # Handle naive datetime (old keys)
            if exp_date.tzinfo is None:
                exp_date = IST.localize(exp_date)
            if get_ist_now() > exp_date:
                update_key_status(api_key, "expired")
                return None, "Key has expired"
        except Exception as e:
            print(f"⚠️ Expiry check error: {e}")
    
    today = get_ist_date()
    usage = key.get("usage", {})
    today_usage = usage.get("today", {})
    last_reset = usage.get("last_reset", today)
    daily_limit = key.get("daily_limit", 1000)
    
    # If date changed since last_reset, treat today's counter as 0
    if last_reset != today:
        today_usage = {"requests": 0, "audio": 0, "video": 0}
    
    if today_usage.get("requests", 0) >= daily_limit:
        return None, f"Daily limit reached ({daily_limit} requests/day)"
    
    return key, None

# ============ COOKIE FUNCTIONS ============

_cookie_cache = None
_cookie_cache_time = 0

def get_cookie_file() -> str:
    global _cookie_cache, _cookie_cache_time
    now = time.time()
    if _cookie_cache is None or now - _cookie_cache_time > 300:
        cookie_files = list(COOKIE_DIR.glob("*.txt"))
        _cookie_cache = str(cookie_files[0]) if cookie_files else None
        _cookie_cache_time = now
    return _cookie_cache

def extract_video_id(url: str) -> str:
    if re.match(r"^[\w-]{11}$", url):
        return url
    
    url = url.split('?')[0]
    patterns = [
        r'(?:youtube\.com\/watch\?v=)([\w-]+)',
        r'(?:youtu\.be\/)([\w-]+)',
        r'(?:youtube\.com\/embed\/)([\w-]+)',
        r'(?:youtube\.com\/v\/)([\w-]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return url.split('/')[-1].split('?')[0]

def is_youtube_url(url: str) -> bool:
    if re.match(r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+$", url):
        return True
    if re.match(r"^[\w-]{11}$", url):
        return True
    return False

# ============ CACHE FUNCTIONS ============

def get_cached_file(video_id: str, media_type: str) -> str:
    ext = "m4a" if media_type == "audio" else "mp4"
    cache_path = SONG_DIR / f"{video_id}.{ext}"
    if cache_path.exists() and cache_path.stat().st_size > 0:
        return str(cache_path)
    return None

def save_to_cache(file_path: str, video_id: str, media_type: str) -> str:
    ext = "m4a" if media_type == "audio" else "mp4"
    cache_path = SONG_DIR / f"{video_id}.{ext}"
    shutil.copy2(file_path, cache_path)
    return str(cache_path)

def cleanup_cache(days: int = 30):
    now = time.time()
    for file in SONG_DIR.glob("*"):
        if file.is_file():
            if now - file.stat().st_mtime > days * 86400:
                file.unlink()
                print(f"🗑️ Deleted old cache: {file.name}")

def cache_cleanup_scheduler():
    while True:
        now = get_ist_now()
        next_run = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        sleep_seconds = (next_run - now).total_seconds()
        time.sleep(sleep_seconds)
        cleanup_cache(days=30)
        print(f"🧹 Cache cleaned up at {get_ist_now().strftime('%Y-%m-%d %H:%M:%S')}")

try:
    cleanup_thread = threading.Thread(target=cache_cleanup_scheduler, daemon=True)
    cleanup_thread.start()
    print("🔄 Cache cleanup scheduler started (runs daily at midnight)")
except Exception as e:
    print(f"⚠️ Could not start cache cleanup scheduler: {e}")

# ============ REQUEST QUEUE ============
request_queue = queue.Queue(maxsize=REQUEST_QUEUE_MAX)

# ============ DOWNLOAD FUNCTIONS ============

def download_audio_parallel(url: str, cookie_file: str, video_id: str) -> str:
    temp_dir = tempfile.gettempdir()
    temp_file = os.path.join(temp_dir, f"{video_id}.m4a")
    
    if re.match(r"^[\w-]{11}$", url):
        url = f"https://youtu.be/{url}"
    
    cmd = [
        "yt-dlp",
        "--cookies", cookie_file,
        "--proxy", WARP_PROXY,
        "--js-runtimes", "quickjs",
        "--extractor-args", "youtube:player_client=android",
        "--extractor-args", "youtube:po_token=android.gvs+",
        "--sleep-requests", "0",
        "--sleep-interval", "0",
        "--max-sleep-interval", "0",
        "--min-sleep-interval", "0",
        "--no-check-formats",
        "--no-part",
        "--concurrent-fragments", "32",
        "--http-chunk-size", "10M",
        "-f", "140/139/251/250",
        "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "-o", temp_file,
        url
    ]
    
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        raise Exception(f"Download failed: {stderr.decode()[:200]}")
    
    if os.path.exists(temp_file):
        return temp_file
    
    for ext in ['m4a', 'webm', 'mp3']:
        alt_file = os.path.join(temp_dir, f"{video_id}.{ext}")
        if os.path.exists(alt_file):
            return alt_file
    
    raise Exception("File not found after download")

def download_video_parallel(url: str, cookie_file: str, video_id: str) -> str:
    temp_dir = tempfile.gettempdir()
    temp_file = os.path.join(temp_dir, f"{video_id}.mp4")
    
    if re.match(r"^[\w-]{11}$", url):
        url = f"https://youtu.be/{url}"
    
    cmd = [
        "yt-dlp",
        "--cookies", cookie_file,
        "--proxy", WARP_PROXY,
        "--js-runtimes", "quickjs",
        "--extractor-args", "youtube:player_client=android",
        "--extractor-args", "youtube:po_token=android.gvs+",
        "--sleep-requests", "0",
        "--sleep-interval", "0",
        "--max-sleep-interval", "0",
        "--min-sleep-interval", "0",
        "--no-check-formats",
        "--no-part",
        "--concurrent-fragments", "32",
        "--http-chunk-size", "10M",
        "-f", "134+140/134+139/160+140/160+139/bestvideo+bestaudio/best",
        "--merge-output-format", "mp4",
        "--postprocessor-args", "ffmpeg:-threads 8 -preset ultrafast",
        "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "-o", temp_file,
        url
    ]
    
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        raise Exception(f"Download failed: {stderr.decode()[:200]}")
    
    if not os.path.exists(temp_file):
        raise Exception("File not found after download")
    
    return temp_file

def download_audio_fast(url: str):
    cookie_file = get_cookie_file()
    video_id = extract_video_id(url)
    
    future = download_executor.submit(download_audio_parallel, url, cookie_file, video_id)
    file_path = future.result(timeout=120)
    
    return file_path

def download_video_fast(url: str):
    cookie_file = get_cookie_file()
    video_id = extract_video_id(url)
    
    future = download_executor.submit(download_video_parallel, url, cookie_file, video_id)
    file_path = future.result(timeout=180)
    
    return file_path

# ============ API ENDPOINTS ============

@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/download', methods=['GET', 'POST', 'OPTIONS'])
def download():
    if request.method == 'OPTIONS':
        response = jsonify({"status": "ok"})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', '*')
        response.headers.add('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        response.headers.add('Access-Control-Max-Age', '86400')
        return response, 200
    
    if request.method == 'POST':
        data = request.get_json() or {}
        url = data.get('url') or request.form.get('url')
        media_type = data.get('type') or request.form.get('type', 'audio').lower()
        api_key = data.get('api_key') or request.form.get('api_key')
    else:
        url = request.args.get('url')
        media_type = request.args.get('type', 'audio').lower()
        api_key = request.args.get('api_key')
    
    if not url:
        return jsonify({"error": "Missing 'url' parameter"}), 400
    
    if not is_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL or Video ID"}), 400
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key' parameter"}), 401
    
    key_info, error = validate_api_key(api_key)
    if error:
        return jsonify({"error": error}), 401
    
    if media_type not in ['audio', 'video']:
        return jsonify({"error": "Type must be 'audio' or 'video'"}), 400
    
    start_time = time.time()
    
    try:
        video_id = extract_video_id(url)
        file_extension = "m4a" if media_type == "audio" else "mp4"
        filename = f"{video_id}.{file_extension}"
        mimetype = "audio/mp4" if media_type == "audio" else "video/mp4"
        
        # ============ CHECK CACHE FIRST ============
        cached_file = get_cached_file(video_id, media_type)
        if cached_file:
            elapsed = time.time() - start_time
            print(f"⚡ FILE CACHE HIT! {video_id} in {elapsed:.2f}s")
            
            # Update usage (ALWAYS - even on cache hit)
            update_usage(api_key, media_type)
            
            response = send_file(
                cached_file,
                as_attachment=True,
                download_name=filename,
                mimetype=mimetype
            )
            response.headers.add('X-Cache', 'FILE-HIT')
            response.headers.add('X-Response-Time', f'{elapsed:.2f}s')
            return response
        
        # ============ DOWNLOAD FROM YOUTUBE ============
        print(f"📥 CACHE MISS! Downloading {video_id} from YouTube")
        
        if media_type == "audio":
            file_path = download_audio_fast(url)
        else:
            file_path = download_video_fast(url)
        
        # ============ SAVE TO CACHE ============
        try:
            cached_path = save_to_cache(file_path, video_id, media_type)
            file_to_send = cached_path
        except Exception as e:
            print(f"⚠️ Could not save to cache: {e}")
            file_to_send = file_path
        
        # ============ UPDATE USAGE (ALWAYS - even after fresh download) ============
        update_usage(api_key, media_type)
        
        elapsed = time.time() - start_time
        print(f"📥 DOWNLOAD COMPLETE! {video_id} in {elapsed:.2f}s")
        
        response = send_file(
            file_to_send,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        response.headers.add('X-Cache', 'MISS')
        response.headers.add('X-Response-Time', f'{elapsed:.2f}s')
        return response
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"❌ Error after {elapsed:.2f}s: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/info', methods=['GET', 'POST', 'OPTIONS'])
def info():
    if request.method == 'OPTIONS':
        return '', 200
    
    if request.method == 'POST':
        data = request.get_json() or {}
        url = data.get('url') or request.form.get('url')
        api_key = data.get('api_key') or request.form.get('api_key')
    else:
        url = request.args.get('url')
        api_key = request.args.get('api_key')
    
    if not url:
        return jsonify({"error": "Missing 'url' parameter"}), 400
    
    if not is_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL or Video ID"}), 400
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key' parameter"}), 401
    
    key_info, error = validate_api_key(api_key)
    if error:
        return jsonify({"error": error}), 401
    
    if re.match(r"^[\w-]{11}$", url):
        url = f"https://youtu.be/{url}"
    
    cookie_file = get_cookie_file()
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'cookiefile': cookie_file,
        'proxy': WARP_PROXY,
        'js_runtimes': {'quickjs': {}},
        'remote_components': ['ejs:npm'],
        'extractor_args': {
            'youtube': {
                'player_client': ['android'],
                'po_token': ['android.gvs+'],
            }
        }
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            return jsonify({
                "video_id": info.get('id'),
                "title": info.get('title'),
                "duration": info.get('duration'),
                "uploader": info.get('uploader'),
                "thumbnail": info.get('thumbnail'),
                "view_count": info.get('view_count'),
                "formats": [{
                    "format_id": f.get('format_id'),
                    "ext": f.get('ext'),
                    "height": f.get('height'),
                    "filesize_mb": round(f.get('filesize', 0) / (1024 * 1024), 2) if f.get('filesize') else None,
                } for f in info.get('formats', []) if f.get('height') or f.get('acodec') != 'none']
            })
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/key/info', methods=['GET', 'OPTIONS'])
def key_info():
    if request.method == 'OPTIONS':
        return '', 200
        
    api_key = request.args.get('api_key')
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key' parameter"}), 400
    
    key = get_key(api_key)
    if not key:
        return jsonify({"error": "Invalid API key"}), 404
    
    return jsonify({
        "api_key": key.get("api_key"),
        "tier": key.get("tier"),
        "daily_limit": key.get("daily_limit"),
        "status": key.get("status"),
        "created_at": key.get("created_at"),
        "expires_at": key.get("expires_at"),
        "label": key.get("label"),
        "usage": key.get("usage", {})
    })

@app.route('/key/stats', methods=['GET', 'OPTIONS'])
def key_stats():
    if request.method == 'OPTIONS':
        return '', 200
        
    api_key = request.args.get('api_key')
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key' parameter"}), 400
    
    key = get_key(api_key)
    if not key:
        return jsonify({"error": "Invalid API key"}), 404
    
    today = get_ist_date()
    usage = key.get("usage", {})
    today_usage = usage.get("today", {})
    total_usage = usage.get("total", {})
    last_reset = usage.get("last_reset", today)
    daily_limit = key.get("daily_limit", 1000)
    
    # If date changed, show 0
    if last_reset != today:
        today_usage = {"requests": 0, "audio": 0, "video": 0}
    
    remaining = max(0, daily_limit - today_usage.get("requests", 0))
    
    return jsonify({
        "today": {
            "requests": today_usage.get("requests", 0),
            "audio": today_usage.get("audio", 0),
            "video": today_usage.get("video", 0),
            "remaining": remaining,
            "limit": daily_limit
        },
        "total": {
            "requests": total_usage.get("requests", 0),
            "audio": total_usage.get("audio", 0),
            "video": total_usage.get("video", 0)
        }
    })

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "time": get_ist_iso()})

# ============ ADMIN ENDPOINTS ============

ADMIN_KEYS = ["vipx_admin_super_secret_2024"]

@app.route('/admin/create_key', methods=['POST', 'OPTIONS'])
def admin_create_key():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    user_id = data.get('user_id')
    tier = data.get('tier', 'Free')
    daily_limit = data.get('daily_limit')
    validity_days = data.get('validity_days')
    label = data.get('label')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not user_id:
        return jsonify({"error": "Missing 'user_id'"}), 400
    
    import secrets, string
    api_key = f"{BRAND_PREFIX}{''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(28))}"
    created_at = get_ist_iso()
    expires_at = (get_ist_now() + timedelta(days=validity_days or 28)).isoformat()
    today = get_ist_date()
    
    new_key = {
        "api_key": api_key,
        "user_id": str(user_id),
        "tier": tier,
        "daily_limit": daily_limit or 1000,
        "created_at": created_at,
        "expires_at": expires_at,
        "status": "active",
        "label": label or f"{tier} Key",
        "usage": {
            "today": {"requests": 0, "audio": 0, "video": 0},
            "total": {"requests": 0, "audio": 0, "video": 0},
            "last_reset": today
        }
    }
    
    keys = load_json(KEYS_FILE)
    if "keys" not in keys:
        keys["keys"] = []
    keys["keys"].append(new_key)
    save_json(KEYS_FILE, keys)
    
    return jsonify({
        "status": "success",
        "api_key": api_key,
        "tier": tier,
        "daily_limit": daily_limit or 1000,
        "message": f"Key created successfully for user {user_id}"
    })

@app.route('/admin/suspend', methods=['POST', 'OPTIONS'])
def admin_suspend_key():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    api_key = data.get('api_key')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key'"}), 400
    
    if update_key_status(api_key, "suspended"):
        return jsonify({"status": "success", "message": f"Key {api_key} suspended"})
    
    return jsonify({"error": "Key not found"}), 404

@app.route('/admin/unsuspend', methods=['POST', 'OPTIONS'])
def admin_unsuspend_key():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    api_key = data.get('api_key')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not api_key:
        return jsonify({"error": "Missing 'api_key'"}), 400
    
    if update_key_status(api_key, "active"):
        return jsonify({"status": "success", "message": f"Key {api_key} unsuspended"})
    
    return jsonify({"error": "Key not found"}), 404

@app.route('/admin/ban', methods=['POST', 'OPTIONS'])
def admin_ban_user():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    user_id = data.get('user_id')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not user_id:
        return jsonify({"error": "Missing 'user_id'"}), 400
    
    users = load_json(USERS_FILE)
    if str(user_id) in users:
        users[str(user_id)]["is_banned"] = True
        save_json(USERS_FILE, users)
        return jsonify({"status": "success", "message": f"User {user_id} banned"})
    
    return jsonify({"error": "User not found"}), 404

@app.route('/admin/unban', methods=['POST', 'OPTIONS'])
def admin_unban_user():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    user_id = data.get('user_id')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not user_id:
        return jsonify({"error": "Missing 'user_id'"}), 400
    
    users = load_json(USERS_FILE)
    if str(user_id) in users:
        users[str(user_id)]["is_banned"] = False
        save_json(USERS_FILE, users)
        return jsonify({"status": "success", "message": f"User {user_id} unbanned"})
    
    return jsonify({"error": "User not found"}), 404

@app.route('/admin/set_limit', methods=['POST', 'OPTIONS'])
def admin_set_limit():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    api_key = data.get('api_key')
    daily_limit = data.get('daily_limit')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not api_key or not daily_limit:
        return jsonify({"error": "Missing 'api_key' or 'daily_limit'"}), 400
    
    keys = load_json(KEYS_FILE)
    for k in keys.get("keys", []):
        if k.get("api_key") == api_key:
            k["daily_limit"] = daily_limit
            save_json(KEYS_FILE, keys)
            return jsonify({"status": "success", "message": f"Limit set to {daily_limit}"})
    
    return jsonify({"error": "Key not found"}), 404

@app.route('/admin/set_expiry', methods=['POST', 'OPTIONS'])
def admin_set_expiry():
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    admin_key = data.get('admin_key')
    api_key = data.get('api_key')
    days = data.get('days')
    
    if admin_key not in ADMIN_KEYS:
        return jsonify({"error": "Unauthorized"}), 401
    
    if not api_key or not days:
        return jsonify({"error": "Missing 'api_key' or 'days'"}), 400
    
    new_expiry = (get_ist_now() + timedelta(days=days)).isoformat()
    
    keys = load_json(KEYS_FILE)
    for k in keys.get("keys", []):
        if k.get("api_key") == api_key:
            k["expires_at"] = new_expiry
            save_json(KEYS_FILE, keys)
            return jsonify({"status": "success", "message": f"Expiry set to {days} days"})
    
    return jsonify({"error": "Key not found"}), 404

# ============ RUN SERVER ============

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7773))
    
    print("=" * 70)
    print(f"🚀 {BRAND_NAME} YouTube Download API (FINAL FIXED)")
    print("=" * 70)
    print(f"📍 Server: http://0.0.0.0:{port}")
    print(f"⚡ Thread Pool: {THREAD_POOL} workers")
    print(f"🌐 CORS: All origins allowed")
    print(f"📡 Methods: GET, POST, OPTIONS")
    print(f"🎯 Video ID Support: YES")
    print(f"🔑 PO Token Support: YES (bgutil provider)")
    print(f"🌐 WARP Proxy: {WARP_PROXY}")
    print(f"📱 Android Client: YES")
    print(f"🎵 Audio Format: M4A")
    print(f"🎬 Video Format: MP4 360p")
    print(f"💾 Cache Folder: SONG/")
    print(f"🕐 Timezone: IST (Asia/Kolkata)")
    print(f"🔄 Daily Reset: Auto at midnight IST")
    print("=" * 70)
    
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)