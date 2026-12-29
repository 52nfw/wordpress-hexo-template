# -*- coding: utf-8 -*-
"""以原书正文为基底重建介绍：只删电商噪声，不删正文。"""
import json, re, sys
B = 'source/_data/xianzhi/'
P = {str(p['id']): p for p in json.load(open(B + 'products.json', encoding='utf-8'))}
M = json.load(open(B + 'product_meta.json', encoding='utf-8'))
C = json.load(open(B + 'product_content.json', encoding='utf-8'))

NOISE = [
    r'本套[^。]{0,30}共有以下分册[^。]{0,40}',
    r'(全套|单册|整套)\s*\d+\s*元', r'可[以]?(全套|分册)?购买', r'也可以分册购买', r'可单册购买',
    r'[A-Z]{1,4}\d{3,6}[\.．]', r'\.pdf', r'PDF下载', r'PDF电子版', r'电子版', r'打包下载', r'网盘',
    r'客服微信[^。]{0,20}', r'QQ[:：]?\s*\d+', r'微信[:：]?\s*[A-Za-z0-9_\-]+',
    r'共\s*\d+\s*页', r'影印文件\s*[\d.]+\s*[Mm][Bb]', r'本站所收[^。]{0,20}', r'所收[为系]原书影印[^。]{0,20}',
    r'非重排新本', r'内容与体例一依原书[，,]?', r'未作改写', r'版式一仍其旧', r'未加校改',
    r'可与本馆[^。]{0,30}', r'同类文献[^。]{0,20}', r'参照查阅', r'一并检索',
]
RX = re.compile('|'.join(NOISE))
LAB = re.compile(r'(字数|记述|编纂|主编|时间|提要|简介|版本|格式|内容时限)\s*[:：]')

def nm(k):
    n = re.split(r'[|｜]', P[k]['name'])[0]
    n = re.sub(r'（原名[:：].*?）', '', n)
    n = re.sub(r'\s+\d+\s*卷.*$', '', n)
    n = re.sub(r'\s+[零一二三四五六七八九十百]+\s*卷.*$', '', n)
    n = re.sub(r'（\s*\d+\s*卷\s*）$', '', n)
    n = re.sub(r'\s+\S{1,8}(修|纂|撰|辑)\s*.*$', '', n)
    n = re.sub(r'\s*\d{4}年.*$', '', n)
    n = re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', n)
    return n.strip().rstrip('.。·、，')

def plain(h):
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', h or '', flags=re.S)
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'[ \t\r\n]+', '', t)

def vols(t):
    out = []
    for m in re.finditer(r'([A-Z]{1,4}\d{3,6})[\.．]\s*([^。]+?)\.pdf', t):
        parts = [x for x in m.group(2).split() if x]
        if len(parts) > 1 and re.search(r'(地区志|市志|州志|县志|区志)$', parts[0]):
            parts = parts[1:]
        n = '、'.join(parts).strip()
        if n: out.append(n)
    return out

def meta_line(k):
    m = M.get(k, {})
    name = nm(k)
    who = (m.get('编纂单位') or m.get('编纂人员') or '').strip()
    pub = (m.get('出版') or m.get('出版时间') or '').strip()
    lim = (m.get('内容时限') or '').strip()
    seg = ['《%s》' % name]
    if who: seg.append(who)
    if pub: seg.append(re.sub(r'[·・]', '', pub))
    if lim: seg.append('记事时限%s' % lim)
    s = '，'.join(seg)
    return re.sub(r'[，]{2,}', '，', s).strip('，') + '。'

def build(k):
    raw = (C.get(k, {}) or {}).get('html', '') or ''
    t = plain(raw)
    vs = vols(raw)
    name = nm(k)
    if len(vs) >= 3:
        seen, uniq = set(), []
        for v in vs:
            if v in seen: continue
            seen.add(v); uniq.append(v)
        return '%s按门类分册，计有%s等%d种。' % (name, '、'.join(uniq), len(uniq)), 'vol'
    t = RX.sub('', t)
    t = LAB.sub('', t)
    t = re.sub(r'[，、；]{2,}', '，', t)
    t = re.sub(r'。{2,}', '。', t).strip('，。；')
    if len(t) < 30:
        return meta_line(k), 'meta'
    if not t.startswith('《'):
        t = '《%s》%s' % (name, t)
    if len(t) > 420:
        cut = t[:420]
        p = max(cut.rfind('。'), cut.rfind('；'))
        if p > 150: cut = cut[:p + 1]
        t = cut
    if not t.endswith('。'): t += '。'
    return t, 'raw'

if __name__ == '__main__':
    ids = sys.argv[1:] or ['10735','11009','5488','8416','6696','10280','11106','6380','10129','10201']
    for k in ids:
        txt, src = build(k)
        print('--- %s [%s] %s' % (k, src, P[k]['name']))
        print(txt[:400])
        print('len', len(txt), '\n')
