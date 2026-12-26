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
 *   /404.html
 */

const fs = require('fs');
const path = require('path');

const PAGE_SIZE = 20;
const HOME_FEATURED = 16;
const HOME_NEWS = 12;

function readData(hexo) {
  const dir = path.join(hexo.base_dir, 'source', '_data', 'xianzhi');
  const read = (name) => JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
  return {
    site: read('site.json'),
    categories: read('categories.json'),
    products: read('products.json'),
    articles: read('articles.json'),
    articleCategories: read('article_categories.json'),
    pages: read('pages.json')
  };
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

/**
 * 生成一组分页列表页
 */
function listRoutes({ items, base, layout, buildData }) {
  const pages = Math.max(1, Math.ceil(items.length / PAGE_SIZE));
  const routes = [];
  for (let n = 1; n <= pages; n++) {
    const slice = items.slice((n - 1) * PAGE_SIZE, n * PAGE_SIZE);
    routes.push({
      path: routePath(base, n),
      layout,
      data: buildData(slice, makePager(items.length, n, base), n)
    });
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

  const products = data.products.slice().sort((a, b) => b.id - a.id);
  const articles = data.articles
    .slice()
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : b.id - a.id));

  const base = {
    siteData,
    categories,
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
      meta_title: `${siteData.name} - ${siteData.slogan}`,
      meta_keywords: siteData.keywords,
      meta_description: siteData.description,
      featured: pickFeatured(products, HOME_FEATURED),
      news: articles.slice(0, HOME_NEWS),
      crumbs: homeCrumbs
    })
  });

  /* ---------------- 书目总目录 ---------------- */
  routes.push(
    ...listRoutes({
      items: products,
      base: '/product_category/',
      layout: 'product_list',
      buildData: (items, pager, n) =>
        Object.assign({}, base, {
          navKey: 'product',
          meta_title: n > 1 ? `县志下载 第${n}页 | ${siteData.name}` : `县志下载 | ${siteData.name}`,
          meta_keywords: `${siteData.keywords},县志目录`,
          meta_description: `全国县志地方志目录，共 ${products.length} 部，按省份分类，支持在线阅读目录与样张核对。`,
          currentCategory: 0,
          crumbs: [{ name: '首页', url: '/' }, { name: '县志下载' }],
          items,
          pager
        })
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
        buildData: (items, pager, n) =>
          Object.assign({}, base, {
            navKey: cat.id === 6 ? 'cat-6' : cat.id === 8 ? 'cat-8' : 'product',
            meta_title:
              n > 1
                ? `${cat.name}县志 第${n}页 | 县志下载 | ${siteData.name}`
                : `${cat.name}县志PDF下载 | 县志下载 | ${siteData.name}`,
            meta_keywords: `${cat.name}县志,${cat.name}地方志,${cat.name}PDF下载`,
            meta_description: `${cat.name}县志、地方志、专业志目录，共 ${catProducts.length} 部，提供PDF电子影印版。`,
            currentCategory: cat.id,
            crumbs: [
              { name: '首页', url: '/' },
              { name: '县志下载', url: '/product_category/' },
              { name: cat.name }
            ],
            items,
            pager
          })
      })
    );
  });

  /* ---------------- 书目详情 ---------------- */
  const byCategory = {};
  products.forEach((p) => {
    (byCategory[p.category_id] = byCategory[p.category_id] || []).push(p);
  });
  products.forEach((p) => {
    const siblings = byCategory[p.category_id] || [];
    const idx = siblings.findIndex((x) => x.id === p.id);
    const cat = categories.find((c) => c.id === p.category_id) || { name: p.province };
    const meta = p.meta || {};
    routes.push({
      path: `product/${p.id}/index.html`,
      layout: 'product',
      data: Object.assign({}, base, {
        navKey: p.category_id === 6 ? 'cat-6' : p.category_id === 8 ? 'cat-8' : 'product',
        meta_title: `${p.name}PDF下载 | ${cat.name} | 县志下载 | ${siteData.name}`,
        meta_keywords: `${p.name},${cat.name}县志,${p.name}PDF下载`,
        meta_description: `${p.name}PDF电子影印版，${meta['出版时间'] || ''}${meta['作者'] ? '，' + meta['作者'] : ''}。${p.summary}`,
        currentCategory: p.category_id,
        crumbs: [
          { name: '首页', url: '/' },
          { name: '县志下载', url: '/product_category/' },
          { name: cat.name, url: `/product_category/${p.category_id}/` },
          { name: `${p.name}PDF下载` }
        ],
        p,
        prevProduct: idx > 0 ? siblings[idx - 1] : null,
        nextProduct: idx >= 0 && idx < siblings.length - 1 ? siblings[idx + 1] : null
      })
    });
  });

  /* ---------------- 资讯总目录 ---------------- */
  routes.push(
    ...listRoutes({
      items: articles,
      base: '/article_category/',
      layout: 'article_list',
      buildData: (items, pager, n) =>
        Object.assign({}, base, {
          navKey: 'article',
          meta_title: n > 1 ? `县志资讯 第${n}页 | ${siteData.name}` : `县志资讯 | ${siteData.name}`,
          meta_description: '地方志编修动态、志书体例与旧志阅读方法、本站公告。',
          currentArticleCategory: 0,
          crumbs: [{ name: '首页', url: '/' }, { name: '县志资讯' }],
          items,
          pager
        })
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
        buildData: (items, pager, n) =>
          Object.assign({}, base, {
            navKey: cat.id === 1 ? 'a-1' : 'a-2',
            meta_title: n > 1 ? `${cat.name} 第${n}页 | 县志资讯 | ${siteData.name}` : `${cat.name} | 县志资讯 | ${siteData.name}`,
            currentArticleCategory: cat.id,
            crumbs: [
              { name: '首页', url: '/' },
              { name: '县志资讯', url: '/article_category/' },
              { name: cat.name }
            ],
            items,
            pager
          })
      })
    );
  });

  /* ---------------- 文章详情 ---------------- */
  const articlesAsc = articles.slice().sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.id - b.id));
  articles.forEach((a) => {
    const idx = articlesAsc.findIndex((x) => x.id === a.id);
    const cat = articleCategories.find((c) => c.id === a.category_id) || { name: '县志资讯' };
    routes.push({
      path: `article/${a.id}/index.html`,
      layout: 'article',
      data: Object.assign({}, base, {
        navKey: a.category_id === 1 ? 'a-1' : 'a-2',
        meta_title: `${a.title} | ${cat.name} | ${siteData.name}`,
        meta_description: a.desc,
        currentArticleCategory: a.category_id,
        crumbs: [
          { name: '首页', url: '/' },
          { name: '县志资讯', url: '/article_category/' },
          { name: cat.name, url: `/article_category/${a.category_id}/` },
          { name: a.title }
        ],
        item: a,
        prevArticle: idx > 0 ? articlesAsc[idx - 1] : null,
        nextArticle: idx >= 0 && idx < articlesAsc.length - 1 ? articlesAsc[idx + 1] : null
      })
    });
  });

  /* ---------------- 单页 ---------------- */
  data.pages.forEach((pg) => {
    routes.push({
      path: `${pg.slug}/index.html`,
      layout: 'page',
      data: Object.assign({}, base, {
        navKey: `page-${pg.slug}`,
        meta_title: `${pg.title} | ${siteData.name}`,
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
      meta_title: `站内检索 | ${siteData.name}`,
      meta_description: '按地名或书名检索县志目录。',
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
      meta_title: `页面不存在 | ${siteData.name}`,
      crumbs: [{ name: '首页', url: '/' }]
    })
  });

  /* ---------------- sitemap.xml ---------------- */
  const urls = routes
    .filter((r) => r.path.endsWith('index.html'))
    .map((r) => {
      const p = r.path.replace(/index\.html$/, '');
      return `  <url><loc>${siteData.canonical || ''}/${p}</loc></url>`;
    })
    .join('\n');
  routes.push({
    path: 'sitemap.xml',
    data: `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>`
  });

  return routes;
});
