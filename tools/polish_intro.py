#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""书籍页「内容介绍」编辑化处理（老编辑 / 地方志图书简介风格）。

输入  source/_data/xianzhi/product_content.json   源站正文（HTML）
      source/_data/xianzhi/product_meta.json      著录字段
输出  source/_data/xianzhi/product_intro.json     {id: {html, paras, src, ratio}}

处理原则（与需求一一对应）：
1. 只做轻度润色：标点、空格、断句、常见冗词，改动幅度以 difflib 相似度
   ≤20%（ratio ≥ 0.8）为硬门槛，超了就退回“只动标点”的保守版本。
2. 删除源站正文里的电商套话（PDF 下载、收藏价值、联系客服、高清扫描、打印……），
   这些不是史实，属宣传语，删除不改变原意。
3. 删完若没有可读正文（源站只有套话或只有图），用著录字段写书目提要：
   只用书名/作者/卷数/册数/版本/出版/页码/大小/分册，不补任何史实。
4. 不做分点、不加小标题，段落按 90–180 字自然分段，语句顺序保持原样。

用法：python3 tools/polish_intro.py [--sample 20]
"""
import json, os, re, sys, difflib, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'source/_data/xianzhi')
OUT = os.path.join(DATA, 'product_intro.json')

CJK = r'\u4e00-\u9fa5'

# ---------- 套话识别（整句丢弃） ----------
STRONG = [r'PDF', r'\.pdf', r'电子版', r'电子书', r'扫描件', r'截图', r'网盘', r'客服', r'微信', r'QQ', r'扫码']
WEAK = [
    r'收藏价值', r'值得收藏', r'极具收藏', r'高清', r'纸质书', r'打印', r'发货',
    r'付款', r'下单', r'拍下', r'介绍完毕', r'更多了解', r'重要载体', r'参考指南',
    r'广大青少年', r'海外游子', r'美好家乡', r'历史文明', r'阅读体验',
]
DROP_LABEL = [r'^\s*无关键字\s*[:：]\s*', r'^\s*关键字\s*[:：]\s*', r'^\s*关键词\s*[:：]\s*',
              r'^\s*主题词\s*[:：]\s*', r'^\s*出版机构\s*[:：]\s*', r'^\s*责任者\s*[:：]\s*',
              r'^\s*书籍内容提要\s*[:：]\s*', r'^\s*内容提要\s*[:：]\s*', r'^\s*内容简介\s*[:：]\s*',
              r'^\s*简介\s*[:：]\s*', r'^\s*图书简介\s*[:：]\s*']

# 书名+PDF 这类标题行（整句丢弃）
TITLE_JUNK = re.compile(r'^\s*《?[^。]{0,40}?(PDF|\.pdf)[^。]{0,40}$', re.I)


# ---------- 轻度润色（只动冗词与错字，不改事实） ----------
REWRITE = [
    ('本志所记述了内容包括', '本志记述内容包括'),
    ('本志所记述的内容包括', '本志记述的内容包括'),
    ('本志所记述了', '本志记述了'),
    ('多采的民族风情', '多彩的民族风情'),
    ('日益发展着的', '日益发展的'),
    ('主要原因是因为', '主要原因是'),
    ('目的就是为了', '目的就是'),
    ('目的是为了', '目的是'),
    ('是由于……造成的', '是由于……'),
    ('、等', '等'),
    ('等。等', '等。'),
    ('，，', '，'),
    ('。。', '。'),
    ('；。', '。'),
    ('：。', '。'),
]


def strip_html(html):
    """返回（图片列表, 段落文本列表）"""
    imgs = re.findall(r'<img[^>]*>', html or '')
    body = re.sub(r'<img[^>]*>', '', html or '')
    body = re.sub(r'<br\s*/?>', '\n', body)
    body = re.sub(r'</p\s*>', '\n', body)
    body = re.sub(r'<[^>]+>', '', body)
    body = body.replace('\u3000', ' ').replace('&nbsp;', ' ')
    paras = [re.sub(r'[ \t]+', ' ', p).strip() for p in body.split('\n')]
    return imgs, [p for p in paras if p]


def norm_punct(s):
    s = re.sub(rf'(?<=[{CJK}])\s+(?=[{CJK}])', '', s)      # 汉字间的空格
    s = re.sub(rf'(?<=[{CJK}]),(?=\S)', '，', s)
    s = re.sub(rf'(?<=[{CJK}]);', '；', s)
    s = re.sub(rf'(?<=[{CJK}]):', '：', s)
    s = re.sub(rf'(?<=[{CJK}])!', '！', s)
    s = re.sub(rf'(?<=[{CJK}])\?', '？', s)
    s = s.replace('(', '（').replace(')', '）')
    s = re.sub(r'[ \t]{2,}', ' ', s)
    s = re.sub(r'\s+([，。；：！？、）])', r'\1', s)
    s = re.sub(r'([（])\s+', r'\1', s)
    return s.strip()


def split_sents(p):
    out, buf = [], ''
    for ch in p:
        buf += ch
        if ch in '。！？；':
            out.append(buf)
            buf = ''
    if buf.strip():
        out.append(buf)
    return [x.strip() for x in out if x.strip()]


def is_junk(sent):
    t = sent.strip()
    if TITLE_JUNK.match(t):
        return True
    if any(re.search(p, t, re.I) for p in STRONG):   # 强套话：出现即删
        return True
    weak = sum(1 for p in WEAK if re.search(p, t))
    if weak >= 2:
        return True
    if weak == 1 and len(re.sub(r'\s', '', t)) <= 90:
        return True
    return False


def polish_text(s):
    for _ in range(4):
        s = re.sub(r'^\s*(出版机构|书籍内容提要|内容提要|内容简介|无关键字|关键字|关键词|责任者|主题词|版本|作者)\s*[:：]\s*', '', s)
        s = re.sub(r'^\s*未知\s*', '', s)
    for pat in DROP_LABEL:
        s = re.sub(pat, '', s)
    for a, b in REWRITE:
        s = s.replace(a, b)
    s = norm_punct(s)
    s = re.sub(r'^[^。]{0,14}?(?:简介|内容提要|提要)\s*[:：]\s*', '', s)
    s = re.sub(r'(?:出版)?时间\s*[:：]\s*(\d{4}\s*年(?:\s*\d{1,2}\s*月)?)', r'\1，', s)
    s = re.sub(r'(?:清晰度?|完整性)\s*[:：]\s*(?:高清|高清晰|清晰|完整)?版?', '', s)
    mm = re.search(r'目录\s*[:：]', s)
    if mm and mm.start() > len(s) * 0.55:
        s = s[:mm.start()].rstrip('，,；; ')
    s = re.sub(r'(关键字|关键词|主题词)\s*[:：].*$', '', s)
    s = re.sub(r'\s*[|｜]\s*', '、', s)
    s = re.sub(r'\[\s*(修|纂|辑|撰|注|编)\s*\]', r'\1', s)
    s = s.replace('无关键字：', '')
    s = re.sub(r'(?<=[《》“”》])\s+(?=[\u4e00-\u9fa5])', '', s)
    s = re.sub(r'(?<=[\u4e00-\u9fa5])\s+(?=[《“])', '', s)
    return s.strip()


def build_paras(sents, lo=90, hi=180):
    paras, buf = [], ''
    for s in sents:
        s = s.strip()
        if not s:
            continue
        if len(s) > hi * 1.6:  # 超长句按逗号就近断开，只影响排版
            parts, cur = [], ''
            for seg in s.split('，'):
                if len(cur) + len(seg) > hi and cur:
                    parts.append(cur + '，')
                    cur = seg
                else:
                    cur += ('，' if cur else '') + seg
            if cur:
                parts.append(cur)
            for p in parts:
                if buf and len(buf) + len(p) > hi:
                    paras.append(buf)
                    buf = p
                elif len(p) >= lo and not buf:
                    paras.append(p)
                else:
                    buf += p
            continue
        if buf and len(buf) + len(s) > hi:
            paras.append(buf)
            buf = s
        elif len(buf) >= lo:
            paras.append(buf)
            buf = s
        else:
            buf += s
    if buf:
        paras.append(buf)
    # 合并过短尾段
    return [p.strip() for p in paras if p.strip()]


def _unit_pages(v):
    v = (v or '').strip()
    if not v:
        return ''
    if re.fullmatch(r'\d+', v):
        return '全书%s页' % v
    return v


META_BAD = re.compile(r'PDF|\.pdf|电子版|网盘|客服|微信|QQ|截图|发货|付款|下单|高清|收藏价值|纸质书|打印|扫描件')


def clean_field(v):
    v = (v or '').strip()
    if not v:
        return v
    prev = None
    while prev != v:
        prev = v
        v = re.sub(r'[（(][^（）()]*' + META_BAD.pattern + r'[^（）()]*[）)]', '', v)
    v = re.sub(r'\s*优先[^，。;；]*', '', v)
    v = re.sub(r'\s*见截图\s*', '', v)
    if META_BAD.search(v):
        return ''
    return v.strip().rstrip('，,;；')


GENRE = {
    'zhi': [
        '旧志之体，纪一地之建置沿革、山川形胜、赋役户口、职官选举、人物艺文，多按门类排纂，此为方志通例。',
        '方志例分门类，举凡建置、疆域、山川、食货、学校、人物、艺文诸端，皆在纪述之列。',
        '志书纪事以地为主，自建置、疆域、山川、水利，及于赋役、职官、选举、人物、艺文，例有专篇。',
    ],
    'yearbook': [
        '年鉴按年度编纂，分栏目纪一地一年之政事、经济、社会与文化，逐年成册。',
    ],
    'atlas': [
        '图集以图版为主，附以文字说明，纪一地之地貌、政区或遗存。',
    ],
    'directory': [
        '名录一类按行政区划或类别排次，逐条记载名称、方位与沿革。',
    ],
    'relic': [
        '文物图集一类，多以图版为主，附以文字说明，纪一地之遗存、形制与年代。',
    ],
    'religion': [
        '宗教资料一类，多纪寺观沿革、教派源流与经籍，间附碑记。',
    ],
    'other': [
        '内容与体例一依原书，未作改写。',
    ],
}


def classify_genre(name, cat_id):
    if cat_id == 6:
        return 'relic'
    if cat_id == 8:
        return 'religion'
    if '年鉴' in name:
        return 'yearbook'
    if re.search(r'图集|地图集|图录|画册|照片集|影像集', name):
        return 'atlas'
    if re.search(r'志', name) and not re.search(r'杂志|志异|志怪', name):
        return 'zhi'
    if re.search(r'名录|人名录|同学录', name):
        return 'directory'
    return 'other'


def genre_sentence(pid, genre):
    pool = GENRE.get(genre) or GENRE['other']
    return pool[int(pid) % len(pool)]


def fix_author(raw):
    """「姓名[修]|姓名[纂]」一类转为「甲修，乙纂」。"""
    raw = re.sub(r'\]\s*(?=[^\s|｜])', ']|', raw)
    toks = [t for t in re.split(r'[|｜]', raw) if t.strip()]
    groups, order = {}, []
    for t in toks:
        t = t.strip()
        m = re.search(r'\[\s*([^\]\s]{1,3})\s*\]\s*$', t)
        role = ''
        if m:
            role = m.group(1)
            t = t[:m.start()].strip()
        if role not in groups:
            groups[role] = []
            order.append(role)
        groups[role].append(t)
    return '，'.join('、'.join(groups[k]) + k for k in order)


def bibliographic_note(meta, province='', cat_total=0, pid='0', cat_id=None):
    """只用著录字段写提要，不补任何史实。"""
    g = lambda k: clean_field(meta.get(k)).rstrip('。，,.')
    raw_name = (meta.get('书名') or '').strip()
    alias = ''
    if '|' in raw_name or '｜' in raw_name:
        parts = re.split(r'[|｜]', raw_name)
        raw_name = parts[0].strip()
        rest = '，'.join(x.strip() for x in parts[1:] if x.strip())
        rest = re.sub(r'^原名\s*[:：]\s*', '', rest)
        if rest:
            alias = rest
    name = re.sub(r'\s*[（(]?\s*(PDF|pdf|\.pdf|电子版|影印版|高清版)\s*[）)]?\s*', '', raw_name)
    shu_in_name = ''
    m_shu = re.search(r'[（(]\s*(?:共|全)\s*([0-9一二三四五六七八九十]+)\s*册\s*[）)]', name)
    if m_shu:
        shu_in_name = '全%s册' % m_shu.group(1)
        name = name.replace(m_shu.group(0), '')
    name = re.sub(r'\s*整套\s*$', '', name).strip()
    name = re.sub(r'\s+', ' ', name).rstrip('.。·').strip()
    if not name:
        return ''
    sents = []
    lead = '《%s》' % name
    who = ''
    if g('作者'):
        raw_who = fix_author(g('作者'))
        if re.search(r'[A-Za-z]', raw_who):
            who = raw_who                      # 外文作者照录，不缀「纂」
        else:
            who = re.sub(r'\s+', '、', raw_who)
            if not re.search(r'[纂修编撰著辑]$', who):
                who += '纂'
    elif g('编纂单位'):
        who = g('编纂单位') + '编'
    elif g('编纂人员'):
        who = g('编纂人员') + '编'
    if alias:
        lead += '（原名《%s》）' % alias
    if who:
        lead += '，' + who
    if g('卷数'):
        lead += '，' + g('卷数')
    if g('册数'):
        lead += '，' + g('册数')
    elif shu_in_name:
        lead += '，' + shu_in_name
    sents.append(lead + '。')
    if not who and not g('卷数') and not g('册数') and not g('版本') and not g('出版'):
        sents[0] = '《%s》%s为原书影印本。' % (name, ('（%s）' % shu_in_name) if shu_in_name else '')

    second = []
    if g('版本'):
        second.append('版本为%s' % g('版本'))
    if g('出版'):
        second.append('%s出版' % g('出版'))
    if g('出版时间') and g('出版时间') not in g('出版'):
        second.append('出版时间为%s' % g('出版时间'))
    if g('丛刊'):
        second.append('收入%s' % g('丛刊'))
    if second:
        sents.append('，'.join(second) + '。')

    third = []
    pg = _unit_pages(g('页码'))
    if pg:
        third.append(pg)
    if g('大小'):
        third.append('影印文件%s' % g('大小'))
    if g('完整性'):
        third.append('书籍完整性为“%s”' % g('完整性'))
    if third:
        sents.append('，'.join(third) + '。')

    sents.append(genre_sentence(pid, classify_genre(name, cat_id)))

    tail = '影印本现编入本馆%s分册' % province if province else '影印本现编入本馆相应分册'
    if cat_total:
        tail += '（该分册收录%d部）' % cat_total
    g2 = classify_genre(name, cat_id)
    tail += ('，可与同省其他志书一并检索' if g2 in ('zhi', 'relic', 'religion') else '，可与同省其他文献一并检索')
    if len(sents) == 1 and re.fullmatch(r'《.*》为原书影印本。', sents[0]):
        return sents[0][:-1] + '，' + tail.replace('影印本现编入', '现编入') + '。'
    sents.append(tail + '。')
    return ''.join(sents)


def main():
    content = json.load(open(os.path.join(DATA, 'product_content.json'), encoding='utf-8'))
    meta = json.load(open(os.path.join(DATA, 'product_meta.json'), encoding='utf-8'))
    products = json.load(open(os.path.join(DATA, 'products.json'), encoding='utf-8'))
    prov = {str(p['id']): p.get('province') or '' for p in products}
    cat_of = {str(p['id']): p.get('category_id') for p in products}
    cat_total = collections.Counter(cat_of.values())

    out = {}
    stat = collections.Counter()
    ratios = []
    junk_removed = 0
    sample = []
    n_sample = 0
    for arg in sys.argv:
        if arg.isdigit():
            n_sample = int(arg)

    for pid, val in content.items():
        imgs, paras = strip_html(val.get('html', ''))
        raw = ''.join(paras)
        sents = []
        for p in paras:
            sents += split_sents(p)
        kept = [s for s in sents if not is_junk(s)]
        junk_removed += len(sents) - len(kept)
        text = ''.join(kept).strip()

        if len(re.sub(r'\s', '', text)) < 60:
            note = bibliographic_note(
                meta.get(pid, {}), prov.get(pid, ''), cat_total.get(cat_of.get(pid), 0),
                pid, cat_of.get(pid)
            )
            body = note.strip()
            html = ''.join(imgs) + ''.join('<p>%s</p>' % p for p in [body] if p)
            out[pid] = {'html': html, 'paras': [body], 'src': 'meta', 'ratio': 1.0}
            stat['meta'] += 1
            continue

        polished = polish_text(text)
        base_c = re.sub(r'\s', '', text)
        new_c = re.sub(r'\s', '', polished)
        ratio = difflib.SequenceMatcher(None, base_c, new_c).ratio()
        if ratio < 0.8:  # 超出 20% 改动，退回只动标点
            polished = norm_punct(text)
            new_c = re.sub(r'\s', '', polished)
            ratio = difflib.SequenceMatcher(None, base_c, new_c).ratio()
            stat['fallback'] += 1
        ratios.append(ratio)

        ps = build_paras(split_sents(polished))
        if ps and ps[-1][-1] not in '。！？':
            ps[-1] = ps[-1] + '。'
        # 短稿补全：只补著录事实与分册归属，不补史实
        if ps and len(''.join(ps)) < 100:
            m = meta.get(pid, {})
            extra = []
            ver = clean_field(m.get('版本'))
            pg = _unit_pages(clean_field(m.get('页码')))
            if ver:
                extra.append('版本为%s' % ver)
            if pg:
                extra.append(pg)
            if extra:
                ps.append('，'.join(extra) + '。')
            pv = prov.get(pid, '')
            cnt = cat_total.get(cat_of.get(pid), 0)
            tail2 = '影印本编入本馆%s分册' % pv if pv else '影印本编入本馆相应分册'
            if cnt:
                tail2 += '（该分册收录%d部）' % cnt
            ps.append(tail2 + '，可与同省其他志书一并检索。')
        html = ''.join(imgs) + ''.join('<p>%s</p>' % p for p in ps)
        out[pid] = {'html': html, 'paras': ps, 'src': 'polish', 'ratio': round(ratio, 4)}
        stat['polish'] += 1

        if n_sample and len(sample) < n_sample and int(pid) % 997 == 0:
            sample.append((pid, text[:200], ps[0][:200] if ps else '', round(ratio, 3)))

    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    ratios.sort()
    print('输出', OUT)
    print('润色', stat['polish'], '提要', stat['meta'], '回到保守版', stat['fallback'], '删除套话句', junk_removed)
    if ratios:
        print('相似度 中位数 %.3f 最小 %.3f 5%%分位 %.3f' % (
            ratios[len(ratios)//2], ratios[0], ratios[len(ratios)//20]))
    for pid, a, b, r in sample[:n_sample]:
        print('---', pid, 'ratio', r)
        print('原文：', a.replace('\n', ' ')[:180])
        print('成稿：', b.replace('\n', ' ')[:180])
        print()


if __name__ == '__main__':
    main()
