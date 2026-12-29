# -*- coding: utf-8 -*-
"""清掉正文里残留的源站水印。

原站采集时把「www.xianzhidaquan.com」插进了正文（有的包在 <span> 里，有的裸在句中间），
不是图片链接，但会暴露来源、污染正文。这里按文本删除，保留「中国县志大全」这层事实主体。
"""
import json, re

B = 'source/_data/xianzhi/'
PATS = [
    re.compile(r'<span[^>]*>\s*(?:https?://)?(?:www\.)?xianzhidaquan\.com\s*</span>', re.I),
    re.compile(r'[（(]\s*(?:https?://)?(?:www\.)?xianzhidaquan\.com\s*[）)]', re.I),
    re.compile(r'(?:https?://)?(?:www\.)?xianzhidaquan\.com', re.I),
]


def strip(s):
    if not isinstance(s, str):
        return s, False
    o = s
    for p in PATS:
        s = p.sub('', s)
    if s != o:
        s = re.sub(r'[ \t]{2,}', ' ', s)
        s = re.sub(r'[，,]\s*[，,]', '，', s)
        s = re.sub(r'（\s*）|\(\s*\)', '', s)
        return s, True
    return s, False


def main():
    n = 0
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    for k, v in C.items():
        v['html'], ch = strip(v.get('html', ''))
        n += ch
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    pn = 0
    P = json.load(open(B + 'products.json', encoding='utf-8'))
    for p in P:
        p['summary'], ch = strip(p.get('summary', ''))
        pn += ch
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    an = 0
    A = json.load(open(B + 'articles.json', encoding='utf-8'))
    for a in A:
        for k in ('content', 'html', 'body', 'text', 'summary', 'description', 'desc', 'excerpt', 'intro', 'keywords', 'title'):
            if k in a:
                a[k], ch = strip(a[k])
                an += ch
    json.dump(A, open(B + 'articles.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('正文去水印 %d 条，摘要 %d 条，文章 %d 条' % (n, pn, an))


if __name__ == '__main__':
    main()
