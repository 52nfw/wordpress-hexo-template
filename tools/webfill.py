# -*- coding: utf-8 -*-
"""按公开资料补全书目介绍：Bing 检索 → 摘要抽取 → 版本闸门 → 事实成句。"""
import json, re, sys, time, urllib.parse, urllib.request, os, random, hashlib

BASE = 'source/_data/xianzhi/'
def load(n): return json.load(open(BASE + n, encoding='utf-8'))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36',
      'Accept-Language': 'zh-CN,zh;q=0.9'}
CACHE = '/tmp/webfill'
os.makedirs(CACHE, exist_ok=True)

def bing(q):
    fn = os.path.join(CACHE, hashlib.md5(q.encode()).hexdigest() + '.txt')
    if os.path.exists(fn):
        return open(fn, encoding='utf-8').read()
    url = 'https://cn.bing.com/search?q=' + urllib.parse.quote(q)
    for i in range(2):
        try:
            h = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode('utf-8', 'ignore')
            open(fn, 'w', encoding='utf-8').write(h)
            return h
        except Exception:
            time.sleep(2 + i * 3)
    return ''

def parse(h):
    out = []
    for it in re.findall(r'<li class="b_algo".*?</li>', h, re.S)[:8]:
        p = re.sub(r'<[^>]+>', ' ', it)
        p = re.sub(r'&nbsp;|&#\d+;', ' ', p)
        out.append(re.sub(r'\s+', ' ', p).strip())
    return out

NUM = r'[0-9一二三四五六七八九十百千两]+'
def extract(txts, meta):
    facts = {}
    joined = ' '.join(txts)
    # 断限
    m = re.search(r'(上限[^。；]{0,40})', joined)
    if m: facts['shang'] = m.group(1)
    m = re.search(r'(下限[^。；]{0,40})', joined)
    if m: facts['xia'] = m.group(1)
    m = re.search(r'(\d{4})\s*[—\-~至]\s*(\d{4})\s*年?', joined)
    if m: facts['range'] = m.groups()
    m = re.search(r'(' + NUM + r'\s*篇[、，]?\s*' + NUM + r'\s*章)', joined)
    if m: facts['pianzhang'] = re.sub(r'\s', '', m.group(1))
    m = re.search(r'(' + NUM + r'\s*章[、，]?\s*' + NUM + r'\s*节)', joined)
    if m: facts['zhangjie'] = re.sub(r'\s', '', m.group(1))
    m = re.search(r'(\d+(?:\.\d+)?)\s*万字', joined)
    if m: facts['zi'] = m.group(1) + '万字'
    m = re.search(r'历时\s*(' + NUM + r')\s*年', joined)
    if m: facts['lishi'] = '历时' + m.group(1) + '年'
    return facts

def gate(txts, meta):
    """版本闸门：出版社、出版年、页数三项至少一项吻合，且书名出现在同一段。"""
    pub = (meta.get('出版') or '').strip()
    pubname = re.split(r'[\s·]', pub)[0] if pub else ''
    year = re.search(r'(19|20)\d{2}', pub or '') or re.search(r'(19|20)\d{2}', meta.get('出版时间') or '')
    year = year.group(0) if year else ''
    pg = re.sub(r'\D', '', meta.get('页码') or '')
    name = re.sub(r'[《》\s]', '', re.split(r'[|｜]', meta.get('书名') or '')[0])
    hit, ev = 0, []
    for t in txts:
        if name and name not in t.replace(' ', ''):
            continue
        if pubname and pubname in t:
            hit += 1; ev.append('出版:' + pubname)
        if year and year in t:
            hit += 1; ev.append('年份:' + year)
        if pg and pg in t:
            hit += 1; ev.append('页数:' + pg)
    return hit, list(dict.fromkeys(ev))

def build(p, meta, facts):
    name = re.split(r'[|｜]', meta.get('书名') or p['name'])[0].strip()
    who = (meta.get('作者') or meta.get('编纂单位') or '').strip()
    pub = (meta.get('出版') or '').strip()
    seg = ['《%s》' % name]
    if who:
        seg.append(who + ('编' if not re.search(r'[纂修编撰著辑]$', who) else ''))
    if pub:
        seg.append(pub + '出版')
    s = '，'.join(seg) + '。'
    body = []
    if facts.get('range'):
        body.append('%s年至%s年' % facts['range'])
    if facts.get('shang') or facts.get('xia'):
        body.append((facts.get('shang', '') + '；' + facts.get('xia', '')).strip('；'))
    if facts.get('lishi'):
        body.append(facts['lishi'] + '编纂而成')
    if facts.get('pianzhang'):
        body.append('全志设' + facts['pianzhang'])
    if facts.get('zhangjie'):
        body.append(facts['zhangjie'])
    if facts.get('zi'):
        body.append('约' + facts['zi'])
    if body:
        s += '本志' + '，'.join(body) + '。'
    return s

def main(n):
    P = load('products.json'); M = load('product_meta.json'); I = load('product_intro.json')
    C = [p for p in P if I.get(str(p['id']), {}).get('src') == 'C' and '志' in p['name']]
    C.sort(key=lambda p: len(p['name']))
    out, stat = {}, {'hit': 0, 'gate': 0, 'built': 0}
    for p in C[:n]:
        pid = str(p['id']); meta = M.get(pid, {})
        name = re.split(r'[|｜]', meta.get('书名') or p['name'])[0].strip()
        q = '%s %s 志 上限 下限 篇 章' % (name, re.sub(r'\s.*', '', meta.get('出版') or ''))
        txts = parse(bing(q))
        time.sleep(random.uniform(1.0, 2.2))
        f = extract(txts, meta)
        hit, ev = gate(txts, meta)
        if f: stat['hit'] += 1
        if hit >= 1: stat['gate'] += 1
        if f and hit >= 1:
            out[pid] = dict(text=build(p, meta, f), facts=f, ev=ev, q=q)
            stat['built'] += 1
    json.dump(out, open('/tmp/webfill_out.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(stat)
    for k, v in list(out.items())[:6]:
        print('---', k, v['ev']); print(v['text'][:260])

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
