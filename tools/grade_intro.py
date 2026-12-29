# -*- coding: utf-8 -*-
"""按素材把书目分 A/B/C 三档，并输出可复查的判定依据。"""
import json, re, sys, collections

BASE = 'source/_data/xianzhi/'
def load(n): return json.load(open(BASE + n, encoding='utf-8'))

CN = '〇零一二三四五六七八九十百千'
def plain(html):
    t = re.sub(r'<[^>]+>', '', html or '')
    return re.sub(r'\s', '', t)

# 槽位判定：只用原文字面证据
SLOT = {
    'yuanliu': r'(始修|创修|重修|续修|历[次修]|先后.{0,6}修|[一二三四五六七八九十两]+次(?:编|修)志|修志[一二三四五六七八九十两]+次|刻本|铅印本|石印本|稿本|未付梓|未刊|失传|佚)',
    'quyu':   r'(建县|置县|设县|建置|沿革|辖地|划归|划入|属.{0,4}县|改属|折置|析置)',
    'duanxian': r'(上限|下限|断限|截至|延至|讫于|起于)',
    'tili':   r'(体裁|述、记、志|述、记|横排竖写|横分门类|纵述|篇、章、节|章、节、目|编、章、节)',
    'pianmu': r'([0-9' + CN + r']+\s*篇[、，]?\s*[0-9' + CN + r']+\s*章|[0-9' + CN + r']+\s*章[、，]?\s*[0-9' + CN + r']+\s*节)',
    'fanwei': r'(记述|记载|辑录|收录|所记|内容.{0,6}(包括|涉及))',
}
# 评述句：整句剔除
COMMENT = r'(优秀代表|奠定|影响深远|重要标志|为数不多|被誉为|堪称|不可多得|珍贵|价值极高|具有重要|意义重大|贡献|填补空白|开先河|典范)'
# 套话
JUNK = r'(收藏价值|极具收藏|值得收藏|高清|纸质书|发货|付款|下单|微信|QQ|网盘|截图|电子版下载|打包|客服)'

def slots_of(t):
    return {k: bool(re.search(v, t)) for k, v in SLOT.items()}

def grade(pid, meta, content):
    t = plain(content.get('html'))
    n = len(t)
    s = slots_of(t)
    hit = [k for k, v in s.items() if v]
    # 目录串占比：形如「第X章」出现多次
    toc = len(re.findall(r'第[' + CN + r'0-9]{1,4}[章节]', t)) + len(re.findall(r'[' + CN + r']+章', t))
    if n >= 260 and len(hit) >= 3 and (s['duanxian'] or s['tili']) and s['yuanliu'] or (n >= 260 and s['duanxian'] and s['tili']):
        g = 'A'
    elif toc >= 6 and n >= 120:
        g = 'B'
    elif n >= 200 and len(hit) >= 2:
        g = 'B'
    else:
        g = 'C'
    return g, dict(n=n, slots=hit, toc=toc)

def main():
    P = load('products.json'); M = load('product_meta.json'); C = load('product_content.json')
    out, stat = {}, collections.Counter()
    for p in P:
        pid = str(p['id'])
        g, ev = grade(pid, M.get(pid, {}), C.get(pid, {}))
        out[pid] = dict(grade=g, **ev)
        stat[g] += 1
    json.dump(out, open(BASE + 'intro_grade.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(dict(stat), '合计', sum(stat.values()))
    # 交叉：A 档里各槽覆盖
    a = [v for v in out.values() if v['grade'] == 'A']
    print('A 槽位覆盖', collections.Counter(k for v in a for k in v['slots']))
    print('A 字数 中位', sorted(v['n'] for v in a)[len(a)//2])

if __name__ == '__main__':
    main()
