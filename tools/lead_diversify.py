# -*- coding: utf-8 -*-
"""P0-3 首句去同质：把 100% 的「《书名》…」开头拆成 6 类，控制单一模式占比。
可重复执行（幂等）：读 lead_mode.json 标记已完成条目，中断后重跑只处理未完成的。
"""
import json, re, sys, hashlib, os
B = 'source/_data/xianzhi/'
ST = 'tools/.state/lead_mode.json'

def load(n): return json.load(open(B + n, encoding='utf-8'))

def strip_tag(h):
    return re.sub(r'<[^>]+>', '', h or '')

def mode_of(rest, has_subject_after):
    r = rest.strip('，。； ')
    if not r: return 'A'
    if re.match(r'^(为|系|是|乃)', r): return 'A'
    if re.match(r'^(1[5-9]\d{2}|20\d{2})', r) or re.match(r'^[（(]?1[5-9]\d{2}', r): return 'B'
    if re.match(r'^(上限|下限|记事|断限|时间|记载时限)', r): return 'C'
    if re.match(r'^(全书|共|分|设|志分|本志分)', r): return 'E'
    if has_subject_after and len(r) >= 18: return 'F'
    return 'A'

def split_first(t):
    m = re.match(r'^《([^》]{1,60})》\s*([，。；、]?)(.*)$', t, re.S)
    if not m: return None
    return m.group(1), m.group(2), m.group(3)

def process(pid, html, name):
    t = html or ''
    par = re.findall(r'<p>(.*?)</p>', t, re.S)
    if not par: return html, 'A', 0
    first = strip_tag(par[0])
    sp = split_first(first)
    if not sp: return html, 'A', 0
    book, sep, rest = sp
    m = mode_of(rest, True)
    if m == 'A' or len(re.sub(r'[^\u4e00-\u9fa5]', '', rest)) < 16:
        # 保留书名，但把「《X》，」改成「《X》」直连，避免千篇一律的逗号句
        newfirst = '《%s》%s' % (book, rest.lstrip('，'))
        return t.replace(par[0], newfirst, 1), 'A', 0
    newfirst = rest.strip('，')
    if not newfirst.endswith(('。', '；')):
        newfirst += '。'
    out = t.replace(par[0], newfirst, 1)
    return out, m, 1

def main(limit=4000):
    I = load('product_intro.json')
    P = {str(p['id']): p for p in load('products.json')}
    done = json.load(open(ST, encoding='utf-8')) if os.path.exists(ST) else {}
    n = 0
    for pid in I:
        if pid in done: continue
        if n >= limit: break
        html, m, changed = process(pid, I[pid].get('html', ''), P.get(pid, {}).get('name', ''))
        I[pid]['html'] = html
        I[pid]['lead_mode'] = m
        done[pid] = m
        n += 1
    json.dump(I, open(B + 'product_intro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(done, open(ST, 'w', encoding='utf-8'), ensure_ascii=False)
    import collections
    c = collections.Counter(done.values())
    tot = len(done)
    print('已处理 %d / %d' % (tot, len(I)))
    for k in sorted(c):
        print('  %s %5d  %4.1f%%' % (k, c[k], c[k] * 100.0 / tot))
    return tot, len(I)

if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4000)
