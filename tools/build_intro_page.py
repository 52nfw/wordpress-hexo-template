# -*- coding: utf-8 -*-
"""重采后重建详情页内容：介绍在前、书影图在后；图片一律走图床（imgdb）。

输入：
  source/_data/xianzhi/content.raw.jsonl   每行 {"id","html","imgs"}
  source/_data/xianzhi/content_img_urls.json  原图 -> 图床
输出：
  source/_data/xianzhi/product_content.json {id: {"html","imgs","len"}}
"""
import json, os, re

B = 'source/_data/xianzhi/'
LAB = ('书名|图书名称|作者|责任者|卷数|册数|版本|出版单位|出版社|出版时间|出版日期|出版|丛刊|丛书|'
       '编者|编纂人员|编纂单位|内容时限|文件格式|格式|文件大小|大小|文件页码|页码|页数|开本|ISBN|定价|'
       '时间|主题词|分类|资料来源')
LINE = re.compile(r'(?i)(?:%s)\s*[：:][^。<>\n][^。<>\n]{0,79}?(?=。|《|<br\s*/?>|</p>|$|\s*(?:%s)\s*[：:])' % (LAB, LAB))
RESID = re.compile(r'(?:文件大小|文件格式|文件页码|页数|页码|册数|卷数|版本|开本|ISBN|定价|主题词|责任者|'
                   r'编纂人员|编纂单位|出版单位|出版时间)\s*[：:][^。<>{}\n]{0,40}')
POLITE = re.compile(r'(值此[^。]{0,30}之际[，,]?|我们认为[^。]*。|这是一个[^。]{0,28}季节。|'
                    r'经过全体[^。]{0,20}共同努力[，,]?|是一件很有意义的事情。|以[^。]{0,10}献礼[，,]?)')
FIX = [('2008年是中国改革开放二十周年也是', '2008年是')]
SHARED = '20260619140640_98713'


def clean_text(h):
    t = h or ''
    t = re.sub(r'<img[^>]*>', '', t)
    t = re.sub(r'图书名称[：:][^<>\n]*', '', t)
    t = t.replace('内容简介：', '').replace('内容简介:', '')
    for a, b in FIX:
        t = t.replace(a, b)
    t = LINE.sub('', t)
    t = RESID.sub('', t)
    t = POLITE.sub('', t)
    t = re.sub(r'<p>\s*(?:<br\s*/?>)?\s*</p>', '', t, flags=re.I)
    t = re.sub(r'(?:<br\s*/?>\s*){2,}', '<br>', t, flags=re.I)
    t = re.sub(r'^\s*(?:<br\s*/?>\s*)+', '', t, flags=re.I)
    t = re.sub(r'(?:\s*<br\s*/?>)+\s*$', '', t, flags=re.I)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'。\s*。', '。', t)
    t = re.sub(r'[，、]{2,}', '，', t)
    return t.strip()


def han(s):
    return len(re.findall(r'[\u4e00-\u9fa5]', s))


def main():
    raw = {}
    for line in open(B + 'content.raw.jsonl', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        if d.get('error'):
            continue
        raw[str(d['id'])] = d

    cdn = json.load(open(B + 'content_img_urls.json', encoding='utf-8'))
    names = {str(p['id']): p.get('name', '') for p in json.load(open(B + 'products.json', encoding='utf-8'))}

    out = {}
    stat = {'img_only': 0, 'body': 0, 'total_img': 0, 'miss_cdn': 0}
    for pid, d in raw.items():
        imgs = [u for u in (d.get('imgs') or []) if SHARED not in u]
        cdn_imgs = []
        for u in imgs:
            v = cdn.get(u)
            if v:
                cdn_imgs.append(v)
            else:
                stat['miss_cdn'] += 1
                cdn_imgs.append(u)
        body = clean_text(d.get('html', ''))
        txt = re.sub(r'<[^>]+>', '', body).strip()
        n = han(txt)
        parts = []
        if n >= 12:
            parts.append('<div class="introBody">%s</div>' % body)
            stat['body'] += 1
        if cdn_imgs:
            figs = ''.join(
                '<img src="%s" alt="《%s》书影 %d" loading="lazy" referrerpolicy="no-referrer">' % (u, names.get(pid, ''), i + 1)
                for i, u in enumerate(cdn_imgs))
            parts.append('<figure class="shots">%s</figure>' % figs)
            stat['total_img'] += len(cdn_imgs)
            if n < 12:
                stat['img_only'] += 1
        out[pid] = {'html': ''.join(parts), 'imgs': cdn_imgs, 'len': n}

    json.dump(out, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    # summary 取正文前 150 字（物流/列表页用）
    P = json.load(open(B + 'products.json', encoding='utf-8'))
    for p in P:
        h = out.get(str(p['id']), {}).get('html', '')
        t = re.sub(r'<[^>]+>', '', h).strip()
        p['summary'] = t[:150]
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)

    print('条目 %d｜有正文 %d｜仅图无文 %d｜图片 %d 张｜图床缺映射 %d'
          % (len(out), stat['body'], stat['img_only'], stat['total_img'], stat['miss_cdn']))


if __name__ == '__main__':
    main()
