# -*- coding: utf-8 -*-
"""把正文图的书影地址收敛到图床直链。

原映射 content_img_urls.json 里存的是 imgdb 短链，imgdb 现在对每张图返回 302，
跳到 files.superbed.cn/proxy/<token>——也就是图片本体在 Superbed。浏览器要多走一跳，
40 张图的页面光跳转就多花几十秒。这个脚本按 302 的 Location 把映射改成 Superbed 直链，
保留原始 imgdb 地址做备份，断点续跑。
"""
import argparse, json, os, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'source', '_data', 'xianzhi', 'content_img_urls.json')
BAK = os.path.join(ROOT, 'tools', '.state', 'content_img_urls.bak.json')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122 Safari/537.36'}


def location(url, retries=2):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA, method='HEAD')
            op = urllib.request.build_opener(urllib.request.HTTPHandler)
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k):
                    return None
            op = urllib.request.build_opener(NoRedirect)
            r = op.open(req, timeout=15)
            return r.geturl() if r.status == 200 else None
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                return e.headers.get('Location')
            if i == retries - 1:
                return None
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(0.6 * (i + 1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    M = json.load(open(MAP, encoding='utf-8'))
    if not os.path.exists(BAK):
        json.dump(M, open(BAK, 'w', encoding='utf-8'), ensure_ascii=False)
    todo = [(k, v) for k, v in M.items() if 'imgdb.cn' in v]
    if a.limit:
        todo = todo[:a.limit]
    print('待解析 %d / 总 %d' % (len(todo), len(M)), flush=True)
    lock, done, hit = threading.Lock(), [0], [0]

    def work(kv):
        k, v = kv
        loc = location(v)
        with lock:
            done[0] += 1
            if loc and 'superbed.cn/proxy' in loc:
                M[k] = loc
                hit[0] += 1
            if done[0] % 200 == 0:
                print('%d/%d 已转直链 %d' % (done[0], len(todo), hit[0]), flush=True)
                json.dump(M, open(MAP, 'w', encoding='utf-8'), ensure_ascii=False)
        return loc

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(work, todo))
    json.dump(M, open(MAP, 'w', encoding='utf-8'), ensure_ascii=False)
    print('完成：转直链 %d 条，用时 %.1f 分钟' % (hit[0], (time.time() - t0) / 60))


if __name__ == '__main__':
    main()
