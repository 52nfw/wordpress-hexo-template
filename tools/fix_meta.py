# -*- coding: utf-8 -*-
"""清洗 product_meta.json 里被正文污染的著录字段。

原站部分页面的字段值后面直接连着正文（例：「文件格式：PDF为了揭示彭阳…」），
采集时按「标签：」切分就把整段正文吃进了字段值，页面上表现为著录「格式」一行
显示一大段介绍。这里按字段类型做白名单收敛：只取合法片段，取不到就置空，
模板对空值不渲染该行。
"""
import json, re

B = 'source/_data/xianzhi/'
PAT = {
    '格式': re.compile(r'(?i)PDF|WORD|DOC|可复制粘贴|图片版|扫描版'),
    '大小': re.compile(r'[\d.]+\s*(?:MB|GB|KB)', re.I),
    '页码': re.compile(r'(?:上[下册卷]\s*\d+\s*页[\s/，,]*)*(?:上[下册卷]\s*\d+\s*页|\d+\s*页?)'),
    '册数': re.compile(r'(?:全\s*)?[\d一二三四五六七八九十百]+\s*[册卷]'),
    '卷数': re.compile(r'[\d一二三四五六七八九十百千零〇]+\s*卷(?:[附并]?[首末]?\s*[\d一二三四五六七八九十]+\s*卷)?'),
    '内容时限': re.compile(r'[\d一二三四五六七八九十]{2,4}\s*年?\s*(?:-|—|~|～|至|到)\s*[\d一二三四五六七八九十]{2,4}\s*年?'),
    '作者': re.compile(r'^.{0,40}(?:编著|主编|纂修|纂|著|撰|编)'),
    '出版': re.compile(r'^.{0,50}(?:出版社|出版传媒集团|书局|书店|出版公司)'),
}
# 只有超过该字段正常长度上限才判定为「吃了正文」，避免误伤「十卷」「某某编纂委员会编」这类正常短值
LIMIT = {'格式': 10, '大小': 12, '页码': 40, '册数': 16, '卷数': 40, '内容时限': 60,
         '作者': 40, '出版': 55}
MAXLEN = {'书名': 60, '作者': 30, '出版': 40, '丛书': 40, '丛刊': 40, '版本': 40, '编者': 40}


def clean_field(k, v):
    if not isinstance(v, str):
        return v, False
    raw = v.strip()
    v = re.sub(r'\s+', ' ', raw)
    if not v:
        return v, False
    if k in PAT and len(v) > LIMIT.get(k, 60):
        m = PAT[k].search(v)
        nv = m.group(0).strip() if m else ''
        if k == '格式' and re.fullmatch(r'(?i)pdf', nv):
            nv = 'PDF'
        return nv, nv != raw
    if k == '书名':
        # 书名里夹带卷数/版本是常态，不做空格切分，只在过长时截断
        if len(v) > MAXLEN['书名']:
            return v[:MAXLEN['书名']], True
        return v, v != raw
    if k in MAXLEN and len(v) > MAXLEN[k]:
        return v[:MAXLEN[k]], True
    return v, v != raw


def main():
    M = json.load(open(B + 'product_meta.json', encoding='utf-8'))
    stat = {}
    for pid, d in M.items():
        for k in list(d.keys()):
            nv, changed = clean_field(k, d[k])
            if changed:
                stat[k] = stat.get(k, 0) + 1
                d[k] = nv
        # 清空后不留空键，模板按存在与否渲染
        for k in [x for x in d if not d[x]]:
            d.pop(k)
    json.dump(M, open(B + 'product_meta.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('清洗字段数：', stat)


if __name__ == '__main__':
    main()
