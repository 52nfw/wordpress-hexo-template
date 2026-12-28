#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把图床的 302 短链解析成 files.superbed.cn 直链，省掉每张封面一次跨域跳转。

背景：源码封面统一是 https://pic1.imgdb.cn/i/<id>.jpg，每次访问 302 到
https://files.superbed.cn/proxy/<hash>。实测（2026-12-29）：
  302 链路 TTFB ≈ 0.68s，直链 TTFB ≈ 0.35s；同页 10 张封面 imgAvg 697ms → 390ms。
所以构建时批量解析一次并缓存，静态页直接引用直链。

用法：
  python3 tools/resolve_cover_urls.py            # 增量解析，已有记录跳过
  python3 tools/resolve_cover_urls.py --refresh  # 强制重解析全部
产物：source/_data/xianzhi/cover_final.json  {"<pic1 url>": "<files url>"}
"""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'source/_data/xianzhi/products.json')
OUT = os.path.join(ROOT, 'source/_data/xianzhi/cover_final.json')
WORKERS = 64

lock = threading.Lock()
done = 0
fail = 0


def load_map():
    if os.path.exists(OUT):
        try:
            return json.load(open(OUT, encoding='utf-8'))
        except Exception:
            return {}
    return {}


def collect():
    items = json.load(open(SRC, encoding='utf-8'))
    urls = []
    seen = set()
    for p in items:
        for k in ('cover', 'thumb'):
            u = p.get(k) or ''
            if 'imgdb.cn' in u and u not in seen:
                seen.add(u)
                urls.append(u)
    return urls


def resolve(sess, url):
    for _ in range(2):
        try:
            r = sess.head(url, allow_redirects=True, timeout=20)
            if r.status_code == 200 and r.url and r.url != url:
                host = urlparse(r.url).netloc
                if host.endswith('superbed.cn'):
                    return r.url
            if r.status_code == 200 and r.url == url:
                return ''  # 不再跳转，保持原样
        except Exception:
            pass
    return None


def main():
    refresh = '--refresh' in sys.argv
    mapping = {} if refresh else load_map()
    urls = [u for u in collect() if u not in mapping]
    total = len(urls)
    print(f'待解析 {total} 张，已缓存 {len(mapping)} 张', flush=True)
    if not urls:
        print('无需解析')
        return

    sess = requests.Session()
    sess.headers.update({'User-Agent': 'Mozilla/5.0 (cover-resolver)'})
    adapter = requests.adapters.HTTPAdapter(pool_connections=WORKERS, pool_maxsize=WORKERS, max_retries=0)
    sess.mount('https://', adapter)

    def task(u):
        global done, fail
        res = resolve(sess, u)
        with lock:
            if res is None:
                fail += 1
            else:
                mapping[u] = res
            done += 1
            if done % 250 == 0:
                print(f'{done}/{total} 失败{fail}', flush=True)
                json.dump(mapping, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(task, urls))

    json.dump(mapping, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    hit = sum(1 for v in mapping.values() if v)
    print(f'完成：映射 {len(mapping)} 条，其中直链 {hit} 条，失败 {fail}')


if __name__ == '__main__':
    main()
