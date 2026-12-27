#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 articles.raw.json 整理成站点用的 articles.json。

做三件事：
1. 清洗正文（去掉脚本/内联框架/外链，图片下载到本地并改写路径）
2. 生成摘要 desc —— 只取正文自己的句子，不掺站点关键词
3. 用 jieba 从“标题 + 正文”里抽关键词，只保留正文真实出现的词
"""
import json
import os
import re
import urllib.request
from html import unescape

import jieba
import jieba.analyse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "source", "_data", "xianzhi")
RAW = os.path.join(DATA_DIR, "articles.raw.json")
OUT = os.path.join(DATA_DIR, "articles.json")
IMG_DIR = os.path.join(ROOT, "source", "images", "article")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36"

GENERIC = set("""召开 举办 开展 组织 整理 编纂 出版 发行 评审 参加 一行 工作 中国 地区 资料 汇编 部分 各省 省市 内容 介绍 大家 如下 以上 价格 版本 提供 获取 相关 系列 情况 方面 问题 时间 方式 工作 目录 记录 记载 全书 本书 该书 本志 资料汇编 电子版 影印版 下载 购买 联系 需要 可以 进行 我们 他们 这个 那个 这些 那些 一些 各种 各类 主要 重要 具有 以及 通过 目前 同时 其中 由于 因此 如果 因为 所以 已经 但是 而且 或者 并且 不是 没有 就是 还是 只是 这样 那样 什么 怎么 为什么 怎么样 一方 一方志""".split())

STOP = set("""的 了 和 与 及 或 在 是 为 对 从 到 等 也 都 就 而 并 但 其 之 者 有 无 不 很 该 本 此 这些 那些 我们 他们 你们 可以 需要 通过 进行 以及 相关 一些 各类 等等 目前 同时 其中 由于 因此 如果 因为 所以 已经 这个 那个 一部 每部 以下 联系 客服 微信 QQ 同号 元 十元""".split())


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.xianzhidaquan.com/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def localize_images(html, aid):
    """正文里的图片下载到本地，返回新 html 和首图路径。"""
    os.makedirs(IMG_DIR, exist_ok=True)
    first = None
    n = [0]

    def repl(m):
        nonlocal first
        src = m.group(1)
        if src.startswith("data:"):
            return ""
        url = src if src.startswith("http") else "https://www.xianzhidaquan.com/" + src.lstrip("/")
        n[0] += 1
        ext = os.path.splitext(url.split("?")[0])[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
            ext = ".jpg"
        name = f"{aid}_{n[0]}{ext}"
        path = os.path.join(IMG_DIR, name)
        if not os.path.exists(path) or os.path.getsize(path) < 1500:
            try:
                data = get(url)
            except Exception:
                return ""
            if len(data) < 1500:      # 空图/坏图直接丢弃，避免页面出现碎图标
                return ""
            open(path, "wb").write(data)
        rel = f"/images/article/{name}"
        if first is None:
            first = rel
        return f'<img src="{rel}" alt="{aid}配图" loading="lazy">'

    html = re.sub(r'<img[^>]*src=["\']([^"\']+)["\'][^>]*>', repl, html, flags=re.I)
    return html, first


def tidy_paragraphs(html):
    """源站正文用制表符/换行排版，还会夹空段落和段首 <br>，直接渲染会出现大片空白。
    这里只做结构性整理：删空段落、去段首尾 <br> 与缩进空白、清理多余的 &nbsp;，不改文字。"""
    def fix(m):
        inner = m.group(1)
        inner = re.sub(r"^(?:\s|&nbsp;|<br\s*/?>)+", "", inner, flags=re.I)
        inner = re.sub(r"(?:\s|&nbsp;|<br\s*/?>)+$", "", inner, flags=re.I)
        inner = re.sub(r"[ \t]*\r?\n[ \t]*", "", inner)
        inner = inner.replace("&nbsp;", "")
        inner = re.sub(r"[ \t]{2,}", " ", inner)
        return "<p>" + inner + "</p>" if inner.strip() else ""
    # 先整体删掉只含空白/空行的段
    html = re.sub(r"<p>(?:\s|&nbsp;|<br\s*/?>)*</p>", "", html, flags=re.I)
    html = re.sub(r"<p>(.*?)</p>", fix, html, flags=re.S | re.I)
    # 段与段之间用作空行的 <br> 串一并去掉，段间距交给 CSS
    html = re.sub(r"</p>\s*(?:<br\s*/?>\s*)+", "</p>", html, flags=re.I)
    html = re.sub(r"(?:<br\s*/?>\s*)+<p>", "<p>", html, flags=re.I)
    html = re.sub(r"^(?:\s|<br\s*/?>)+", "", html, flags=re.I)
    return html


def clean_html(html):
    html = re.sub(r"<(script|style|iframe|object|embed)[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    # 站外链接只留文字
    html = re.sub(r'<a\b[^>]*>(.*?)</a>', r"\1", html, flags=re.S | re.I)
    html = re.sub(r"<(?!\/?(p|br|strong|b|em|i|span|ul|ol|li|img|h2|h3|table|thead|tbody|tr|td|th)\b)[^>]+>", "", html, flags=re.I)
    html = re.sub(r"\s+(class|id|style|width|height|align)=\"[^\"]*\"", "", html, flags=re.I)
    # 保留必要的强调色（价格提示那行）
    html = re.sub(r"<span>\s*</span>", "", html)
    html = re.sub(r"(<br\s*/?>\s*){3,}", "<br><br>", html, flags=re.I)
    html = tidy_paragraphs(html)
    return html.strip()


def plain(html):
    t = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    t = re.sub(r"</p>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    return unescape(t)


def make_desc(text, limit=110):
    """摘要取正文前几句，去掉促销话术行，只保留文章自身表述。"""
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.split("\n")]
    lines = [x for x in lines if x and not re.search(r"(联系客服|每部\s*\d+\s*元|微信和?QQ|同号)", x)]
    if not lines:
        return ""
    s = lines[0]
    for extra in lines[1:]:
        if len(s) >= limit:
            break
        s += " " + extra
    s = s[:limit].rstrip("，。、 ")
    return s + ("…" if len(s) >= limit or len(lines) > 1 else "")


def make_keywords(title, text, limit=8):
    body = text[:4000]
    # 标题里的词优先（它们一定出现在页面上），再用正文 TF-IDF 补充
    title_tags = [w for w in jieba.lcut(re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", " ", title)) if len(w) >= 2]
    tags = title_tags[:4] + jieba.analyse.extract_tags(title + "。" + body, topK=limit * 3, withWeight=False)
    out = []
    for w in tags:
        w = w.strip()
        if len(w) < 2 or w in STOP or w in GENERIC or re.fullmatch(r"[\d.\-_]+", w):
            continue
        if w not in body and w not in title:  # 只允许正文/标题真实出现的词
            continue
        if w in out:
            continue
        out.append(w)
        if len(out) >= limit:
            break
    return out


def main():
    raw = json.load(open(RAW, encoding="utf-8"))
    out = []
    for a in raw:
        body, first_img = localize_images(clean_html(a["content"]), a["id"])
        text = plain(body)
        out.append({
            "id": a["id"],
            "title": a["title"],
            "category_id": a["category_id"],
            "date": a["date"],
            "views": a["views"],
            "desc": make_desc(text),
            "keywords": make_keywords(a["title"], text),
            "cover": first_img,
            "content": body,
        })
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    kw = sum(1 for a in out if a["keywords"])
    print(f"文章 {len(out)} 篇，带关键词 {kw} 篇，带配图 {sum(1 for a in out if a['cover'])} 篇")
    print("样例：", out[0]["title"], out[0]["desc"][:60], out[0]["keywords"])


if __name__ == "__main__":
    main()
