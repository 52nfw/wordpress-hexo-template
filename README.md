# Boost WordPress Site Speed: Deploy to EdgeOne Pages With Hexo

This example demonstrates how to deploy a WordPress site to EdgeOne Pages to enhance access speed.

This example is based on [Hexo-Theme-Argon](https://github.com/solstice23/hexo-theme-argon), uses WordPress as CMS.

## Deployment

[![Deploy with EdgeOne Pages](https://cdnstatic.tencentcs.com/edgeone/pages/deploy.svg)](https://edgeone.ai/pages/new?from=github&template=wordpress-gatsby)

Complete the following preparations, fill in your WordPress site address as an environment variable, and you can deploy, for example: https://xxx.com

More Templates: [EdgeOne Pages](https://edgeone.ai/pages/templates)



## Local Development

```sh
# Install dependencies
npm i

# Local debugging
WP_URL=https://your.site.url node scripts/wp-sync.js && hexo serve
```

## County gazetteer site template (theme: xianzhi)

A second theme in this repo reproduces a county-gazetteer / local-chronicle PDF catalog site: home, full catalog, 34 category listings, book detail, news list, article detail, static pages, client-side search and 404. All content is driven by `source/_data/xianzhi/*.json`.

- Theme: `themes/xianzhi/`
- Generator: `scripts/xianzhi_generator.js` (also emits `search-index.json` and `sitemap.xml`)
- Full guide (URL map, data schema, maintenance, deploy): [docs/xianzhi.md](docs/xianzhi.md)

The original Argon theme and `scripts/wp-sync.js` are untouched: set `theme: argon` in `_config.yml` to switch back.
