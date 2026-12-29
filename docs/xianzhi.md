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
  scrape_full.py                # 全量采集：列表 → 详情著录 → 封面原图（--step 断点续跑）
  scrape_catalog.py             # 早期版本，按分类前若干页采集（保留备用）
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

`intro` 是详情页的介绍段落数组（4 段：版本著录 / 内容范围 / 用途 / 电子版说明），由 `tools/build_seed_data.py` 生成，规则见「4.3 详情页文案」。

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
| 加一部书目 | 往 `products.json` 加一条（或改 `products.raw.json` 后重跑 `tools/build_seed_data.py`），封面放 `source/images/cover/<id>.jpg` |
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

### 4.1 封面图

仓库内 10,525 张封面全部来自源站原图（`tools/scrape_full.py --step cover` 抓取），统一处理成两个尺寸：

| 用途 | 路径 | 规格 |
| --- | --- | --- |
| 详情页 | `source/images/cover/<id>.jpg` | 长边 ≤ 320px，JPEG q74，约 15KB |
| 列表/检索缩略图 | `source/images/cover/thumb/<id>.jpg` | 135×135 白底正方，约 4KB |

原图缓存在 `covers_raw/`（已 gitignore，不进仓库也不发布），需要重新生成成品时：

```bash
python3 tools/fetch_covers.py --workers 8        # 抓取/补齐原图，已存在自动跳过
python3 tools/import_covers.py --src covers_raw --size 420 --quality 78 --thumb 140
```

换成自己的图源也一样：

```bash
# 1) 把图片放进任意目录，文件名以书目 id 开头：1769.jpg、1769_唐县志.jpg、1769-cover.png 都行
#    书籍 id 就是详情页地址里的数字：/product/1769/ → 1769
# 2) 转换 + 生成缩略图 + 回写 products.json（--keep-svg 可保留占位图）
python3 tools/import_covers.py --src ~/covers
# 可选参数：--size 420（详情页长边）--thumb 140（列表缩略图边长）--quality 78
# 3) 重新构建
npm run clean && npm run build
```

脚本会输出 `source/images/cover/<id>.jpg`（详情页用）和 `source/images/cover/thumb/<id>.jpg`（列表用，避免列表页加载大图），并把 `products.json` 的 `cover` / `thumb` 字段指过去；文件名对不上 id 的会被列出来。

图片对不上 id 的文件会被列出来，可以分批导入；未覆盖的书目会用 `build_seed_data.py` 生成的 SVG 占位图兜底。

## 4.2 资讯同步与 SEO

资讯（`source/_data/xianzhi/articles.json`）由源站整站抓取，共 1641 篇（县志公告 360 篇、县志新闻 1281 篇），正文图片下载到 `source/images/article/`。

```bash
python3 tools/scrape_articles.py --workers 8   # 抓取/增量更新，已抓过的跳过
python3 tools/build_articles.py                # 清洗正文、生成摘要与关键词
npm run clean && npm run build
```

`build_articles.py` 的三条规则：

1. **摘要**只取正文自己的句子，遇到「联系客服 / 每部 X 元」这类促销行会跳过，不掺站点关键词。
2. **关键词**用 jieba 对「标题 + 正文」抽词，过滤通用词与动词（召开、举办、编纂……），并且只保留正文里真实出现过的词——页面上没有的字不会出现在 `meta keywords` 里。
3. **配图**把正文图片下载到本地并改写为相对路径，首图同时作为 `og:image` 和结构化数据的 image。

SEO 相关产物一览（都由 `scripts/xianzhi_generator.js` 生成）：

| 项目 | 位置 | 说明 |
| --- | --- | --- |
| 唯一 title | 每页 `<title>` | 格式：`内容_细分_站名`，书名超 26 字截断 |
| description | 每页 | 书目按著录字段拼；文章取正文首句；栏目带真实条数 |
| keywords | 每页 | 只保留该页正文里真实出现过的词（书目取书名/省份/版本/纂修者，文章取 jieba 抽词结果），生成时按正文子串校验，堆不进去站外词 |
| canonical | 每页 | `site.json` 的 `canonical` + 页面路径 |
| rel prev/next | 分页 | 帮助爬虫理解列表分页 |
| Open Graph / Twitter | 每页 | 分享卡片，含 `og:image` |
| JSON-LD | 每页 | WebSite+SearchAction、BreadcrumbList、Book+Offer、Article、CollectionPage |
| robots.txt | `/robots.txt` | 屏蔽 `/search/`，声明 sitemap |
| sitemap.xml | `/sitemap.xml` | 13,408 条（书目 10,525 + 文章 1,641 + 列表/单页），带 `lastmod` |

## 4.3 详情页文案

`tools/build_seed_data.py` 只使用源站著录字段（版本、卷数、册数、作者、编纂单位、出版社、丛书、出版时间、大小、清晰度、完整性）和书名、所属分类来组织 4 段文案，不编造内容提要、不臆断史料价值：

1. **版本著录段**：`《书名》+ 版本 + 卷数 + 纂修者 + 编纂单位 + 出版社/年份`。书名里已经出现过的信息自动去重（`appears()`）；源站把出版社填进「丛书」、把机构填进「作者」的，按字面判断改写为「XX出版」「XX编」。
2. **内容范围段**：按志书类型（县志/州志/府志/厅志/市志/区志/乡镇志/乡土志/专业志/文物图集/宗教资料/合编）给不同的门类措辞，地名从书名里提取（`乾隆无极县志…` → `无极县`），再按版本年代（明刻本/清刻本/民国印本/新编志书）补一句记事时限。
3. **用途段**：按类型区分（志书 / 专业志 / 图集与宗教资料 / 合编），只讲可查什么，不作价值判断。
4. **电子版段**：格式、页数、大小、清晰度、完整性 + 阅读与打印说明 + 缺页核对提示。

变体选取用 `V(pid, salt, options)`（`(id*131 + salt*37) % n`），同一部书每次生成结果一致，可复现；不同书之间措辞分散，不会整屏雷同。

## 4.4 响应式与移动端

- 断点：`1024px`（侧栏与两列改单列）、`640px`（手机）。样式集中在 `themes/xianzhi/source/css/style.css` 末尾两个 `@media`。
- 首页幻灯片改为 HTML 文本 + CSS 渐变（原来的文案烤在 SVG 里，小屏会被 `background-size: cover` 裁掉），`sTitle/sDesc/sBtn` 随断点缩放。
- 主导航二级菜单在小屏折叠，`nav.ejs` 里的 `.subToggle` 是独立按钮（`site.js` 的 `initNav()` 处理），父级链接仍可正常进入栏目页。
- 公告条小屏改为两行静态文本（不再用跑马灯裁切）；商品卡片标题 `-webkit-line-clamp: 2`；详情页封面 `max-width: 250px`；正文图片 `max-width:100%`、表格横向滚动。
- 自查方式：本地起静态服务后用一个 390px 定宽的 iframe 页面套各模板页，直接截图比对（`python3 -m http.server 4101 --directory public`）。

## 4.5 封面图床

封面统一上传到图床（superbed / imgdb），文件夹名 `县志大全`，详情页大图直接引用远端地址，列表仍用本地缩略图（3KB，快）：

```bash
python3 tools/upload_superbed.py --dry-run            # 看待传数量
python3 tools/upload_superbed.py --limit 1000 --hours 1   # 每小时 1000 张，可反复跑
```

- 映射表：`source/_data/xianzhi/cover_urls.json`（`<id>: <url>`），断点续传靠它，脚本每 20 张落盘一次。
- `tools/build_seed_data.py` 读该表，把 `products.json` 的 `cover` 换成远端 URL；未上传的仍用 `source/images/cover/<id>.jpg`。
- 全部传完后可删除 `source/images/cover/*.jpg`（保留 `thumb/`），`public/` 会从 528MB 降到约 300MB。

## 5. 采集脚本（可选）

`tools/fetch_covers.py` 按 id 抓取封面原图（先按 raw 数据里的 `source_thumb` 推原图地址，失败再解析详情页），`tools/import_covers.py` 统一尺寸并回写数据。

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

当前仓库内的数据：34 个分类、998 部书目（其中 91 部带完整著录字段：作者/册卷/大小/清晰度等），1641 篇资讯。

> 书目目前是每个分类前 3 页（每页 10 条）的样本。源站分类总量远大于此（如河北 594 部、安徽 726 部），要全量需要把 `--pages` 调大后重跑，注意封面与页面体积会线性增长，建议先把图片放到对象存储。

## 6. 部署

- **GitHub Pages**：`npm run build` 后把 `public/` 推到 `gh-pages` 分支；或在仓库 Settings → Pages 里选 Actions 自行加工作流。404 需要 `404.html`（已生成）。
- **EdgeOne Pages / Vercel / Netlify**：构建命令 `npm run build`，输出目录 `public`。
- **对象存储 + CDN**：`public/` 整目录上传即可，注意把 404 指向 `404.html`。
- 上线前把 `_config.yml` 的 `url`、`site.json` 的 `beian` / `address` 改成真实信息，并替换 `logo.svg`、幻灯片。
- 站点体积参考：`public/` 约 111MB（书目封面 26MB + 缩略图 3.5MB + 资讯配图 10.6MB + 5159 个页面），首页 21 个请求约 103KB，书目详情 5 个请求约 45KB，文章详情 5 个请求约 43KB。
- 部署注意：静态资源建议 `Cache-Control: public, max-age=31536000, immutable`，HTML 用 `max-age=300` 之类的短缓存；务必开启 gzip/brotli，否则 20KB 的 CSS 与上万字的文章正文都是原样传输。
- 静态资源建议开长缓存（CSS/JS/图片 `Cache-Control: public, max-age=31536000, immutable`，HTML 短缓存）；首页只有 24 个请求、约 70KB，瓶颈通常在建站平台的响应时间，而不在页面体积。

## 7. 与原站的差异（必读）

1. **地址形式**：PHP 的 `?id=` 参数改为目录式静态地址，见第 1 节对照表；如需保留旧链接，可在托管侧加 301 规则。
2. **目录数据与封面**：著录字段（书名、卷数、纂修者、版本、出版年、价格、分类）与封面原图均取自本站作者自己的源站（由站点所有者确认并授权复用），封面经 `import_covers.py` 压缩为 420px 成品 + 140px 缩略图；原站的产品介绍正文未搬运，详情页正文是本站模板文案。
3. **资讯**：文章为示例稿件（原创撰写），结构与栏目对齐原站，正文需替换为运营方自己的内容。
4. **手机版**：原站是 `/m` 独立模板，这里改为全站响应式；`手机版` 链接指向首页。
5. **统计/推广代码**：原站的 CNZZ、百度推送等第三方代码未迁入，如需统计请自行加。

## 4.6 移动端版式（2026-12 重构）

- 页头：logo 独占一行，搜索框整行显示（旧版搜索框被 float 挤到 logo 右侧）。
- 主导航：≤640px 改 4 列 × 2 行网格；子栏目改为整条下拉面板（`#mainNav li` 在移动端 `position: static`，`ul` 相对 `.nav` 绝对定位铺满宽度）。
- 首页推荐：CSS Grid 两列等高卡片，封面统一 132% 纵宽比的 `object-fit: contain` 容器，避免不同长宽比封面把行撑歪。
- 产品列表：横向卡片行（88×116 缩略图 + 右侧信息），标题与简介各 2 行截断。
- 文章列表：标题 2 行、摘要 2 行截断，点击数徽标缩小，不再出现被硬裁的半句。
- 文章详情：隐藏 780×110 的小字横幅图（移动端不可读），正文 15px/1.85，段间距交给 CSS。
- 检索结果：缩略图 60×80，标题与元信息左对齐正文列。
- 公告条：文字色由 #8ec200 改为 #5f7a00（原色在 #fffdf0 底上对比度约 2.2:1，不达标）。

## 4.7 正文 HTML 清洗（tools/build_articles.py）

源站正文用制表符/换行排版，并夹空段落与段首 `<br>`，直接渲染会出现大片空白与缩进错位。`tidy_paragraphs()` 只做结构性整理：删空段落、去段首尾 `<br>` 与缩进空白、清理多余 `&nbsp;`、把段间用于留白的 `<br>` 串去掉；不改动任何文字。

## 4.8 静态资源缓存与指纹

`scripts/asset_version.js` 在 `before_generate` 里对 `style.css`、`site.js` 取 MD5 前 8 位写入 `config.asset_v`，模板引用为 `/css/style.css?v=119b7f57`。配合 `edgeone.json` 的 `/css/*`、`/js/*` 一年 `immutable`，改版后地址变化自然失效，不会让老访客卡在旧样式上。

## 4.9 详情页配图与图床策略（2026-12-27）

源站每个产品页的「县志介绍」里会有 0–3 张独有扫描图（`images/upload/image/<日期>/<文件>.jpg`），另有一张全站公用图（`20260619/20260619140640_98713.jpg`，已从正文剔除）。抓取链路：`tools/scrape_content.py`（抓正文 HTML，只留 p/br/strong/img）→ `tools/merge_content.py`（合并 + 图片地址映射）→ `scripts/xianzhi_generator.js` 注入 `page.content`。

图床现状（重要）：

- 2026-12-27 起，superbed/imgdb **新上传文件**（`pic1/pic2.imgdb.cn/i/<id>.jpg` → `files.superbed.cn/proxy/<hash>`）大面积返回 `HTTP 524`（`server: envoy`，body 空，耗时约 15.8s）；同一账号早前上传的老文件仍有 200。用"不带 categories 上传一张测试图"复现，同样 524，说明与相册无关，是图床侧存储/代理异常。
- 2026-12-28 图床恢复：12,540 张配图已全量上传（`content_img_urls.json` 12,540/12,540，0 失败），抽样 15 张全部 200。当前策略为**图床优先、源站兜底**：
  - 正文 `<img src="<图床>" data-origin="<源站>">`；图床再次故障时 `CONTENT_PREFER_SOURCE=1 python3 tools/merge_content.py` 可整体切回源站；
  - 封面保持图床地址，`products.json` 里另有 `coverOrigin` 记录源站封面；构建时 `USE_SOURCE_COVER=1` 可整体切回源站。
- 兜底脚本：`layout.ejs` 里有一行内联捕获阶段监听，任何带 `data-origin` 的 `<img>` 加载失败即换到 `data-origin`，用于图床优先模式下自动回退源站。
- 图床恢复后的收尾：`python3 tools/upload_content.py --workers 48`（断点文件 `content_img_urls.json`，已传 6,450/12,540）→ `CONTENT_PREFER_CDN=1 python3 tools/merge_content.py` → 生成 → 推送。

## 4.10 著录字段补全与正文润色（tools/fix_meta_intro.py）

问题：源站把著录写在「县志介绍」正文最前面（`书名：…`、`作者：…` 等一行一字段），旧采集只取了 7 个字段，导致详情页少「出版/丛刊/页码/清晰度/完整性」；同时「书名」的值本身带着卷数、纂者、版本，与下面的字段重复。

做法（`python3 tools/fix_meta_intro.py`）：

- 字段名归一：`图书名称→书名`、`文件格式/书籍格式→格式`、`文件大小/书籍大小→大小`、`文件页码→页码`、`丛书→丛刊`、`出版社→出版` 等；一行里并排多个字段（空格分隔）会拆开；`内容简介：` 当作正文小标题，不占字段。
- 源站把出版社误写成「丛书」时（值里含“出版社/书局/书店”），自动改记到「出版」。
- 书名去重：从书名里剔除与「卷数/作者/版本/册数/出版」重复的串，`广州城坊志 六卷 黄佛颐纂 民国三十七年广东丛书本（上下册）` → `广州城坊志`。
- 正文剥离字段行（避免和著录块重复），再做轻度润色：合并断行、去连续重复句、统一中英文标点、按约 190 字在句读处分段（手机上更好读）。不新增事实、不改写措辞。
- 产物：`product_meta.json`（按固定顺序：书名/作者/卷数/册数/版本/出版/出版时间/丛刊/格式/大小/页码/…）与更新后的 `product_content.json`；`scripts/xianzhi_generator.js` 里 `meta: productMeta[id] || p.meta` 优先用新数据。

统计（2026-12-28 全量）：10,525 条中 7,202 条正文自带著录块，3,323 条源站本身只有书名/格式，退回旧字段；正文<120 字 3,170 条，仍由模板补写说明。

## 4.11 UI 与可维护性（2026-12-28）

- **设计令牌**：`style.css` 顶部 `:root` 统一了 `--brand/--accent/--text/--mute/--line/--bg/--card/--soft`、`--radius-s|m|l`、`--shadow-s|m`、`--space`、`--font-read`。换主题色、圆角、阴影只改这一处，其余样式引用变量。
- **组件复用**：沿用现有 class 不新增私有样式——`.incBox h3`/`.treeBox h3` 统一“朱红竖线 + 细分割线”的区块标题；`.bookMeta` 改成 `<dl>` 两列定义表（84px 标签 + 自适应值），桌面两列、≤640px 收成 62px 标签列；`.tips` 统一为浅金提示卡；`.lift` 统一为胶囊；`.pager a` 统一为按钮；`.btn`、`.btnAsk dd a` 统一圆角。
- **正文可读性**：详情与文章正文 `text-align: left`（此前 justify 在中文里出现大字距）、15px/1.95、段距 14px；书影图 `max-width: min(100%, 680px)` 居中并加细边框与浅阴影，移动端缩到 100%。
- **列表/首页**：书名卡片化（白底 + 1px 边框 + 圆角 10 + hover 抬升），列表页卡片同源样式，避免两套写法。
- **移动端增量**：所有新增样式只在 640px 断点内做收窄覆盖，不复制整段规则；`#onlineService` 在窄屏隐藏，保留底部联系方式。

### 4.11.1 视觉优化第二遍（2026-12-28 晚）

- 搜索框 34/36px 高、圆角 6、聚焦时描边 + 3px 柔和光圈；按钮 hover 变浅而非变色。
- 区块标题的「全部」入口加 `›` 提示；幻灯片圆角 + 阴影，指示点改 4px 药丸（当前项拉长到 28px），标题加文字阴影提高在深色底上的可读性。
- 价格：数字用 `tabular-nums` 等宽数字，书目卡片价格 15px/700。
- 列表卡片改成 flex 布局（`dt 152px` + 自适应文本列），修掉了 float 宽度算错导致文字掉到图下的问题；「购买咨询」由实心深色块改成描边按钮（hover 反色），移动端仍保持实心便于点按。
- 详情页：价格 26px、信息区加虚线分隔、邮件咨询改描边金色；著录表隔行留白；正文首行缩进 2 字（含图的段落不缩进）。
- 文章页：发布时间/点击数做成胶囊，相关阅读做成卡片；页脚压暗一档。
- 可访问性：`a:focus-visible` / `input:focus-visible` 2px 焦点环、`::selection` 用品牌色 15% 透明、`prefers-reduced-motion` 下关闭过渡。
- 桌面列表页与移动端均截图回归：`/`、`/product_category/7/`、`/product/11151/`、`/article/3702/` 图片破坏数 0。

### 4.11.2 交互增强（2026-12-28 深夜）

- **列表工具条**（`_partial/list_toolbar.ejs`，纯前端）：默认/价格低到高/价格高到低 + 价格区间（≤10 元、10–25 元、25 元以上）+ “本页 x / y 部”。卡片带 `data-price`，`site.js` 的 `initListBar()` 做 DOM 排序与过滤，不请求后端；筛不出结果时显示空态文案。已验证：`/product_category/21/` 排序后 `[20,20,20,20,20,15,15,10…]` 正确降序。
- **详情页按钮**：文案缩短为「微信咨询 / 邮件咨询」，加 14px 线性图标（内联 SVG，不引外部资源），邮件按钮改描边金色，移动端字号 12.5px。
- **图片骨架屏**：`site.js` 的 `initImageSkeleton()` 给未完成加载的 `<img>` 加 `.isLoading`（浅灰流光），load/error 后切换 `.isLoaded`；`prefers-reduced-motion` 下不动画。图片不透明，加载失败也不会留下白块或隐藏内容。

### 4.12 移动端深度优化（2026-12-28）

**问题（复刻源站时继承的老版移动端）**：390×844 首屏只有 logo、搜索、4×2 导航格、公告，列表正文从 y≈431px 才开始；详情页封面独占 270px 高、按钮在首屏边缘；价格写法「￥10.00 元」符号与单位重复；分页在窄屏折成「文字 + 竖线 + 零散链接」；公告、导航、列表工具条各占一大块。

**改动（只作用于 ≤640px，桌面端逻辑与观感不变）**

| 区块 | 改动 | 量化 |
| --- | --- | --- |
| 顶部工具条 | 手机端整条隐藏（手机版/收藏本站/站内检索 在手机上无意义） | −32px |
| 页头 | 品牌与搜索并排一行，logo 28px 高、max-width 42vw，搜索框 flex 自适应；占位文案收成「搜索县志地名」 | 103px → 52px |
| 主导航 | 4×2 网格改为单行横滑胶囊（scroll-snap + 右侧渐隐遮罩）；子栏目浮层由 JS 挂到 `#mainNav` 上以脱离滚动容器裁剪，浮层内为胶囊网格；点外部/Esc 收起；进入页面时把当前栏目滚到中间 | 78px → 40px |
| 公告 | 默认单行省略 + 「展开/收起」 | 54px → 33px |
| 列表工具条 | 单行横滑，去掉「排序/价格」文字标签，筛选后才多出一行计数 | 104px → 44px |
| 列表卡片 | 封面 82×110、`object-fit: contain`（封面常有书名，不能裁）；名称 2 行、摘要 1 行；价格与「购买咨询」同一行（price 左、按钮右），价格用朱红加粗 | 160px → 130px |
| 详情页 | 封面 118×166 与标题/价格并排两栏；书影容器去卡片化；页内「购买咨询」让位给底部常驻条 | 标题由 y≈619 → y≈187 |
| 详情页底部条 | `#mobileCta` 固定底部：价格 + PDF 格式 + 微信咨询/邮件，`env(safe-area-inset-bottom)` 适配刘海屏；`body.pageProduct` 预留 74px | 常驻 |
| 分页 | 结构改为「共 N 页 · 第 M 页 · 共 T 部」+ 4 个 34px 高按钮（禁用态虚线灰、下一页实心），桌面仍右对齐 | — |
| 其他 | 价格统一「¥10.00」（去掉重复的「元」）；首页「查看详细关于本站」由红字下划线改为描边胶囊；联系卡地址为空时整行不渲染；文章点击数徽标改浅灰胶囊；幻灯片指示点用伪元素把可点区扩到 28px | — |

**验证方法与结果**

- 工具：Playwright（chromium 无头，device_scale_factor=2，`is_mobile`），分别在 360×780 / 390×844 / 430×932 三档截图，`document.documentElement.scrollWidth` 均等于视口宽（无横向溢出）。
- 首屏位置：列表页首张卡片 top 由 431px → 243px（390 宽）；详情页 h1 top 由 619px → 187px，著录表 top 462px，首屏可见 10 条著录字段 + 底部咨询条。
- 交互：`#mainNav .subToggle` 点击后浮层 `display:flex`、父节点为 `#mainNav`；点空白处与 Esc 均能收起；公告「展开」切换为「收起」；列表排序在混价栏目实测降序 `[20,20,20,20,20,15,15,10…]`。
- 触摸目标审计（高度 <30px 者）：仅剩正文内文字链接与幻灯指示点（后者已用伪元素扩面），胶囊/按钮/分页 30–38px。
- 桌面回归：1366×900 下首页、列表、详情、`/about/` 截图比对，导航、侧栏、分页、按钮组与改动前一致。

## 4.13 自由重设计：数字方志馆 / 纸上馆藏

用户放弃「对齐源站版式」的约束，要求按自己（AI）的版式认知重做 UI，移动端为重点，但不限于移动端。这一版换掉整站骨架，只保留数据、URL 与交互钩子。

**设计语言**

| 项 | 取值 | 说明 |
| --- | --- | --- |
| 底色 | `#f7f4ec` 纸色 / `#fdfbf6` 纸白 | `body::before` 加 4px 周期的极淡横向肌理，避免大面平色 |
| 文字 | `#151d1a` 墨 / `#2c3733` 墨二 / `#56615c` 墨三 / `#8b948e` 灰 | 正文用无衬线，标题与书名用宋体 |
| 点睛 | `#a52d21` 朱印红 / `#a4803f` 黄铜 | 朱红只用于价格、当前态、小方块；黄铜用于 kicker 小标 |
| 分隔 | `#e2dbca` / `#cfc6b1` | 全站 1px 细线取代阴影块 |
| 字体 | 标题 Songti SC / Source Han Serif；界面 PingFang SC | 中文排版的主角是书名，故书名一律衬线 |
| 栅格 | 1200 定宽，四列书目、两栏正文 | 断点 1080 / 720 |

**结构改动**

| 区域 | 旧 | 新 |
| --- | --- | --- |
| 馆头 | 工具条 + logo + 独立搜索行 + 导航条（三行） | 单行 sticky `#masthead`：印章式品牌 + 内联导航（悬停展二级）+ 下划线式检索 + 手机检索/菜单按钮；滚动 >6px 加阴影 |
| 手机导航 | 4×2 网格胶囊 | 抽屉 `#drawer`：检索、栏目、32 个地域分册、客服信息四组，一次点开即达；`Esc`/点空白关闭，锁背景滚动 |
| 首页 | 幻灯片 + 分类侧栏 + 列表 | search-first hero（标语 + 检索 + 热门地域 + 3 个统计）+ 书影叠放 + 地域矩阵 + 4 列馆藏精选 + 资讯/关于双栏 |
| 列表 | 左侧分类树 + 工具条 + 4 列 | 页头 + 地域横滑胶囊（带部数）+ 工具条 + 4 列书影网格；手机 2 列、封面 4:5 |
| 详情 | 左树 + 封面/价格 + 正文 | 两栏：书头（封面 + kicker + 标题 + 三项事实）/ 著录表 / 内容介绍 / 提示 / 上下部卡片；右栏 sticky 下载卡（价格 + 两种咨询 + 说明）；手机下载卡变底部常驻条 |
| 文章 | 左侧栏目 + banner + 正文 | 760px 衬线阅读栏，无 banner；文章列表用「年 / 月-日」日期块 + 摘要两行 |
| 页脚 | 单行版权 | 深墨三/四栏（品牌 + 馆藏导航 + 使用帮助 + 联系方式），顶部朱红/黄铜双色条 |

**保留的钩子（JS 依赖，勿删）**：`[data-list-bar]`、`.lbChip[data-sort]/[data-price]`、`[data-list-count]`、`[data-list-empty]`、`.productList` 内 `dl[data-price]`、`#ntToggle`、`#goTop`、`#osHandle`、`#onlineService`、`#searchResult/#searchStat/#searchKeyword`、`window.SEARCH_INDEX_URL`、`img[data-origin]`。`#mobileCta`、`#favBtn`、`.slideShow` 随结构下线。

**数据侧补充**：generator 首页数据新增 `stats`（部数/地域分册数/文章数）、`hotCategories`（按部数取前 6）、`featured` 补 `url/priceText/originThumb`、`news` 补 `url/dateText`；base 新增 `geoCategories`（排除 6 文物图集 / 8 宗教资料两个专题），地域矩阵、地域胶囊、抽屉地域组均改用它，统计口径随之由 34 → 32。

**踩坑记录**

- `#drawer` 用 `inset: 72px 0 auto` 时宽度按 shrink-to-fit 计算，内部长 placeholder 的 input 把面板撑到 457px，手机整页横向溢出 489px；改为显式 `left/right/top` + `width:100%` + 输入框 `min-width:0`。
- 手机详情把 `.detailSide` 改 `position:fixed` 时忘了清掉桌面 `top:100px`，`top+bottom` 同时生效把面板拉成 744px 高、盖住整页；需补 `top:auto; height:auto`。
- 首页「资讯」栏 `a{white-space:nowrap}` 使 grid 列的最小内容宽度顶到 472px；给 `.bandTwo > div` 与 `li` 加 `min-width:0` 才收住。
- 手机搜索浮层最初是 16px 内缩的小盒，公告条的粉色边会在两侧漏出；改为整条 `left:0;right:0;top:60px` 覆盖。
- 输入框沿用全局 `:focus-visible` 红色描边，在手机上像报错态；输入类元素取消 outline，交给容器描边表达焦点。

**验证**

- Playwright 390×844（`is_mobile`）+ 1440×900 双档，七个模板（首页/列表/详情/文章列表/关于/检索）`scrollWidth` 均等于视口宽。
- 交互实测：抽屉开合与 `Esc`、手机检索条展开、排序 + ≤10 元筛选后计数「本页 19 / 20 部」、列表价格升序。
- 线上验收：改样式后 `scripts/asset_version.js` 自动换 `?v=` 指纹，EdgeOne 构建约 4–5 分钟生效。

### 4.13.1 书名去重与著录表精简

源站把卷数、纂者、版本一并写进书名（如「广州城坊志 六卷 黄佛颐纂 民国三十七年广东丛书本（上下册）」），详情页标题与下方「作者/卷数/版本」字段重复。

- generator 载入后按 `product_meta.json` 的 `卷数/作者/版本/册数/出版/丛刊` 值从书名中剔除，得到 `p.disp`（展示名），用于详情 h1、书目卡片、首页精选与面包屑；原始 `p.name` 仍用于 SEO 标题与检索索引。
- 详情「著录」表：当 `书名` 值与展示名相同或为其前缀时不再单列该行，避免标题下再重复一次书名。
- 实测 `product/11151`：h1「广州城坊志（上下册）」，著录 9 行（作者/卷数/册数/版本/出版/丛刊/格式/大小/页码），此前为 7 行且书名重复。

补充（同日）：列表卡片副行收敛为「地域 · 大小 · PDF」，版本/丛书等长字段只留在详情著录；卡片与详情 `alt` 同用展示名；手机详情页隐藏右下浮动客服（底部已有常驻咨询条，避免两个重复入口）。

### 4.14 深色模式 / 封面直链 / 联系方式统一（2026-12-29）

**一、手机深色模式（跟随系统）**

做法：先做「颜色令牌化」再上暗色。原先散落在样式里的 30 余处 `#fff / #f7f3e8 / #f6f1e4 / #ece7da / #7a3a30` 全部收敛成变量，浅色值留在 `:root`，暗色值写在 `@media (prefers-color-scheme: dark)` 的 `:root` 里覆盖。

| 令牌 | 浅色 | 深色 | 用途 |
| --- | --- | --- | --- |
| `--solid` / `--solid-fg` | `#151d1a` / `#f7f3e8` | `#e7e2d3` / `#141714` | 实心按钮、当前项胶囊、分页「下一页」（暗色下整体反转为浅底深字） |
| `--paper` / `--paper-2` | `#f7f4ec` / `#fbf9f3` | `#121513` / `#191d19` | 纸面与卡片底 |
| `--cover-bg` | `#fff` | `#e4ddcc` | 书影衬底（扫描件本身浅色，衬底也跟着降亮度） |
| `--field-bg` | `#fff` | `#1c211d` | 检索输入框 |
| `--meta-bg` | `rgba(239,233,220,.45)` | `rgba(255,255,255,.05)` | 著录表字段名列 |
| `--notice-bg/fg/link/border` | 浅粉/赭红 | `#2b1d19` / 墨底暖红 | 公告条 |
| `--head-bg` / `--bar-bg` | 半透明纸色 | 半透明墨色 | 吸顶栏、手机详情底部条 |
| `--skel` / `--raise` / `--chip-bg` | 纸灰 / 白 | 墨灰 / 微光白 | 图片骨架、hover 底、胶囊底 |

另外：`color-scheme: dark` + 双 `theme-color`（浅 `#f7f4ec` / 暗 `#121513`）；`body::before` 纸纹在暗色下 `opacity:.18`；书影与正文扫描图 `filter: brightness(.93~.94) saturate(.92)` 降低夜间刺眼；首页/页脚印章在暗色下改浅底深字；输入框 `:focus` 从 `--ink`（暗色下是纯白）改为 `--ink-3`，避免像高光描边。

**二、封面加载：把 302 跳转换成直链**

排查结论（可复查）：封面统一是 `https://pic1.imgdb.cn/i/<id>.jpg`，每次 302 到 `https://files.superbed.cn/proxy/<hash>`。

- `curl -w` 实测同一张图：短链 TTFB 0.68s / 直链 TTFB 0.35s；HEAD 与 GET 一致，瓶颈在图床服务端首字节，不在本站 HTML/JS。
- Playwright 390×844 对比（同页 10 张封面）：短链 `imgAvg 697ms`、`load 840ms`；把 8 张换成直链后 `imgAvg 390ms`、`load 500ms`。

落地：

- `tools/resolve_cover_urls.py`：读 `products.json` 里全部图床地址，16/64 并发 HEAD 解析，结果缓存到 `source/_data/xianzhi/cover_final.json`，可断点续跑（`--refresh` 强刷）。本次 10,525 张解析成功 10,503 张、失败 22 张。
- generator 命中映射时把 `p.cover/p.thumb` 换成直链，原短链存 `p.coverCdn/p.thumbCdn`，源站图仍在 `p.coverOrigin`。
- 模板 `src` 用直链，失败回退链由 `layout.ejs` 的捕获式 error 监听统一处理：`data-fallback`（302 短链）→ `data-origin`（源站）。`site.js` 里原来那套回退逻辑删掉，避免两处抢 `data-fallback` 属性。
- 头部加 `preconnect`：`pic1.imgdb.cn`、`files.superbed.cn`，`dns-prefetch` 源站。
- `loading` 首屏 eager 从 8 张降到 4 张（手机两列首屏就 4 张），首图 `fetchpriority="high"`，全部 `decoding="async"`。

实测（本地 http.server + Playwright 390×844，图床真实地址）：

| 指标 | 改动前 | 改动后 |
| --- | --- | --- |
| 列表页 `load` | 1,297 ms | 468–535 ms |
| 单图平均耗时 `imgAvg` | 953 ms | 322–390 ms |
| 详情页 `load` | — | 415 ms |

若图床直链将来失效（换域名/换签名），构建时加 `USE_CDN_302=1` 即整体退回短链；`USE_SOURCE_COVER=1` 仍可切回源站图。

**三、联系方式全站统一**

邮箱 `nfwcn@foxmail.com`、QQ `212516132`、微信 `nfwcn1`。改动面：`site.json`（`contact`/`notice`）、`pages.json`（联系我们、下载须知两页正文与 desc）、`articles.json`、模板（header/footer/onlineservice/index/product）。同时把「微信 / QQ：212516132（同号）」拆成两行（两者已不同号）、把「通讯地址：上海市静安区南京西路（示例地址）」改为「线上服务，无线下门店」，并删掉关于页「文中地址、联系方式、备案号均为占位信息」的占位说明。校验：`grep -rn 1224567231` 在模板与数据里零命中（`articles.raw.json` 为源站原始副本，保留不动）。

**四、验收**

- Playwright `color_scheme="dark"` 截首页/列表/详情/文章列表/404/联系我们 + 抽屉展开 + 手机检索条 + 1440 桌面首页/列表/详情，`scrollWidth` 均为 390（无横向溢出）。
- 浅色回归截图对比，著录表、卡片、底部条配色未变。

### 4.15 价格筛选下线 + 百度 / 必应深度适配（2026-12-29）

**一、列表工具条精简**

用户指出价格排序无用：全库 10,525 部里有 9,818 部单价 10.00 元，价格区间筛选与价格排序在同一页 20 部里几乎没有区分度。已删除「排序」「价格」两组胶囊（`.listBar` 只保留「共 N 部 · 本页 M 部」，服务端直出），`site.js` 的 `initListBar` 在没有 `.lbChip` 时直接返回，不再接管工具条；`dl[data-price]` 属性保留，后续要用随时能接回。

**二、索引层：标题 / 描述的唯一性**

体检发现两类重复内容，都来自源站而不是模板：

| 问题 | 数量 | 处理 |
| --- | --- | --- |
| 同名书目（如《中国戏曲志》多条） | 639 组 | 标题按「出版时间 → 版本 → 卷数 → 册数 → 丛书 → 第 N 种」逐级加括号后缀，保证 13,359 个可收录页标题唯一 |
| 资讯重复稿（同标题同摘要，id 不同） | 39 组 / 86 页 | 次条 canonical 指向首发、`robots: noindex,follow`、不进 sitemap |
| 书目重复条目（同省同名同著录，挂两个 id） | 10 组 | 同上：canonical 归一 + noindex |

标题长度按百度展示上限控制：`书名（≤18 字）PDF下载_广东地方志_中国县志大全` 三段拼装，超 31 字先丢品牌、再丢「地方志」，可收录页标题平均 26.9 字（此前 30.9 字，百度结果页会被截断）。

描述长度：书目页 80–120 字占 5,705 页、50–79 字 4,686 页；仅书名/格式的 3,323 部补了一句该页真实成立的归属（「收录于 XX 县志分册，该分册共 N 部…」），避免整站出现大段雷同短描述。

**三、内链：给 10,525 个详情页补入度**

详情页新增「XX 其他志书」模块，取同栏目前后各 4 部（不足回绕），8 条纯文本内链 + 省份标签。审计结果：书目页入度中位数 **16**，入度 ≤2 的孤岛页 **0**（此前详情页仅靠上下篇与栏目页获得 2–3 条入链）。

**四、站点地图与协议层**

- `sitemap.xml` 改为 **sitemapindex**：`sitemap-books-1..3.xml`（每片 5,000）、`sitemap-articles.xml`、`sitemap-lists.xml`，总计 13,359 条，与可收录页数一一对应；每片带 `lastmod`（书目按构建日、文章按发布日期）。百度与必应都支持索引型 sitemap，分片后单文件体积从 3MB+ 降到 1MB 级，抓取更稳。
- `robots.txt` 显式分三段：`*`、`Baiduspider`、`bingbot`，统一放行内容页与静态资源，屏蔽 `/search/` 与 `/search-index.json`（站内检索结果页是典型的重复/薄内容）。
- **IndexNow**（必应、Yandex、Naver 共用）：生成 32 位 key，构建输出站点根目录 `/<key>.txt`；`tools/indexnow.py` 从 sitemap 索引拉全量 URL，按 10,000 条/批 POST 到 `api.indexnow.org`，无需账号即可让必应尽快发现新页。
- **百度普通收录 API**：`tools/baidu_push.py`，token 走环境变量 `BAIDU_TOKEN` 或 `baidu.token`（已 gitignore），单次 10,000 条。
- `edgeone.json` 补 `sitemap*.xml` 与 `/*.txt` 的 1 小时缓存。
- 首页 JSON-LD 增加 `Organization`（含 logo、客服 contactPoint），配合已有 `WebSite + SearchAction`、`BreadcrumbList`、`Book`、`Article`、`CollectionPage`。

**五、体检脚本与结果（可复跑）**

`/tmp/seo_audit.py`（读 `public/`，正则抽 `<title>`、description、`<h1>`、canonical、JSON-LD、站内链接）输出：

| 指标 | 改前 | 改后 |
| --- | --- | --- |
| 可收录页 | 13,409 | 13,359（50 页重复稿转 noindex） |
| 重复标题组 | 32（64 页） | 0 |
| 重复描述组 | 39（86 页） | 0 |
| H1 数量异常 | 0 | 0 |
| 缺 canonical / title / description | 0 | 0 |
| JSON-LD 解析失败 | 0 | 0 |
| 书目页入度中位数 | 16 | 16（新增模块后仍为 16，孤岛页 0） |

**六、需要你在平台侧补的两步（我无法代做）**

1. 百度搜索资源平台验证 `blog.fzwo.cn` → 拿到 token 后 `BAIDU_TOKEN=xxx python3 tools/baidu_push.py`；同时把平台给的 `baidu-site-verification` meta 值发我，我加进 `<head>`。
2. 必应 Webmaster 验证站点（可只用 IndexNow key 文件，也可给 `msvalidate.01` 值，我加 meta）。

### 4.16 详情页「内容介绍」改写：地方志图书简介（老编辑口吻）

**目标**：源站正文要么是干净志书描述，要么是电商套话（"PDF电子版…收藏价值！…联系客服"）。统一改为正式出版物口吻的图书简介，只做轻度润色（相似度 ≥0.8），不新增史实、不补数据、不改论述顺序、不分点不加小标题。

**实现**（`tools/polish_intro.py` → `source/_data/xianzhi/product_intro.json`，10,525 条）：

- 分句后按规则丢弃套话整句：强词（PDF / .pdf / 电子版 / 电子书 / 扫描件 / 截图 / 网盘 / 客服 / 微信 / QQ / 扫码）命中即删；弱词（收藏价值 / 高清 / 纸质书 / 打印 / 发货 / 付款 / 下单 / 拍下 / 介绍完毕 / 更多了解 / 重要载体 / 参考指南 / 广大青少年 / 海外游子 / 美好家乡 / 历史文明 / 阅读体验）需同句 ≥2 命中，或单命中且句长 ≤90 字。累计删句 25,463 条。
- 只做冗余与错字修正（"本志所记述了内容包括"→"本志记述内容包括"、"多采"→"多彩"、"主要原因是因为"→"主要原因是"、"目的是为了"→"目的是"等），统一半角括号与引号为全角，去句首"书籍内容提要：""简介："类标签，去书名号旁多余空格，按句末补齐句号。
- 全文相似度用 `difflib.SequenceMatcher` 卡 0.8（即润色幅度 ≤20%），越线回退到"只动标点"版本；本轮回退 2 条。
- 删后不足 60 字、或原文只有图片/套话的 6,258 条，改写为**书目提要**：只用著录字段（书名/作者/编纂单位/卷数/册数/版本/出版/出版时间/丛刊/页码/大小/完整性）+ 分册归属与分册部数。著录值先清洗：括号内带 PDF/网盘/截图 等电商说明的整段删除，残留的弃用该字段；书名尾部"PDF/电子版/整套"剥掉。
- 结果：润色 4,267 条、提要 6,258 条；相似度中位 0.995、5% 分位 0.942、最小 0.801。

**接入**：`scripts/xianzhi_generator.js` 新增 `productIntro`（optional 读取），详情 `content` 优先取改写结果，缺失才回落 `product_content.json`；`themes/xianzhi/layout/product.ejs` 去掉 `content.len < 120` 追加旧简介的逻辑，无内容时才用 `p.intro`。

**验收**（`public/product/*/index.html` 全量扫描「内容介绍」区）：

| 检查项 | 结果 |
| --- | --- |
| 残留 PDF／电子版／客服／微信／QQ／截图／网盘／发货 等 | 0 页 |
| 介绍正文为空 | 0 页 |
| 介绍字数中位数 | 96 字（低于 80 字的 30.7%，均为源站仅存书名、按著录写提要的书目） |
| 套话整句删除 | 25,463 句 |
| 润色幅度越线回退 | 2 条 |

**已知限制**：部分书目在源站抓取时正文即被截断（如 10967、3988、9970 末尾断句），润色无法补全；仅存书名的 3,323 部提要偏短，如需再充实只能重抓源站属性表或补写新内容（会超出"不新增史实"的边界）。

### 4.17 无正文书目的介绍补全（用户授权越过"不新增"边界）

**问题**：源站 6,258 部的「县志介绍」栏位本身只有电商套话（如"…PDF电子版详细记载了…重要载体和参考指南…收藏价值！"），没有可润色的史实，删完套话只剩书名；另有 403 部润色后不足 90 字。重抓源站已确认无更多内容（`product.php?id=` 同段落，正文即套话）。

**越过边界的范围**（用户明确同意）：只补"非该书专属"的体例通例与著录事实，**不**编造具体门类、藏本、人物、事件。

- 提要分支新增体例通例句，按 `id % 3` 轮换三种写法（志书）；文物图集（分类 6）、宗教资料（分类 8）各一种专用写法。
- 润色后不足 100 字的 403 部，补一句著录（版本 / 页码）与分册归属句，不改动原句顺序。
- 全部仍只用既有字段：书名/作者/编纂单位/卷数/册数/版本/出版/出版时间/丛刊/页码/大小/完整性 + 分册部数。

**结果**：介绍字数中位数 96 → 137 字；提要 6,258 部中位 126 字、最小 97 字；不足 100 字的 984 部（多为源站仅存书名且著录仅格式的书目）。全站扫描 PDF/电子版/客服/微信/网盘等残留仍为 0 页。

**未采用的做法**：用第三方志书站（gujixiazai 等，robots 允许抓取，4,544 篇）的提要批量替换。原因：其提要本身多为二次转抄，整段搬运有版权与原创性风险，且与本站 10,525 部标题难以稳定对齐；如需做，建议只对指定省份/专题的书目逐部核对后撰写。

### 4.18 分页目录页治理：第 2 页起 noindex 并退出 sitemap

**问题（实测计数）**：全站目录分页 526 页（`/product_category/page/N/`）、省分册分页 510 页（`/{cid}/page/N/`）、资讯分页 81 页，合计 1,117 个页面，每页仅 20 条卡片，无独有内容，却都进了 `sitemap-lists.xml`，与详情页争「XX县志PDF下载」周边词，摊薄整站质量。

**做法**：`listRoutes()` 内对 `n > 1` 的分页路由统一注入 `robots: 'noindex,follow'`；sitemap 生成侧既有过滤规则（`robots` 以 `noindex` 开头不进 sitemap）自动生效。第 1 页保持 `index,follow`，作为该类目的唯一入口承接泛词。

**验证（构建产物）**：

| 项 | 结果 |
| --- | --- |
| `/product_category/page/2/`、`/10/page/5/`、`/article_category/page/2/` | `noindex,follow` |
| `/product_category/`、`/10/`、`/article_category/` 第 1 页 | `index,follow` |
| `sitemap-lists.xml` 条数 | 1,159 → 42 |
| 各分片条数 | books 5,000 / 5,000 / 514，articles 1,604，lists 42（合计 12,160） |
| 站内链接 | 分页仍有 pager 链接，`follow` 保留爬取通路，权重回流第 1 页 |

### 4.19 地域胶囊条桌面端可达性（左右按钮 / 拖拽 / 滚轮横移）

**问题**：`.regionBar` 只靠 `overflow-x:auto` 横滑，触屏可滑，**鼠标用户没有拖拽也没有可点的箭头**，右侧省份（如末位「新疆 79」）被裁掉、点不到。1200 定宽下列表首屏只露出到「山东」。

**做法**（`product_list.ejs` + `style.css` + `site.js:initRegionBar`）：

- 模板：`.regionWrap[data-region]` 包住 `.regionBar`，前后各加一个 `.rbNav` 圆形按钮，内联 SVG 箭头。
- 默认 `.rbNav` 不显示；仅当 `scrollWidth > clientWidth` 时容器加 `.isOverflow` 才出现；`atStart`/`atEnd` 时对应按钮降到 28% 透明度并 `pointer-events:none`。
- 交互三路：按钮每点前进约 70% 可视宽度；鼠标按住可拖拽（`pointerdown/move/up`，位移 >4px 才进入拖拽态并抑制随后的 click，避免误跳转）；竖向滚轮在条内可继续横移时转成横向，到头则放行页面滚动。
- 移动端（`max-width:720`）强制隐藏按钮，保留原生触屏滑动；当前选中省份仍自动滚到可视区中间。

**踩坑记录**：① 按钮最初用 `position:absolute` 叠在条上（`right:-8px`），被子元素（带 `mask-image` 形成层叠上下文）遮住，Playwright 点击被 anchor 拦截 → 改为 flex 常规流布局；② 拖拽类 `.isDragging` 最初在 `pointerdown` 就加，配合 CSS `.isDragging a{pointer-events:none}`，导致**所有胶囊都点不动**（按下瞬间链接失活，click 落到容器）→ 改为位移超过阈值才加类，并删掉该 CSS 规则，改由 JS 在捕获阶段抑制一次 click。

**验证（Playwright，chromium，本地 4111）**：

| 用例 | 结果 |
| --- | --- |
| 1440/1080/900 宽 | 均 `isOverflow`，左右按钮出现 |
| 点右箭头 | scrollLeft 0 → 795 |
| 鼠标从右向左拖 300px | scrollLeft 30，URL 未跳转（拖拽抑制生效） |
| 条内竖向滚轮 320 | scrollLeft 0 → 160，页面未滚动 |
| 连点到末尾 | `atEnd`，最后一项「新疆 79」可见，点击导航到 `/product_category/39/` |
| 390 宽移动端 | 按钮隐藏，原生横滑保留 |

### 4.20 提要体裁分流与著录噪声清理（polish_intro v3）

`/product/5488/`（《西藏史》）一类非志书条目原被套上「方志例分门类……」，成因是 automatc 补全分支不区分体裁。本轮：

- 新增 `classify_genre()`：6→文物图集、8→宗教资料、名含「年鉴」→年鉴、含图集/地图集/图录/画册/照片集/影像集→图集、含「志」（排除杂志/志异/志怪）→志书、含名录/人名录/同学录→名录、其余→其他。句库 `GENRE` 六类各一句，「其他」只写「内容与体例一依原书，未作改写。」
- 尾部检索句按体裁：志书/文物/宗教→「同省其他志书」，其余→「同省其他文献」。
- 著录清理：书名 `|`/「原名：」拆为「（原名《×》）」紧跟书名；`姓名[修]|姓名[纂]` 及无分隔的 `任弘烈[修]段廷选[纂]` 归一为「甲修，乙纂」（`fix_author`）；书名内「（共N册）」移入册数；提要分支册数不入正题。
- 行首标签噪声（出版机构/书籍内容提要/无关键字/责任者/主题词…）连续剥离，`|` 分隔的关键词串转顿号，`[修][纂]` 方括号去掉。
- 全量复核：提要分支 6,258 条中，「非志书名却用志书体例句」0 条；残余竖线 0；残余 `[修]` 0。

### 4.21 A/B/C 分档改写（intro_v4）

按“能否抽到书内原句”实测分档，不再动词命中即判：

- A 325 部：可用原句 ≥4、覆盖 ≥3 槽且含自指句（本志/该志/全书），按原文顺序拼接“修志源流—区域—断限—体例—篇目—范围”，字数中位 261。
- B 920 部：可用原句 2—3 句，中位 192，只写能坐实的两三段。
- C 9,280 部：源文无书内文字，只写“著录＋体裁句＋影印说明＋分册句”，中位 100；体裁句 3—6 变体、影印句 4 变体、分册句 6 变体，按书名 md5 取，避免全站同句。
- 抽取器规则：句级 span 留档（`product_intro.json` 的 `spans`）；评述词表拦截 40 余条（优秀代表/奠定/影响深远/一大特点/书之优点…）；含“碑记/《X》一文/又如”的举例句不入选；近似句 >0.72 去重；行首标签（纂修/刊印/责任者/出版时间/分类号…）与 `时间：YYYY.MM` 剥离。
- 数据实测：0 可用句 6,786 部、1 句 1,687 部，这是 C 档高达 88% 的原因，非阈值问题。
