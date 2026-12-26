#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把抓取到的书目元数据整理为站点数据（生成分类、产品条目与本地占位封面）。
封面为程序生成的 SVG 占位图，不使用源站图片。文案为本项目自写模板。
"""
import json, os, re, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
COVER_DIR = os.path.join(ROOT, "source", "images", "cover")
os.makedirs(COVER_DIR, exist_ok=True)

PALETTE = ["#7a2b28", "#1f4f45", "#243f63", "#6b4a1f", "#3d2f4f", "#513b2b", "#2f4b2f", "#7d3f1f"]
TOTAL = {}


def slim_title(t):
    t = re.sub(r"\s*PDF\s*下载\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*电子版\s*$", "", t)
    return t.strip()


def parse_year(title):
    m = re.search(r"(1[6-9]\d{2}|20\d{2})\s*[-—–]\s*(1[6-9]\d{2}|20\d{2})", title)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = re.search(r"(1[6-9]\d{2}|20\d{2})", title)
    return m.group(1) if m else ""


def parse_dynasty(title):
    for d in ("乾隆", "光绪", "同治", "康熙", "雍正", "嘉庆", "道光", "咸丰", "宣统", "天启", "万历", "嘉靖", "正德", "弘治", "崇祯", "民国"):
        if d in title:
            return d
    return ""


def wrap_columns(s, per=5, maxcol=4):
    s = s[: per * maxcol]
    return [s[i:i + per] for i in range(0, len(s), per)]


def cover_svg(pid, name, province, bg):
    cols = wrap_columns(name)
    n = len(cols)
    x0 = 150 + (n - 1) * 19
    parts = []
    for i, col in enumerate(cols):
        x = x0 - i * 38
        chars = "".join(f'<tspan x="{x}" dy="{0 if j == 0 else 30}">{c}</tspan>' for j, c in enumerate(col))
        parts.append(f'<text x="{x}" y="120" class="v">{chars}</text>')
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="300" height="400" viewBox="0 0 300 400">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{bg}"/><stop offset="1" stop-color="#1b1b1b"/></linearGradient></defs>
<rect width="300" height="400" fill="url(#g)"/>
<rect x="14" y="14" width="272" height="372" fill="none" stroke="#d8c79a" stroke-opacity=".55" stroke-width="1.2"/>
<rect x="20" y="20" width="260" height="360" fill="none" stroke="#d8c79a" stroke-opacity=".22" stroke-width="1"/>
<style>.v{{font-family:"Songti SC","SimSun",serif;font-size:26px;font-weight:700;fill:#f3e7c9;letter-spacing:1px}}</style>
{''.join(parts)}
<text x="150" y="300" text-anchor="middle" font-family="SimSun,serif" font-size="13" fill="#e8dcc0" opacity=".85">{esc(province)}</text>
<line x1="95" y1="316" x2="205" y2="316" stroke="#d8c79a" stroke-opacity=".5"/>
<text x="150" y="342" text-anchor="middle" font-family="Microsoft YaHei,sans-serif" font-size="11" fill="#d8c79a" opacity=".8">PDF 电子影印版</text>
<text x="150" y="372" text-anchor="middle" font-family="Arial" font-size="9" fill="#ffffff" opacity=".35">DEMO / {pid}</text>
</svg>'''


def intro_paras(name, province, year, size):
    p1 = (f"《{name}》为{province}地方志文献的PDF电子影印版，按原书版面逐页扫描制作，"
          f"保留原书的目录、正文、图表与附录，编号、页码与影印顺序与原书一致。"
          f"本页所列版本、编纂单位、出版信息均以书目著录为准。")
    p2 = (f"本志记载{province}的自然地理、建置沿革、行政区划、人口民族、经济产业、教育文化、"
          f"风俗方言、人物艺文等内容，是了解该地区历史与社会面貌的基础资料，可供地方史研究、"
          f"家谱族谱考订、地名考证、文旅与方志编修工作参考。")
    p3 = ("本商品为电子影印版，非纸质图书。文件为PDF格式，支持电脑、平板、手机阅读，"
          "可直接检索文字层、放大查看细节，也可按需打印。孤本、残卷可能存在缺页或字迹漫漶，"
          "下单前可联系客服核对目录与样张。")
    return [p1, p2, p3]


def main():
    cats = json.load(open(os.path.join(DATA, "categories.json"), encoding="utf-8"))
    raw = json.load(open(os.path.join(DATA, "products.raw.json"), encoding="utf-8"))
    cat_name = {c["id"]: c["name"] for c in cats}
    for c in cats:
        TOTAL[c["id"]] = c["total"]

    products = []
    for i, p in enumerate(raw):
        name = slim_title(p["title"])
        province = cat_name.get(p["category_id"], "")
        d = p.get("detail") or {}
        bg = PALETTE[p["category_id"] % len(PALETTE)]
        fn = f"{p['id']}.svg"
        cover_name = re.split(r"[\s（(]", name)[0][:8] or name[:8]
        with open(os.path.join(COVER_DIR, fn), "w", encoding="utf-8") as f:
            f.write(cover_svg(p["id"], cover_name, province, bg))

        def pick(*keys, default=""):
            for k in keys:
                if d.get(k):
                    return d[k]
            return default

        meta = {
            "书名": name,
            "作者": pick("作者"),
            "编纂单位": pick("编纂单位"),
            "版本": pick("版本", default=parse_dynasty(name)),
            "出版时间": pick("出版时间", default=parse_year(name)),
            "卷数": pick("卷数"),
            "册数": pick("册数"),
            "丛书": pick("丛书"),
            "出版社": pick("出版社"),
            "书籍格式": pick("书籍格式", default="PDF"),
            "书籍大小": pick("书籍大小"),
            "页数": pick("页数"),
            "书籍清晰度": pick("书籍清晰度", default="清晰版"),
            "书籍完整性": pick("书籍完整性", default="完整"),
        }
        meta = {k: v for k, v in meta.items() if v}
        year = meta.get("出版时间", "")
        summary = "·".join([x for x in [province, year, "PDF 电子影印版", meta.get("书籍大小", "")] if x])
        products.append({
            "id": p["id"],
            "name": name,
            "title": name + "PDF下载",
            "category_id": p["category_id"],
            "province": province,
            "price": p["price"] or "10.00",
            "format": "PDF 电子版",
            "cover": f"/images/cover/{fn}",
            "summary": summary,
            "meta": meta,
            "intro": intro_paras(name, province, year, meta.get("书籍大小", "")),
        })

    # 首页推荐：优先有完整详情的、再按 id 倒序
    products.sort(key=lambda x: (-x["id"]))
    json.dump(products, open(os.path.join(DATA, "products.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"products: {len(products)}, covers: {len(os.listdir(COVER_DIR))}")
    print("categories:", [(c["name"], c["total"]) for c in cats][:6], "...")


if __name__ == "__main__":
    main()
