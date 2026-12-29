# -*- coding: utf-8 -*-
"""槽位语法 + 版式变体原型：同一素材按素材结构自动选版式，逐页呈现不同。仅演示，不写数据。"""
import json, re, sys, random, hashlib
sys.path.insert(0, 'tools')
import intro_v4 as V4

BASE = 'source/_data/xianzhi/'
def load(n): return json.load(open(BASE + n, encoding='utf-8'))

def lead_of(meta, p, style):
    name = re.split(r'[|｜]', (meta.get('书名') or p['name']))[0]
    name = re.sub(r'（原名[：:].*?）', '', name)
    name = re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', name).strip().rstrip('.。·')
    alias = ''
    m = re.split(r'[|｜]', meta.get('书名') or '')
    if len(m) > 1:
        r = re.sub(r'^原名\s*[:：]\s*', '', m[1].strip())
        if r: alias = r
    who = (meta.get('作者') or meta.get('编纂单位') or meta.get('编纂人员') or '').strip()
    who = re.sub(r'[\s,，]+', '，', who).strip('，')
    who = re.sub(r'\[\s*(纂修|修|纂|辑|撰|注|编)\s*\]', r'\1', who)
    pub = (meta.get('出版') or '').strip()
    juan = (meta.get('卷数') or '').strip()
    shu = (meta.get('册数') or '').strip()
    zi = (meta.get('字数') or '').strip()
    nm = '《%s》' % name + ('（原名《%s》）' % alias if alias else '')
    if style == 0:
        s = nm + ('，' + who if who else '') + ('，' + pub + '出版' if pub else '')
    elif style == 1:
        s = nm + ('，' + who if who else '') + ('，' + pub if pub else '')
    else:
        s = nm + ('，' + juan if juan else '') + ('，' + shu if shu else '') + ('，' + pub if pub else '')
    s = re.sub(r'^，', '', s)
    return s

DROP_GEN = r'(一般而言|众所周知|自古以来|实践证明|方志的编纂是|所谓|我们认为|不难看出|由此可见|总而言之)'
DROP_CONN = r'^(然|但|故|盖|此则|则该|至于|因之|是以|而是|又|另|[”"”‘’])'

def slots(p, meta):
    t = V4.plain(load('product_content.json').get(str(p['id']), {}).get('html'))
    ch = V4.pick(t)
    d = {}
    _seen = set()
    for k, s, a, b in ch:
        if re.search(DROP_GEN, s) or re.match(DROP_CONN, s) or re.search(r'(代表之一|颇具|不可忽视|尤具)', s):
            continue
        key = re.sub(r'[^\u4e00-\u9fa5]', '', s)
        if key in _seen:
            continue
        _seen.add(key)
        if re.match(r'^[^。]{0,10}序', s) and len(s) > 24:
            continue
        d.setdefault(k, []).append(s)
    return d, t

def version_of(texts):
    """历次修志年表：句子里含 3 个以上年份且含修/志/纂。"""
    years = []
    for s in texts:
        if re.search(r'(修|纂|志)', s):
            years += re.findall(r'(1[5-9]\d{2}|20\d{2})', s)
    return len(set(years))

def catalog(texts):
    """编名/门类串：一句里顿号 ≥6 且含门类词。"""
    for s in texts:
        if s.count('、') >= 7 and re.search(r'(卷|篇|编|门)', s) and re.search(r'(分|设|列|依次为)', s):
            return s
    for s in texts:
        if s.count('、') >= 6:
            return s
    return ''

def build(p, meta):
    d, t = slots(p, meta)
    for k in d:
        seen, out = set(), []
        for s in d[k]:
            if s in seen: continue
            seen.add(s); out.append(s)
        d[k] = out
    alls = [x for v in d.values() for x in v]
    h = int(hashlib.md5(str(p['id']).encode()).hexdigest()[:8], 16)
    lstyle = h % 3
    lead = lead_of(meta, p, lstyle)
    cat = catalog(alls)
    ny = version_of(alls)
    has = lambda k: bool(d.get(k))
    if ny >= 3 and has('yuanliu'):
        ver = 'V5'
    elif cat and (has('tili') or has('pianmu')):
        ver = 'V4'
    elif has('yuanliu') and has('duanxian') and (has('tili') or has('pianmu')):
        ver = 'V3'
    elif (has('duanxian') and has('tili')) or (has('yuanliu') and has('quyu')):
        ver = 'V2'
    else:
        ver = 'V1'
    P = []
    if ver == 'V1':
        one = (d.get('duanxian') or d.get('tili') or d.get('pianmu') or d.get('yuanliu') or [''])[0]
        P = [lead + '。', one]
    elif ver == 'V2':
        P = [lead + '。', ''.join((d.get('duanxian') or [])[:1] + (d.get('tili') or [])[:1] + (d.get('yuanliu') or [])[:1] + (d.get('quyu') or [])[:1])]
    elif ver == 'V3':
        P = [lead + '。', ''.join(d.get('yuanliu', [])[:2] + d.get('quyu', [])[:1]),
             ''.join(d.get('duanxian', [])[:1] + d.get('tili', [])[:1] + d.get('pianmu', [])[:1])]
    elif ver == 'V4':
        body = ''.join(d.get('tili', [])[:1] + d.get('duanxian', [])[:1])
        P = [lead + '。', body, re.sub(r'[。；]', '；', cat).rstrip('；') + '。']
    else:
        src = ''.join(d.get('yuanliu', [])[:3])
        P = [lead + '。', re.sub(r'^本志', '', src), ''.join(d.get('duanxian', [])[:1] + d.get('tili', [])[:1])]
    P = [re.sub(r'。+', '。', x).strip() for x in P if x.strip()]
    return ver, P

def main(n, seed):
    P = load('products.json'); M = load('product_meta.json'); I = load('product_intro.json')
    cand = [p for p in P if I.get(str(p['id']), {}).get('src') == 'A'
            or (I.get(str(p['id']), {}).get('src') == 'B' and len(I[str(p['id'])].get('spans') or []) >= 3)]
    random.seed(seed)
    pick = random.sample(cand, n)
    for p in pick:
        ver, paras = build(p, M.get(str(p['id']), {}))
        print('### %s ｜ %s ｜ %s' % (p['id'], ver, p['name']))
        for x in paras: print(x)
        print()

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10, int(sys.argv[2]) if len(sys.argv) > 2 else 1)
