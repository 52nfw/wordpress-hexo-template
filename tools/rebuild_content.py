# -*- coding: utf-8 -*-
"""从 content.raw.jsonl（原站抓取原文）重建 product_content.json。
规则：只去站点噪声（图片、"图书名称："、"内容简介："前缀、价格句、pdf 文件名编号），
正文一律保留；分册清单转为可读的分册列表。"""
import json, re
B = 'source/_data/xianzhi/'
raw = {}
for line in open(B + 'content.raw.jsonl', encoding='utf-8'):
    line = line.strip()
    if not line: continue
    d = json.loads(line)
    raw[str(d['id'])] = d.get('html') or ''
old = json.load(open(B + 'product_content.json', encoding='utf-8'))
CDN = json.load(open(B + 'content_img_urls.json', encoding='utf-8'))
NAMES = {str(p['id']): p.get('name', '') for p in json.load(open(B + 'products.json', encoding='utf-8'))}
out = {}
nch = 0
for pid, html in raw.items():
    h = html
    # 抽出书影图，稍后以 figure 形式前置（不丢图）
    shots = re.findall(r'<img[^>]*?src="([^"]+)"', h)
    h = re.sub(r'<img[^>]*>', '', h)
    h = re.sub(r'图书名称[：:][^<]*', '', h)
    h = re.sub(r'内容简介[：:]', '', h)
    vol = re.findall(r'([A-Z]{1,4}\d{3,6})[.．]\s*([^<>\n]+?)\.pdf', h)
    if len(vol) >= 3:
        names = []
        for _no, nm in vol:
            nm = re.sub(r'^[^ ]*\s*', '', nm.strip())
            nm = nm.replace(' ', '、')
            if nm and nm not in names: names.append(nm)
        h = re.sub(r'([A-Z]{1,4}\d{3,6})[.．][^<>]*?\.pdf', '', h)
        h = re.sub(r'本套[^<]{0,30}(全套|单册|分册购买)[^<]*', '', h)
        h = h.strip() or ''
        h += '<p>本套按门类分册，计有%s等%d种。</p>' % ('、'.join(names), len(names))
    h = re.sub(r'[^。！？<]*?(全套|单册|也可以分册购买)[^<]*', '', h)
    h = re.sub(r'(?i)PDF\s*电子版下载?', '', h)
    h = re.sub(r'<p>\s*</p>', '', h)
    h = re.sub(r'\s{2,}', ' ', h).strip()
    txt = re.sub(r'<[^>]+>', '', h).strip()
    if len(txt) < 10:
        h = re.sub(r'<img[^>]*>', '', html)  # 清洗过头就退回原文（图仍由 figure 统一前置）
    else:
        nch += 1
    if shots:
        nm = NAMES.get(pid, '')
        figs = ''.join(
            '<figure class="shot"><img src="%s" alt="《%s》书影与内页 %d" loading="lazy"></figure>'
            % (CDN.get(u, u), nm, i + 1) for i, u in enumerate(shots))
        h = h + figs   # 介绍在前，图片在后
    out[pid] = {'html': h, 'imgs': shots, 'len': len(txt)}
json.dump(out, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('重建 %d 条，清洗生效 %d 条' % (len(out), nch))
