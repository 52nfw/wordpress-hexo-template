#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""百度搜索资源平台「普通收录-API 推送」（需站点 token）。

准备：
1. 百度搜索资源平台（ziyuan.baidu.com）验证 blog.fzwo.cn，拿到 token；
2. 把 token 写入环境变量 BAIDU_TOKEN，或写入仓库根目录 baidu.token（已 gitignore）。

用法：
  BAIDU_TOKEN=xxxx python3 tools/baidu_push.py          # 推送 sitemap 里全部 URL
  BAIDU_TOKEN=xxxx python3 tools/baidu_push.py latest 50 # 只推前 50 条
限制：单次最多 10000 条，单站每天配额以平台显示为准（通常 10 万条/天）。
"""
import json, os, re, sys, urllib.parse, urllib.request

SITE = 'https://blog.fzwo.cn'
ENDPOINT = 'http://data.zz.baidu.com/urls?site={}&token={}&type=daily'


def token():
    t = os.environ.get('BAIDU_TOKEN', '').strip()
    if not t and os.path.exists('baidu.token'):
        t = open('baidu.token').read().strip()
    return t


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (baidu-push)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def urls():
    idx = fetch(SITE + '/sitemap.xml')
    out = []
    for part in re.findall(r'<loc>(.*?)</loc>', idx):
        out += re.findall(r'<loc>(.*?)</loc>', fetch(part))
    return out


def main():
    t = token()
    if not t:
        print('缺少 BAIDU_TOKEN（或 baidu.token 文件）')
        return 1
    allurls = urls()
    if len(sys.argv) > 2:
        allurls = allurls[: int(sys.argv[2])]
    body = '\n'.join(allurls).encode()
    req = urllib.request.Request(
        ENDPOINT.format(urllib.parse.quote(SITE, safe=''), t),
        data=body,
        headers={'Content-Type': 'text/plain', 'User-Agent': 'curl/8'},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.status, r.read().decode('utf-8', 'replace'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
