#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从源站「县志介绍」里拆出完整著录字段 + 正文，去掉重复、做轻度润色。

背景：源站产品页的著录（书名/作者/卷数/册数/版本/出版/丛刊/格式/大小/页码）不是独立的
列表，而是写在「县志介绍」正文最前面的若干行「键：值」。旧版只抓了 7 个字段，导致
详情页少「出版/丛刊/页码」，且「书名」值本身带着卷数、纂者、版本，与下面的字段重复。

产物：
  source/_data/xianzhi/product_meta.json   { id: {规范字段: 值} }   按固定顺序输出
  source/_data/xianzhi/product_content.json 覆盖 html 字段（去掉字段行、保留书影与正文）

用法：
    python3 tools/fix_meta_intro.py            # 全量重建
    python3 tools/fix_meta_intro.py --dry-run  # 只看统计
"""
import argparse
import html as htmllib
import json
import os
import re
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA, "content.raw.jsonl")
PRODUCTS = os.path.join(DATA, "products.json")
CONTENT = os.path.join(DATA, "product_content.json")
OUT_META = os.path.join(DATA, "product_meta.json")
IMG_MAP_FILE = os.path.join(DATA, "content_img_urls.json")
# 图床优先（失败由前端 onerror 按 data-origin 回退源站）；CONTENT_PREFER_SOURCE=1 切回源站
PREFER_CDN = os.environ.get("CONTENT_PREFER_SOURCE") != "1"

# 源站字段名不统一，统一映射到规范名
ALIAS = {
    "图书名称": "书名", "书名": "书名",
    "作者": "作者", "编纂": "作者", "编纂者": "作者", "撰者": "作者",
    "卷数": "卷数",
    "册数": "册数", "册": "册数", "数量": "册数",
    "版本": "版本",
    "出版": "出版", "出版单位": "出版", "出版者": "出版", "出版时间": "出版时间",
    "丛刊": "丛刊", "丛书": "丛刊",
    "格式": "格式", "文件格式": "格式", "书籍格式": "格式",
    "大小": "大小", "文件大小": "大小", "书籍大小": "大小",
    "页码": "页码", "文件页码": "页码", "页数": "页码",
    "内容时限": "内容时限", "编纂人员": "编纂人员", "出版社": "出版",
    "书籍清晰度": "清晰度", "书籍完整性": "完整性", "清晰度": "清晰度", "完整性": "完整性",
    "编纂单位": "编纂单位", "定价": "定价", "印次": "印次", "印刷时间": "印刷时间",
}
# 详情页固定展示顺序（其余字段按出现顺序追加在后）
ORDER = ["书名", "作者", "卷数", "册数", "版本", "出版", "出版时间", "丛刊",
         "格式", "大小", "页码", "编纂人员", "编纂单位", "内容时限"]
# 这些字段的值会与书名重复，用于从书名里剔除
TITLE_TOKENS = ["卷数", "作者", "版本", "册数", "出版"]

SENT_END = "。！？!?"
PAIR_RE = re.compile(r"^\s*([\u4e00-\u9fa5]{2,6})\s*[：:]\s*(.+?)\s*$")


def split_html(raw):
    """把正文 HTML 拆成 (imgs, 行列表)：img 单独拎出，其余按 <br>/<p> 断行后去标签。"""
    imgs = re.findall(r'<img[^>]+src="([^"]+)"[^>]*>', raw)
    t = re.sub(r"<img[^>]*>", "\n", raw)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"</p\s*>", "\n", t, flags=re.I)
    t = re.sub(r"<p[^>]*>", "", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = htmllib.unescape(t)
    lines = [x.strip() for x in re.split(r"\n", t)]
    return imgs, [x for x in lines if x]


def parse_fields(lines):
    """扫描「键：值」行取字段；一行里并排多个字段（空格分隔）也能拆开。"""
    fields = OrderedDict()
    rest = []

    def frags(ln):
        return [x.strip() for x in re.split(r"\s+(?=[\u4e00-\u9fa5]{2,6}\s*[：:])", ln) if x.strip()]

    for ln in lines:
        leftovers = []
        for f in frags(ln):
            m = PAIR_RE.match(f)
            if m and m.group(1) in ("内容简介", "简介", "内容提要"):
                rest.append(m.group(2).strip())
                continue
            if m and m.group(1) in ALIAS:
                key = ALIAS[m.group(1)]
                val = m.group(2).strip().strip("：:，,")
                if val and key not in fields:
                    fields[key] = val
                continue
            leftovers.append(f)
        if leftovers:
            rest.append(" ".join(leftovers))

    # 源站有时把出版社写成「丛书/丛刊」，按字面特征纠正
    if fields.get("丛刊") and re.search(r"出版社|书局|书店|人民出版社", fields["丛刊"]):
        fields.setdefault("出版", fields.pop("丛刊"))
    return fields, rest


def clean_title(title, fields):
    """书名去掉与后续字段重复的卷数/纂者/版本/册数，避免同一信息出现两遍。"""
    base = re.sub(r"\s+", " ", title or "").strip()
    for k in TITLE_TOKENS:
        v = fields.get(k)
        if v:
            base = base.replace(v, " ")
    base = re.sub(r"\s+", " ", base).strip()
    base = re.sub(r"[（(]\s*[)）]", "", base)      # 清掉被掏空的括号
    base = re.sub(r"\s*[，,、]\s*$", "", base)
    base = re.sub(r"\s+([（(])", r"\1", base)
    return base.strip(" ，,、") or (title or "").strip()


def polish_paras(lines):
    """正文轻度润色：合并断行、去重复句、按句读分段。不改写事实与措辞。"""
    text = " ".join(lines)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace(" ,", "，").replace(" .", "。").replace(" ;", "；")
    text = re.sub(r"([。；！？])\s*(?=[^\s])", r"\1", text)

    # 去重复句（同一句连续或隔一句重复，源站复制粘贴留下的）
    sents = re.split(r"(?<=[%s])" % SENT_END, text)
    out = []
    for s in sents:
        s = s.strip()
        if not s:
            continue
        if out and (s == out[-1].strip() or (len(s) > 12 and s in "".join(out[-2:]))):
            continue
        out.append(s)

    # 分段：按句子累积，超过 190 字且以句号结束就断开，手机上更好读
    paras, buf = [], ""
    for s in out:
        buf += s
        if len(buf) >= 190:
            paras.append(buf.strip())
            buf = ""
    if buf.strip():
        paras.append(buf.strip())
    if paras and not paras[-1].endswith(("。", "！", "？", "…")):
        paras[-1] += "。"
    return paras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    products = {str(p["id"]): p for p in json.load(open(PRODUCTS, encoding="utf-8"))}
    content = json.load(open(CONTENT, encoding="utf-8")) if os.path.exists(CONTENT) else {}
    IMG_MAP = json.load(open(IMG_MAP_FILE, encoding="utf-8")) if os.path.exists(IMG_MAP_FILE) else {}

    meta_out = {}
    content_out = {}
    stat = {"rows": 0, "with_fields": 0, "from_products": 0, "polished": 0}
    field_cov = {}

    for line in open(RAW, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        pid = str(r.get("id"))
        if r.get("error") or not r.get("html"):
            continue
        stat["rows"] += 1
        imgs, lines = split_html(r["html"])
        fields, rest = parse_fields(lines)

        if len(fields) >= 3:
            stat["with_fields"] += 1
        else:
            # 正文里没有著录块的，退回旧数据（字段名统一规范）
            fields = OrderedDict()
            for k, v in (products.get(pid, {}).get("meta") or {}).items():
                key = ALIAS.get(k, k)
                if v and key not in fields:
                    fields[key] = str(v)
            stat["from_products"] += 1

        if "书名" in fields:
            fields["书名"] = clean_title(fields["书名"], fields)
        else:
            fields = OrderedDict([("书名", clean_title(products.get(pid, {}).get("name", ""), fields))] + list(fields.items()))

        ordered = OrderedDict()
        for k in ORDER:
            if fields.get(k):
                ordered[k] = fields[k]
        for k, v in fields.items():
            if k not in ordered and v:
                ordered[k] = v
        meta_out[pid] = ordered
        for k in ordered:
            field_cov[k] = field_cov.get(k, 0) + 1

        # 正文：保留书影图 + 润色后的段落（字段行已剥离，避免与 bookMeta 重复）
        paras = polish_paras(rest)
        stat["polished"] += 1
        shots = []
        for u in imgs[:3]:
            cdn = IMG_MAP.get(u)
            if cdn and cdn != u:
                if PREFER_CDN:
                    shots.append('<p><img src="%s" data-origin="%s" alt="" loading="lazy"></p>' % (cdn, u))
                else:
                    shots.append('<p><img src="%s" data-cdn="%s" alt="" loading="lazy"></p>' % (u, cdn))
            else:
                shots.append('<p><img src="%s" alt="" loading="lazy"></p>' % u)
        img_html = "".join(shots)
        body = "".join("<p>%s</p>" % htmllib.escape(p, quote=False) for p in paras)
        html_out = img_html + body
        plain = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html_out))
        content_out[pid] = {"html": html_out, "len": len(plain), "imgs": r.get("imgs", [])}

    json.dump(meta_out, open(OUT_META, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if not args.dry_run:
        json.dump(content_out, open(CONTENT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)

    thin = sum(1 for v in content_out.values() if v["len"] < 120)
    print(f"处理 {stat['rows']} 条；正文有著录块 {stat['with_fields']}；退回 products.meta {stat['from_products']}；正文<120字 {thin}")
    print("字段覆盖：" + "，".join(f"{k} {v}" for k, v in sorted(field_cov.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
