#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取源站「县志资讯」全部文章（标题、发布时间、点击数、正文），存成 articles.raw.json。

用法：
    python3 tools/scrape_articles.py                 # 全量（已抓过的跳过，可断点续跑）
    python3 tools/scrape_articles.py --workers 8
    python3 tools/scrape_articles.py --refresh       # 重新抓取已有条目
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA_DIR, "articles.raw.json")
BASE = "https://www.xianzhidaquan.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36"


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": BASE + "/"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            last = e
            time.sleep(1 + i)
    raise last


def categories():
    h = get(f"{BASE}/article_category.php")
    pairs = re.findall(r"article_category\.php\?id=(\d+)[^>]*>([^<]{1,20})<", h)
    seen, out = set(), []
    for cid, name in pairs:
        cid = int(cid)
        if cid in seen:
            continue
        seen.add(cid)
        out.append((cid, name.strip()))
    return out


def list_ids(cid):
    """遍历某栏目全部分页，按列表顺序返回 id。"""
    first = get(f"{BASE}/article_category.php?id={cid}")
    m = re.search(r"总计 (\d+) 个记录，共 (\d+) 页", first)
    pages = int(m.group(2)) if m else 1
    ids = re.findall(r"article\.php\?id=(\d+)", first)
    for p in range(2, pages + 1):
        try:
            h = get(f"{BASE}/article_category.php?id={cid}&page={p}")
        except Exception as e:
            print(f"  [warn] 栏目 {cid} 第 {p} 页失败：{e}")
            continue
        ids += re.findall(r"article\.php\?id=(\d+)", h)
        if p % 20 == 0:
            print(f"  栏目 {cid} 列表 {p}/{pages}")
    out, seen = [], set()
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(int(i))
    return out


def parse_article(pid, cid, cat_name):
    h = get(f"{BASE}/article.php?id={pid}")
    m = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    info = re.search(r'<div class="info">(.*?)</div>', h, re.S)
    info_txt = re.sub(r"<[^>]+>", " ", info.group(1)) if info else ""
    date = re.search(r"(\d{4}-\d{2}-\d{2})", info_txt)
    views = re.search(r"点击数[：:]\s*(\d+)", info_txt)
    content = re.search(r'<div class="content">(.*?)</div>\s*<div class="(?:lift|footNav)', h, re.S)
    body = content.group(1).strip() if content else ""
    if not title or not body:
        raise ValueError("解析失败：标题或正文为空")
    return {
        "id": pid,
        "title": title,
        "category_id": cid,
        "category": cat_name,
        "date": date.group(1) if date else "",
        "views": int(views.group(1)) if views else 0,
        "content": body,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    cats = categories()
    print("栏目：", cats)

    tasks = []
    for cid, name in cats:
        ids = list_ids(cid)
        print(f"栏目 {cid} {name}：{len(ids)} 篇")
        tasks += [(pid, cid, name) for pid in ids]

    old = {}
    if os.path.exists(RAW):
        old = {a["id"]: a for a in json.load(open(RAW, encoding="utf-8"))}
    todo = [t for t in tasks if args.refresh or t[0] not in old]
    print(f"待抓取 {len(todo)} 篇（已有 {len(old)} 篇）")

    done, fail = 0, []

    def work(t):
        pid, cid, name = t
        try:
            return parse_article(pid, cid, name)
        except Exception as e:
            return {"id": pid, "error": str(e)[:80]}

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for rec in ex.map(work, todo):
            if "error" in rec:
                fail.append(rec)
                continue
            old[rec["id"]] = rec
            done += 1
            if done % 100 == 0:
                print(f"  ... 已抓 {done}/{len(todo)}")
                json.dump(sorted(old.values(), key=lambda a: a["id"], reverse=True),
                          open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    json.dump(sorted(old.values(), key=lambda a: a["id"], reverse=True),
              open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"完成：新增 {done}，总计 {len(old)}，失败 {len(fail)}")
    if fail:
        print("失败 id：", ", ".join(str(f["id"]) for f in fail[:30]))
        sys.exit(1 if len(fail) > len(todo) * 0.2 else 0)


if __name__ == "__main__":
    main()
