#!/bin/bash
# 每小时额度用完后自动等待并续传，直到全部传完
cd "$(dirname "$0")/.." || exit 1
LOG="$(dirname "$0")/../upload.log"
while true; do
  TOTAL=$(python3 -c "import json;print(len(json.load(open('source/_data/xianzhi/cover_urls.json'))))")
  if [ "$TOTAL" -ge 10525 ]; then echo "[$(date +%H:%M)] 全部完成 $TOTAL" >> "$LOG"; break; fi
  python3 -u tools/upload_superbed.py --limit 1000 --hours 1 --workers 6 >> "$LOG" 2>&1
  DONE=$(python3 -c "import json;print(len(json.load(open('source/_data/xianzhi/cover_urls.json'))))")
  if [ "$DONE" -ge 10525 ]; then break; fi
  echo "[$(date +%H:%M)] 等待下一小时额度（已传 $DONE）" >> "$LOG"
  sleep 1200
done
