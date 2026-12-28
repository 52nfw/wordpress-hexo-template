#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IndexNow 提交（必应/Bing、Yandex、Naver 共用同一协议）。

用法：
  python3 tools/indexnow.py                # 提交 sitemap 里的全部 URL
  python3 tools/indexnow.py --changed 20   # 只提交最近 20 条（改版后常用）
前置：站点根目录已放 <key>.txt（内容与文件名一致），构建后随静态站一起部署。
"""
import json, sys, re, time, urllib.request

SITE = 'https://blog.fzwo.cn'
KEY = open('indexnow.key').read().strip() if __import__('os').path.exists('indexnow.key') else None
ENDPOINT = 'https://api.indexnow.org/indexnow'
BATCH = 10000


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (indexnow)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def urls_from_sitemaps():
    idx = fetch(SITE + '/sitemap.xml')
    parts = re.findall(r'<loc>(.*?)</loc>', idx)
    out = []
    for p in parts:
        xml = fetch(p)
        out += re.findall(r'<loc>(.*?)</loc>', xml)
    return out


def submit(urls, key):
    body = json.dumps({
        'host': SITE.split('//')[1],
        'key': key,
        'keyLocation': f'{SITE}/{key}.txt',
        'urlList': urls,
    }).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={
        'Content-Type': 'application/json; charset=utf-8',
        'User-Agent': 'Mozilla/5.0 (indexnow)',
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read().decode('utf-8', 'replace')[:200]


def main():
    key = KEY
    if not key:
        # 从站点根目录探测 key 文件名
        import os
        for f in os.listdir('source'):
            if re.fullmatch(r'[0-9a-f]{32}', f[:-4] if f.endswith('.txt') else ''):
                key = f[:-4]
                break
    urls = urls_from_sitemaps()
    if '--changed' in sys.argv:
        n = int(sys.argv[sys.argv.index('--changed') + 1])
        urls = urls[:n]
    print('待提交', len(urls), '条，key', key)
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        status, msg = submit(part, key)
        print('批次', i // BATCH + 1, status, msg)
        time.sleep(1)


if __name__ == '__main__':
    main()
