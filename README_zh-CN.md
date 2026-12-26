# 提升 WordPress 站点访问速度：结合 Hexo 部署到 EdgeOne Pages

此示例演示如何把 WordPress 站点部署到 EdgeOne Pages 上，提升访问速度。

此示例基于 [Hexo-Theme-Argon](https://github.com/solstice23/hexo-theme-argon) 开发，集成了 WordPress 作为CMS。

## 部署

[![使用 EdgeOne Pages 部署](https://cdnstatic.tencentcs.com/edgeone/pages/deploy.svg)](https://console.cloud.tencent.com/edgeone/pages/new?from=github&template=wordpress-hexo-template)

完成下面准备工作，填入您的的 WordPress 站点地址作为环境变量，即可部署，例如：https://xxx.com

## 本地开发

```sh
# Install dependencies
npm i

# Local debugging
WP_URL=https://your.site.url node scripts/wp-sync.js && hexo serve
```

## 县志站模板（theme: xianzhi）

仓库内新增了一套「县志 / 地方志 PDF 目录站」模板，复刻了 首页、书目总目录、分类目录（34 个分类）、书目详情、资讯列表、文章详情、单页（关于/须知/联系）、站内检索、404 的完整结构与版式，数据全部由 `source/_data/xianzhi/*.json` 驱动。

- 主题目录：`themes/xianzhi/`
- 页面生成器：`scripts/xianzhi_generator.js`（同时输出 `search-index.json` 与 `sitemap.xml`）
- 详细说明（URL 对照、数据格式、维护方式、部署）：[docs/xianzhi.md](docs/xianzhi.md)

原有 Argon 主题与 `scripts/wp-sync.js` 仍然保留：把 `_config.yml` 的 `theme` 改回 `argon` 即可切回 WordPress 同步方案。

```sh
npm i
npm run build     # 生成静态站到 public/
npm run server    # 本地预览
```
