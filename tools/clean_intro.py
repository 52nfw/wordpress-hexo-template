# -*- coding: utf-8 -*-
"""介绍清洗：删影印/页数/文件大小/著录复述句，保证首句以书名起并带实质谓语。
幂等：以 .state/clean_done.json 记账，中断可续。
"""
import json, re, os, sys, collections
B = 'source/_data/xianzhi/'
ST = 'tools/.state/clean_done.json'

DROP = re.compile(r'(影印文件\s*[\d.]+\s*[Mm][Bb]|共\s*\d+\s*页|\d+\s*页，|本站所收|所收为原书影印|版式一仍其旧|未加校改|非重排|参照查阅|一并检索|可与本馆|同类文献|此处所收)')
LEADONLY = re.compile(r'^[^。]{0,40}(编纂委员会|编委会|办公室|编纂人员)(编|纂|编修)?。?$')

def clean_one(html, name):
    if not html: return html, 0
    ps = re.findall(r'<p>(.*?)</p>', html, re.S)
    if not ps:
        ps = [html]
    sents = []
    for p in ps:
        t = re.sub(r'<[^>]+>', '', p)
        for s in re.split(r'(?<=[。；])', t):
            s = s.strip()
            if not s: continue
            if DROP.search(s): continue
            if LEADONLY.match(s): continue
            sents.append(s)
    if not sents: return html, 0
    body = sents[0]
    if not body.startswith('《'):
        body = '《%s》%s' % (name, body.lstrip('，'))
    for s in sents[1:]:
        body += s if body.endswith(('。', '；')) else '。' + s
    body = re.sub(r'[，]{2,}', '，', body)
    body = re.sub(r'。{2,}', '。', body)
    return '<p>%s</p>' % body, 1

def name_of(p):
    n = re.split(r'[|｜]', p.get('name', ''))[0]
    n = re.sub(r'（原名[：:].*?）', '', n)
    n = re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', n)
    return n.strip().rstrip('.。·、，')

def main(limit=3000):
    I = json.load(open(B + 'product_intro.json', encoding='utf-8'))
    P = {str(p['id']): p for p in json.load(open(B + 'products.json', encoding='utf-8'))}
    done = json.load(open(ST, encoding='utf-8')) if os.path.exists(ST) else {}
    n = 0
    for pid in I:
        if pid in done: continue
        if n >= limit: break
        I[pid]['html'], ch = clean_one(I[pid].get('html', ''), name_of(P.get(pid, {})))
        done[pid] = ch
        n += 1
    json.dump(I, open(B + 'product_intro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(done, open(ST, 'w', encoding='utf-8'), ensure_ascii=False)
    print('进度 %d / %d' % (len(done), len(I)))

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3000)
