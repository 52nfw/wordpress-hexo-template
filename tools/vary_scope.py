# -*- coding: utf-8 -*-
"""门类枚举子集化：降低「九门类全列」模板句的全站同质度。

原文模板：X志详细记录了X的历史沿革、行政区划、…、民俗宗教等X相关内容。
处理：按页取 4—6 个门类（保持原顺序，不跳序）、换 4 种述语、收尾改「等门类/等方面」。
只做删减与换词，不新增原文没有的门类，不动其他句子。
"""
import json, re, hashlib

B = 'source/_data/xianzhi/'
VERB = ['记载', '记述', '记录', '载录']
TAIL = ['等门类', '等方面', '等项', '等内容']
ENUM = re.compile(r'(?:详细)?(?:记载|记述|记录|志载|载录)了?(.+?)(?:等[^，。]{0,10})?相关内容')
SPLIT = re.compile(r'、')


def vary(sentence, pid):
    m = ENUM.search(sentence)
    if not m:
        return sentence
    head, body = sentence[:m.start()], m.group(1)
    parts = [x.strip() for x in SPLIT.split(body) if x.strip()]
    if len(parts) < 4:
        return sentence
    h = int(hashlib.md5((str(pid) + 'v').encode()).hexdigest(), 16)
    k = 4 + h % 3
    if k >= len(parts):
        pick = parts
    else:
        # 等间隔取 k 个，保持原顺序，避免跳序造成语义错乱
        step = len(parts) / k
        pick = [parts[min(len(parts) - 1, int(i * step))] for i in range(k)]
        pick = list(dict.fromkeys(pick))
    verb = VERB[(h >> 3) % len(VERB)]
    tail = TAIL[(h >> 5) % len(TAIL)]
    return f'{head}{verb}{"、".join(pick)}{tail}。'


def main():
    C = json.load(open(B + 'product_content.json', encoding='utf-8'))
    n = 0
    for k, v in C.items():
        h = v.get('html') or ''
        if not h or '相关内容' not in h:
            continue
        parts = re.split(r'(<[^>]+>)', h)
        hit = False
        for i, p in enumerate(parts):
            if i % 2 == 1 or not p.strip():
                continue
            out = []
            for s in re.split(r'(?<=[。！？])', p):
                ns = vary(s, k) if '相关内容' in s else s
                if ns != s:
                    hit = True
                out.append(ns)
            parts[i] = ''.join(out)
        if hit:
            v['html'] = ''.join(parts)
            n += 1
    json.dump(C, open(B + 'product_content.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('子集化页面 %d' % n)


if __name__ == '__main__':
    main()
