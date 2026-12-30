# -*- coding: utf-8 -*-
"""标题与正文的标点规范化。

只处理文本节点，不碰 HTML 标签和属性；数字、英文语境不动。
规则：
  1. 中文后紧跟的半角 , ; : ! ? 一律转全角
  2. 中文后的半角句点转「。」（小数、版本号不动）
  3. 连续重复标点合并；中文段落末尾的逗号/顿号/分号/冒号改为句号
  4. 中文语境里的半角括号、直引号成对转全角
  5. 「--」转破折号；中文之间多余空格压成单个
  6. 采集遗留的「PDF电子版 / PDF下载」字样删除
标题额外：去掉末尾句点，多空格归一。
"""
import json, re, sys

B = 'source/_data/xianzhi/'
TAG = re.compile(r'(<[^>]+>)')
NOISE = re.compile(r'(?:PDF|pdf)\s*(?:电子版|电子书|下载|版)?')
HALF = {',': '，', ';': '；', ':': '：', '!': '！', '?': '？'}


def fix_text(s):
    s = NOISE.sub('', s)
    # 中文后的半角标点
    s = re.sub(r'(?<=[\u4e00-\u9fa5])\s*([,;:!?])', lambda m: HALF[m.group(1)], s)
    # 中文后的半角句点（排除 3.5、v1.2 之类）
    s = re.sub(r'(?<=[\u4e00-\u9fa5])\.(?![0-9])', '。', s)
    # 重复标点
    s = re.sub(r'，{2,}', '，', s)
    s = re.sub(r'。{2,}', '。', s)
    s = re.sub(r'、{2,}', '、', s)
    s = re.sub(r'；{2,}', '；', s)
    s = re.sub(r'：{2,}', '：', s)
    # 破折号
    s = s.replace('--', '——')
    s = re.sub(r'—{3,}', '——', s)
    # 半角括号包中文 -> 全角
    s = re.sub(r'\(([^()]*[\u4e00-\u9fa5][^()]*)\)', r'（\1）', s)
    # 直引号成对 -> 弯引号
    s = re.sub(r'"([^"\n]{1,80})"', r'“\1”', s)
    # 中文间的多余空白压成单个空格（书名与卷数之间靠空格分隔，保留一个）
    s = re.sub(r'(?<=[\u4e00-\u9fa5])[ \t]{2,}(?=[\u4e00-\u9fa5])', ' ', s)
    s = re.sub(r'[ \t]+(?=[，。；：、])', '', s)
    s = re.sub(r'(?<=[，。；：、（])[ \t]+', '', s)
    return s


def fix_html(html):
    if not html:
        return html
    parts = TAG.split(html)
    for i, p in enumerate(parts):
        if i % 2 == 0 and p:
            parts[i] = fix_text(p)
    out = ''.join(parts)
    # 段落末尾的逗号/顿号/分号/冒号改句号
    out = re.sub(r'([，、；：])(\s*(?:<br\s*/?>|</p>|$))', r'。\2', out)
    return out


def fix_punct_only(s):
    """只做标点规范，不删 PDF 之类的关键词（标题要靠它保 SEO 意图）。"""
    keep = NOISE
    globals()['NOISE'] = re.compile(r'(?!x)x')  # 临时关掉噪声删除
    try:
        return fix_text(s)
    finally:
        globals()['NOISE'] = keep


def fix_title(s, drop_noise=False):
    if not isinstance(s, str):
        return s
    s = re.sub(r'[。.，、；：]\s*(?=PDF)', '', s)  # 书名与「PDF下载」之间的标点去掉
    s = fix_text(s) if drop_noise else fix_punct_only(s)
    s = re.sub(r'\s{2,}', ' ', s).strip()
    s = re.sub(r'[.。,，、；：]+$', '', s).strip()
    return s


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
        for k in ('name', 'title'):
            if k in p:
                nv = fix_title(p[k])
                if nv != p[k]:
                    p[k] = nv
                    m += 1
        if 'summary' in p:
            nv = fix_title(p['summary'], drop_noise=True)
            if nv != p['summary']:
                p['summary'] = nv
    json.dump(P, open(B + 'products.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('正文改动 %d 条，标题/摘要改动 %d 处' % (n, m))


if __name__ == '__main__':
    main()
