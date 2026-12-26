#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全量抓取源站书目：列表（全部页）→ 详情著录字段 → 封面原图。

与 scrape_catalog.py 的区别：并发抓取、按分类 total 自动翻完全部页、详情与封面都可断点续跑。

用法：
    python3 tools/scrape_full.py                   # 列表 + 详情 + 封面
    python3 tools/scrape_full.py --step list       # 只抓列表
    python3 tools/scrape_full.py --step detail     # 只补详情
    python3 tools/scrape_full.py --step cover      # 只补封面
"""
import argparse
import json
import os
import re
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://www.xianzhidaquan.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA, "products.raw.json")
LIST = os.path.join(DATA, "products.list.json")
COVERS = os.path.join(ROOT, "covers_raw")

CATS = [
    (7, "北京"), (14, "天津"), (9, "河北"), (10, "辽宁"), (11, "吉林"), (12, "黑龙江"),
    (13, "浙江"), (15, "山西"), (16, "安徽"), (17, "内蒙古"), (18, "湖南"), (19, "河南"),
    (20, "山东"), (21, "江西"), (22, "上海"), (23, "江苏"), (24, "广西"), (25, "陕西"),
    (26, "广东"), (27, "湖北"), (28, "福建"), (29, "甘肃"), (30, "台湾"), (31, "云南"),
    (32, "海南"), (33, "港澳"), (34, "四川"), (35, "青海"), (36, "贵州"), (37, "西藏"),
    (38, "宁夏"), (39, "新疆"), (6, "文物图集"), (8, "宗教资料"),
]

LABELS = {
    "书名": "书名", "图书名称": "书名", "志名": "书名",
    "作者": "作者", "编纂人员": "作者", "编著": "作者", "主编": "作者",
    "编纂单位": "编纂单位", "编修单位": "编纂单位",
    "丛书": "丛书", "出版社": "出版社", "出版者": "出版社",
    "书籍格式": "书籍格式", "格式": "书籍格式",
    "出版时间": "出版时间", "出版年": "出版时间", "版本": "版本", "年代": "出版时间",
    "书籍大小": "书籍大小", "文件大小": "书籍大小", "大小": "书籍大小",
    "书籍清晰度": "书籍清晰度", "清晰度": "书籍清晰度",
    "书籍完整性": "书籍完整性", "完整性": "书籍完整性",
    "页数": "页数", "册数": "册数", "卷数": "卷数",
}
SKIP = {"简介", "内容简介", "介绍"}

_lock = threading.Lock()


def get(url, retry=3, binary=False):
    last = None
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": BASE + "/"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(0.8 + i)
    raise last


def text(s):
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"')):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def parse_list(html):
    items = []
    for m in re.finditer(r'<dt><a href="[^"]*product\.php\?id=(\d+)"><img src="([^"]+)" alt="([^"]*)"', html):
        pid, img, alt = int(m.group(1)), m.group(2), m.group(3)
        tail = html[m.end(): m.end() + 1200]
        price = re.search(r'class="price">[^￥]*￥\s*([\d.]+)', tail)
        items.append({"id": pid, "title": text(alt), "price": price.group(1) if price else "", "source_thumb": img})
    return items


def parse_detail(html):
    d = {}
    h1 = re.search(r"<h1>(.*?)</h1>", html, re.S)
    if h1:
        d["heading"] = text(h1.group(1))
    price = re.search(r'<em class="price">\s*￥\s*([\d.]+)', html)
    if price:
        d["price"] = price.group(1)
    fmt = re.search(r"<li>格式：(.*?)</li>", html, re.S)
    if fmt:
        d["format"] = text(fmt.group(1))
    block = re.search(r'<div class="productContent">(.*?)</div>', html, re.S)
    if block:
        for ln in [text(x) for x in re.sub(r"<br\s*/?>", "\n", block.group(1)).split("\n")]:
            if not ln or len(ln) > 400:
                continue
            m = re.match(r"^([\u4e00-\u9fa5]{2,6})\s*[:：]\s*(.+)$", ln)
            if not m:
                continue
            label, val = m.group(1), m.group(2).strip()
            if label in SKIP:
                continue
            key = LABELS.get(label)
            if key and val:
                d[key] = val
    return d


def step_list(workers=4):
    tasks = []
    for cid, name in CATS:
        first = get(f"{BASE}/product_category.php?id={cid}")
        total = re.search(r"总计\s*(\d+)\s*个记录", first)
        pages = re.search(r"共\s*(\d+)\s*页", first)
        total = int(total.group(1)) if total else len(parse_list(first))
        pages = int(pages.group(1)) if pages else 1
        print(f"[list] {cid} {name} total={total} pages={pages}", flush=True)
        tasks.append((cid, name, total, pages, parse_list(first)))

    def work(t):
        cid, name, total, pages, items = t
        for p in range(2, pages + 1):
            try:
                html = get(f"{BASE}/product_category.php?id={cid}&page={p}")
                items += parse_list(html)
            except Exception as e:
                print(f"  [warn] {cid} page {p}: {e}", flush=True)
        return cid, name, total, items

    rows, out = [], []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cid, name, total, items in ex.map(work, tasks):
            seen, uniq = set(), []
            for it in items:
                if it["id"] in seen:
                    continue
                seen.add(it["id"])
                uniq.append({**it, "category_id": cid, "province": name})
            rows.append({"id": cid, "name": name, "total": total, "scraped": len(uniq)})
            out += uniq
            print(f"[list] {cid} {name}: {len(uniq)}/{total}", flush=True)

    json.dump(out, open(LIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump([{k: r[k] for k in ("id", "name", "total")} for r in rows],
              open(os.path.join(DATA, "categories.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    missing = [(r["name"], r["total"] - r["scraped"]) for r in rows if r["scraped"] < r["total"]]
    print(f"[list] 合计 {len(out)} 条；条数不足的分类：{missing}", flush=True)


def step_detail(workers=8):
    items = json.load(open(LIST, encoding="utf-8"))
    old = {}
    if os.path.exists(RAW):
        old = {p["id"]: p for p in json.load(open(RAW, encoding="utf-8"))}

    todo = [it for it in items if not (old.get(it["id"], {}).get("detail"))]

    def work(it):
        try:
            d = parse_detail(get(f"{BASE}/product.php?id={it['id']}"))
            return it["id"], d
        except Exception as e:
            return it["id"], {"_error": str(e)[:60]}

    done = fail = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for pid, d in ex.map(work, todo):
            if "_error" in d:
                fail += 1
                continue
            rec = old.get(pid) or next(x for x in items if x["id"] == pid)
            rec = dict(rec)
            rec["detail"] = d
            old[pid] = rec
            done += 1
            if done % 500 == 0:
                print(f"  ... 详情 {done}/{len(todo)}", flush=True)
                with _lock:
                    json.dump(list(old.values()), open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 列表里新增但还没进 raw 的条目
    for it in items:
        if it["id"] not in old:
            old[it["id"]] = dict(it)
    json.dump(list(old.values()), open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[detail] 新抓 {done}，失败 {fail}，raw 共 {len(old)}", flush=True)


def step_cover(workers=8):
    os.makedirs(COVERS, exist_ok=True)
    items = json.load(open(LIST, encoding="utf-8"))
    have = {os.path.splitext(f)[0] for f in os.listdir(COVERS)}

    def work(it):
        pid = it["id"]
        if str(pid) in have:
            return "skip"
        urls = []
        if it.get("source_thumb"):
            urls.append(re.sub(r"_thumb(\.\w+)$", r"\1", it["source_thumb"]))
            urls.append(it["source_thumb"])
        for u in dict.fromkeys(urls):
            if not u.startswith("http"):
                u = BASE + u
            try:
                data = get(u, binary=True)
            except Exception:
                continue
            if len(data) < 3000:
                continue
            ext = os.path.splitext(u.split("?")[0])[1].lower() or ".jpg"
            if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                ext = ".jpg"
            open(os.path.join(COVERS, f"{pid}{ext}"), "wb").write(data)
            return "ok"
        return "fail"

    ok = skip = fail = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(work, items):
            if r == "ok":
                ok += 1
                if ok % 300 == 0:
                    print(f"  ... 封面 {ok}", flush=True)
            elif r == "skip":
                skip += 1
            else:
                fail += 1
    total = len([f for f in os.listdir(COVERS) if os.path.isfile(os.path.join(COVERS, f))])
    size = sum(os.path.getsize(os.path.join(COVERS, f)) for f in os.listdir(COVERS))
    print(f"[cover] 新下载 {ok}，已存在 {skip}，失败 {fail}；目录 {total} 个 / {size/1048576:.0f}MB", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", choices=["all", "list", "detail", "cover"], default="all")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    if args.step in ("all", "list"):
        step_list(4)
    if args.step in ("all", "detail"):
        step_detail(args.workers)
    if args.step in ("all", "cover"):
        step_cover(args.workers)


if __name__ == "__main__":
    main()
