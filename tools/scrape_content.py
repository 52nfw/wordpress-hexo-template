#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓源站每部志书详情页的「县志介绍」正文（含书影/内页图）。

源站详情页的 productContent 里并不只有著录，而是一段富文本：书影图片、
编辑说明、正文段落；之前的采集只取了著录字段，页面因此「少图」。

用法：
    python3 tools/scrape_content.py --limit 100          # 试跑
    python3 tools/scrape_content.py --workers 12         # 全量，断点续跑

产物：
    source/_data/xianzhi/content.raw.jsonl   每行 {"id","html","imgs"}，可重复运行自动续
"""
import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
PRODUCTS = os.path.join(DATA, "products.json")
OUT = os.path.join(DATA, "content.raw.jsonl")
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36",
    "Referer": "https://www.xianzhidaquan.com/",
}
# 这个图在每一页页脚都出现，属于站点公用图，不算某部书的配图
SHARED = "images/upload/image/20260619/20260619140640_98713.jpg"

lock = threading.Lock()
count = [0]


def fetch(pid, retries=3):
    url = f"https://www.xianzhidaquan.com/product.php?id={pid}"
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(1.2 * (i + 1))


def extract(html):
    if "县志介绍" not in html:
        return None
    seg = html.split("县志介绍", 1)[1]
    if "</ul>" not in seg:
        return None
    seg = seg.split("</ul>", 1)[0]
    seg = re.sub(r"</?ul[^>]*>", "", seg)

    def fix_img(m):
        src = m.group(1).replace("http://www.", "https://www.").replace("http://", "https://")
        return f'<img src="{src}">'

    imgs = [m.replace("http://www.", "https://www.").replace("http://", "https://")
            for m in re.findall(r'<img[^>]+src="([^"]+)"', seg)]
    imgs = [u for u in imgs if SHARED not in u]

    # 只保留有意义的行内结构，其余标签（span/style/strong 外层）剥掉
    html = re.sub(r"<(?!\/?(p|br|strong|img)\b)[^>]+>", "", seg)
    html = re.sub(r'<img[^>]+src="([^"]+)"[^>]*>', fix_img, html)
    html = re.sub(r"<p>(?:\s|&nbsp;|<br\s*/?>)*</p>", "", html, flags=re.I)
    html = re.sub(r"</p>\s*(?:<br\s*/?>\s*)+", "</p>", html, flags=re.I)
    html = re.sub(r"(?:<br\s*/?>\s*)+<p>", "<p>", html, flags=re.I)
    html = re.sub(r"[ \t]*\r?\n[ \t]*", "", html)
    html = re.sub(r"(<br\s*/?>\s*){2,}", "<br>", html, flags=re.I)
    html = html.replace("&nbsp;", "").strip()
    html = re.sub(r"^(?:<br\s*/?>)+", "", html, flags=re.I)
    html = re.sub(r"(?:<br\s*/?>)+$", "", html, flags=re.I)
    return {"html": html, "imgs": list(dict.fromkeys(imgs))}


def worker(pid):
    global done
    try:
        data = fetch(pid)
    except Exception as e:
        return {"id": pid, "error": str(e)[:80]}
    got = extract(data)
    if got is None:
        return {"id": pid, "error": "no-content"}
    return {"id": pid, "html": got["html"], "imgs": got["imgs"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    products = json.load(open(PRODUCTS, encoding="utf-8"))
    ids = [int(p["id"]) for p in products]

    have = set()
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            for line in f:
                try:
                    have.add(int(json.loads(line)["id"]))
                except Exception:
                    pass
    todo = [i for i in ids if i not in have]
    if args.limit:
        todo = todo[: args.limit]
    print(f"总书目 {len(ids)}，已抓 {len(have)}，本次 {len(todo)}", flush=True)
    if not todo:
        return

    t0 = time.time()
    fh = open(OUT, "a", encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for rec in ex.map(worker, todo):
            with lock:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count[0] += 1
                done = count[0]
                if done % 100 == 0:
                    fh.flush()
                    rate = done / max(time.time() - t0, 1e-6)
                    eta = (len(todo) - done) / max(rate, 1e-6) / 60
                    print(f"{done}/{len(todo)}  {rate:.1f}/s  ETA {eta:.0f} min", flush=True)
    fh.close()
    print(f"完成 {count[0]} 条，用时 {(time.time()-t0)/60:.1f} 分钟", flush=True)


if __name__ == "__main__":
    main()
