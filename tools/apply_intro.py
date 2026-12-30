# -*- coding: utf-8 -*-
"""把 tools/intro_v2/*.json 里人工撰写的介绍并入 product_content.json。

每个 batch 文件是 {id: 正文文本}。并入时替换原文字部分，保留原有 <figure> 书影块，
保证「文在前、图在后」。已并入过的 id 记录在 tools/intro_v2/.applied.json，可重复执行。
"""
import json, re, glob, os

B = 'source/_data/xianzhi/'
D = 'tools/intro_v2/'
FIG = re.compile(r'<figure.*?</figure>', re.S)
TAG = re.compile(r'<[^>]+>')


def plain(h):
    return re.sub(r'\s+', ' ', TAG.sub(' ', h or '')).strip()


def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    applied = {'ids': []}
    ap = D + '.applied.json'
    if os.path.exists(ap):
        applied = json.load(open(ap, encoding='utf-8'))
    done = set(applied.get('ids') or [])
    n = 0
    for f in sorted(glob.glob(D + 'batch_*.json')):
        data = json.load(open(f, encoding='utf-8'))
        for k, text in data.items():
            k = str(k)
            if k in done or k not in C:
                continue
            figs = ''.join(FIG.findall(C[k].get('html') or ''))
            text = text.strip()
            if not text.endswith('。') and not text.endswith('！'):
                text += '。'
            C[k]['html'] = text + figs
            done.add(k)
            n += 1
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump({'ids': sorted(done, key=lambda x: int(x))}, open(ap, 'w', encoding='utf-8'), ensure_ascii=False)
    print('本次并入 %d 条，累计 %d 条' % (n, len(done)))


if __name__ == '__main__':
    main()
