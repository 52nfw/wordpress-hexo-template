#!/usr/bin/env node
/**
 * CI 里 hexo generate 默认并发 = Infinity，构建容器 fd 上限低时会报
 * EMFILE: too many open files，导致 EdgeOne Pages 构建失败。
 * 这里在 npm install 之后把默认并发降到 40（不提命令行参数也能生效）。
 */
const fs = require('fs');
const path = require('path');

const target = path.join(__dirname, '..', 'node_modules', 'hexo', 'dist', 'plugins', 'console', 'generate.js');

try {
  if (!fs.existsSync(target)) {
    console.log('[patch-hexo] hexo 未安装，跳过');
    process.exit(0);
  }
  let code = fs.readFileSync(target, 'utf8');
  if (code.includes("parseFloat(concurrency || '40')")) {
    console.log('[patch-hexo] 已是 40 并发，跳过');
    process.exit(0);
  }
  code = code.replace("parseFloat(concurrency || 'Infinity')", "parseFloat(concurrency || '40')");
  fs.writeFileSync(target, code);
  console.log('[patch-hexo] 默认并发已改为 40，避免 EMFILE');
} catch (e) {
  console.log('[patch-hexo] 跳过：' + e.message);
}
