# -*- coding: utf-8 -*-
"""第二轮标点清理：处理跨 <br> 的孤立标点行、多余点号、标题内分隔符。"""
import json, re

B = 'source/_data/xianzhi/'
BR = re.compile(r'<br\s*/?>', re.I)
PUNCT_ONLY = re.compile(r'^[。．.，、；：…·\-—\s]{1,8}$')
SENT_END = re.compile(r'[。！？…”』」]$')


def fix_lines(html):
    if not html:
        return html
    # 只在正文部分处理（figure 之前）
    parts = BR.split(html)
    out = []
    for seg in parts:
        bare = re.sub(r'<[^>]+>', '', seg).strip()
        if bare and PUNCT_ONLY.match(bare):
            # 纯标点行：句号类补到上一行末尾，其余丢弃
            add = '。' if re.match(r'^[。．.]+$', bare) else ''
            if add and out:
                last = out[-1]
                tail = re.sub(r'<[^>]+>', '', last).rstrip()
                if not SENT_END.search(tail):
                    out[-1] = last + '。'
            continue
        if not bare:
            if '<figure' in seg or '<img' in seg:
                out.append(seg)
            continue
        out.append(seg)
    return '<br>'.join(out)


def fix_text(s):
    s = re.sub(r'[。．]\s*[.．](?=[\u4e00-\u9fa5])', '。', s)
    s = re.sub(r'(?<=[\u4e00-\u9fa5])\.{2,}', '……', s)
    s = re.sub(r'(?<=[\u4e00-\u9fa5])[。．]\.(?=[\u4e00-\u9fa5])', '。', s)
    s = re.sub(r'。{2,}', '。', s)
    s = re.sub(r'\.{3,}', '……', s)
    s = re.sub(r'…{3,}', '……', s)
    return s


def fix_html(html):
    if not html:
        return html
    html = fix_lines(html)
    parts = re.split(r'(<[^>]+>)', html)
    for i, p in enumerate(parts):
        if i % 2 == 0:
            parts[i] = fix_text(p)
    out = ''.join(parts)
    # 正文结尾的悬挂标点（后接图或结束）删掉
    out = re.sub(r'([，、；：])\s*(<figure)', r'\2', out)
    out = re.sub(r'[，、；：]\s*$', '', out)
    return out


def fix_title(s):
    if not isinstance(s, str):
        return s
    head, sep, tail = s.partition('PDF')
    if sep:
        head = re.sub(r'[。．.]\s*$', '', head)
        head = re.sub(r'(?<=[\u4e00-\u9fa5])[。．.](?=[\u4e00-\u9fa5\d])', '·', head)
        head = re.sub(r'·{2,}', '·', head).strip('·')
        return head + sep + tail
    s = re.sub(r'(?<=[\u4e00-\u9fa5])[。．.](?=[\u4e00-\u9fa5\d])', '·', s)
    return re.sub(r'·{2,}', '·', s).strip('·')


def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    n = 0
    for k, v in C.items():
        old = v.get('html', '') or ''
        new = fix_html(old)
        if new != old:
            v['html'] = new
            n += 1
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)

    P = json.load(open(B + 'products.json', encoding='utf-8'))
    m = 0
    for p in P:
        if 'name' in p:
            nv = fix_title(p['name'])
            if nv != p['name']:
                p['name'] = nv
                m += 1
        if 'summary' in p:
            nv = fix_text(p['summary'])
            if nv != p['summary']:
                p['summary'] = nv
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('正文 %d 条，标题 %d 条' % (n, m))


if __name__ == '__main__':
    main()
