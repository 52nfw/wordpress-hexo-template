# -*- coding: utf-8 -*-
"""在原站原文基础上编校：①删著录字段行（与页面著录重复）②删纯客套句 ③修正明显误记。
只删不改事实，不新增任何信息。幂等可重复。"""
import json, re
B = 'source/_data/xianzhi/'
LAB = '书名|图书名称|作者|责任者|卷数|册数|版本|出版单位|出版社|出版时间|出版日期|出版|丛刊|丛书|编者|编纂人员|编纂单位|内容时限|文件格式|格式|文件大小|大小|文件页码|页码|页数|开本|ISBN|定价|时间|主题词|分类|资料来源'
# 删「标签：值」：值延续到下一个标签 / 句号 / 书名号 / 段落或换行结束，避免吞掉后面的正文
LINE = re.compile(r'(?i)(?:%s)\s*[：:][^。<>\n][^。<>\n]{0,79}?(?=。|《|<br\s*/?>|</p>|$|\s*(?:%s)\s*[：:])' % (LAB, LAB))
# 客套与口水
# 兜底：残留的短字段（值短、不含句号）直接清掉
RESID = re.compile(r'(?:%s)\s*[：:][^。<>{}\n]{0,40}' % '文件大小|文件格式|文件页码|页数|页码|册数|卷数|版本|开本|ISBN|定价|主题词|责任者|编纂人员|编纂单位|出版单位|出版时间')
POLITE = re.compile(r'(值此[^。]{0,30}之际[，,]?|我们认为[^。]*。|这是一个[^。]{0,28}季节。|经过全体[^。]{0,20}共同努力[，,]?|是一件很有意义的事情。|以[^。]{0,10}献礼[，,]?)')
FIELDLIKE = re.compile(r'(书名|作者|丛书|出版|时间|编者|页数|格式)\s*[：:]')
FIX = [('2008年是中国改革开放二十周年也是', '2008年是')]

def edit(h):
    t = h or ''
    t = re.sub(r'图书名称[：:][^<>\n]*', '', t)
    t = t.replace('内容简介：', '').replace('内容简介:', '')
    for a, b in FIX:
        t = t.replace(a, b)
    t = LINE.sub('', t)
    t = RESID.sub('', t)
    t = POLITE.sub('', t)
    t = re.sub(r'(<br\s*/?>\s*){2,}', '<br>', t)
    t = re.sub(r'<p>\s*(<br\s*/?>)?\s*</p>', '', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'。\s*。', '。', t)
    return t.strip()

def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    n = 0
    for k, v in C.items():
        o = v.get('html', '') or ''
        new = edit(o)
        han = len(re.sub(r'[^\u4e00-\u9fa5]', '', re.sub(r'<[^>]+>', '', new)))
        plain = re.sub(r'<[^>]+>', '', new)
        if len(FIELDLIKE.findall(plain)) >= 2 or (han < 40 and len(FIELDLIKE.findall(re.sub(r'<[^>]+>', '', o))) >= 2):
            # 原文只是著录串、无正文：不渲染文字，但保留书影图
            new = ''.join(re.findall(r'<figure class="shot">.*?</figure>', new, re.S))
        if new != o:
            v['html'] = new; n += 1
        v['len'] = len(re.sub(r'<[^>]+>', '', v['html']))
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    P = json.load(open(B + 'products.json', encoding='utf-8'))
    for p in P:
        h = C.get(str(p['id']), {}).get('html', '')
        t = re.sub(r'<[^>]+>', '', h).strip()
        p['summary'] = t[:150]
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('编校生效', n, '条')

if __name__ == '__main__':
    main()
