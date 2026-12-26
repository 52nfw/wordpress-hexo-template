#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从源站下载书目封面原图（非缩略图），存到 covers_raw/<id>.jpg（不入库、不发布）。

用法：
    python3 tools/fetch_covers.py                # 全量，已存在的跳过
    python3 tools/fetch_covers.py --only 1769 1  # 只补指定 id
    python3 tools/fetch_covers.py --workers 6

下载完接 tools/import_covers.py --src source/images/cover/raw 统一尺寸并回写 products.json。
"""
import argparse
import io
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install pillow")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW_DIR = os.path.join(ROOT, "covers_raw")
BASE = "https://www.xianzhidaquan.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36"


def get(url, referer=None, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer or BASE + "/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def thumb_url_from_page(pid):
    html = get(f"{BASE}/product.php?id={pid}").decode("utf-8", "ignore")
    m = re.search(r"/images/product/[0-9]+_[0-9]+_thumb\.(?:jpg|png|webp)", html)
    if not m:
        m = re.search(r"/images/product/[0-9]+_[0-9]+\.(?:jpg|png|webp)", html)
        return (BASE + m.group(0)) if m else None
    return BASE + m.group(0)


def full_of(url):
    """缩略图地址 -> 原图地址；本身就是原图则原样返回。"""
    return re.sub(r"_thumb(\.(?:jpg|png|webp))$", r"\1", url)


def save(pid, data):
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        w, h = im.size
    except Exception:
        return None
    if w < 150 or h < 150:
        return None
    ext = ".png" if im.format == "PNG" else ".jpg"
    path = os.path.join(RAW_DIR, f"{pid}{ext}")
    with open(path, "wb") as f:
        f.write(data)
    return (path, w, h, len(data))


def work(args):
    pid, guess = args
    for ext in (".jpg", ".png"):
        if os.path.exists(os.path.join(RAW_DIR, f"{pid}{ext}")):
            return pid, "skip", None
    urls = []
    if guess:
        urls.append(full_of(guess))
    try:
        page_url = thumb_url_from_page(pid)
    except Exception as e:
        page_url = None
        err = str(e)[:60]
    else:
        err = None
    if page_url:
        urls.extend([full_of(page_url), page_url])
    for u in dict.fromkeys(urls):
        try:
            data = get(u)
        except Exception:
            continue
        got = save(pid, data)
        if got:
            return pid, "ok", got
    return pid, "fail", err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", type=int, nargs="*", help="只处理指定 id")
    args = ap.parse_args()

    os.makedirs(RAW_DIR, exist_ok=True)
    products = json.load(open(os.path.join(DATA_DIR, "products.json"), encoding="utf-8"))
    raw = {r["id"]: r for r in json.load(open(os.path.join(DATA_DIR, "products.raw.json"), encoding="utf-8"))}

    ids = args.only or [p["id"] for p in products]
    jobs = [(pid, (raw.get(pid) or {}).get("source_thumb")) for pid in ids]

    ok = fail = skip = 0
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for pid, state, info in ex.map(work, jobs):
            if state == "ok":
                ok += 1
                if ok % 50 == 0:
                    print(f"  ... 已下载 {ok}")
            elif state == "skip":
                skip += 1
            else:
                fail += 1
                failed.append(pid)
                print(f"[fail] {pid} {info or ''}")

    total = sum(len(f) for _, _, f in os.walk(RAW_DIR))
    size = sum(os.path.getsize(os.path.join(RAW_DIR, f)) for f in os.listdir(RAW_DIR))
    print(f"完成：新下载 {ok}，已存在 {skip}，失败 {fail}；目录共 {total} 个文件 / {size / 1048576:.1f}MB")
    if failed:
        print("失败 id：", ",".join(map(str, sorted(failed)[:40])))


if __name__ == "__main__":
    main()
