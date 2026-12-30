# -*- coding: utf-8 -*-
"""三轮清理：正文首行书名重复行、著录「书名」尾部点号。"""
import json, re

B = 'source/_data/xianzhi/'
TAG = re.compile(r'<[^>]+>')
TAIL = re.compile(r'[.。·，、；：\s]+$')


def norm(s):
    return re.sub(r'[\s.。·，、；：]', '', s or '')


def main():
    P = json.load(open(B + 'products.json', encoding='utf-8'))
    names = {str(p['id']): p.get('name', '') for p in P}
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    dropped = trimmed = 0
    for k, v in C.items():
        h = v.get('html') or ''
        if not h:
            continue
        first, sep, rest = h.partition('<br>')
        text = TAG.sub('', first).strip()
        if not text:
            continue
        plain = TAIL.sub('', text)
        nm = norm(names.get(k, ''))
        if nm and plain and (norm(plain) == nm or nm.endswith(norm(plain)) or norm(plain).endswith(nm)):
            v['html'] = rest.lstrip('<br>')
            dropped += 1
            continue
        if plain != text:
            v['html'] = plain + sep + rest
            trimmed += 1
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)

    M = json.load(open(B + 'product_meta.json', encoding='utf-8'))
    meta = 0
    for k, d in M.items():
        for f, val in list(d.items()):
            if not isinstance(val, str):
                continue
            nv = re.sub(r'《([^》]{1,40}?)[.。．]\s*》', r'《\1》', val)
            if f in ('书名', '作者', '出版'):
                nv = TAIL.sub('', nv)
            if nv != val:
                d[f] = nv
                meta += 1
    json.dump(M, open(B + 'product_meta.json', 'w', encoding='utf-8'), ensure_ascii=False)

    pn = 0
    for p in P:
        nv = TAIL.sub('', p.get('name', ''))
        if nv != p.get('name'):
            p['name'] = nv
            pn += 1
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('删重复首行 %d，首行去尾点 %d，著录字段 %d，书名 %d' % (dropped, trimmed, meta, pn))


if __name__ == '__main__':
    main()
