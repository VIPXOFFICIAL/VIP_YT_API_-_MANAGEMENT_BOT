# ARCHITECTURE.md
**Project:** VIP_X_OFFICIAL YouTube Download API + Telegram Bot  
**Owner / Creator / Developer:** @VIP_X_OFFICIAL  
**Version:** 2.0.0

## Tech Stack
- **Language:** Python 3.12
- **API Framework:** Flask + flask-cors
- **Bot Framework:** Pyrogram
- **Downloader:** yt-dlp (with PO Token + Android client)
- **Proxy:** Cloudflare WARP (socks5h://127.0.0.1:1080)
- **Database:** SQLite (aiosqlite)
- **Timezone:** Asia/Kolkata (IST)
- **Process Management:** systemd + bash auto-restart scripts

## Folder Structure
```
.
├── main.py                 # Flask API server (YouTube download endpoints)
├── bot.py                  # Pyrogram bot client
├── __main__.py             # Bot entry point
├── config.py               # All configuration (use env vars in production)
├── database/
│   ├── connection.py
│   ├── key_db.py
│   ├── user_db.py
│   ├── payment_db.py
│   └── log_db.py
├── plugins/                # Telegram command handlers
│   ├── start.py
│   ├── free_key.py
│   ├── my_keys.py
│   ├── plans.py
│   ├── admin.py
│   └── owner.py
├── utils/
│   ├── formatters.py
│   └── upi_qr.py
├── downloads/              # Temporary download cache
├── cookies/                # YouTube cookies (user must provide)
├── requirements.txt
├── SETUP.md
├── README.md
├── LICENSE
├── PRD.md
├── ARCHITECTURE.md
├── DESIGN.md
├── MEMORY.md
├── RULES.md
├── TRACKER.md
└── warp-auto-restart.sh
```

## Database Design
- `users` — Telegram user info + tier
- `keys` — API keys, limits, expiry, owner
- `payments` — UPI payment records
- `logs` — Download / usage logs

## API Flow
1. Client sends request with `X-API-Key` header
2. API validates key + daily limit
3. yt-dlp downloads via WARP proxy + cookies + PO token
4. File served or cached
5. Usage incremented

## Bot Flow
- /start → Welcome + Free key button
- Free key → Generate limited key
- Plans → Show UPI QR + plans
- Admin/Owner commands → Key management
