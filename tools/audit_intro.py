# -*- coding: utf-8 -*-
"""详情页介绍质检：字数 / 与原文重合率 / 句首重复 / 禁用词 / 著录复述。
用法：python3 tools/audit_intro.py [--all]
默认只审 tools/intro_v2/.applied.json 里已重写的页；--all 审全站。
"""
import json, re, sys, statistics, collections, os

B = 'source/_data/xianzhi/'
TAG = re.compile(r'<[^>]+>')
FIG = re.compile(r'<figure.*?</figure>', re.S)

BAN = ['堪称', '首屈一指', '不可替代', '权威', '详尽', '珍贵', '重要载体', '参考指南', '价值极高',
       '意义深远', '提供了宝贵资料', '值得一读', '不可或缺', '图文并茂', '内容丰富', '资料翔实',
       '全面翔实', '具有重要', '最直接', '最有特色', '重心']


def plain(h):
    h = FIG.sub(' ', h or '')
    return re.sub(r'\s+', ' ', TAG.sub(' ', h)).strip()


def big(s):
    s = re.sub(r'[^\u4e00-\u9fa5]', '', s)
    return set(s[i:i + 2] for i in range(len(s) - 1))


def main():
    allf = '--all' in sys.argv
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    raw = {}
    for l in open(B + 'content.raw.jsonl', encoding='utf-8'):
        d = json.loads(l)
        raw[str(d['id'])] = d.get('html') or ''
    ids = [str(p) for p in json.load(open(B + 'products.json', encoding='utf-8'))] if False else list(C)
    if not allf:
        ap = 'tools/intro_v2/.applied.json'
        ids = json.load(open(ap, encoding='utf-8'))['ids'] if os.path.exists(ap) else []
    L, ov, s0, ban = [], [], collections.Counter(), collections.Counter()
    for k in ids:
        t = plain(C[k].get('html'))
        if not t:
            continue
        L.append(len(t))
        r = plain(raw.get(k, ''))
        if r:
            ov.append(len(big(t) & big(r)) / max(1, len(big(t))))
        s0[t[:6]] += 1
        for w in BAN:
            if w in t:
                ban[w] += 1
    if not L:
        print('无可审样本')
        return
    print('样本 %d 页（%s）' % (len(L), '全站' if allf else '已重写'))
    print('字数  min %d / 中位 %d / max %d ；<180 字 %d 页' % (min(L), statistics.median(L), max(L), sum(1 for x in L if x < 180)))
    if ov:
        print('与原文二元组重合率 中位 %.2f / max %.2f ；>0.35 的 %d 页' % (statistics.median(ov), max(ov), sum(1 for x in ov if x > 0.35)))
    top = [x for x in s0.most_common(3) if x[1] > 1]
    print('句首 6 字重复:', top if top else '无')
    print('禁用词命中:', dict(ban) if ban else '无')


if __name__ == '__main__':
    main()
