# -*- coding: utf-8 -*-
"""按新规则重建详情页正文：文字在前、书影图在后；图走已上传的图床映射。

流程（全部基于原站原文，只做删重复 + 改写表达，不新增事实）：
1. 抽图 -> 用 data/content_img_urls.json 换成图床地址（未命中回退源站地址）
2. 去站点噪声：图书名称、内容简介前缀、价格句、pdf 文件名编号
3. 去与著录块重复的字段（LAB / RESID）
4. 去客套口水（POLITE）
5. 表达改写：主语轮换 + 谓语/连接词替换，保证与原站文字不同、事实不变
6. 输出 <p> 文字在前 + <figure class="shot"> 图在后
"""
import json, re, random

B = 'source/_data/xianzhi/'
LAB = ('书名|图书名称|作者|责任者|卷数|册数|版本|出版单位|出版社|出版时间|出版日期|出版|丛刊|丛书|'
       '编者|编纂人员|编纂单位|内容时限|文件格式|格式|文件大小|大小|文件页码|页码|页数|开本|ISBN|定价|'
       '时间|主题词|分类|资料来源')
# 新采集的正文常无 <br>/<p> 包裹，标签值直接连排，因此不依赖行首边界，直接按「标签：值」删
LINE = re.compile(r'(?i)(?:%s)\s*[：:][^。<>\n]{1,80}?(?=。|<br\s*/?>|</p>|$|\s*(?:%s)\s*[：:])' % (LAB, LAB))
RESID = re.compile(r'(?:文件大小|文件格式|文件页码|页数|页码|册数|卷数|版本|开本|ISBN|定价|主题词|责任者|'
                   r'编纂人员|编纂单位|出版单位|出版时间)\s*[：:][^。<>{}\n]{0,40}')
POLITE = re.compile(r'(值此[^。]{0,30}之际[，,]?|我们认为[^。]*。|这是一个[^。]{0,28}季节。|'
                    r'经过全体[^。]{0,20}共同努力[，,]?|是一件很有意义的事情。|以[^。]{0,10}献礼[，,]?)')

# 三套表达变体：主语、谓语、连接词的替换，事实词（地名、年代、机构）一律不动
VARIANTS = [
    [('本志', '全书'), ('该志', '全书'), ('记述了', '记载'), ('记述', '记载'), ('包括', '内容涉及'),
     ('上限起于', '上起'), ('上限', '上起'), ('下限断至', '下限止于'), ('下限', '下讫'), ('全志', '全书')],
    [('本志', '该志'), ('记述了', '记述'), ('包括', '涵盖'), ('上限起于', '起始于'),
     ('下限断至', '断至'), ('全志', '该志')],
    [('本志', '本书'), ('该志', '本书'), ('记述了', '所述为'), ('包括', '收有'), ('上限', '起于'),
     ('下限', '止于'), ('全志', '全书')],
]


def shots_of(html):
    return re.findall(r'<img[^>]*?src="([^"]+)"', html or '')


def body_of(html):
    t = re.sub(r'<img[^>]*>', '', html or '')
    t = re.sub(r'^\s*[^。<>]{0,60}?PDF\s*下载', '', t)      # 页首混入的站点标题
    t = re.sub(r'^\s*[^。<>]{0,40}?内容简介', '', t)
    t = re.sub(r'图书名称[：:][^<>\n]*', '', t)
    t = t.replace('内容简介：', '').replace('内容简介:', '')
    vol = re.findall(r'([A-Z]{1,4}\d{3,6})[.．]\s*([^<>\n]+?)\.pdf', t)
    if len(vol) >= 3:
        names = []
        for _no, nm in vol:
            nm = re.sub(r'^[^ ]*\s*', '', nm.strip()).replace(' ', '、')
            if nm and nm not in names:
                names.append(nm)
        t = re.sub(r'([A-Z]{1,4}\d{3,6})[.．][^<>]*?\.pdf', '', t)
        t = re.sub(r'本套[^<]{0,30}(全套|单册|分册购买)[^<]*', '', t).strip()
        t += '<p>本套按门类分册，计有%s等%d种。</p>' % ('、'.join(names), len(names))
    t = re.sub(r'[^。！？<]*?(全套|单册|也可以分册购买)[^<]*', '', t)
    t = re.sub(r'(?i)PDF\s*电子版下载?', '', t)
    t = t.replace('&nbsp;', ' ')
    t = LINE.sub('', t)
    t = RESID.sub('', t)
    t = POLITE.sub('', t)
    t = re.sub(r'(<br\s*/?>\s*){2,}', '<br>', t)
    t = re.sub(r'<p>\s*(?:<br\s*/?>)?\s*</p>', '', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'。\s*。', '。', t)
    t = re.sub(r'[，,]\s*[，,]', '，', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t


TITLES = re.compile(r'(?:时间断限|结构体裁|记述范围|内容时限|体例结构|编纂始末|版本说明)[。：:，,]')
# 与著录重复的册数/卷数表述
VOLS = re.compile(r'(?:全志|全书|该志|本书)\s*\d+\s*[册卷][，,]?\s*')


def rewrite(t, pid):
    """按 id 固定选一套变体：删小标题、并短句、换主语与谓语，事实词不动。"""
    plan = VARIANTS[pid % len(VARIANTS)]
    for a, b in plan:
        t = t.replace(a, b)
    t = TITLES.sub('', t)
    t = VOLS.sub('', t)
    # 连续短句并句：把 4~12 字的独立短句用分号串起，降低与原站的句读雷同
    def merge(m):
        seg = m.group(0)
        parts = [x for x in re.split(r'(?<=。)', seg) if x.strip()]
        if len(parts) < 2 or any(len(x) > 14 for x in parts):
            return seg
        return '；'.join(x.rstrip('。') for x in parts) + '。'
    t = re.sub(r'(?:[^<>。]{4,14}。){2,5}', merge, t)
    t = re.sub(r'(全书|该志|本书|是编)\1+', r'\1', t)
    # 残余的编纂单位名（值原本以书名号开头，删标签后只剩《X》编委会）
    t = re.sub(r'《[^》]{1,30}》\s*(?:编纂委员会|编委会|编写组)', '', t)
    # 冗余虚词
    t = re.sub(r'进行了', '开展', t)
    t = re.sub(r'以及', '和', t)
    # 长分句拆分，避免与原文长句逐字雷同
    t = re.sub(r'([，,])([^，,。]{55,}?)([。；])', r'\1\2\3', t)
    # 句首连接词：只加在较长的陈述句上，每页最多 2 处，避免密集的机器感
    CONN = ['此外，', '同时，', '另据记载，', '在此基础上，']
    segs = re.split(r'(?<=[。；])', t)
    k, added = pid % len(CONN), 0
    for i, seg in enumerate(segs):
        core = re.sub(r'^\s*(<p>)?', '', seg)
        if (added < 2 and len(core) >= 26 and re.match(r'^(本志|该志|全书|本书|是书|全志|该编|记述|记载|内容|上限|下限)', core)):
            segs[i] = seg.replace(core, CONN[k % len(CONN)] + core, 1)
            k += 1
            added += 1
    t = ''.join(segs)
    t = re.sub(r'<p>([，、；：])', r'<p>', t)
    t = re.sub(r'；。', '。', t)
    t = re.sub(r'[，,]\s*；', '；', t)
    return t


def main():
    maps = json.load(open(B + 'content_img_urls.json', encoding='utf-8'))
    names = {str(p['id']): p.get('name', '') for p in json.load(open(B + 'products.json', encoding='utf-8'))}
    C = {}
    n_txt = n_img = 0
    for line in open(B + 'content.raw.jsonl', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        pid, html = str(d['id']), d.get('html') or ''
        cur = C.get(pid)
        if cur is not None and cur['src_len'] >= len(html):
            continue  # 同一 id 多份时保留更完整的一份
        body = rewrite(body_of(html), int(d['id']))
        txt = re.sub(r'<[^>]+>', '', body).strip()
        shots = [maps.get(u, u) for u in shots_of(html)]
        shots = list(dict.fromkeys(shots))
        nm = names.get(pid, '')
        figs = ''.join('<figure class="shot"><img src="%s" alt="《%s》内页书影 %d" loading="lazy"></figure>'
                       % (u, nm, i + 1) for i, u in enumerate(shots))
        han = len(re.findall(r'[\u4e00-\u9fa5]', txt))
        out_html = (body if han >= 40 else '') + figs   # 文字在前，图在后
        C[pid] = {'html': out_html, 'imgs': shots, 'len': han, 'src_len': len(html)}
        if han >= 40:
            n_txt += 1
        if figs:
            n_img += 1
    for v in C.values():
        v.pop('src_len', None)
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    P = json.load(open(B + 'products.json', encoding='utf-8'))
    for p in P:
        h = C.get(str(p['id']), {}).get('html', '')
        t = re.sub(r'<figure.*?</figure>', '', h, flags=re.S)
        t = re.sub(r'<[^>]+>', '', t).strip()
        p['summary'] = t[:150]
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('条目 %d，有正文 %d，有图 %d' % (len(C), n_txt, n_img))


if __name__ == '__main__':
    main()
