# -*- coding: utf-8 -*-
"""移除原站营销话术段。

只删命中文案的整句，不动机器名/事实句；删完若剩余正文不足 40 字则整页回退，
避免把页面清成空页（残句比营销段更伤）。
关键词均取自原站固定句式，逐条列出便于复查：
  不是纸质书 / 电子扫描件 / 具有很高的收藏价值 / 如您对纸质版有需要 /
  广大青少年、历史学者、文史爱好者 / 重要载体和参考指南 / 美好家乡 /
  联系客服查看更多
"""
import json, re

B = 'source/_data/xianzhi/'
KEYS = [
    '不是纸质书',
    '电子扫描件',
    '很高的收藏价值',
    '如您对纸质版有需要',
    '广大青少年、历史学者、文史爱好者',
    '重要载体和参考指南',
    '美好家乡',
    '美好家园',
    '介绍完毕',
    '联系客服查看更多',
]


def strip_html(h):
    parts = re.split(r'(<[^>]+>)', h or '')
    removed = 0
    for i, p in enumerate(parts):
        if i % 2 == 1 or not p.strip():
            continue
        keep = []
        for s in re.split(r'(?<=[。！？])', p):
            if s.strip() and any(k in s for k in KEYS):
                removed += 1
            else:
                keep.append(s)
        parts[i] = ''.join(keep)
    out = ''.join(parts)
    out = re.sub(r'(<br\s*/?>){2,}', '<br>', out)
    out = re.sub(r'^(?:\s*<br\s*/?>)+', '', out).strip()
    return out, removed


def plain_len(h):
    return len(re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', h or '')))


def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    n = sent = reverted = 0
    for k, v in C.items():
        old = v.get('html') or ''
        new, r = strip_html(old)
        if not r:
            continue
        if plain_len(new) < 40:
            reverted += 1
            continue
        v['html'] = new
        n += 1
        sent += r
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('清理页面 %d，删除句子 %d，回退 %d' % (n, sent, reverted))


if __name__ == '__main__':
    main()
