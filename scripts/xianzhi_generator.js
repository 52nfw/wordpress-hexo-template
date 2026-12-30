'use strict';

/**
 * 县志站页面生成器
 * ---------------------------------------------------------------------------
 * 数据源：source/_data/xianzhi/*.json
 *   site.json               站点信息与导航
 *   categories.json         产品分类（省 / 文物图集 / 宗教资料）
 *   products.json           书目条目
 *   articles.json           资讯文章
 *   article_categories.json 资讯分类
 *   pages.json              单页（关于本站、下载须知、联系我们）
 *
 * 生成的页面：
 *   /                                首页
 *   /product_category/               书目总目录（分页）
 *   /product_category/:cid/          分类目录（分页）
 *   /product/:id/                    书目详情
 *   /article_category/               资讯总目录（分页）
 *   /article_category/:cid/          资讯分类（分页）
 *   /article/:id/                    文章详情
 *   /about/ /notice/ /contact/       单页
 *   /search/                         站内检索（前端索引）
 *   /robots.txt  /sitemap.xml  /404.html
 *
 * SEO：每页输出唯一 title / description / keywords、canonical、rel=prev|next、
 *      Open Graph、Twitter Card 与 JSON-LD（WebSite / BreadcrumbList / Book / Article / CollectionPage）。
 */

const fs = require('fs');
const path = require('path');

const PAGE_SIZE = 20;
const HOME_FEATURED = 16;
const HOME_NEWS = 12;

function readData(hexo) {
  const dir = path.join(hexo.base_dir, 'source', '_data', 'xianzhi');
  const read = (name) => JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
  const optional = (name) => {
    const f = path.join(dir, name);
    return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
  };
  const data = {
    site: read('site.json'),
    categories: read('categories.json'),
    products: read('products.json'),
    articles: read('articles.json'),
    articleCategories: read('article_categories.json'),
    pages: read('pages.json'),
    productContent: optional('product_content.json'),
    productIntro: optional('product_intro.json'),
    productMeta: optional('product_meta.json')
  };

  // 封面图床地址 → 源站封面（图床 524/失效时前端 onerror 回退用）
  const rawProducts = optional('products.raw.json');
  const srcThumb = {};
  (Array.isArray(rawProducts) ? rawProducts : []).forEach((r) => {
    if (r && r.id && r.source_thumb) srcThumb[String(r.id)] = r.source_thumb;
  });
  // 图床 302 直链映射（tools/resolve_cover_urls.py 产物），命中则静态页直接引用直链，
  // 省掉每张封面一次 pic1 → files.superbed.cn 的跳转；coverCdn 保留短链做前端兜底
  const coverFinal = optional('cover_final.json') || {};
  data.products.forEach((p) => {
    const o = srcThumb[String(p.id)];
    if (o && p.cover && /imgdb\.cn/.test(p.cover)) {
      p.coverCdn = p.cover;
      p.coverOrigin = o;
      // 默认封面走图床（2026-12-28 已全量迁移），失败由前端 onerror 回退源站；
      // 若图床再次故障，构建时加 USE_SOURCE_COVER=1 可整体切回源站地址
      if (process.env.USE_SOURCE_COVER === '1') {
        if (p.cover) p.cover = o;
        if (p.thumb) p.thumb = o;
      }
    }
  });
  if (process.env.USE_CDN_302 !== '1') {
    data.products.forEach((p) => {
      ['cover', 'thumb'].forEach((k) => {
        const u = p[k];
        if (!u || !/imgdb\.cn/.test(u)) return;
        const f = coverFinal[u];
        if (!f) return;
        if (k === 'cover') {
          if (!p.coverCdn) p.coverCdn = u; // 302 短链，直链失败时前端回退
          p.cover = f;
        } else {
          if (!p.thumbCdn) p.thumbCdn = u;
          p.thumb = f;
        }
      });
    });
  }

  // 展示用书名：从书名里剔除与著录字段重复的卷数/纂者/版本/册数/出版/丛刊
  data.products.forEach((p) => {
    const m = (data.productMeta && data.productMeta[String(p.id)]) || null;
    if (!m) return;
    let d = String(p.name || '').replace(/\s+/g, ' ').trim();
    // 作者前缀「某某 某某主编：书名」→ 只留书名
    const colon = d.match(/^(.{2,40})[：:](.{2,})$/);
    if (colon && /(主编|编著|编著|著|编|撰|点校|校注|译|整理|等)$/.test(colon[1].trim())) d = colon[2].trim();
    // 只从尾部剔除著录成分：整段后缀匹配 + 卷数/册数/版本末段
    const drops = ['卷数', '作者', '版本', '出版', '丛刊', '册数']
      .map((k) => m[k])
      .filter((v) => v && v.length >= 2)
      .map((v) => String(v).replace(/\s+/g, ' ').trim());
    const isEdition = (seg) =>
      (/^(?:清|民国|光绪|宣统|乾隆|嘉庆|道光|咸丰|同治|康熙|雍正|正德|嘉靖|万历|天启|崇祯)/.test(seg) &&
        /(刻本|抄本|稿本|铅印本|石印本|影印本|排印本|油印本|刊本|活字本|铅活字)$/.test(seg));
    for (let guard = 0; guard < 8; guard += 1) {
      let hit = false;
      for (const v of drops) {
        if (d.length > v.length && d.endsWith(' ' + v)) {
          d = d.slice(0, d.length - v.length - 1).trim();
          hit = true;
          break;
        }
      }
      if (hit) continue;
      const seg = d.split(' ').pop();
      if (!seg || seg === d) break;
      const isRole = /(?:纂|修|辑|著|编|校注|点校|校|译|撰|整理|主编|督修|等纂|等编|等辑|等修|标点)$/.test(seg);
      if (/^\d+卷/.test(seg) || /^全?\d+册$/.test(seg) || /^[（(](?:全)?\d+[、-]?\d*册[)）]$/.test(seg) || isEdition(seg) || (isRole && seg.length <= 12)) {
        d = d.slice(0, d.length - seg.length).trim();
        continue;
      }
      break;
    }
    d = d.replace(/^[，,、:：\s]+/, '').replace(/[（(]\s*[)）]/g, '');
    if (d.length >= 2) p.disp = d;

    // 卡片副行只要「地域 · 大小 · 格式」，版本/丛书等长字段留给详情页著录
    const bits = [p.province, m['大小'], 'PDF'].filter(Boolean);
    p.brief = bits.join(' · ');
  });

  return data;
}

function pageUrl(base, n) {
  return n <= 1 ? base : `${base}page/${n}/`;
}

function makePager(total, current, base) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  return {
    total,
    pages,
    current,
    first: pageUrl(base, 1),
    prev: pageUrl(base, Math.max(1, current - 1)),
    next: pageUrl(base, Math.min(pages, current + 1)),
    last: pageUrl(base, pages)
  };
}

function routePath(base, n) {
  const p = pageUrl(base, n).replace(/^\//, '');
  return p.endsWith('/') ? `${p}index.html` : p;
}

/* ------------------------------ SEO 工具 ------------------------------ */

function absUrl(site, p) {
  const base = String(site.canonical || '').replace(/\/+$/, '');
  return base + (p.startsWith('/') ? p : `/${p}`);
}

function uniq(list) {
  return Array.from(new Set(list.filter(Boolean)));
}

/** 面包屑 JSON-LD */
function crumbsLd(site, crumbs, selfUrl) {
  return {
    '@type': 'BreadcrumbList',
    itemListElement: crumbs.map((c, i) => {
      const item = { '@type': 'ListItem', position: i + 1, name: c.name };
      if (c.url) item.item = absUrl(site, c.url);
      else if (i === crumbs.length - 1) item.item = selfUrl;
      return item;
    })
  };
}

/** 站点主体（便于 Bing / Google 识别品牌实体） */
function orgLd(site, siteUrl) {
  return {
    '@type': 'Organization',
    '@id': `${siteUrl}#org`,
    name: site.name,
    url: siteUrl,
    logo: { '@type': 'ImageObject', url: absUrl(site, '/images/logo.svg') },
    contactPoint: {
      '@type': 'ContactPoint',
      contactType: 'customer service',
      email: site.email,
      availableLanguage: ['zh-CN']
    }
  };
}

/** 站点级 WebSite + 站内搜索 Action */
function websiteLd(site, siteUrl) {
  return {
    '@type': 'WebSite',
    '@id': `${siteUrl}#website`,
    url: siteUrl,
    name: site.name,
    description: site.description,
    inLanguage: 'zh-CN',
    potentialAction: {
      '@type': 'SearchAction',
      target: { '@type': 'EntryPoint', urlTemplate: `${absUrl(site, '/search/')}?s={search_term_string}` },
      'query-input': 'required name=search_term_string'
    }
  };
}

function articleLd(site, a, url, catName) {
  return {
    '@type': 'Article',
    '@id': `${url}#article`,
    headline: a.title,
    description: a.desc,
    image: a.cover ? absUrl(site, a.cover) : undefined,
    datePublished: a.date,
    dateModified: a.date,
    inLanguage: 'zh-CN',
    articleSection: catName,
    keywords: (a.keywords || []).join(','),
    author: { '@type': 'Organization', name: site.name },
    publisher: {
      '@type': 'Organization',
      name: site.name,
      logo: { '@type': 'ImageObject', url: absUrl(site, '/images/logo.svg') }
    },
    mainEntityOfPage: { '@type': 'WebPage', '@id': url },
    interactionStatistic: {
      '@type': 'InteractionCounter',
      interactionType: 'https://schema.org/ReadAction',
      userInteractionCount: a.views || 0
    }
  };
}

function productLd(site, p, url, catName) {
  const m = p.meta || {};
  return {
    '@type': 'Book',
    '@id': `${url}#book`,
    name: p.name,
    alternateName: p.title,
    url,
    image: absUrl(site, p.cover),
    description: productDesc(p),
    inLanguage: 'zh-CN',
    bookFormat: 'https://schema.org/EBook',
    genre: `${p.province}地方志`,
    author: m['作者'] ? { '@type': 'Person', name: m['作者'] } : undefined,
    publisher: m['出版社'] ? { '@type': 'Organization', name: m['出版社'] } : undefined,
    datePublished: m['出版时间'] || undefined,
    offers: {
      '@type': 'Offer',
      url,
      price: String(p.price || ''),
      priceCurrency: 'CNY',
      availability: 'https://schema.org/InStock',
      seller: { '@type': 'Organization', name: site.name }
    },
    isPartOf: {
      '@type': 'CollectionPage',
      name: `${catName}县志目录`,
      url: absUrl(site, `/product_category/${p.category_id}/`)
    }
  };
}

function collectionLd(site, url, name, description, items, itemUrl) {
  return {
    '@type': 'CollectionPage',
    '@id': `${url}#collection`,
    url,
    name,
    description,
    inLanguage: 'zh-CN',
    isPartOf: { '@type': 'WebSite', '@id': `${absUrl(site, '/')}#website` },
    mainEntity: {
      '@type': 'ItemList',
      numberOfItems: items.length,
      itemListElement: items.slice(0, 20).map((it, i) => ({
        '@type': 'ListItem',
        position: i + 1,
        url: absUrl(site, itemUrl(it)),
        name: it.name || it.title
      }))
    }
  };
}

/** 书目 description：只用页面上真实呈现的著录字段 */
function productDesc(p) {
  const m = p.meta || {};
  const cleanName = String(p.name || '').replace(/[.。,，、;；:：\s]+$/, '');
  const parts = [`${cleanName}，${p.province}地方志 PDF 电子影印版`];
  if (m['版本']) parts.push(m['版本']);
  if (m['出版时间']) parts.push(`出版时间 ${m['出版时间']}`);
  if (m['册数']) parts.push(m['册数']);
  if (m['书籍大小']) parts.push(`文件大小 ${m['书籍大小']}`);
  if (m['书籍清晰度']) parts.push(m['书籍清晰度']);
  if (m['书籍完整性']) parts.push(m['书籍完整性']);
  // 3,323 部只有书名与格式，补一句该页真实成立的归属信息，避免整站出现大段雷同短描述
  if (parts.length === 1) {
    const tot = p.catCount ? `，${p.province}分册共 ${p.catCount} 部` : '';
    parts.push(`收录于${p.province}县志分册${tot}，与同省其他市县志一并检索`);
    parts.push('支持微信或邮件发送，付款当日发货');
  }
  let out = `${parts.join('，')}。可先核对目录与样张，再决定是否购买。`;
  if (out.length < 62) out = `${parts.join('，')}。本书为 ${p.province} 地方志影印本，可按地名与年代在同栏目检索，支持微信或邮件发送。`;
  return out;
}

function productKeywords(p, catName) {
  // 只输出在该页正文里真实出现过的词，避免堆与内容无关的搜索词
  const m = p.meta || {};
  const text = [
    p.name,
    p.title,
    p.province,
    catName,
    p.type,
    p.summary,
    Object.keys(m).join(' '),
    Object.values(m).join(' '),
    (p.intro || []).join(' ')
  ]
    .filter(Boolean)
    .join(' ');
  const cands = [
    p.name,
    String(p.name || '').replace(/\s+/g, ''),
    `${p.name}PDF下载`,
    p.province,
    catName,
    p.type,
    m['版本'],
    m['记事年代'],
    m['记事起止'],
    m['作者'],
    m['编纂单位'],
    m['出版社'],
    'PDF下载',
    '电子影印本',
    '地方志'
  ];
  const out = [];
  cands.forEach((c) => {
    const k = String(c || '').trim();
    if (!k || k.length > 30) return;
    if (out.indexOf(k) >= 0) return;
    if (text.indexOf(k) >= 0) out.push(k);
  });
  return out.slice(0, 6).join(',');
}

/**
 * 文章关键词：去掉被更长关键词包含的碎片（例如「大湾」包含于「粤港澳大湾区」），
 * 并按长度优先，最多 8 个；关键词都来自正文 jieba 抽词结果。
 */
function articleKeywords(a) {
  const list = (a.keywords || []).slice().sort((x, y) => y.length - x.length);
  const out = [];
  list.forEach((k) => {
    if (!k || k.length < 2) return;
    if (out.some((o) => o.indexOf(k) >= 0 || k.indexOf(o) >= 0)) return;
    out.push(k);
  });
  const finalList = out.length ? out : [a.title];
  return finalList.slice(0, 8).join(',');
}


/** 详情页标题：优先保住「书名 + PDF下载 + 地域」，品牌名放不下就丢品牌 */
function productTitle(p, catName, siteName) {
  const nm = clip(p.disp || p.name, 18);
  const tries = [`${nm}PDF下载_${catName}地方志_${siteName}`, `${nm}PDF下载_${catName}地方志`, `${nm}PDF下载_${catName}`];
  for (const t of tries) if (t.length <= 31) return t;
  return tries[tries.length - 1];
}

/** 截断过长的书名，避免 title 被搜索引擎截掉后半段 */
function clip(text, max) {
  const t = String(text || '').replace(/\s+/g, ' ').trim();
  return t.length <= max ? t : `${t.slice(0, max - 1)}…`;
}

/**
 * 生成一组分页列表页
 */
function listRoutes({ items, base, layout, buildData }) {
  const pages = Math.max(1, Math.ceil(items.length / PAGE_SIZE));
  const routes = [];
  for (let n = 1; n <= pages; n++) {
    const slice = items.slice((n - 1) * PAGE_SIZE, n * PAGE_SIZE);
    const data = buildData(slice, makePager(items.length, n, base), n, pages);
    // 分页目录页（第 2 页起）无独有内容：不进 sitemap、noindex follow，权重归第 1 页
    if (n > 1) data.robots = data.robots || 'noindex,follow';
    routes.push({ path: routePath(base, n), layout, data });
  }
  return routes;
}

/**
 * 首页推荐位：按分类轮转取最新书目，保证首页不出现整屏同一省份
 */
function pickFeatured(products, limit) {
  const buckets = new Map();
  products.forEach((p) => {
    if (!buckets.has(p.category_id)) buckets.set(p.category_id, []);
    buckets.get(p.category_id).push(p);
  });
  const keys = Array.from(buckets.keys());
  const picked = [];
  let round = 0;
  while (picked.length < limit) {
    let added = false;
    for (const k of keys) {
      const list = buckets.get(k);
      if (round < list.length) {
        picked.push(list[round]);
        added = true;
        if (picked.length >= limit) break;
      }
    }
    if (!added) break;
    round += 1;
  }
  return picked;
}

hexo.extend.generator.register('xianzhi', function (locals) {
  const data = readData(this);
  const siteData = data.site;
  const categories = data.categories;
  const articleCategories = data.articleCategories;
  const siteUrl = absUrl(siteData, '/');

  const products = data.products.slice().sort((a, b) => b.id - a.id);
  const articles = data.articles
    .slice()
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : b.id - a.id));

  // 地域分册：排除「文物图集/宗教资料」这两个专题分类，它们走导航入口
  const geoCategories = categories.filter((c) => c.id !== 6 && c.id !== 8);

  const base = {
    siteData,
    categories,
    geoCategories,
    articleCategories,
    onlineService: true
  };

  const homeCrumbs = [{ name: '首页' }];
  const routes = [];

  /* ---------------- 首页 ---------------- */
  routes.push({
    path: 'index.html',
    layout: 'index',
    data: Object.assign({}, base, {
      navKey: 'home',
      meta_title: `${siteData.name}_全国县志地方志PDF电子版下载`,
      meta_keywords: siteData.keywords,
      meta_description: siteData.description,
      canonical: siteUrl,
      ogType: 'website',
      ogImage: absUrl(siteData, '/images/slide-1.svg'),
      jsonld: {
        '@context': 'https://schema.org',
        '@graph': [websiteLd(siteData, siteUrl), orgLd(siteData, siteUrl), crumbsLd(siteData, homeCrumbs, siteUrl)]
      },
      h1: `${siteData.name} - ${siteData.slogan}`,
      featured: pickFeatured(products, HOME_FEATURED).map((p) => ({
        id: p.id,
        name: p.disp || p.name,
        url: `/product/${p.id}/`,
        thumb: p.thumb || p.cover,
        cdnThumb: p.coverCdn || '',
        originThumb: p.coverOrigin || '',
        priceText: p.price,
        summary: p.summary
      })),
      news: articles.slice(0, HOME_NEWS).map((a) => ({
        id: a.id,
        title: a.title,
        dateText: (a.date || '').slice(5),
        url: `/article/${a.id}/`
      })),
      stats: {
        products: products.length,
        categories: geoCategories.length,
        articles: articles.length
      },
      hotCategories: geoCategories.slice().sort((a, b) => b.total - a.total).slice(0, 6),
      crumbs: homeCrumbs
    })
  });

  /* ---------------- 书目总目录 ---------------- */
  routes.push(
    ...listRoutes({
      items: products,
      base: '/product_category/',
      layout: 'product_list',
      buildData: (items, pager, n, pages) => {
        const selfPath = pageUrl('/product_category/', n);
        const url = absUrl(siteData, selfPath);
        const title =
          n > 1
            ? `全国县志目录 第${n}页_共${products.length}部_${siteData.name}`
            : `县志下载目录_全国${products.length}部县志地方志PDF_${siteData.name}`;
        const desc = `全国县志、府志、州志与专业志目录，共 ${products.length} 部，按 34 个省级分类整理。当前第 ${n} 页，每页 ${PAGE_SIZE} 部，可按书名或地名检索。`;
        return Object.assign({}, base, {
          navKey: 'product',
          meta_title: title,
          meta_keywords: `县志目录,县志下载,地方志PDF,${siteData.name}`,
          meta_description: desc,
          canonical: url,
          relPrev: n > 1 ? absUrl(siteData, pageUrl('/product_category/', n - 1)) : null,
          relNext: n < pages ? absUrl(siteData, pageUrl('/product_category/', n + 1)) : null,
          ogType: 'website',
          jsonld: {
            '@context': 'https://schema.org',
            '@graph': [
              crumbsLd(siteData, [{ name: '首页', url: '/' }, { name: '县志下载' }], url),
              collectionLd(siteData, url, title, desc, items, (it) => `/product/${it.id}/`)
            ]
          },
          h1: n > 1 ? `全国县志目录 第${n}页` : '全国县志地方志目录',
          currentCategory: 0,
          crumbs: [{ name: '首页', url: '/' }, { name: '县志下载' }],
          items,
          pager
        });
      }
    })
  );

  /* ---------------- 分类目录 ---------------- */
  categories.forEach((cat) => {
    const catProducts = products.filter((p) => p.category_id === cat.id);
    routes.push(
      ...listRoutes({
        items: catProducts,
        base: `/product_category/${cat.id}/`,
        layout: 'product_list',
        buildData: (items, pager, n, pages) => {
          const selfPath = pageUrl(`/product_category/${cat.id}/`, n);
          const url = absUrl(siteData, selfPath);
          const catName = cat.id === 6 ? '文物图集' : cat.id === 8 ? '宗教资料' : `${cat.name}县志`;
          const title =
            n > 1
              ? `${catName}目录 第${n}页_共${catProducts.length}部_${siteData.name}`
              : `${catName}PDF下载_共${catProducts.length}部${cat.name}地方志_${siteData.name}`;
          const desc = `收录${cat.name}${catProducts.length}部志书：县志、府志、州志、乡土志与专业志，含明清刻本、民国铅印本与新中国新志的 PDF 电子影印版。当前第 ${n} 页。`;
          return Object.assign({}, base, {
            navKey: cat.id === 6 ? 'cat-6' : cat.id === 8 ? 'cat-8' : 'product',
            meta_title: title,
            meta_keywords: `${cat.name}县志,${cat.name}地方志,${cat.name}PDF下载,${catName}目录`,
            meta_description: desc,
            canonical: url,
            relPrev: n > 1 ? absUrl(siteData, pageUrl(`/product_category/${cat.id}/`, n - 1)) : null,
            relNext: n < pages ? absUrl(siteData, pageUrl(`/product_category/${cat.id}/`, n + 1)) : null,
            ogType: 'website',
            jsonld: {
              '@context': 'https://schema.org',
              '@graph': [
                crumbsLd(
                  siteData,
                  [{ name: '首页', url: '/' }, { name: '县志下载', url: '/product_category/' }, { name: cat.name }],
                  url
                ),
                collectionLd(siteData, url, title, desc, items, (it) => `/product/${it.id}/`)
              ]
            },
            h1: n > 1 ? `${catName}目录 第${n}页` : `${catName}目录`,
            currentCategory: cat.id,
            crumbs: [
              { name: '首页', url: '/' },
              { name: '县志下载', url: '/product_category/' },
              { name: cat.name }
            ],
            items,
            pager
          });
        }
      })
    );
  });

  /* ---------------- 书目详情 ---------------- */
  const byCategory = {};
  products.forEach((p) => {
    (byCategory[p.category_id] = byCategory[p.category_id] || []).push(p);
  });
  // 源站存在同一部书挂两个 id 的情况（实测 10 组），次要条目 canonical 指向首发并 noindex
  const dupProduct = new Map();
  function introLen(pid) {
    const it = (data.productIntro && data.productIntro[String(pid)]) || {};
    return String(it.html || '').replace(/<[^>]+>/g, '').length;
  }
  function tierOf(pid) {
    const n = introLen(pid);
    return n >= 150 ? 1 : n >= 60 ? 2 : 3;   // 1 核心 2 常规 3 薄页
  }
  (function findDupProducts() {
    const seen = new Map();
    products
      .slice()
      .sort((a, b) => a.id - b.id)
      .forEach((p) => {
        const m = (data.productMeta && data.productMeta[String(p.id)]) || p.meta || {};
        const key = [p.disp || p.name, p.province, m['版本'], m['出版时间'], m['册数'], m['大小']]
          .map((x) => String(x || '').replace(/[\s.。,，]+$/, ''))
          .join('|');
        if (seen.has(key)) dupProduct.set(p.id, seen.get(key));
        else seen.set(key, p.id);
      });
  })();
  Object.keys(byCategory).forEach((cid) => {
    const n = byCategory[cid].length;
    byCategory[cid].forEach((p) => { p.catCount = n; });
  });
  products.forEach((p) => {
    const siblings = byCategory[p.category_id] || [];
    const idx = siblings.findIndex((x) => x.id === p.id);
    const cat = categories.find((c) => c.id === p.category_id) || { name: p.province };
    const url = absUrl(siteData, `/product/${p.id}/`);
    const desc = productDesc(p);
    routes.push({
      path: `product/${p.id}/index.html`,
      layout: 'product',
      data: Object.assign({}, base, {
        bodyClass: 'pageProduct',
        navKey: p.category_id === 6 ? 'cat-6' : p.category_id === 8 ? 'cat-8' : 'product',
        meta_title: productTitle(p, cat.name, siteData.name),
        meta_keywords: productKeywords(p, cat.name),
        meta_description: desc.slice(0, 150),
        canonical: dupProduct.has(p.id) ? absUrl(siteData, `/product/${dupProduct.get(p.id)}/`) : url,
        robots: dupProduct.has(p.id) ? 'noindex,follow' : undefined,
        tier: tierOf(p.id),
        ogType: 'book',
        ogImage: absUrl(siteData, p.cover),
        jsonld: {
          '@context': 'https://schema.org',
          '@graph': [
            crumbsLd(
              siteData,
              [
                { name: '首页', url: '/' },
                { name: '县志下载', url: '/product_category/' },
                { name: cat.name, url: `/product_category/${p.category_id}/` },
                { name: p.disp || p.name }
              ],
              url
            ),
            productLd(siteData, p, url, cat.name)
          ]
        },
        currentCategory: p.category_id,
        crumbs: [
          { name: '首页', url: '/' },
          { name: '县志下载', url: '/product_category/' },
          { name: cat.name, url: `/product_category/${p.category_id}/` },
          { name: p.disp || p.name }
        ],
        p: Object.assign({}, p, { meta: data.productMeta[String(p.id)] || p.meta }),
        content: (function(){
          var pc = data.productContent[String(p.id)];
          var pi = data.productIntro[String(p.id)];
          if (pc && pc.html && String(pc.html).trim()) return pc;   // 原站原文优先
          if (pi && pi.html && String(pi.html).trim()) return pi;
          return null;
        })(),
        prevProduct: idx > 0 ? siblings[idx - 1] : null,
        nextProduct: idx >= 0 && idx < siblings.length - 1 ? siblings[idx + 1] : null,
        relatedLabel: cat.name === p.province ? `${p.province}其他志书` : `${cat.name}其他资料`,
        // 同栏目相关书目：前后各取 4 部（不足则回绕补足），用于加深内链、降低孤岛页
        related: (function () {
          if (siblings.length <= 1) return [];
          const out = [];
          const seen = new Set([p.id]);
          const step = [1, 2, 3, 4, -1, -2, -3, -4, 5, 6, -5, -6];
          for (let i = 0; i < step.length && out.length < 8; i++) {
            const j = idx + step[i];
            if (j < 0 || j >= siblings.length || seen.has(siblings[j].id)) continue;
            seen.add(siblings[j].id);
            const x = siblings[j];
            out.push({ id: x.id, name: x.disp || x.name, province: x.province, url: `/product/${x.id}/` });
          }
          if (!out.length) return [];
          return out;
        })()
      })
    });
  });

  /* ---------------- 资讯总目录 ---------------- */
  routes.push(
    ...listRoutes({
      items: articles,
      base: '/article_category/',
      layout: 'article_list',
      buildData: (items, pager, n, pages) => {
        const selfPath = pageUrl('/article_category/', n);
        const url = absUrl(siteData, selfPath);
        const title =
          n > 1 ? `县志资讯 第${n}页_${siteData.name}` : `县志资讯_县志公告与县志新闻_${siteData.name}`;
        const desc = `县志公告与县志新闻，共 ${articles.length} 篇：地方志编修动态、志书体例与阅读方法、本站发货与下载说明。当前第 ${n} 页。`;
        return Object.assign({}, base, {
          navKey: 'article',
          meta_title: title,
          meta_keywords: '县志资讯,县志公告,县志新闻,地方志编修',
          meta_description: desc,
          canonical: url,
          relPrev: n > 1 ? absUrl(siteData, pageUrl('/article_category/', n - 1)) : null,
          relNext: n < pages ? absUrl(siteData, pageUrl('/article_category/', n + 1)) : null,
          jsonld: {
            '@context': 'https://schema.org',
            '@graph': [
              crumbsLd(siteData, [{ name: '首页', url: '/' }, { name: '县志资讯' }], url),
              collectionLd(siteData, url, title, desc, items, (it) => `/article/${it.id}/`)
            ]
          },
          h1: n > 1 ? `县志资讯 第${n}页` : '县志资讯',
          currentArticleCategory: 0,
          crumbs: [{ name: '首页', url: '/' }, { name: '县志资讯' }],
          items,
          pager
        });
      }
    })
  );

  /* ---------------- 资讯分类 ---------------- */
  articleCategories.forEach((cat) => {
    const catArticles = articles.filter((a) => a.category_id === cat.id);
    routes.push(
      ...listRoutes({
        items: catArticles,
        base: `/article_category/${cat.id}/`,
        layout: 'article_list',
        buildData: (items, pager, n, pages) => {
          const selfPath = pageUrl(`/article_category/${cat.id}/`, n);
          const url = absUrl(siteData, selfPath);
          const title =
            n > 1
              ? `${cat.name} 第${n}页_${siteData.name}`
              : `${cat.name}_共${catArticles.length}篇_县志资讯_${siteData.name}`;
          const desc = `${cat.name}栏目共 ${catArticles.length} 篇：围绕地方志编修、志书体例、旧志版本与本站服务展开。当前第 ${n} 页。`;
          return Object.assign({}, base, {
            navKey: cat.id === 1 ? 'a-1' : 'a-2',
            meta_title: title,
            meta_keywords: `${cat.name},县志资讯,地方志`,
            meta_description: desc,
            canonical: url,
            relPrev: n > 1 ? absUrl(siteData, pageUrl(`/article_category/${cat.id}/`, n - 1)) : null,
            relNext: n < pages ? absUrl(siteData, pageUrl(`/article_category/${cat.id}/`, n + 1)) : null,
            jsonld: {
              '@context': 'https://schema.org',
              '@graph': [
                crumbsLd(
                  siteData,
                  [{ name: '首页', url: '/' }, { name: '县志资讯', url: '/article_category/' }, { name: cat.name }],
                  url
                ),
                collectionLd(siteData, url, title, desc, items, (it) => `/article/${it.id}/`)
              ]
            },
            h1: n > 1 ? `${cat.name} 第${n}页` : cat.name,
            currentArticleCategory: cat.id,
            crumbs: [
              { name: '首页', url: '/' },
              { name: '县志资讯', url: '/article_category/' },
              { name: cat.name }
            ],
            items,
            pager
          });
        }
      })
    );
  });

  /* ---------------- 文章详情 ---------------- */
  const articlesAsc = articles
    .slice()
    .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.id - b.id));
  const articleIndex = new Map(articlesAsc.map((a, i) => [a.id, i]));
  // 源站把同一条新闻发过两次（标题与摘要完全相同），这类页做 canonical 归一并 noindex，
  // 避免百度/必应判为镜像重复内容、稀释栏目权重
  const dupArticle = new Map();
  const articleSeen = new Map();
  articles
    .slice()
    .sort((a, b) => a.id - b.id)
    .forEach((a) => {
      const tKey = `t:${(a.title || '').trim()}||${(a.desc || '').trim()}`;
      const dKey = (a.desc || '').trim().length >= 40 ? `d:${(a.desc || '').trim()}` : '';
      const primary = articleSeen.get(tKey) || (dKey ? articleSeen.get(dKey) : null);
      if (primary) {
        dupArticle.set(a.id, primary);
        return;
      }
      articleSeen.set(tKey, a.id);
      if (dKey && !articleSeen.has(dKey)) articleSeen.set(dKey, a.id);
    });
  const relatedCache = new Map();
  articles.forEach((a) => {
    const idx = articleIndex.get(a.id);
    const cat = articleCategories.find((c) => c.id === a.category_id) || { name: '县志资讯' };
    const url = absUrl(siteData, `/article/${a.id}/`);

    // 相关阅读：同栏目，按共享关键词数量排序，取 8 篇
    let pool = relatedCache.get(a.category_id);
    if (!pool) {
      pool = articles.filter((x) => x.category_id === a.category_id);
      relatedCache.set(a.category_id, pool);
    }
    const kw = new Set(a.keywords || []);
    const related = pool
      .filter((x) => x.id !== a.id)
      .map((x) => ({ a: x, score: (x.keywords || []).filter((k) => kw.has(k)).length }))
      .sort((p, q) => q.score - p.score || (q.a.date > p.a.date ? 1 : -1))
      .slice(0, 8)
      .map((x) => x.a);

    routes.push({
      path: `article/${a.id}/index.html`,
      layout: 'article',
      data: Object.assign({}, base, {
        navKey: a.category_id === 1 ? 'a-1' : 'a-2',
        meta_title: `${clip(a.title, 30)}_${cat.name}_${siteData.name}`,
        meta_keywords: articleKeywords(a),
        meta_description: a.desc,
        canonical: dupArticle.has(a.id) ? absUrl(siteData, `/article/${dupArticle.get(a.id)}/`) : url,
        robots: dupArticle.has(a.id) ? 'noindex,follow' : undefined,
        ogType: 'article',
        ogImage: a.cover ? absUrl(siteData, a.cover) : absUrl(siteData, `/images/art-${a.category_id}.svg`),
        jsonld: {
          '@context': 'https://schema.org',
          '@graph': [
            crumbsLd(
              siteData,
              [
                { name: '首页', url: '/' },
                { name: '县志资讯', url: '/article_category/' },
                { name: cat.name, url: `/article_category/${a.category_id}/` },
                { name: a.title }
              ],
              url
            ),
            articleLd(siteData, a, url, cat.name)
          ]
        },
        currentArticleCategory: a.category_id,
        crumbs: [
          { name: '首页', url: '/' },
          { name: '县志资讯', url: '/article_category/' },
          { name: cat.name, url: `/article_category/${a.category_id}/` },
          { name: a.title }
        ],
        item: a,
        related,
        banner: `/images/art-${a.category_id}.svg`,
        prevArticle: idx > 0 ? articlesAsc[idx - 1] : null,
        nextArticle: idx < articlesAsc.length - 1 ? articlesAsc[idx + 1] : null
      })
    });
  });

  /* ---------------- 单页 ---------------- */
  data.pages.forEach((pg) => {
    const url = absUrl(siteData, `/${pg.slug}/`);
    routes.push({
      path: `${pg.slug}/index.html`,
      layout: 'page',
      data: Object.assign({}, base, {
        navKey: `page-${pg.slug}`,
        meta_title: `${pg.title}_${siteData.name}`,
        meta_keywords: `${pg.title},${siteData.name}`,
        meta_description: pg.desc || `${pg.title}：${siteData.description}`,
        canonical: url,
        jsonld: {
          '@context': 'https://schema.org',
          '@graph': [
            crumbsLd(siteData, [{ name: '首页', url: '/' }, { name: pg.title }], url),
            {
              '@type': 'WebPage',
              '@id': `${url}#webpage`,
              url,
              name: pg.title,
              description: pg.desc || siteData.description,
              inLanguage: 'zh-CN',
              isPartOf: { '@type': 'WebSite', '@id': `${siteUrl}#website` }
            }
          ]
        },
        currentCategory: 0,
        crumbs: [{ name: '首页', url: '/' }, { name: pg.title }],
        item: pg
      })
    });
  });

  /* ---------------- 检索页 ---------------- */
  routes.push({
    path: 'search/index.html',
    layout: 'search',
    data: Object.assign({}, base, {
      navKey: '',
      meta_title: `站内检索_${siteData.name}`,
      meta_keywords: `站内检索,县志检索,${siteData.name}`,
      meta_description: '按地名或书名检索县志目录与资讯，支持“蓟县”“唐县”这类简称。',
      canonical: absUrl(siteData, '/search/'),
      robots: 'noindex,follow',
      currentCategory: 0,
      crumbs: [{ name: '首页', url: '/' }, { name: '站内检索' }]
    })
  });

  /* ---------------- 检索索引（静态 JSON） ---------------- */
  const searchIndex = {
    generated_at: new Date().toISOString(),
    products: products.map((p) => ({
      id: p.id,
      n: p.name,
      p: p.province,
      v: p.meta && p.meta['出版时间'] ? p.meta['出版时间'] : '',
      c: p.cover,
      t: p.thumb || p.cover,
      u: `/product/${p.id}/`
    })),
    articles: articles.map((a) => ({ id: a.id, t: a.title, d: a.date, u: `/article/${a.id}/` }))
  };
  routes.push({
    path: 'search-index.json',
    data: JSON.stringify(searchIndex)
  });

  /* ---------------- 404 ---------------- */
  routes.push({
    path: '404.html',
    layout: '404',
    data: Object.assign({}, base, {
      navKey: '',
      onlineService: false,
      meta_title: `页面不存在_${siteData.name}`,
      meta_description: '页面不存在或地址已调整，可从首页或检索入口重新查找。',
      canonical: absUrl(siteData, '/404.html'),
      robots: 'noindex,follow',
      crumbs: [{ name: '首页', url: '/' }]
    })
  });

  /* ---------------- 标题去重（10,525 部里有 639 组同名志书；资讯里也有同名稿） ---------------- */
  (function dedupeTitles() {
    const seen = new Set();
    const withSuffix = (t, s) => {
      const i = t.indexOf('_');
      return i > 0 ? `${t.slice(0, i)}（${s}）${t.slice(i)}` : `${t}（${s}）`;
    };
    routes.forEach((r) => {
      const d = r.data;
      if (!d || !d.meta_title) return;
      const base = d.meta_title;
      if (!seen.has(base)) {
        seen.add(base);
        return;
      }
      const m = (d.p && d.p.meta) || {};
      const tries = [m['出版时间'], m['版本'], m['卷数'], m['册数'], m['丛书']].filter(Boolean);
      if (d.item && d.item.date) {
        tries.push(d.item.date.slice(5), d.item.date.slice(0, 4));
      }
      for (let i = 0; i < tries.length; i++) {
        const t = withSuffix(base, tries[i]);
        if (!seen.has(t)) {
          d.meta_title = t;
          seen.add(t);
          return;
        }
      }
      let k = 2;
      let t = withSuffix(base, `第${k}种`);
      while (seen.has(t) && k < 50) {
        k += 1;
        t = withSuffix(base, `第${k}种`);
      }
      d.meta_title = t;
      seen.add(t);
    });
  })();

  /* ---------------- robots.txt ---------------- */
  routes.push({
    path: 'robots.txt',
    data: [
      'User-agent: *',
      'Allow: /',
      'Disallow: /search/',
      'Disallow: /search-index.json',
      '',
      '# 百度：明确放行内容页与静态资源，屏蔽站内检索结果页',
      'User-agent: Baiduspider',
      'Allow: /',
      'Disallow: /search/',
      'Disallow: /search-index.json',
      '',
      '# 必应 / 其他：同上，配合 IndexNow 提交',
      'User-agent: bingbot',
      'Allow: /',
      'Disallow: /search/',
      '',
      `Sitemap: ${absUrl(siteData, '/sitemap.xml')}`,
      ''
    ].join('\n')
  });

  /* ---------------- sitemap：索引 + 分片 ---------------- */
  const BUILD_DATE = new Date().toISOString().slice(0, 10);
  const allPages = routes.filter(
    (r) => r.path.endsWith('index.html') && !(r.data && String(r.data.robots || '').indexOf('noindex') === 0)
  );
  const docUrl = (r) => siteUrl + r.path.replace(/index\.html$/, '');
  const entry = (loc, lastmod, priority, changefreq) =>
    `  <url>\n    <loc>${loc}</loc>\n    <lastmod>${lastmod}</lastmod>\n    <changefreq>${changefreq}</changefreq>\n    <priority>${priority}</priority>\n  </url>`;
  const urlset = (list) =>
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${list.join('\n')}\n</urlset>\n`;

  const bookPages = allPages.filter((r) => r.path.startsWith('product/'));
  const articlePages = allPages.filter((r) => r.path.startsWith('article/'));
  const otherPages = allPages.filter(
    (r) => !r.path.startsWith('product/') && !r.path.startsWith('article/') && !r.path.startsWith('search/')
  );
  const CHUNK = 5000;
  const shardFiles = [];

  const coreBooks = bookPages.filter((r) => (r.data.tier || 2) <= 2);
  const thinBooks = bookPages.filter((r) => (r.data.tier || 2) === 3);
  for (let i = 0; i < coreBooks.length; i += CHUNK) {
    const part = coreBooks.slice(i, i + CHUNK);
    const no = i / CHUNK + 1;
    const file = `sitemap-books-${no}.xml`;
    routes.push({
      path: file,
      data: urlset(part.map((r) => entry(docUrl(r), BUILD_DATE, '0.8', 'monthly')))
    });
    shardFiles.push({ file, lastmod: BUILD_DATE });
  }
  for (let i = 0; i < thinBooks.length; i += CHUNK) {
    const part = thinBooks.slice(i, i + CHUNK);
    const no = i / CHUNK + 1;
    const file = `sitemap-thin-${no}.xml`;
    routes.push({
      path: file,
      data: urlset(part.map((r) => entry(docUrl(r), BUILD_DATE, '0.35', 'yearly')))
    });
    shardFiles.push({ file, lastmod: BUILD_DATE });
  }

  if (articlePages.length) {
    routes.push({
      path: 'sitemap-articles.xml',
      data: urlset(
        articlePages.map((r) => {
          const a = (r.data && r.data.article) || {};
          return entry(docUrl(r), a.date || BUILD_DATE, '0.7', 'yearly');
        })
      )
    });
    shardFiles.push({ file: 'sitemap-articles.xml', lastmod: BUILD_DATE });
  }

  routes.push({
    path: 'sitemap-lists.xml',
    data: urlset(otherPages.map((r) => entry(docUrl(r), BUILD_DATE, '0.6', 'weekly')))
  });
  shardFiles.push({ file: 'sitemap-lists.xml', lastmod: BUILD_DATE });

  routes.push({
    path: 'sitemap.xml',
    data:
      `<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n` +
      shardFiles
        .map(
          (f) =>
            `  <sitemap>\n    <loc>${siteUrl.replace(/\/$/, '')}/${f.file}</loc>\n    <lastmod>${f.lastmod}</lastmod>\n  </sitemap>`
        )
        .join('\n') +
      `\n</sitemapindex>\n`
  });

  return routes;
});
