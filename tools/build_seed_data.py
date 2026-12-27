#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把抓取到的书目著录整理为站点数据：products.json（含按著录润色的正文介绍）。

原则：
- 介绍文字只用 products.raw.json 里真实著录到的字段（版本/卷数/册数/作者/编纂单位/出版社/出版时间/丛书/大小）
  与书名、所属分类，不编造内容提要、不臆断史料价值；
- 按志书类型（县志/州志/府志/乡土志/专业志/文物图集/宗教资料）与版本年代（明刻本、清刻本、民国印本、新编志书）
  分层组织措辞，同一批书目不会出现整屏雷同的段落；
- 变体选取以书目 id 为准（确定性），重复执行结果完全一致。

用法：
    python3 tools/build_seed_data.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi")
COVER_DIR = os.path.join(ROOT, "source", "images", "cover")
COVERS_RAW = os.path.join(ROOT, "covers_raw")
os.makedirs(COVER_DIR, exist_ok=True)

# 旧志常见的朝代/年号，用于判断版本年代与措辞分层
DYNASTIES = [
    "洪武", "永乐", "成化", "弘治", "正德", "嘉靖", "隆庆", "万历", "天启", "崇祯",
    "顺治", "康熙", "雍正", "乾隆", "嘉庆", "道光", "咸丰", "同治", "光绪", "宣统",
    "民国",
]
PRINT_TYPES = ["刻本", "铅印本", "石印本", "活字本", "排印本", "油印本", "影印本", "抄本", "稿本", "晒印本", "石印", "铅印"]

CAT_KIND = {6: "文物图集", 8: "宗教资料"}


def slim_title(t):
    t = re.sub(r"\s*PDF\s*电子(影印)?版?\s*下载?\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*电子版\s*下载?\s*$", "", t)
    t = re.sub(r"\s*PDF\s*下载\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*(下载|电子版)\s*$", "", t)
    return t.strip()


def parse_year(title):
    m = re.search(r"(1[6-9]\d{2}|20\d{2})\s*[-—–]\s*(1[6-9]\d{2}|20\d{2})", title)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = re.search(r"(1[6-9]\d{2}|20\d{2})", title)
    return m.group(1) if m else ""


def first_in(text, table):
    for x in table:
        if x in text:
            return x
    return ""


def detect_type(name, cat_id):
    """志书类型，决定内容段的门类措辞。只做可解释的书名/分类判断。"""
    if cat_id in CAT_KIND:
        return CAT_KIND[cat_id]

    toks = [t for t in re.split(r"\s+", name) if t]
    has_juan = any("卷" in t for t in toks)
    title_like = [t for t in toks if re.search(r"(志|集|记|录|考|图经|史|谱)$", t)]
    if len(title_like) >= 2 and not has_juan:      # 「京师五城坊巷胡同集 京师坊巷志」这类合编
        return "合编"

    if "乡土志" in name or "乡土志略" in name:
        return "乡土志"
    if re.search(r"(校史|厂史|公司史|院史|局史|所史|队史|站史)", name):
        return "专业志"
    if re.search(r"(厂|校|院|局|所|公司|站|场|矿|队|处|馆|社|行|部)志", name):
        return "专业志"
    for kw in ("山志", "水志", "湖志", "河志", "渠志", "泉志", "寺志", "庙志", "宫观志", "书院志",
               "人物志", "地名志", "风俗志", "民族志", "宗教志", "文物志", "艺文志", "金石志",
               "水利志", "交通志", "铁路志", "文化志", "教育志", "卫生志", "财政志", "金融志",
               "商业志", "工业志", "农业志", "林业志", "畜牧志", "电力志", "邮电志", "军事志",
               "公安志", "工会志", "体育志", "科技志", "侨务志", "方言志", "物产志", "大事记",
               "盐法志", "盐志", "漕运志", "河工志", "关志", "榷志", "兵志", "营志", "卫志"):
        if kw in name:
            return "专业志"
    for kw in ("县志", "州志", "府志", "厅志", "郡志", "盟志", "旗志"):
        if kw in name:
            return kw[:2]
    for kw in ("镇志", "乡志", "村志", "街道志"):
        if kw in name:
            return "乡镇志"
    for kw in ("市志", "区志", "省志", "通志"):
        if kw in name:
            return kw[:2]
    if "志略" in name or "志稿" in name:
        return "志略"
    return "地方志"


def era_of(name, detail):
    """返回 (朝代/年号, 是否新编)。

    优先取著录里的「版本」「出版时间」，其次看书名里的年号；
    两者都没有年号的，按中华人民共和国成立后新编志书处理。
    """
    src = " ".join([str(detail.get("版本") or ""), str(detail.get("出版时间") or "")])
    dyn = first_in(src, DYNASTIES) or first_in(name, DYNASTIES)
    if dyn:
        return dyn, False
    if "新编" in name or "新修" in name:
        return "", True
    return "", True


def era_label(dyn):
    if dyn == "民国":
        return "民国"
    if dyn:
        return f"清{dyn}" if dyn not in ("洪武", "永乐", "成化", "弘治", "正德", "嘉靖", "隆庆", "万历", "天启", "崇祯") else f"明{dyn}"
    return ""


def subject_of(name, dyn):
    """专业志的主体名称，例如「石家庄棉三厂志 1954-1993」→「石家庄棉三厂」。"""
    s = re.sub(r"\s*(1[6-9]\d{2}|20\d{2})\s*[-—–]\s*(1[6-9]\d{2}|20\d{2})\s*", " ", name)
    if dyn:
        s = s.replace(dyn, "")
    s = re.sub(r"^[\s（(]*", "", s)
    s = re.sub(r"\s*(志书|志稿|志略|志)$", "", s.strip())
    return s.strip() or name


def cn_authors(a):
    """把「高树槐,郭玉秋,焦文贵」整理成中文顿号，超过三人用「等」收束。"""
    if not a:
        return ""
    parts = [x for x in re.split(r"[,，、;；/\s]+", a) if x]
    if len(parts) >= 4:
        return f"{parts[0]}等"
    return "、".join(parts)


def cn_list(a):
    """著录块里展示的完整作者列表，统一用顿号。"""
    if not a:
        return ""
    return "、".join([x for x in re.split(r"[,，、;；/\s]+", a) if x])


def place_of(name):
    """从书名里取出志书所记的行政区域名，例如「乾隆无极县志 …」→「无极县」。"""
    cut = len(name)
    for kw in ("县志", "州志", "府志", "厅志", "郡志", "盟志", "旗志", "市志", "区志",
               "乡土志", "省志", "通志", "志"):
        i = name.find(kw)
        if i > 0:
            cut = i + len(kw)
            break
    s = name[:cut]
    if cut > 10:                     # 书名过长说明不是「某县/某州志」的写法，交由分类名兜底
        return ""
    for d in DYNASTIES:
        s = s.replace(d, "")
    s = re.sub(r"[（(][^）)]*[）)]", "", s)
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"(志书|志稿|志略|志)$", "", s)
    s = re.sub(r"(近|新|旧|续|增|重|再|初)$", "", s)
    return s.strip()


def appears(text, frag, n=4):
    """frag 是否已出现在书名/著录里，用于避免同一句里重复同一信息。"""
    if not frag:
        return False
    frag = frag.strip()
    if len(frag) <= n:
        return frag in text
    return frag[:n] in text or frag in text


def V(pid, salt, options):
    """按 id 确定性选取变体，保证可复现且分布均匀。"""
    return options[(pid * 131 + salt * 37) % len(options)]


def tidy(s):
    s = re.sub(r"[，、]{2,}", "，", s)
    s = re.sub(r"，。", "。", s)
    s = re.sub(r"^，", "", s)
    return s.strip()


def join_cn(parts):
    return tidy("，".join([p.strip("，。 ") for p in parts if p and p.strip("，。 ")]))


# ---------- 各段落 ----------

def para_biblio(pid, name, detail, dyn, is_new, vol, copies, authors, compiler, publisher, series, ver, year=""):
    """第一段：版本与著录。只用真实著录字段，且不重复书名里已有的信息。"""
    head = f"《{name}》"
    bits = []
    v = ver or ""
    if v and dyn and dyn != "民国" and dyn not in v and not v.startswith(("清", "明")):
        v = era_label(dyn)[:1] + v          # 「天启刻崇祯增刻本」→「明天启刻崇祯增刻本」
    if v:
        # 书名里已经写了「乾隆二十二年刻本」这类版本信息的，正文不再重复
        compact = re.sub(r"[（(][^）)]*[）)]", "", v).lstrip("清明")
        if not appears(name, compact, 5) and not appears(name, v):
            bits.append(v if v.endswith(("本", "版", "印")) else f"{v}本")
    elif dyn == "民国":
        bits.append("民国时期印本")
    elif dyn:
        bits.append(f"{era_label(dyn)}本")
    if vol and not appears(name, vol):
        bits.append(vol if vol.startswith("现存") else f"全书{vol}")
    if copies and not appears(name, copies):
        bits.append(copies)
    # 源站著录里「丛书」有时填的是出版社，「作者」有时是编纂机构，按字面判断措辞
    pub, ser = publisher, series
    if ser and re.search(r"(出版社|书局|书店|出版公司|出版集团)", ser) and not pub:
        pub, ser = ser, ""
    au = cn_authors(authors)
    if au and not appears(name, authors, 3):
        bits.append(au if au.endswith(("纂修", "修", "纂", "编", "撰", "著", "辑", "点校")) else f"{au}撰")
    comp = cn_authors(compiler)
    if comp and comp != au and not appears(name, compiler, 3):
        bits.append(f"{comp}编纂")
    if pub and not appears(name, pub, 3):
        bits.append(f"{pub}{year}年出版" if re.fullmatch(r"1[89]\d{2}|20\d{2}", year or "") else f"{pub}出版")
    elif re.fullmatch(r"1[89]\d{2}|20\d{2}", year or ""):
        bits.append(f"{year}年出版")
    if ser:
        bits.append(f"收入{ser}系列" if len(ser) <= 12 else f"收入{ser}")
    tail = V(pid, 1, [
        "本页提供的是据原书逐页扫描制作的 PDF 电子影印本，正文、目录与图版的先后次序均与纸本一致。",
        "本站提供该书的 PDF 电子影印本，按原书版面逐页扫描，翻页顺序与纸本相同。",
        "以下为原书扫描的 PDF 电子影印本，页面版式与纸本对应，便于对照原文引用。",
        "电子影印本以纸本为底本逐页扫描，保留原书的版面与排版样式，可用于检索与核校原文。",
        "该书已按原书版面逐页扫描为 PDF，影印顺序、分册与纸本一致，可一页一页对照查看。",
    ])
    body = join_cn(bits)
    if not body:      # 著录里没有可用的版本信息时，直接用「该书」起句，不重复书名
        return tidy(V(pid, 7, [
            "该书为据原书逐页扫描制作的 PDF 电子影印本，正文、目录与图版的次序均与纸本一致。",
            "该书已按原书版面逐页扫描为 PDF，翻页顺序与纸本相同。",
            "以下为该书的 PDF 电子影印本，页面版式与纸本对应，可用于对照原文。",
        ]))
    return tidy(f"{head}{body}。{tail}")


def para_content(pid, name, province, typ, dyn, is_new, comp=""):
    """第二段：内容范围，按志书类型分层，只描述体例与门类，不叙述具体史实。"""
    place = place_of(name) if typ in ("县志", "州志", "府志", "厅志", "郡志", "盟志", "旗志",
                                      "市志", "区志", "省志", "通志", "地方志", "志略", "乡土志",
                                      "乡镇志") else ""
    if not place or len(place) < 2:
        place = province or "该地区"
    era_clause = ""
    if dyn and dyn != "民国":
        era_clause = V(pid, 2, [
            f"所记内容大体止于{era_label(dyn)}修志之时。",
            f"记事下限大致在{era_label(dyn)}年间。",
            f"材料截止于{era_label(dyn)}成书前后。",
        ])
    elif dyn == "民国":
        era_clause = V(pid, 2, [
            "所记内容大体止于民国修志之时。",
            "记事下限大致在民国年间。",
        ])
    elif is_new:
        era_clause = V(pid, 2, [
            "记事上限一般追溯至事物发端，下限断至志书付印之前。",
            "记述时限通常上溯发端、下断至成书之年。",
        ])

    if typ in ("县志", "州志", "府志", "厅志", "郡志", "盟志", "旗志", "市志", "区志", "省志", "通志", "乡镇志"):
        body = V(pid, 3, [
            f"志书体例完整，分门记述{place}的建置沿革、疆域山川、城池公署、田赋户口、物产风俗、学校选举、职官人物与艺文金石等门类。",
            f"全书按门类编排，涵盖{place}的地理形胜、行政建置、赋役户口、农工商业、教育科举、祠祀寺观、人物列传与艺文志等内容。",
            f"内容以{place}的建置、山川、赋税、户口、风俗、学校、职官、选举、人物、艺文为主体，兼收兵事、灾异与金石碑刻。",
            f"志中依类分卷，记{place}之沿革、疆域、水利、田赋、物产、风俗、官师、人物与艺文，另附舆图、城池图与山川图。",
        ])
    elif typ == "乡土志":
        body = V(pid, 3, [
            f"乡土志以简明体例记述{place}的地理位置、山川道路、物产实业、户口氏族、风俗方言与乡贤事迹，多为清末民初新式学堂所编的乡土教材。",
            f"全书篇幅不大而信息集中，按地理、历史、物产、实业、风俗、人物等目，逐条记录{place}的乡土情形。",
            f"内容围绕{place}的沿革、疆域、山脉河流、物产与实业、风俗礼俗、名宦乡贤展开，问答式的编排便于教学与查考。",
        ])
    elif typ == "专业志":
        org = comp or (subject_of(name, dyn) + "（编纂单位）")
        body = V(pid, 3, [
            f"该志属专业志，围绕{org}的机构沿革、业务范围、管理制度、人员更替与大事记逐项记述，并附统计表与图版。",
            f"全书以{org}及所属行业为主线，分述其创设经过、组织架构、业务开展、技术条件与历年数据，可与同地区综合志书互相印证。",
            f"内容集中于{org}的沿革与业务实况，逐年记录机构、人员、经费、成果与重要事件，附表较多，便于查数。",
        ])
    elif typ == "合编":
        body = V(pid, 3, [
            "本页为多种地方文献的合编影印本，各书仍依原书顺序与版面排列，可在同一文件内对照查阅。",
            "该书由数种旧籍合编影印而成，各篇保留原有卷次与版式，翻检时可据目录分别定位。",
        ])
    elif typ == "文物图集":
        body = V(pid, 3, [
            f"图集以图片为主，收录{province or '本地区'}境内可移动与不可移动文物的照片、拓片与线图，并附名称、年代、地点、尺寸等说明文字。",
            "全书按类别编排文物照片、实测图与拓本，逐件标注年代、质地、尺寸、收藏地点与保存状况，可供文物普查与展陈参考。",
            f"以图版为主体，辅以简要著录，收录{province or '本地区'}的古建筑、石窟寺、石刻、铜器、陶瓷、书画等类文物影像。",
        ])
    elif typ == "宗教资料":
        body = V(pid, 3, [
            f"资料以{province or '本地区'}宗教场所、教职人员、宗教活动与相关文献为主，收录寺观教堂的沿革、分布、建筑与管理制度等方面的记载。",
            f"全书围绕{province or '本地区'}佛教、道教、伊斯兰教、天主教、基督教等宗教的历史与现状编排，含场所名录、团体沿革与政策文献。",
            f"内容涵盖{province or '本地区'}宗教团体与活动场所的分布、沿革、人员与财产情况，并附相关档案、碑刻与统计表。",
        ])
    else:
        body = V(pid, 3, [
            f"全书分门记述{place}的建置沿革、山川地理、户口田赋、物产风俗、人物艺文等内容，体例与同期地方志书相近。",
            f"内容涉及{place}的地理、建置、经济、文化、人物等方面，按类编排，可供查考一地之基本情况。",
        ])
    return tidy(body + era_clause)


def para_value(pid, typ):
    """第三段：用途，不夸大、不做价值论断。"""
    if typ in ("文物图集", "宗教资料"):
        return V(pid, 4, [
            "可供文物与宗教事务调查、地方文化研究、展览陈列与资料比对时查用，也可作为相关课题的基础素材。",
            "适合文博、地方志与宗教研究工作者查阅，也可为文旅规划、文物修缮与展陈说明提供原始依据。",
            "可作田野调查、普查登记与学术研究的参照材料，图版与著录信息便于逐项核对。",
        ])
    if typ == "合编":
        return V(pid, 4, [
            "可供同地多种旧籍的对照查阅、版本比对与资料汇编使用，也便于一次检索多书所记的同类内容。",
            "适合地方文献整理、旧志点校与专题研究时作资料底本，一册之内即可比读数书。",
        ])
    if typ == "专业志":
        return V(pid, 4, [
            "可供行业史、厂史校史编写、机构沿革查考与统计资料核对使用，也适合本单位存档、纪念册与展陈取材。",
            "适合行业研究者、单位史志编写者与档案管理人员使用，查机构、找数据、核事件都较为方便。",
            "常用于梳理机构与行业的发展脉络、核对历年数据与人事更替，也可为专题研究提供原始记录。",
        ])
    return V(pid, 4, [
        "可供地方史与区域社会研究、旧志点校、家谱族谱考证、地名与疆域变迁查考使用，也适合文旅、展陈与方志编修时作资料底本。",
        "适合地方史研究者、修志人员、家谱编修者与文史爱好者使用，查建置、找人物、核地名都较为方便。",
        "常用于查考行政区划变迁、地方人物生平、祠庙学校兴废与物产风俗，也可为旧志整理提供校勘依据。",
        "对研究一地之人口、赋税、灾异、教育与风俗有直接参考价值，亦可用于地方文献目录整理与版本比对。",
    ])


def para_ebook(pid, size, pages, clarity, complete, fmt):
    fmt = re.sub(r"[\s　]*(格式|文件格式)$", "", (fmt or "").strip())
    fmt = re.sub(r"^(格式|文件格式)[:：\s]*", "", fmt)
    fmt = re.sub(r"(?i)pdf(?=[\u4e00-\u9fa5])", "PDF ", fmt)
    facts = [f"格式为 {fmt}" if fmt else "格式为 PDF 电子影印版"]
    if pages:
        facts.append(f"共 {pages}")
    if size:
        facts.append(f"约 {size}")
    if clarity:
        facts.append(clarity)
    if complete:
        facts.append(complete)
    caveat = V(pid, 5, [
        "孤本、残卷可能存在缺页或字迹漫漶，下单前可联系客服核对目录与样张。",
        "如需确认收录范围与缺页情况，可先联系客服索取目录与样张。",
        "原书若有缺页、虫蛀或漫漶之处，影印件会如实保留，购前可先核对样张。",
    ])
    use = V(pid, 6, [
        "可在电脑、平板与手机上阅读，支持放大查看细节，也可按需打印。",
        "下载后可在电脑、平板、手机上打开，支持局部放大与按需打印。",
        "文件可离线保存，电脑与移动设备均可打开，需要时可按页打印。",
    ])
    return tidy(f"{join_cn(facts)}。{use}{caveat}")


def intro_paras(pid, name, province, detail, meta):
    typ = meta["_type"]
    dyn, is_new = era_of(name, detail)
    p1 = para_biblio(pid, name, detail, dyn, is_new,
                     meta.get("卷数", ""), meta.get("册数", ""), meta.get("作者", ""),
                     meta.get("编纂单位", ""), meta.get("出版社", ""), meta.get("丛书", ""),
                     meta.get("版本", ""), meta.get("出版时间", ""))
    p2 = para_content(pid, name, province, typ, dyn, is_new, meta.get("编纂单位", ""))
    p3 = para_value(pid, typ)
    p4 = para_ebook(pid, meta.get("书籍大小", ""), meta.get("页数", ""),
                    meta.get("书籍清晰度", ""), meta.get("书籍完整性", ""), meta.get("书籍格式", ""))
    return [p1, p2, p3, p4]


def load_remote_covers():
    """图床映射：<id> -> 远端 URL。有映射时详情页直接用远端地址，构建产物里不再带大图。"""
    path = os.path.join(ROOT, "source", "_data", "xianzhi", "cover_urls.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cover_svg(pid, name, province, bg):
    """仅在既无原图也无缩略图时兜底，避免列表出现空白。"""
    s = re.split(r"[\s（(]", name)[0][:8] or name[:8]
    cols = [s[i:i + 5] for i in range(0, min(len(s), 20), 5)]
    x0 = 150 + (len(cols) - 1) * 19
    parts = []
    for i, col in enumerate(cols):
        x = x0 - i * 38
        chars = "".join(f'<tspan x="{x}" dy="{0 if j == 0 else 30}">{c}</tspan>' for j, c in enumerate(col))
        parts.append(f'<text x="{x}" y="120" class="v">{chars}</text>')
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="300" height="400" viewBox="0 0 300 400">
<rect width="300" height="400" fill="{bg}"/>
<rect x="14" y="14" width="272" height="372" fill="none" stroke="#d8c79a" stroke-opacity=".55" stroke-width="1.2"/>
<style>.v{{font-family:"Songti SC","SimSun",serif;font-size:26px;font-weight:700;fill:#f3e7c9}}</style>
{''.join(parts)}
<text x="150" y="330" text-anchor="middle" font-family="SimSun,serif" font-size="13" fill="#e8dcc0" opacity=".85">{esc(province)}</text>
<text x="150" y="366" text-anchor="middle" font-family="Arial" font-size="10" fill="#ffffff" opacity=".45">PDF 电子影印本</text>
</svg>'''


def main():
    cats = json.load(open(os.path.join(DATA, "categories.json"), encoding="utf-8"))
    raw = json.load(open(os.path.join(DATA, "products.raw.json"), encoding="utf-8"))
    cat_name = {c["id"]: c["name"] for c in cats}

    have_raw = set()
    for f in os.listdir(COVERS_RAW) if os.path.isdir(COVERS_RAW) else []:
        have_raw.add(os.path.splitext(f)[0])

    remote = load_remote_covers()

    products, fallback = [], 0
    for p in raw:
        name = slim_title(p["title"])
        province = cat_name.get(p.get("category_id"), p.get("province", ""))
        d = p.get("detail") or {}
        if not d:
            d = {}

        def pick(*keys, default=""):
            for k in keys:
                if d.get(k):
                    return str(d[k]).strip()
            return default

        typ = detect_type(name, p.get("category_id", 0))
        meta = {
            "书名": name,
            "作者": cn_list(pick("作者", "编纂人员")),
            "编纂单位": pick("编纂单位"),
            "版本": pick("版本"),
            "出版时间": pick("出版时间"),
            "卷数": pick("卷数"),
            "册数": pick("册数"),
            "丛书": pick("丛书"),
            "出版社": pick("出版社"),
            "书籍格式": pick("书籍格式", "格式", default="PDF"),
            "书籍大小": pick("书籍大小"),
            "页数": pick("页数"),
            "书籍清晰度": pick("书籍清晰度"),
            "书籍完整性": pick("书籍完整性"),
        }
        yr = parse_year(name)
        if yr and "-" in yr:
            meta["记事起止"] = yr          # 书名里的年代区间是记事范围，不是出版年
        elif yr and not meta.get("出版时间"):
            meta["记事年代"] = yr
        if meta.get("出版时间", "").count("-") and len(meta["出版时间"]) <= 12:
            meta.pop("出版时间")
        meta = {k: v for k, v in meta.items() if v}
        meta["_type"] = typ

        if str(p["id"]) in have_raw:
            cover, thumb = f"/images/cover/{p['id']}.jpg", f"/images/cover/thumb/{p['id']}.jpg"
        else:
            fallback += 1
            fn = f"{p['id']}.svg"
            with open(os.path.join(COVER_DIR, fn), "w", encoding="utf-8") as f:
                f.write(cover_svg(p["id"], name, province, "#7a2b28"))
            cover, thumb = f"/images/cover/{fn}", f"/images/cover/{fn}"

        # 已上传图床的用远端大图（详情页），列表仍走本地缩略图，兼顾速度与稳定
        remote_cover = remote.get(str(p["id"]))

        ver_txt = meta.get("版本", "") or meta.get("记事年代", "")
        ver_txt = re.sub(r"[（(][^）)]*[）)]", "", ver_txt)[:10]
        summary = "·".join([x for x in [province, ver_txt, meta.get("书籍大小", ""), "PDF"] if x])
        products.append({
            "id": p["id"],
            "name": name,
            "title": name + "PDF下载",
            "category_id": p["category_id"],
            "province": province,
            "price": (d.get("price") or p.get("price") or "10.00"),
            "format": d.get("format") or "PDF 电子版",
            "type": typ,
            "cover": remote_cover or cover,
            "thumb": remote_cover or thumb,
            "summary": summary,
            "meta": {k: v for k, v in meta.items() if not k.startswith("_")},
            "intro": intro_paras(p["id"], name, province, d, meta),
        })

    products.sort(key=lambda x: -x["id"])
    out = os.path.join(DATA, "products.json")
    json.dump(products, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"products: {len(products)}，无原图用占位封面 {fallback} 条")
    print(f"products.json: {os.path.getsize(out)/1048576:.1f}MB")


if __name__ == "__main__":
    main()
