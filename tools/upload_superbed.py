#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把封面批量上传到图床（superbed / imgdb），支持断点续传与限速。

用法：
    python3 tools/upload_superbed.py --limit 1000 --hours 1      # 每小时最多 1000 张
    python3 tools/upload_superbed.py --dry-run                   # 只统计待传数量

产物：
    source/_data/xianzhi/cover_urls.json   { "书目id": "https://...jpg" }
    /tmp/superbed_upload.log               运行日志
"""

import argparse
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COVER_DIR = os.path.join(ROOT, "source", "images", "cover")
MAP_PATH = os.path.join(ROOT, "source", "_data", "xianzhi", "cover_urls.json")
PRODUCTS = os.path.join(ROOT, "source", "_data", "xianzhi", "products.json")

API = "https://api.superbed.cn/upload"
TOKEN = "57de2123f9855996f206a0a274feb43e"
ALBUM = "县志大全"


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)


def load_map():
    if os.path.exists(MAP_PATH):
        with open(MAP_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_map(m):
    tmp = MAP_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, MAP_PATH)


def upload_one(pid, path, retries=3):
    """返回 (pid, url, err)"""
    for i in range(retries):
        try:
            with open(path, "rb") as fh:
                r = requests.post(
                    API,
                    data={"token": TOKEN, "categories": ALBUM},
                    files={"file": (os.path.basename(path), fh, "image/jpeg")},
                    timeout=60,
                )
            if r.status_code == 200:
                j = r.json()
                if j.get("err") == 0 and j.get("url"):
                    return pid, j["url"], None
                msg = str(j)[:120]
                if "limit" in msg.lower() or "quota" in msg.lower() or "频繁" in msg:
                    return pid, None, "RATE"
                return pid, None, msg
            if r.status_code == 429:
                return pid, None, "RATE"
            if r.status_code == 503:
                if i < retries - 1:
                    time.sleep(1.5 * (i + 1))
                    continue
                return pid, None, "HTTP 503"
            if r.status_code >= 500 and i < retries - 1:
                time.sleep(2 + 2 * i)
                continue
            return pid, None, f"HTTP {r.status_code} {r.text[:80]}"
        except Exception as e:                       # 网络抖动重试
            if i == retries - 1:
                return pid, None, str(e)[:100]
            time.sleep(1.5 * (i + 1))
    return pid, None, "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1000, help="每个时间窗最多成功上传张数")
    ap.add_argument("--hours", type=float, default=1.0, help="时间窗长度（小时）")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(PRODUCTS, encoding="utf-8") as f:
        products = json.load(f)

    done = load_map()
    todo = []
    for p in products:
        pid = str(p["id"])
        if pid in done:
            continue
        path = os.path.join(COVER_DIR, f"{pid}.jpg")
        if os.path.exists(path) and os.path.getsize(path) > 800:
            todo.append((pid, path))

    log(f"总书目 {len(products)}，已上传 {len(done)}，待上传 {len(todo)}")
    if args.dry_run or not todo:
        return 0

    window = args.hours * 3600
    window_start = time.time()
    interval = window / args.limit            # 全局均匀节流：每小时 limit 张
    ok = 0
    batch = todo[: args.limit]
    gate_lock = threading.Lock()
    last_start = [time.time()]

    def paced_task(item):
        # 全局节拍：任意两次上传的起始时间至少间隔 interval 秒
        with gate_lock:
            wait = last_start[0] + interval - time.time()
            if wait > 0:
                time.sleep(wait)
            last_start[0] = time.time() + random.uniform(0, 0.3)
        return upload_one(*item)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for pid, url, err in ex.map(paced_task, batch):
            if url:
                done[pid] = url
                ok += 1
                if ok % 20 == 0:
                    save_map(done)
                    log(f"已上传 {ok}（累计 {len(done)}）最近 {pid} {url}")
            elif err == "RATE":
                log(f"命中限速：{pid}，停止本轮（已成功 {ok}）")
                break
            else:
                log(f"失败 {pid}: {err}")
            if time.time() - window_start > window:
                log(f"本轮时间窗结束，成功 {ok}")
                break

    save_map(done)
    log(f"本轮完成 {ok}，累计 {len(done)} / {len(products)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
