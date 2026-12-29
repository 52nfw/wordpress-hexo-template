# -*- coding: utf-8 -*-
"""二轮去著录：删纯修纂人片段、出版者片段，只在同类多版时保留年份。幂等可续。"""
import json, re, os, sys
B = 'source/_data/xianzhi/'
ST = 'tools/.state/clean2.json'
AUTH = re.compile(r'[，、]?\s*[^，。；]{1,14}?(修|纂|撰|辑|编修|纂修|总纂)(?=[，。；]|$)')
PUB = re.compile(r'[，、]?\s*[^，。；]{0,12}?(出版社|书局|书社|出版公司|出版集团)[^，。；]{0,8}?(出版|印行)?(?=[，。；]|$)')
VER = re.compile(r'(内部印行|内部发行)(出版)?[，。；]?')

def fix(html):
    ps = re.findall(r'<p>(.*?)</p>', html, re.S)
    if not ps: return html, 0
    t = re.sub(r'<[^>]+>', '', ps[0])
    before = t
    head = re.match(r'^《[^》]{1,60}》[，,]?', t)
    if head:
        pre, rest = head.group(0), t[head.end():]
        if len(re.sub(r'[^\u4e00-\u9fa5]', '', rest)) < 12:
            return html, 1
        rest = AUTH.sub('', rest)
        rest = PUB.sub('', rest)
        rest = VER.sub('', rest)
        rest = re.sub(r'^[，。；、]+', '', rest)
        rest = re.sub(r'[，]{2,}', '，', rest)
        t = pre + rest
    t = re.sub(r'[，]{2,}', '，', t)
    t = re.sub(r'。{2,}', '。', t).strip()
    if t != before:
        return '<p>%s</p>' % t, 1
    return html, 0

def main(limit=4000):
    I = json.load(open(B + 'product_intro.json', encoding='utf-8'))
    done = json.load(open(ST, encoding='utf-8')) if os.path.exists(ST) else {}
    n = 0
    for pid in I:
        if pid in done: continue
        if n >= limit: break
        I[pid]['html'], ch = fix(I[pid].get('html', ''))
        done[pid] = ch; n += 1
    json.dump(I, open(B + 'product_intro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(done, open(ST, 'w', encoding='utf-8'), ensure_ascii=False)
    print('进度 %d / %d' % (len(done), len(I)))

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4000)
