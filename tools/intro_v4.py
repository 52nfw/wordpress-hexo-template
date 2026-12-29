# -*- coding: utf-8 -*-
"""A/B/C 分档改写：A/B 抽取原书句重组，C 只写著录。每句保留原文出处（span）。"""
import json, re, sys, collections, hashlib
sys.path.insert(0, 'tools')
from polish_intro import (clean_field, bibliographic_note, classify_genre,
                          fix_author, polish_text)

BASE = 'source/_data/xianzhi/'
def load(n): return json.load(open(BASE + n, encoding='utf-8'))
CN = '〇零一二三四五六七八九十百千'

SLOT = collections.OrderedDict([
    ('yuanliu', r'(始修|创修|重修|续修|修志|历[次修]|先后.{0,6}修|[一二三四五六七八九十两]+次(?:编|修)|刻本|铅印本|石印本|稿本|未付梓|未刊|失传|已佚)'),
    ('quyu',    r'(建县|置县|设县|建置|沿革|辖地|划归|划入|改属|析置|并入|分属)'),
    ('duanxian',r'(上限|下限|断限|截至|延至|讫于|起于|记事至)'),
    ('tili',    r'(体裁|述、记、志|述、记|横排竖写|横分门类|纵述|篇、章、节|章、节、目|编、章、节|体例)'),
    ('pianmu',  r'ac([0-9' + CN + r']+\s*篇[、，]?\s*[0-9' + CN + r']+\s*章|[0-9' + CN + r']+\s*章[、，]?\s*[0-9' + CN + r']+\s*节)'),
    ('fanwei',  r'(记述|记载|辑录|收录|所记|内容包括)'),
])
SLOT['pianmu'] = r'([0-9' + CN + r']+\s*篇[、，]?\s*[0-9' + CN + r']+\s*章|[0-9' + CN + r']+\s*章[、，]?\s*[0-9' + CN + r']+\s*节)'

COMMENT = r'(优秀代表|奠定|影响深远|重要标志|为数不多|被誉为|堪称|不可多得|珍贵|价值极高|具有重要|意义重大|填补空白|开先河|典范|可供借鉴|参考价值|书之优点|更为完备|更为充实|观点鲜明|真实可靠|文字简炼|文字简练|突出.{0,6}特点|信而可征|素为地方盛事|备受关注|可读性强|特色鲜明|质量上乘|功不可没|不可磨灭|优良传统|纵观古今|古镜|百科全书|一大特点|一大特色|一大亮点|详明记载|鉴古知今|兴衰起伏|发展脉胳|有机补充|结合得较好|较具体|厚重|力作|不当处|多有不当|仓促)'
JUNK = r'(收藏价值|极具收藏|值得收藏|高清|纸质书|发货|付款|下单|微信|QQ|网盘|截图|电子版|打包|客服|联系电话)'
CAUSAL = r'(因此|故|以致|致使|从而|于是|由此)'
TOCISH = re.compile(r'第[' + CN + r'0-9]{1,4}[章节]')

def plain(html):
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html or '', flags=re.S)
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'\s', '', t)

def split(t):
    out = []
    for m in re.finditer(r'[^。！？；]+[。！？；]?', t):
        s = m.group(0).strip()
        if s:
            out.append((s, m.start(), m.end()))
    return out

def slot_of(s):
    for k, p in SLOT.items():
        if re.search(p, s):
            return k
    return None

def usable(s):
    n = len(s)
    if n < 18 or n > 130:
        return False
    if re.search(COMMENT, s) or re.search(JUNK, s):
        return False
    if len(TOCISH.findall(s)) >= 3:
        return False
    if re.match(r'^(目录|附录|序|前言|凡例|后记|编后记)[:：]', s):
        return False
    return True

def pick(t, max_per_slot=2, budget=(3, 6)):
    """按槽排序取句；因果句不跨槽搬动。返回 [(slot, sent, start, end)]"""
    ss = split(t)
    cand = collections.defaultdict(list)
    for s, a, b in ss:
        if not usable(s):
            continue
        if re.search(r'(碑记|《.{2,12}》一文|又如|例如|诸如)', s) and not re.search(r'(上限|下限|体裁|篇|章|节)', s):
            continue
        k = slot_of(s)
        if k:
            cand[k].append((s, a, b))
    # 先按槽优先级取，再回原文顺序输出
    pri = {'duanxian': 0, 'pianmu': 1, 'tili': 2, 'yuanliu': 3, 'quyu': 4, 'fanwei': 5}
    chosen, seen = [], set()
    for k in sorted(SLOT, key=lambda x: pri.get(x, 9)):
        for s, a, b in cand.get(k, [])[:max_per_slot]:
            key = re.sub(r'[^\u4e00-\u9fa5]', '', s)[:14]
            if key in seen:
                continue
            seen.add(key)
            chosen.append((k, s, a, b))
    chosen.sort(key=lambda x: x[2])
    import difflib
    ded = []
    for it in chosen:
        if any(difflib.SequenceMatcher(None, it[1], j[1]).ratio() > 0.72 for j in ded):
            continue
        ded.append(it)
    chosen = ded
    total = sum(len(x[1]) for x in chosen)
    while len(chosen) > budget[1] or total > 430:
        # 从尾部删（fanwei/pianmu 优先保留 pianmu）
        drop = None
        for i in range(len(chosen) - 1, -1, -1):
            if chosen[i][0] == 'fanwei':
                drop = i
                break
        if drop is None:
            drop = len(chosen) - 1
        total -= len(chosen[drop][1])
        chosen.pop(drop)
    return chosen

def join_sents(sents):
    out = ''
    prev_lead = None
    for s in sents:
        s = re.sub(r'^本志所?记述了', '本志记述', s)
        if out and out.endswith('。') and s.startswith('本志') and prev_lead == '本志':
            s = re.sub(r'^本志', '志中', s)
        if out and not out.endswith(('。', '；', '，')):
            out += '。'
        out += s
        prev_lead = '本志' if s.startswith('本志') else None
    return re.sub(r'。+', '。', out).strip()

def make_ab(pid, p, meta, content, grade):
    parts = []
    name = clean_field(meta.get('书名')) or p.get('name', '')
    name = re.split(r'[|｜]', name)[0].strip().rstrip('.。·． ').strip()
    alias = ''
    m = re.split(r'[|｜]', meta.get('书名') or '')
    if len(m) > 1:
        r = re.sub(r'^原名\s*[:：]\s*', '', m[1].strip())
        if r:
            alias = r
    lead = '《%s》' % re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', name).strip().rstrip('.。·')
    if alias:
        lead += '（原名《%s》）' % alias
    who = clean_field(meta.get('作者')) or clean_field(meta.get('编纂单位')) or clean_field(meta.get('编纂人员'))
    if who:
        who = fix_author(re.sub(r'\s{1,}', '，', who))
        if not re.search(r'[A-Za-z]', who) and not re.search(r'[纂修编撰著辑]$', who):
            who += '纂'
        lead += '，' + who
    tail_meta = []
    for k, suf in (('卷数', ''), ('册数', ''), ('版本', ''), ('出版', '出版'), ('丛刊', '收入')):
        v = clean_field(meta.get(k))
        if not v:
            continue
        tail_meta.append(('收入' + v) if k == '丛刊' else (v + suf if suf else v))
    t = plain(content.get('html'))
    t = re.sub(r'时间\s*[:：]\s*\d{4}[.\-/]\d{1,2}', '', t)
    t = re.sub(r'(PDF|pdf)\s*(电子版)?\s*(下载|电子版)', '', t)
    t = re.sub(r'(纂修|刊印|责任者|出版者|出版时间|版本|分类号|索取号|总册数|描述)\s*[:：]\s*', '', t)
    chosen = pick(t)
    selfref = any(re.search(r'(本志|该志|全志|全书|此志|新编|这部)', x[1]) for x in chosen)
    if not selfref and grade == 'A':
        grade = 'B'
    ss = [x[1] for x in chosen]
    if ss and re.match(r'^(上限|下限|断限|记事)', ss[0]) and not re.match(r'^(本志|该志|全志)', ss[0]):
        ss[0] = '本志' + ss[0]
    body = join_sents(ss)
    if body:
        body = polish_text(body)
    pieces = [lead + '。']
    if tail_meta:
        pieces.append('，'.join(tail_meta[:3]) + '。')
    if body:
        pieces.append(body)
    pg = clean_field(meta.get('页码'))
    if pg:
        pieces.append(('共%s。' % pg) if not pg.startswith('共') else ('%s。' % pg))
    pieces.append(FILE_Q[int(hashlib.md5(name.encode()).hexdigest()[6:12], 16) % len(FILE_Q)])
    text = ''.join(pieces)
    spans = [dict(slot=k, s=s, start=a, end=b) for k, s, a, b in chosen]
    return text, spans, len(chosen)

GENRE_Q = {
    'zhi': ['志书以地为经，分门纪事，建置、山川、赋役、人物、艺文诸端各有专篇。',
            '方志一体，例分门类，横排纵写，一事一目，脉络可寻。',
            '旧志多按门类排纂，先建置疆域，次食货学校，终以人物艺文。',
            '此类志乘多以疆域建置冠首，而以人物、艺文终篇，中间各门依事类排次。',
            '地方志乘体例相沿，分门系事，详于一方之沿革、赋役与人文。',
            '志体尚实，凡所纪述多据档册、采访与旧乘，按门排比成书。'],
    'yearbook': ['年鉴按年编次，分栏纪一地一年之政事、经济与社会，逐年成册。'],
    'atlas': ['图集以图版为主，间附说明文字，纪一地之形胜与政区。'],
    'directory': ['名录一类按区划或门类排次，逐条著录名称、方位与沿革。'],
    'relic': ['文物图集多图版，兼附文字，纪遗存之形制与年代。'],
    'religion': ['宗教资料纪寺观沿革、教派源流与经籍，间附碑记。'],
    'other': ['内容与体例一依原书，未作改写。'],
}
SUBJ = ['同类文献，可与本馆其他分册参照查阅。', '同省所收诸书，可一并检索。',
        '本馆按地域编次，此书入%s分册（该分册收录%d部）。',
        '同省同类之书尚有多部，可对照检索%s分册。',
        '本馆藏书按省分册，%s分册共收录%d部，此书在其中。',
        '可与本馆%s分册所收同类文献并观。']
FILE_Q = ['本站所收为原书影印本。', '所收为原书影印，未加校改。', '本站所收系原书影印本，非重排新本。',
          '此处所收为原书影印，版式一仍其旧。']

C_VAR = [
    '%(name)s，%(who)s。%(ver)s%(pub)s。%(pg)s',
    '%(name)s为%(who)s所%(act)s，%(ver)s%(pub)s。%(pg)s',
    '%(name)s，%(ver)s%(pub)s，%(who)s%(act)s。%(pg)s',
]
def PGF(v):
    v = (v or '').strip()
    return v if (not v or v.endswith('页')) else v + '页'

def SZF(v):
    v = (v or '').strip()
    return v if (not v or v.endswith(('B', 'b'))) else v + 'B'

def c_note(p, meta):
    g = lambda k: clean_field(meta.get(k)).rstrip('。，,.')
    name = re.split(r'[|｜]', (g('书名') or p.get('name', '')))[0]
    name = re.sub(r'（原名[：:].*?）', '', name)
    name = re.sub(r'\s*(PDF|pdf|电子版|影印版)\s*', '', name).strip()
    alias = ''
    m = re.split(r'[|｜]', (meta.get('书名') or ''))
    if len(m) > 1:
        r = re.sub(r'^原名\s*[:：]\s*', '', m[1].strip())
        if r:
            alias = r
    who = g('作者') or g('编纂单位') or g('编纂人员')
    d = dict(name='《%s》' % name, who=who, act='纂' if who else '编',
             ver=g('版本'), pub=(g('出版') + '出版') if g('出版') else '',
             pg=(PGF(g('页码')) + '，影印文件' + SZF(g('大小'))) if g('页码') and g('大小') else (PGF(g('页码')) or ''))
    if alias:
        d['name'] += '（原名《%s》）' % alias
    idx = int(hashlib.md5(name.encode('utf-8')).hexdigest()[:6], 16) % len(C_VAR)
    t = C_VAR[idx] % d
    if not who:
        t = '%(name)s%(ver)s%(pub)s。%(pg)s' % d
    t = re.sub(r'。+', '。', t).replace('。。', '。')
    shu = g('册数')
    hh2 = hashlib.md5(name.encode()).hexdigest()
    tail = FILE_Q[int(hh2[12:18], 16) % len(FILE_Q)]
    if shu:
        tail = tail.rstrip('。') + '，共%s。' % shu
    t = t.rstrip('。') + '。' + tail
    t = re.sub(r'，。', '。', t).replace('，)', ')')
    # 体裁句与分册句：变体轮换，避免全站同句
    genre = classify_genre(name, p.get('category_id'))
    gs = GENRE_Q.get(genre, GENRE_Q['other'])
    t += gs[int(hashlib.md5((name + 'g').encode()).hexdigest()[:6], 16) % len(gs)]
    hh = hashlib.md5(name.encode()).hexdigest()
    subj = SUBJ[int(hh[:6], 16) % len(SUBJ)]
    prov = p.get('province') or ''

    if '%s' in subj and '%d' in subj:
        subj = subj % (prov, p.get('catCount') or 0)
    elif '%s' in subj:
        subj = subj % prov
    t += subj
    return t


def main(nsample=0):
    P = load('products.json'); M = load('product_meta.json'); C = load('product_content.json')
    G = load('intro_grade.json')
    fixed, cache = {}, {}
    for p in P:
        pid = str(p['id'])
        t = plain(C.get(pid, {}).get('html'))
        ch = pick(t)
        cache[pid] = ch
        k, sl = len(ch), {x[0] for x in ch}
        qc = sum(len(x[1]) for x in ch)
        if k >= 4 and len(sl) >= 3 and qc >= 150:
            fixed[pid] = 'A'
        elif k >= 3 and len(sl) >= 2 and qc >= 120:
            fixed[pid] = 'B'
        elif k >= 2 and qc >= 100:
            fixed[pid] = 'B'
        else:
            fixed[pid] = 'C'
    stat = collections.Counter(fixed.values())
    print('分档', dict(stat))
    out = {}
    for p in P:
        pid = str(p['id']); g = fixed[pid]
        meta = M.get(pid, {}); content = C.get(pid, {})
        if g in ('A', 'B'):
            text, spans, k = make_ab(pid, p, meta, content, g)
            if k < 2 or len(text) < 140:
                g = 'C'
                text = c_note(p, meta)
                spans = []
        else:
            text = c_note(p, meta)
            spans = []
        out[pid] = dict(html='<p>%s</p>' % text, paras=[text], src=g, spans=spans)
    json.dump(out, open(BASE + 'product_intro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('落档', dict(collections.Counter(v['src'] for v in out.values())))
    L = [len(re.sub(r'\s', '', ''.join(v['paras']))) for v in out.values()]
    L.sort()
    print('字数 中位', L[len(L)//2], '最小', L[0], '5%分位', L[len(L)//20])
    if nsample:
        for k in list(out)[:nsample]:
            print('---', k, out[k]['src'])
            print(out[k]['paras'][0][:400])

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
