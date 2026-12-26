# 县志站（xianzhi）说明

把「县志 / 地方志 PDF 目录站」的整站结构复刻进本 Hexo 工程的实现说明。主题独立于原有的 Argon 主题，WordPress 同步脚本（`scripts/wp-sync.js`）保持可用。

- 技术栈：Hexo 7 + EJS 模板 + 原生 CSS/JS（无 jQuery、无构建链）
- 数据驱动：所有书目、资讯、单页、站点文案都在 `source/_data/xianzhi/*.json`
- 输出：纯静态站点，可直接托管到 GitHub Pages / EdgeOne Pages / 任意对象存储

## 1. 页面与 URL 对照

原站是 PHP 动态站（`product.php?id=1769` 这类带参数的地址），静态站无法保留 `?id=` 形式，因此改为等价的目录式地址。对照如下：

| 原站地址 | 本站地址 | 模板 |
| --- | --- | --- |
| `/` | `/` | `index.ejs` |
| `/product_category.php` | `/product_category/`（分页 `/product_category/page/2/`） | `product_list.ejs` |
| `/product_category.php?id=9` | `/product_category/9/`（分页 `/product_category/9/page/2/`） | `product_list.ejs` |
| `/product.php?id=1769` | `/product/1769/` | `product.ejs` |
| `/article_category.php` | `/article_category/` | `article_list.ejs` |
| `/article_category.php?id=1` | `/article_category/1/` | `article_list.ejs` |
| `/article.php?id=3703` | `/article/3703/` | `article.ejs` |
| `/page.php?id=1` | `/about/` | `page.ejs` |
| `/page.php?id=7` | `/notice/` | `page.ejs` |
| `/page.php?id=4` | `/contact/` | `page.ejs` |
| `/?s=唐县` | `/search/?s=唐县` | `search.ejs`（前端检索） |
| 无 | `/404.html` | `404.ejs` |
| `/m`（独立手机版） | —（全站响应式，`手机版` 链接回首页） | 媒体查询 |

页面元素对齐情况：顶部条（手机版 / 收藏本站）、页头 Logo + 搜索框、主导航（含二级下拉）、滚动公告条、首页幻灯片 + 县志展示（4 列）+ 关于本站 + 新闻中心 + 联系卡、左侧分类树（34 个分类，当前项加粗带深色竖条）、面包屑、书目两列列表、分页（总计 / 共 N 页 / 第一页 / 上一页 / 下一页 / 最末页）、书目详情的价格与格式、购买咨询按钮、著录信息块、客服与交易流程提示、上一篇/下一篇、右侧浮动客服、页脚导航与版权。

## 2. 目录结构

```
_config.yml                     # 主题切换（theme: xianzhi）、站点 url / 标题 / 关键词
themes/xianzhi/
  _config.yml                   # 每页条数、首页推荐数、幻灯片、是否显示浮动客服
  layout/
    layout.ejs                  # HTML 骨架，串起所有 partial
    index.ejs                   # 首页
    product_list.ejs            # 书目列表（总目录 / 分类目录，含分页）
    product.ejs                 # 书目详情
    article_list.ejs            # 资讯列表
    article.ejs                 # 文章详情
    page.ejs                    # 单页（关于 / 须知 / 联系）
    search.ejs                  # 站内检索（读 search-index.json）
    404.ejs
    _partial/                   # topbar header nav notice footer pager
                                # breadcrumb product_card sidebar_product
                                # sidebar_article onlineservice
  source/css/style.css          # 版式（980px 定宽 + 响应式断点 1024 / 640）
  source/js/site.js             # 幻灯片、下拉、收藏、浮动客服、检索
  source/images/                # logo、三张幻灯片、关于插画
scripts/xianzhi_generator.js    # 生成所有页面 + search-index.json + sitemap.xml
source/_data/xianzhi/           # 站点数据（见第 3 节）
source/images/cover/            # 书目封面占位图（SVG，程序生成）
tools/
  scrape_catalog.py             # 采集书目著录字段（可选，用于扩充目录）
  build_seed_data.py            # 著录 → products.json + 封面
  build_content.py              # 站点文案 / 单页 / 资讯 / 幻灯片配置
```

## 3. 数据格式

### 3.1 `products.json`（书目）

```json
{
  "id": 1769,
  "name": "唐县志",
  "title": "唐县志PDF下载",
  "category_id": 9,
  "province": "河北",
  "price": "10.00",
  "format": "PDF 电子版",
  "cover": "/images/cover/1769.svg",
  "summary": "河北·1999·PDF 电子影印版·18.9MB",
  "meta": {
    "书名": "唐县志",
    "作者": "河北省唐县地方志编纂委员会编",
    "出版时间": "1999",
    "丛书": "河北人民出版社",
    "书籍格式": "PDF",
    "书籍大小": "18.9MB",
    "书籍清晰度": "清晰版",
    "书籍完整性": "完整"
  },
  "intro": ["段落 1", "段落 2", "段落 3"]
}
```

`meta` 的键名会原样出现在详情页的著录信息块里，键的顺序即显示顺序；空值自动隐藏该行。想加「页数」「册数」「版本」等字段，直接在 `meta` 里加键即可，无需改模板。

`intro` 是详情页的介绍段落数组。当前是模板化文案（由书名、省份、年份生成），可在 `tools/build_seed_data.py` 的 `intro_paras()` 里改，或直接改 JSON。

### 3.2 `categories.json`

```json
[{ "id": 9, "name": "河北", "total": 594 }]
```

`id` 决定分类页地址 `/product_category/<id>/`；顺序即左侧分类树的顺序；`total` 是原站目录规模，仅作展示数据源，列表分页以 `products.json` 的实际条数为准。

### 3.3 `articles.json` / `article_categories.json`

```json
{ "id": 3800, "title": "…", "category_id": 2, "date": "2026-12-20",
  "views": 1163, "desc": "列表摘要", "content": "<p>正文 HTML</p>" }
```

`content` 支持完整 HTML（段落、列表、图片、引用）。排序按 `date` 倒序。

### 3.4 `pages.json` / `site.json`

`pages.json` 的 `slug` 决定地址（`about` / `notice` / `contact`），`content` 为 HTML。
`site.json` 管站点名、关键词、描述、公告条文字、客服微信/QQ/邮箱、地址、备案号、交易流程、导航（含 `key` 用于高亮当前栏目）。

## 4. 日常维护

| 要做的事 | 改哪里 |
| --- | --- |
| 改站名、公告、客服号、备案号 | `source/_data/xianzhi/site.json` |
| 加一部书目 | 往 `products.json` 加一条，封面放 `source/images/cover/<id>.svg`（或 jpg/png） |
| 换真实封面 | 见「4.1 接入自己的封面图」 |
| 加一个省份 | `categories.json` 加一条，再放书目 |
| 发一篇资讯 | `articles.json` 加一条 |
| 改「下载须知 / 关于本站 / 联系我们」 | `pages.json` |
| 换幻灯片 | 图片放 `themes/xianzhi/source/images/`，改 `themes/xianzhi/_config.yml` 的 `slides` |
| 每页条数 | `themes/xianzhi/_config.yml` 的 `page_size`（默认 20，与原站一致） |

改完执行：

```bash
npm run clean && npm run build     # 输出到 public/
npm run server                     # 本地预览 http://localhost:4000
```

### 4.1 接入自己的封面图

仓库里 998 张封面是 `tools/build_seed_data.py` 按书名生成的 SVG 占位图（每张 1.4KB）。换成真实封面只需一条命令：

```bash
# 1) 把图片放进任意目录，文件名以书目 id 开头：1769.jpg、1769_唐县志.jpg、1769-cover.png 都行
#    书籍 id 就是详情页地址里的数字：/product/1769/ → 1769
# 2) 转换 + 生成缩略图 + 回写 products.json
python3 tools/import_covers.py --src ~/covers
# 可选参数：--size 700（详情页长边）--thumb 180（列表缩略图宽）--quality 80
# 3) 重新构建
npm run clean && npm run build
```

脚本会输出 `source/images/cover/<id>.jpg`（详情页用）和 `source/images/cover/thumb/<id>.jpg`（列表用，避免列表页加载大图），并把 `products.json` 的 `cover` / `thumb` 字段指过去；文件名对不上 id 的会被列出来。

没有图片的书目会继续用占位图，可以分批导入。封面扫描件、设计稿等素材请自备并确认授权——仓库的采集脚本只取书目著录字段，不下载第三方站点的图片。

## 5. 采集脚本（可选）

`tools/scrape_catalog.py` 只采集**书目著录字段**（书名、作者、编纂单位、版本、出版时间、册卷、文件大小、清晰度、完整性），用于把目录一次性铺满；不采集介绍正文、不下载封面图片。

```bash
# 每个分类抓 3 页列表（每页 10 条）
python3 tools/scrape_catalog.py --out source/_data/xianzhi --pages 3
# 只补详情（不重抓列表），并追加指定书目
python3 tools/scrape_catalog.py --out source/_data/xianzhi --details-only --add-ids 1769
# 整理成 products.json 并生成封面占位图
python3 tools/build_seed_data.py
# 换成自己的真实封面（见 4.1）
python3 tools/import_covers.py --src ~/covers
```

当前仓库内的数据：34 个分类、998 部书目（其中 91 部带完整著录字段：作者/册卷/大小/清晰度等），13 篇示例资讯。

## 6. 部署

- **GitHub Pages**：`npm run build` 后把 `public/` 推到 `gh-pages` 分支；或在仓库 Settings → Pages 里选 Actions 自行加工作流。404 需要 `404.html`（已生成）。
- **EdgeOne Pages / Vercel / Netlify**：构建命令 `npm run build`，输出目录 `public`。
- **对象存储 + CDN**：`public/` 整目录上传即可，注意把 404 指向 `404.html`。
- 上线前把 `_config.yml` 的 `url`、`site.json` 的 `beian` / `address` 改成真实信息，并替换 `logo.svg`、幻灯片与封面。
- 静态资源建议开长缓存（CSS/JS/图片 `Cache-Control: public, max-age=31536000, immutable`，HTML 短缓存）；首页只有 24 个请求、约 70KB，瓶颈通常在建站平台的响应时间，而不在页面体积。

## 7. 与原站的差异（必读）

1. **地址形式**：PHP 的 `?id=` 参数改为目录式静态地址，见第 1 节对照表；如需保留旧链接，可在托管侧加 301 规则。
2. **目录数据**：只采用了事实性著录字段（书名、卷数、纂修者、版本、出版年、价格、分类）。原站的介绍文案、封面扫描件属于原站内容，未复制；详情页正文为本站模板文案，封面默认为程序生成的占位图，可用 `tools/import_covers.py` 换成自己的图（见 4.1）。
3. **资讯**：文章为示例稿件（原创撰写），结构与栏目对齐原站，正文需替换为运营方自己的内容。
4. **手机版**：原站是 `/m` 独立模板，这里改为全站响应式；`手机版` 链接指向首页。
5. **统计/推广代码**：原站的 CNZZ、百度推送等第三方代码未迁入，如需统计请自行加。
