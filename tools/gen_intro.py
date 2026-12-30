# -*- coding: utf-8 -*-
"""按素材分档重排内容介绍。

A 档（正文 >300 字）：抽句重排，只搬原文事实，改连接词与句序。
B 档（正文 1—300 字）：只有一两句记载范围，用「时代+地域+体裁+范围」四槽句式重写，
    每槽 8 种句法 × 3 种版式，逐条轮换以拉开结构指纹。
C 档（无正文）：不动，保持只展示书影。

铁律：
  * 不复述著录字段（作者/版本/出版/卷册/页码），这些由著录块承担；
  * 不新增原文没有的事实，不写评述性空话（黑名单整句/整词剔除）；
  * 图片一律留在文字之后。
"""
import json, re, hashlib

B = 'source/_data/xianzhi/'
FIG = re.compile(r'<figure.*?</figure>', re.S)
TAG = re.compile(r'<[^>]+>')
PRAISE = ['优秀代表', '奠定', '影响深远', '为数不多', '被誉为', '堪称', '彰显', '展现', '承载',
          '深厚', '悠久', '翔实', '全面系统', '图文并茂', '不可多得', '佳作', '瑰宝', '珍品']
DYN = {'光绪': '清', '宣统': '清', '乾隆': '清', '嘉庆': '清', '道光': '清', '咸丰': '清',
       '同治': '清', '康熙': '清', '雍正': '清', '正德': '明', '嘉靖': '明', '万历': '明',
       '天启': '明', '崇祯': '明', '民国': '民国'}
GENRE = ['乡土志', '场志', '校志', '厂志', '校史', '纪事', '纪要', '图经', '志', '史', '录', '谱', '乘']


def plain(h):
    return re.sub(r'\s+', ' ', TAG.sub(' ', h or '')).strip()


def sents(t):
    return [s.strip() for s in re.split(r'(?<=[。！？])', t) if len(s.strip()) >= 8]


def has_praise(s):
    if any(w in s for w in PRAISE):
        return True
    if '详细记载了' in s and '相关内容' in s:  # 原站模板句
        return True
    if re.search(r'如果您|联系客服|购买电子版|纸质版|收藏价值|不是纸质书', s):
        return True
    return False


def parse_name(nm):
    n = re.sub(r'[（(](?:全|[\d、\-—]+册)[)）]', '', nm or '').strip()
    n = n.split(' ')[0]  # 长名多为「书名 卷数 纂者 版本」，主书名在第一段
    dynasty = ''
    n2 = n
    for k in sorted(DYN, key=len, reverse=True):
        if n.startswith(k):
            dynasty = DYN[k]
            n2 = n[len(k):]
            n2 = re.sub(r'^(?:时期|年间|朝|代)', '', n2)
            break
    genre = '志'
    for g in GENRE:
        if n2.endswith(g):
            genre = g
            n2 = n2[:-len(g)]
            break
    place = n2.strip()
    return dynasty, place, genre


S1 = [  # 时代 + 体裁
    lambda d, p, g: f'《{p}{g}》成于{d}代' if d else f'《{p}{g}》属{g}类文献',
    lambda d, p, g: f'这是一部{d}{p}{g}' if d else f'这是一部{p}{g}',
    lambda d, p, g: f'{p}{g}成书于{d}代' if d else f'{p}{g}为旧志之一种',
    lambda d, p, g: f'《{p}{g}》成于{d}时' if d else f'《{p}{g}》系{g}书',
    lambda d, p, g: f'本{g}成于{d}时' if d else f'本{g}为旧本',
]
S2 = [  # 记述范围
    lambda r: f'所记以{r}为主',
    lambda r: f'内容分述{r}',
    lambda r: f'记述范围涉及{r}',
    lambda r: f'全书按门类载录{r}',
    lambda r: f'举凡{r}，均有涉及',
    lambda r: f'篇目围绕{r}展开',
]
S3 = [  # 收束（只描述文献性质，不写著录）
    lambda: '可供查考一地旧事。',
    lambda: '是了解当地旧况的基础材料。',
    lambda: '其间建置、人物、艺文诸事可据此检索。',
    lambda: '所存记载对地方史研究有参考之用。',
    lambda: '原书为旧志通行体例，检索时宜先看目录。',
]


def scope_from(text):
    """从原文抓「记载范围」短语；抓不到返回空串。"""
    m = re.search(r'(?:记载|记述|记录|志载|详载|载录)了?([^。]{6,80}?)(?:等[^。]{0,12}?)?相关内容', text)
    r = m.group(1) if m else ''
    if not r:
        m = re.search(r'(?:记载|记述|记录)了?([^。]{6,80})', text)
        r = m.group(1) if m else ''
    return re.sub(r'(?:的|等)$', '', r.strip())


def enum_trim(r, pid):
    parts = [x.strip() for x in re.split(r'[、]', r) if x.strip()]
    if len(parts) < 6:
        return r
    h = int(hashlib.md5((str(pid) + 'e').encode()).hexdigest(), 16)
    k = 4 + h % 3
    idx, used = [], set()
    for i in range(k):
        j = (h >> (i * 5)) % len(parts)
        while j in used:
            j = (j + 1) % len(parts)
        used.add(j)
        idx.append(j)
    return '、'.join(parts[j] for j in idx)


def pick(nums, n, k):
    h = int(hashlib.md5(str(nums).encode()).hexdigest(), 16)
    out = []
    for i in range(k):
        out.append((h >> (i * 7)) % n)
    return out


def build_b(pid, name, text):
    d, p, g = parse_name(name)
    r = scope_from(text)
    if not r:            # 原文没有可搬的范围描述，就不写，避免编造
        return None
    i1, i2, i3 = pick(pid, len(S1), 3)
    j1, j2 = pick(pid + 'y', len(S2), 2)
    body = S1[i1](d, p, g) + '，' + S2[j1](enum_trim(r, pid)) + '。'
    mode = int(hashlib.md5((str(pid) + 'm').encode()).hexdigest(), 16) % 3
    if mode == 1:
        body += S1[i2](d, p, g) + '，' + S2[j2](r) + '。'
    elif mode == 2:
        body += S3[i3]()
    return body


def build_a(pid, name, text):
    ss = [re.sub(r'^[一二三四五六七八九十]+[、.．]\s*', '', s) for s in sents(text)]
    ss = [s for s in ss if not has_praise(s) and len(s) >= 12]
    if not ss:
        return build_b(pid, name, text)
    key = []
    for s in ss:
        score = 0
        if re.search(r'(上限|下限|断限|起于|止于|截至)', s):
            score += 3
        if re.search(r'\d+\s*(篇|章|节|卷|册|万字|年)', s):
            score += 2
        if re.search(r'(体例|凡例|编|门类|分志)', s):
            score += 2
        if re.search(r'(沿革|建置|境域|疆域|辖)', s):
            score += 1
        key.append((score, -len(s), s))
    key.sort(reverse=True)
    d, p, g = parse_name(name)
    out = [S1[pick(pid, len(S1), 1)[0]](d, p, g) + '。']
    seen = plain(' '.join(out))
    used = 0
    for _, _, s in key:
        if used >= 3:
            break
        core = s[:14]
        if core in seen:          # 与首句或已选内容重复就跳过
            continue
        if len(s) > 120:
            s = s[:118] + '。'
        out.append(s)
        seen += s[:14]
        used += 1
    return ''.join(out) if used else (build_b(pid, name, text) or text)


def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    P = {str(p['id']): p for p in json.load(open(B + 'products.json', encoding='utf-8'))}
    n_a = n_b = n_c = 0
    for k, v in C.items():
        h = v.get('html') or ''
        figures = FIG.findall(h)
        text = plain(FIG.sub(' ', h))
        L = len(re.sub(r'\s', '', text))
        if L == 0:
            n_c += 1
            continue
        name = P.get(k, {}).get('name', '')
        if L > 120:
            body = build_a(k, name, text)
            n_a += 1
        else:
            body = build_b(k, name, text)
            if body is None:
                n_c += 1
                continue          # 原文没有可搬事实，保留原句不动
            n_b += 1
        v['html'] = body + (''.join(figures) if figures else '')
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('A档 %d，B档 %d，C档(未动) %d' % (n_a, n_b, n_c))


if __name__ == '__main__':
    main()
