#!/bin/bash

echo "═══════════════════════════════════════════"
echo "🔧 WARP AUTO-RESTART FIXED SETUP"
echo "═══════════════════════════════════════════"

# 1. Clean old
rm -f ~/warp-auto-restart.sh
crontab -l 2>/dev/null | grep -v "warp-auto-restart" | crontab -

# 2. Create fixed script
cat > ~/warp-auto-restart.sh << 'SCRIPT_END'
#!/bin/bash

API_DIR="/home/ubuntu/api"
WARP_DIR="/home/ubuntu/warp-proxy"
LOG_FILE="/var/log/warp-auto-restart.log"

echo "═══════════════════════════════════════════" >> $LOG_FILE
echo "WARP Auto Restart: $(date)" >> $LOG_FILE
echo "═══════════════════════════════════════════" >> $LOG_FILE

cd $API_DIR || { echo "❌ API dir not found" >> $LOG_FILE; exit 1; }

rm -f /tmp/warp_health_test.m4a

timeout 30 yt-dlp \
  --cookies $API_DIR/cookies/youtube.txt \
  --proxy "socks5h://127.0.0.1:1080" \
  --js-runtimes quickjs \
  --extractor-args "youtube:player_client=android" \
  --extractor-args "youtube:po_token=android.gvs+" \
  --no-check-formats --no-part \
  -f "140/bestaudio" \
  -o /tmp/warp_health_test.m4a \
  "https://youtu.be/dQw4w9WgXcQ" > /dev/null 2>&1

if [ -f /tmp/warp_health_test.m4a ]; then
    SIZE=$(stat -c%s /tmp/warp_health_test.m4a)
    echo "✅ WARP working | Size: $((SIZE/1024)) KB" >> $LOG_FILE
else
    echo "❌ WARP blocked! Restarting..." >> $LOG_FILE
    
    cd $WARP_DIR || { echo "❌ WARP dir not found" >> $LOG_FILE; exit 1; }
    sudo docker-compose down >> $LOG_FILE 2>&1
    sleep 5
    sudo docker-compose up -d >> $LOG_FILE 2>&1
    sleep 15
    
    NEW_IP=$(curl -m 5 -x socks5h://127.0.0.1:1080 -s https://www.cloudflare.com/cdn-cgi/trace | grep "ip=")
    echo "🔄 New IP: $NEW_IP" >> $LOG_FILE
    
    sudo docker restart bgutil-provider >> $LOG_FILE 2>&1
    sleep 10
    
    sudo systemctl restart vip-api
    echo "✅ All services restarted" >> $LOG_FILE
fi

echo "───────────────────────────────────────────" >> $LOG_FILE
SCRIPT_END

chmod +x ~/warp-auto-restart.sh

echo "✅ Script created"

# 3. Syntax check
bash -n ~/warp-auto-restart.sh && echo "✅ Syntax OK"

# 4. Manual test
echo ""
echo "🧪 Manual test run..."
sudo bash ~/warp-auto-restart.sh
echo ""
echo "📊 Log:"
sudo cat /var/log/warp-auto-restart.log

# 5. Root cron (because script needs sudo)
echo ""
echo "🕐 Setting up root cron..."
sudo bash -c '(crontab -l 2>/dev/null | grep -v "warp-auto-restart"; echo "0 */6 * * * /home/ubuntu/warp-auto-restart.sh") | crontab -'
echo "✅ Cron added"

# 6. Verify
echo ""
echo "📋 Root cron:"
sudo crontab -l | grep warp

echo ""
echo "═══════════════════════════════════════════"
echo "✅ SETUP COMPLETE"
echo "═══════════════════════════════════════════"
echo ""
echo "🕐 Runs every 6 hours (12 AM, 6 AM, 12 PM, 6 PM IST)"
echo "📝 Log: /var/log/warp-auto-restart.log"
echo "🔧 Manual: sudo bash ~/warp-auto-restart.sh"
echo "═══════════════════════════════════════════"