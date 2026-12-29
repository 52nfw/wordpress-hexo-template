# -*- coding: utf-8 -*-
"""v5 抽取器：遵守"不与著录重复"规则。书名仅一次，不写编纂单位/出版者/年份/页数/大小/影印。"""
import json, re, sys, random
sys.path.insert(0, 'tools')
import intro_v4 as V4
B = 'source/_data/xianzhi/'
def L(n): return json.load(open(B + n, encoding='utf-8'))
P, M, C = L('products.json'), L('product_meta.json'), L('product_content.json')
PM = {str(p['id']): p for p in P}
def yr(k):
    m = M.get(k, {}); s = (m.get('出版时间') or '') + ' ' + (m.get('出版') or '') + ' ' + (m.get('内容时限') or '')
    ys = [int(x) for x in re.findall(r'(19[5-9]\d|20[0-2]\d)', s)]
    return max(ys) if ys else 0
NOISE = re.compile(r'(共\s*\d+\s*页|影印文件\s*[\d.]+\s*[Mm][Bb]|本站所收|版式一仍其旧|参照查阅|一并检索|可通过本站|点击|下载)')
BOIL2 = re.compile(r'(PDF|pdf|\.pdf|书签|书籍便利度|稽注版|翻印|校对版|序幕|值得借鉴|提供.{0,10}借鉴|科学决策|可读、可信|最系统|最完备|余甚|余每读|予观|仆以为)')
TIAO = re.compile(r'^[一二三四五六七八九十]+、')
FIRSTP = re.compile(r'^(余|予|仆|吾)')
BOIL = re.compile(r'(科学发展观|重要思想|三个代表|为指导|力求思想性|翔实|流畅的文笔|填补.{0,8}空白|深远的意义|提供了深入的信息|辩证唯物主义和历史唯物主义|物质文明和精神文明|事以类从|详今略古|为.{0,6}服务)')
LABEL = re.compile(r'(编者\s*[:：]|字数\s*[:：]|时间\s*[:：]|提要\s*[:：]|主编\s*[:：]|出版社\s*[:：]|定价\s*[:：]|开本\s*[:：])')
def name_of(k):
    n = re.split(r'[|｜]', PM[k]['name'])[0]
    n = re.sub(r'（原名[：:].*?）', '', n)
    return re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', n).strip().rstrip('.。·、')
def name_of(k):
    n = re.split(r'[|｜]', PM[k]['name'])[0]
    n = re.sub(r'（原名[：:].*?）', '', n)
    n = re.sub(r'\s+\d+\s*卷.*$', '', n)
    n = re.sub(r'\s+[零一二三四五六七八九十百]+\s*卷.*$', '', n)
    n = re.sub(r'（\s*\d+\s*卷\s*）$', '', n)
    n = re.sub(r'\s+\S{1,6}(修|纂|撰|辑|注)\s*$', '', n)
    n = re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', n)
    return n.strip().rstrip('.。·、，')

def kind_of(k):
    m = M.get(k, {})
    s = PM[k]['name'] + ' ' + (m.get('内容时限') or '') + ' ' + (m.get('出版') or '') + ' ' + (m.get('出版时间') or '')
    if re.search(r'(刻本|铅印|石印|稿本|抄本|民国|光绪|宣统|乾隆|嘉庆|道光|同治|咸丰|康熙|雍正|明万历|崇祯)', s):
        return 'old'
    ys = [int(x) for x in re.findall(r'(1[5-9]\d{2}|20[0-2]\d)', s)]
    if ys and max(ys) >= 1949: return 'mod'
    t = V4.plain((C.get(k, {}) or {}).get('html', ''))
    if re.search(r'(19[5-9]\d年|20[0-2]\d年)', t) and not re.search(r'(刻本|民国|光绪)', t):
        return 'mod'
    return 'old'

def clean(s):
    s = NOISE.sub('', s)
    s = re.sub(r'[,，]{2,}', '，', s)
    s = re.sub(r'。{2,}', '。', s)
    s = re.sub(r'\s+', '', s)
    return s.strip('，、；')
def lead_subj(s, name):
    """把首句的'本志/该志/全志'换成书名，形成一句有主语的开篇"""
    m = re.match(r'^(本志|该志|全书|全志|是志|此志)', s)
    if not m: return '《%s》%s' % (name, s.lstrip('，'))
    rest = s[m.end():]
    if rest.startswith('是') or rest.startswith('为') or rest.startswith('记述') or rest.startswith('记载'):
        return '《%s》%s' % (name, rest)
    return '《%s》，%s' % (name, rest)
def build(k, kind):
    t = V4.plain((C.get(k, {}) or {}).get('html', ''))
    ch = V4.pick(t, max_per_slot=2, budget=(3, 6))
    seen, d = set(), {}
    for slot, s, a, b in ch:
        if BOIL.search(s) or LABEL.search(s) or BOIL2.search(s) or TIAO.match(s) or FIRSTP.match(s): continue
        key = re.sub(r'[^\u4e00-\u9fa5]', '', s)
        if key in seen: continue
        seen.add(key); d.setdefault(slot, []).append(s)
    if kind == 'old':
        pri = ['yuanliu', 'quyu', 'duanxian', 'pianmu', 'tili', 'fanwei']
    else:
        pri = ['duanxian', 'pianmu', 'fanwei', 'tili', 'yuanliu']
    seq, used = [], set()
    for sl in pri:
        for s in d.get(sl, [])[:2]:
            ws = re.sub(r'[^\u4e00-\u9fa5]', '', s)
            if any(ws[:10] == re.sub(r'[^\u4e00-\u9fa5]', '', x)[:10] for x in seq): continue
            seq.append(s)
    if not seq: return None
    seq[0] = re.sub(r'^的', '', seq[0])
    if re.match(r'^(一卷|二卷|三卷|四卷|五卷|六卷|七卷|八卷|九卷|十卷|十一卷|十二卷|卷一|卷二)', seq[0]):
        juan = (M.get(k, {}).get('卷数') or '').strip()
        seq[0] = ('全书%s，卷目为：' % (juan + '卷' if juan and '卷' not in juan else juan)) + seq[0] if juan else ('全书卷目为：' + seq[0])
    name = name_of(k)
    paras, cur = [], []
    total = 0
    for i, s in enumerate(seq):
        if total + len(s) > (330 if kind == 'old' else 260) and cur:
            paras.append(''.join(cur)); cur = []; total = 0
        cur.append(s); total += len(s)
        if len(cur) >= 2 and len(paras) < 2: paras.append(''.join(cur)); cur = []; total = 0
    if cur: paras.append(''.join(cur))
    body = []
    for i, x in enumerate(paras):
        x = clean(x)
        if not x: continue
        body.append(lead_subj(x, name) if i == 0 else x)
    if not body: return None
    return body
def run(n_old, n_mod, seed):
    ks = list(PM)
    old = [k for k in ks if kind_of(k) == 'old']
    mod = [k for k in ks if kind_of(k) == 'mod']
    print('# 池: 古 %d / 今 %d' % (len(old), len(mod)), file=sys.stderr)
    random.seed(seed)
    out = []
    for kind, pool, n in (('old', old, n_old), ('mod', mod, n_mod)):
        got, tries = [], 0
        while len(got) < n and tries < 4000:
            tries += 1
            k = random.choice(pool)
            if k in [g[0] for g in got]: continue
            b = build(k, kind)
            if not b: continue
            ln = sum(len(x) for x in b)
            if ln < 68: continue
            got.append((k, b))
        out += [(kind,) + g for g in got]
    for kind, k, b in out:
        print('### [%s] %s ｜ %s ｜ %d字' % ('古' if kind == 'old' else '今', k, PM[k]['name'], sum(len(x) for x in b)))
        for x in b: print(x)
        print()
if __name__ == '__main__':
    run(10, 10, int(sys.argv[1]) if len(sys.argv) > 1 else 21)
