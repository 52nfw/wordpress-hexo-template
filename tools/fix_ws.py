# -*- coding: utf-8 -*-
"""清理正文里删除分册行后残留的连续 <br> 与多余空白。"""
import json, re
B = 'source/_data/xianzhi/'
C = json.load(open(B + 'product_content.json', encoding='utf-8'))
n = 0
for k, v in C.items():
    o = v.get('html', '') or ''
    h = o
    h = re.sub(r'(?:<br\s*/?>\s*){2,}', '<br>', h, flags=re.I)
    h = re.sub(r'^\s*(?:<br\s*/?>\s*)+', '', h, flags=re.I)
    h = re.sub(r'(?:\s*<br\s*/?>)+\s*$', '', h, flags=re.I)
    h = re.sub(r'<p>\s*(?:<br\s*/?>)?\s*</p>', '', h, flags=re.I)
    h = re.sub(r'[ \t]{2,}', ' ', h)
    h = re.sub(r'\n\s*\n+', '\n', h)
    h = h.strip()
    if h != o:
        v['html'] = h
        v['len'] = len(re.sub(r'<[^>]+>', '', h))
        n += 1
json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('清理空白', n, '条')
bad = [k for k, v in C.items() if re.search(r'(?:<br\s*/?>\s*){3,}', v.get('html', ''), re.I)]
print('仍有连续br的条目', len(bad))
