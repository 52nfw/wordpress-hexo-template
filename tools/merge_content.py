#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 content.raw.jsonl（源站「县志介绍」正文）合并成站点用的 product_content.json。

- 同一 id 多条时后写覆盖
- 统计正文纯文字长度，决定详情页是否再补一段说明
- 图片 src 换成图床地址（content_img_urls.json），尚未上传的保留源站地址
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA, "content.raw.jsonl")
MAP = os.path.join(DATA, "content_img_urls.json")
OUT = os.path.join(DATA, "product_content.json")


def plain_len(html):
    t = re.sub(r"<[^>]+>", "", html)
    return len(re.sub(r"\s+", "", t))


def main():
    rows = {}
    with open(RAW, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("error") or not r.get("html"):
                continue
            rows[int(r["id"])] = r

    imgs_map = {}
    if os.path.exists(MAP):
        imgs_map = json.load(open(MAP, encoding="utf-8"))

    out = {}
    unmapped = 0
    for pid, r in rows.items():
        html = r["html"]

        def fix(m, _html=None):
            nonlocal unmapped
            src = m.group(1)
            url = imgs_map.get(src)
            if url:
                return f'<img src="{url}" alt="" loading="lazy">'
            unmapped += 1
            return f'<img src="{src}" alt="" loading="lazy">'

        html = re.sub(r'<img[^>]+src="([^"]+)"[^>]*>', fix, html)
        out[str(pid)] = {"html": html, "len": plain_len(html), "imgs": r.get("imgs", [])}

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    thin = sum(1 for v in out.values() if v["len"] < 120)
    print(f"介绍正文 {len(out)} 条；纯文字<120字 {thin} 条；图片未映射 {unmapped} 处", flush=True)


if __name__ == "__main__":
    main()
