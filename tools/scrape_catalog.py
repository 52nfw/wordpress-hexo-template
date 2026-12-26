#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取县志目录的公开书目元数据（标题/分类/价格/页数统计），生成站点 JSON 数据。
仅采集书目级事实信息（书名、册卷、作者、版本、出版年、价格、分类），不复制站点文案与图片。
用法: python3 tools/scrape_catalog.py --out source/_data/xianzhi
"""
import argparse, json, os, re, time, urllib.request

BASE = "https://www.xianzhidaquan.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

CATS = [
    (7, "北京"), (14, "天津"), (9, "河北"), (10, "辽宁"), (11, "吉林"), (12, "黑龙江"),
    (13, "浙江"), (15, "山西"), (16, "安徽"), (17, "内蒙古"), (18, "湖南"), (19, "河南"),
    (20, "山东"), (21, "江西"), (22, "上海"), (23, "江苏"), (24, "广西"), (25, "陕西"),
    (26, "广东"), (27, "湖北"), (28, "福建"), (29, "甘肃"), (30, "台湾"), (31, "云南"),
    (32, "海南"), (33, "港澳"), (34, "四川"), (35, "青海"), (36, "贵州"), (37, "西藏"),
    (38, "宁夏"), (39, "新疆"), (6, "文物图集"), (8, "宗教资料"),
]


def get(url, retry=3):
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                raw = r.read()
            return raw.decode("utf-8", "replace")
        except Exception as e:
            if i == retry - 1:
                raise
            time.sleep(1 + i)


def text(s):
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", s).strip()


def parse_list(html):
    items = []
    for m in re.finditer(
        r'<dt><a href="[^"]*product\.php\?id=(\d+)"><img src="([^"]+)" alt="([^"]*)"', html):
        pid, img, alt = m.group(1), m.group(2), m.group(3)
        tail = html[m.end(): m.end() + 1200]
        price = re.search(r'class="price">[^￥]*￥\s*([\d.]+)', tail)
        items.append({
            "id": int(pid),
            "title": text(alt),
            "price": price.group(1) if price else "",
            "source_thumb": img,
        })
    return items


def parse_total(html):
    m = re.search(r"总计\s*(\d+)\s*个记录", html)
    return int(m.group(1)) if m else None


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
# 内容简介/简介 属于站点撰写的介绍文字，不入库
SKIP = {"简介", "内容简介", "介绍"}


def parse_detail(html):
    """抽取书目著录字段（书名/作者/版本/出版信息等事实性元数据），不采集介绍正文。"""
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="source/_data/xianzhi")
    ap.add_argument("--pages", type=int, default=1, help="每个分类抓取的列表页数")
    ap.add_argument("--detail-cats", default="9,26,32", help="额外抓取详情元数据的分类")
    ap.add_argument("--extra-ids", default="", help="无论分类都抓取详情的书目 id，逗号分隔")
    ap.add_argument("--details-only", action="store_true", help="只补详情，不重抓列表")
    ap.add_argument("--add-ids", default="", help="按 id 追加书目（不在列表页中的单品），逗号分隔")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    categories, products = [], []
    if args.details_only:
        raw_path = os.path.join(args.out, "products.raw.json")
        products = json.load(open(raw_path, encoding="utf-8"))
        categories = json.load(open(os.path.join(args.out, "categories.json"), encoding="utf-8"))
        print(f"[details-only] {len(products)} products loaded")
    for cid, name in ([] if args.details_only else CATS):
        cat = {"id": cid, "name": name, "total": 0, "items": []}
        for page in range(1, args.pages + 1):
            url = f"{BASE}/product_category.php?id={cid}" + (f"&page={page}" if page > 1 else "")
            html = get(url)
            if page == 1:
                cat["total"] = parse_total(html) or 0
                if not cat["total"]:
                    cat["total"] = len(parse_list(html))
            cat["items"] += parse_list(html)
            time.sleep(0.4)
        categories.append({"id": cid, "name": name, "total": cat["total"]})
        for it in cat["items"]:
            products.append({**it, "category_id": cid, "province": name})
        print(f"[cat] {cid} {name}: total={cat['total']} scraped={len(cat['items'])}")

    add_ids = [int(x) for x in args.add_ids.split(",") if x.strip()]
    have = {p["id"] for p in products}
    for pid in add_ids:
        if pid in have:
            continue
        html = get(f"{BASE}/product.php?id={pid}")
        d = parse_detail(html)
        bc = re.findall(r"product_category\.php\?id=(\d+)", html)
        cid = int(bc[-1]) if bc else 0
        name = dict(CATS).get(cid, "")
        products.append({
            "id": pid,
            "title": d.get("heading", ""),
            "price": d.get("price", ""),
            "source_thumb": "",
            "category_id": cid,
            "province": name,
            "detail": d,
        })
        print(f"[add] {pid} {d.get('heading','')} -> {cid} {name}")
        time.sleep(0.4)

    detail_cats = {int(x) for x in args.detail_cats.split(",") if x.strip()}
    extra_ids = {int(x) for x in args.extra_ids.split(",") if x.strip()}
    n = 0
    for p in products:
        if p["category_id"] in detail_cats or p["id"] in extra_ids:
            try:
                d = parse_detail(get(f"{BASE}/product.php?id={p['id']}"))
                p["detail"] = d
                n += 1
                time.sleep(0.3)
            except Exception as e:
                print("detail fail", p["id"], e)
    print(f"[detail] fetched {n}")

    # 去重（同书可能挂在多个分类）
    seen, uniq = set(), []
    for p in ([] if args.details_only else products):
        if p["id"] in seen:
            continue
        seen.add(p["id"])
        uniq.append(p)

    with open(os.path.join(args.out, "categories.json"), "w", encoding="utf-8") as f:
        json.dump(categories, f, ensure_ascii=False, indent=1)
    out_products = products if args.details_only else uniq
    with open(os.path.join(args.out, "products.raw.json"), "w", encoding="utf-8") as f:
        json.dump(out_products, f, ensure_ascii=False, indent=1)
    print(f"[done] {len(out_products)} products, {len(categories)} categories -> {args.out}")


if __name__ == "__main__":
    main()
