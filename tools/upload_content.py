#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把详情页里的书影/内页图传到图床（superbed / imgdb），支持断点续传。

来源：source/_data/xianzhi/content.raw.jsonl 里每部书的 imgs 列表（源站地址）。
产物：source/_data/xianzhi/content_img_urls.json  { 源站url: 图床url }

用法：
    python3 tools/upload_content.py --dry-run
    python3 tools/upload_content.py --workers 12
"""
import argparse
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA, "content.raw.jsonl")
LIST = os.path.join(DATA, "content_img_list.json")
MAP = os.path.join(DATA, "content_img_urls.json")

API = "https://api.superbed.cn/upload"
TOKEN = "57de2123f9855996f206a0a274feb43e"
ALBUM = "县志大全"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
      "Referer": "https://www.xianzhidaquan.com/"}

lock = threading.Lock()
stat = {"ok": 0, "fail": 0, "rate": 0}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def load_urls():
    if os.path.exists(LIST):                      # 采集阶段的完整图片清单，重采正文时不会丢
        return list(dict.fromkeys(json.load(open(LIST, encoding="utf-8"))))
    urls = []
    with open(RAW, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            urls.extend(r.get("imgs") or [])
    return list(dict.fromkeys(urls))


def load_map():
    if os.path.exists(MAP):
        return json.load(open(MAP, encoding="utf-8"))
    return {}


def save_map(m):
    tmp = MAP + ".tmp"
    json.dump(m, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, MAP)


def download(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(1.5 * (i + 1))
    return None


def upload(data, name, retries=3):
    for i in range(retries):
        try:
            r = requests.post(API, data={"token": TOKEN, "categories": ALBUM},
                              files={"file": (name, data, "image/jpeg")}, timeout=90)
            if r.status_code == 200:
                j = r.json()
                if j.get("err") == 0 and j.get("url"):
                    return j["url"], None
                msg = str(j)[:120]
                if "limit" in msg.lower() or "quota" in msg.lower() or "频繁" in msg:
                    return None, "RATE"
                return None, msg
            if r.status_code == 429:
                return None, "RATE"
            if r.status_code >= 500 and i < retries - 1:
                time.sleep(1.5 * (i + 1))
                continue
            return None, f"HTTP {r.status_code}"
        except Exception as e:
            if i == retries - 1:
                return None, str(e)[:60]
            time.sleep(1.5 * (i + 1))
    return None, "retry-exhausted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    urls = load_urls()
    m = load_map()
    todo = [u for u in urls if u not in m]
    log(f"配图共 {len(urls)} 张，已传 {len(m)}，待传 {len(todo)}")
    if args.dry_run or not todo:
        return

    t0 = time.time()
    done = [0]

    def one(u):
        data = download(u)
        if not data or len(data) < 800:
            with lock:
                stat["fail"] += 1
            return None
        name = os.path.basename(u.split("?")[0]) or "img.jpg"
        url, err = upload(data, name)
        with lock:
            done[0] += 1
            if url:
                m[u] = url
                stat["ok"] += 1
                if stat["ok"] % 50 == 0:
                    save_map(m)
            elif err == "RATE":
                stat["rate"] += 1
                stat["fail"] += 1
            else:
                stat["fail"] += 1
            if done[0] % 100 == 0:
                save_map(m)
                rate = done[0] / max(time.time() - t0, 1e-6)
                eta = (len(todo) - done[0]) / max(rate, 1e-6) / 60
                log(f"{done[0]}/{len(todo)} ok={stat['ok']} fail={stat['fail']} {rate:.1f}/s ETA {eta:.0f}min")
        if err == "RATE":
            time.sleep(2.0)
        return url

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(one, todo))
    save_map(m)
    log(f"完成：成功 {stat['ok']}，失败 {stat['fail']}（限速 {stat['rate']}），映射总数 {len(m)}")


if __name__ == "__main__":
    main()
