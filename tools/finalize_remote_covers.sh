#!/bin/bash
# 全部封面转图床后：重建数据 → 删除本地大图 → 生成 → 报表
set -e
cd "$(dirname "$0")/.."
python3 tools/build_seed_data.py
python3 - <<'PY'
import json, os, glob
prods = json.load(open('source/_data/xianzhi/products.json', encoding='utf-8'))
remote = [p for p in prods if str(p['cover']).startswith('http')]
print(f'远端封面 {len(remote)}/{len(prods)}')
if len(remote) == len(prods):
    n = 0
    for f in glob.glob('source/images/cover/*.jpg') + glob.glob('source/images/cover/thumb/*.jpg'):
        os.remove(f); n += 1
    print(f'删除本地封面 {n} 个')
else:
    print('仍有本地封面，跳过删除')
PY
npx hexo clean > /dev/null 2>&1
npx hexo generate > /tmp/gen.log 2>&1
tail -2 /tmp/gen.log
echo -n 'public 文件数: '; find public -type f | wc -l
echo -n 'public 体积: '; du -sh public | cut -f1
