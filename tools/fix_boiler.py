# -*- coding: utf-8 -*-
"""清除 C 档模板套话；分册型（套书）改为真实分册目录。幂等，可重复执行。"""
import json, re
B = 'source/_data/xianzhi/'
TM = re.compile(r'(地方志乘体例相沿[^。]*。|方志一体，例分门类[^。]*。|本馆按地域编次[^。]*。|本馆藏书按省分册[^。]*。|该分册收录\d+部[^。]*。|同省同类之书尚有多部[^。]*。|同类文献[^。]*。|旧志多按门类排纂[^。]*。|此类志乘多以疆域[^。]*。|志体尚实[^。]*。|同省所收诸书[^。]*。|可与本馆[^。]*。|参照查阅|一并检索|志书以地为经[^。]*。|方志的编纂[^。]*。|书中分门系事[^。]*。|体例相沿[^。]*。)')

def volumes(t):
    """从分册清单提取：[(编号,分册名)]"""
    out = []
    for m in re.finditer(r'([A-Z]{1,4}\d{3,6})[.．]\s*([^。]+?)\.pdf', t):
        name = re.sub(r'^[^ ]*\s*', '', m.group(2)).strip()
        name = re.sub(r'\s+', '、', name)
        if name: out.append(name)
    return out

def main():
    I = json.load(open(B + 'product_intro.json', encoding='utf-8'))
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    P = {str(p['id']): p for p in json.load(open(B + 'products.json', encoding='utf-8'))}
    n_tm = n_vol = n_empty = 0
    for k in I:
        t = re.sub(r'<[^>]+>', '', (C.get(k, {}) or {}).get('html', '') or '')
        vs = volumes(t)
        name = re.split(r'[|｜]', P.get(k, {}).get('name', ''))[0].strip()
        if len(vs) >= 3:
            seen, uniq = set(), []
            for v in vs:
                if v in seen: continue
                seen.add(v); uniq.append(v)
            body = '%s按门类分册，计有%s等%d种。' % (name, '、'.join(uniq), len(uniq))
            I[k]['html'] = '<p>%s</p>' % body
            I[k]['src'] = 'vol'
            n_vol += 1
            continue
        h = I[k].get('html', '') or ''
        new = TM.sub('', h)
        new = re.sub(r'<p>\s*</p>', '', new)
        new = re.sub(r'[，]{2,}', '，', new)
        new = re.sub(r'。{2,}', '。', new)
        if new != h:
            n_tm += 1
        txt = re.sub(r'<[^>]+>', '', new).strip()
        if len(txt) < 12:
            I[k]['html'] = ''
            n_empty += 1
        else:
            I[k]['html'] = new
    json.dump(I, open(B + 'product_intro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('清模板 %d 条；分册型重写 %d 条；清空 %d 条' % (n_tm, n_vol, n_empty))

if __name__ == '__main__':
    main()
