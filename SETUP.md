# SETUP.md — Complete Installation Guide
**Developer / Owner / Creator:** @VIP_X_OFFICIAL  
**Hashtag:** #VIP_X_OFFICIAL  
**Project:** VIP_X_OFFICIAL YouTube Download API + Telegram Bot

---

## 1. System Requirements
- Ubuntu 22.04 or 24.04 (recommended)
- Python 3.12+
- Docker (for Cloudflare WARP)
- Root or sudo access
- At least 2 GB RAM / 2 vCPU

---

## 2. Clone / Upload Repository
```bash
git clone https://github.com/YOUR_USERNAME/vip-x-official-yt-api.git
cd vip-x-official-yt-api
```

Or upload the zip and extract:
```bash
unzip VIP_X_OFFICIAL_Full_Repo.zip
cd VIP_X_OFFICIAL_Full_Repo
```

---

## 3. Install System Dependencies
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv ffmpeg git curl docker.io docker-compose
```

---

## 4. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 5. Configure Environment Variables
Copy the example and edit:
```bash
cp .env.example .env
nano .env
```

Required variables:
```env
API_ID=your_telegram_api_id
API_HASH=your_telegram_api_hash
BOT_TOKEN=your_bot_token
OWNER_ID=your_telegram_user_id
PORT=7773
UPI_ID=your@upi
UPI_NAME=Your Name
LOG_CHANNEL_ID=-100xxxxxxxxxx   # optional
```

**Never commit real tokens to GitHub.**

---

## 6. YouTube Cookies
Place a valid Netscape cookie file at:
```
cookies/youtube.txt
```
You can export cookies using browser extensions (Get cookies.txt LOCALLY etc.).

---

## 7. Cloudflare WARP Proxy (Critical)
```bash
mkdir -p ~/warp-proxy
cd ~/warp-proxy
# Use any working WARP docker-compose setup that exposes socks5 on 1080
# Example: docker run with warp client that listens on 1080
```

Test:
```bash
curl -x socks5h://127.0.0.1:1080 https://www.cloudflare.com/cdn-cgi/trace
```

---

## 8. PO Token Provider (bgutil)
Follow the official bgutil-ytdlp-pot-provider setup so that:
```
BGUTIL_PROVIDER_URL=http://localhost:4416
```
is available.

---

## 9. Run the API
```bash
source venv/bin/activate
python main.py
```

API will listen on `http://0.0.0.0:7773`

---

## 10. Run the Telegram Bot
In another terminal:
```bash
source venv/bin/activate
python -m bot
# or
python __main__.py
```

---

## 11. Systemd Services (Production)
Example service files are documented in the main README.md.  
Create `/etc/systemd/system/vip-api.service` and `vip-bot.service`, then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vip-api vip-bot
```

---

## 12. WARP Auto-Restart
```bash
chmod +x warp-auto-restart.sh
# Follow instructions inside the script or README
```

---

## Quick Test
```bash
curl -H "X-API-Key: YOUR_KEY" "http://localhost:7773/audio?url=https://youtu.be/dQw4w9WgXcQ"
```

---

**Built with ❤️ by @VIP_X_OFFICIAL**  
**#VIP_X_OFFICIAL**
