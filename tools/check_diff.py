# -*- coding: utf-8 -*-
"""详情节改造质检：对照原站原文，量出每页的介绍与原文差多远、是否还带著录字段。

输出（可复查）：
  - 与原文的最大公共子串（搜索引擎判"大段照搬"通常看这个，>25 字有风险）
  - difflib 相似度均值/分位
  - 正文是否仍含 编纂人员/编纂单位/出版单位/文件大小/页码 等与著录重复的字段
  - 介绍字数分布、无正文条数、有图条数
用法：python3 tools/check_diff.py [样本数]
"""
import json, re, sys, difflib, statistics

B = 'source/_data/xianzhi/'
LAB = re.compile(r'(编纂人员|编纂单位|出版单位|出版社|文件格式|文件大小|文件页码|页码|页数|册数|卷数|版本|ISBN|定价)\s*[：:]')
FIELD_WORDS = re.compile(r'(编纂委员会|编纂人员|出版单位|文件大小|文件页码|PDF电子版)')


def plain(h):
    h = re.sub(r'<figure.*?</figure>', '', h or '', flags=re.S)
    h = re.sub(r'<[^>]+>', '', h)
    return re.sub(r'\s+', '', h)


def lcs_len(a, b):
    """最长公共子串长度（滚动数组，O(n*m)）"""
    if not a or not b:
        return 0
    best = 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    raw = {}
    for line in open(B + 'content.raw.jsonl', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        raw[str(d['id'])] = d.get('html') or ''
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))

    ids = list(C.keys())
    if n:
        ids = ids[::max(1, len(ids) // n)][:n]
    sims, lcss, lens = [], [], []
    empty = img = field = 0
    worst = []
    for pid in ids:
        cur = plain(C[pid]['html'])
        org = plain(re.sub(r'<img[^>]*>', '', raw.get(pid, '')))
        lens.append(len(cur))
        if not cur:
            empty += 1
        if '<figure' in C[pid]['html']:
            img += 1
        if LAB.search(cur) or len(FIELD_WORDS.findall(cur)) >= 2:
            field += 1
        if not cur or not org:
            continue
        s = difflib.SequenceMatcher(None, org, cur).ratio()
        sims.append(s)
        L = lcs_len(org[:1200], cur[:1200])
        lcss.append(L)
        worst.append((L, pid, round(s, 2), len(cur)))
    worst.sort(reverse=True)
    print('检查条目 %d（全站 %d）' % (len(ids), len(C)))
    print('无正文 %d，有图 %d，仍含著录字段 %d' % (empty, img, field))
    if lens:
        print('介绍字数：中位 %d，均值 %d' % (statistics.median(lens), statistics.mean(lens)))
    if sims:
        sims.sort()
        print('相似度：均值 %.2f，中位 %.2f，P90 %.2f' % (
            statistics.mean(sims), statistics.median(sims), sims[int(len(sims) * 0.9)]))
    if lcss:
        lcss.sort()
        print('最大公共子串：中位 %d 字，P90 %d 字，最长 %d 字' % (
            statistics.median(lcss), lcss[int(len(lcss) * 0.9)], lcss[-1]))
        print('最像原文的 8 条：', [(p, L, s, n2) for L, p, s, n2 in worst[:8]])


if __name__ == '__main__':
    main()
