/**
 * 给 style.css / site.js 生成内容指纹，拼在引用地址后面（?v=xxxx）。
 * 这样 CSS/JS 可以放心用一年 immutable 缓存，改版时地址变了会自然失效。
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const FILES = [
  'themes/xianzhi/source/css/style.css',
  'themes/xianzhi/source/js/site.js',
];

hexo.extend.filter.register('before_generate', function () {
  const h = crypto.createHash('md5');
  FILES.forEach(function (f) {
    try {
      h.update(fs.readFileSync(path.join(hexo.base_dir, f)));
    } catch (e) {
      /* 文件不存在就跳过，指纹自然变化 */
    }
  });
  hexo.config.asset_v = h.digest('hex').slice(0, 8);
});
