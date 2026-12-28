/* 县志站模板前端脚本：幻灯片、导航下拉、收藏、浮动客服、检索 */
(function () {
  'use strict';

  /* ---------- 幻灯片 ---------- */
  function initSlider() {
    var box = document.querySelector('.slideShow');
    if (!box) return;
    var slides = [].slice.call(box.querySelectorAll('.slides li'));
    if (slides.length < 2) return;
    var dots = [].slice.call(box.querySelectorAll('.dots a'));
    var idx = 0;
    var timer = null;

    function show(n) {
      idx = (n + slides.length) % slides.length;
      slides.forEach(function (s, i) { s.classList.toggle('active', i === idx); });
      dots.forEach(function (d, i) { d.classList.toggle('active', i === idx); });
    }
    function play() {
      stop();
      timer = setInterval(function () { show(idx + 1); }, 5000);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }

    var prev = box.querySelector('[data-slide="prev"]');
    var next = box.querySelector('[data-slide="next"]');
    if (prev) prev.addEventListener('click', function () { show(idx - 1); play(); });
    if (next) next.addEventListener('click', function () { show(idx + 1); play(); });
    dots.forEach(function (d) {
      d.addEventListener('click', function () {
        show(parseInt(d.getAttribute('data-slide-to'), 10) || 0);
        play();
      });
    });
    box.addEventListener('mouseenter', stop);
    box.addEventListener('mouseleave', play);
    play();
  }

  /* ---------- 导航二级菜单 ---------- */
  function initNav() {
    var items = document.querySelectorAll('#mainNav li.hasSub');
    [].forEach.call(items, function (li) {
      li.addEventListener('mouseenter', function () { li.classList.add('hover'); });
      li.addEventListener('mouseleave', function () { li.classList.remove('hover'); });
      var t = li.querySelector('.subToggle');
      if (!t) return;
      // 小屏：点箭头展开子栏目，父级链接仍可点击进入栏目首页
      function toggle(e) {
        e.preventDefault();
        e.stopPropagation();
        var willOpen = !li.classList.contains('open');
        [].forEach.call(document.querySelectorAll('#mainNav li.open'), function (o) { o.classList.remove('open'); });
        li.classList.toggle('open', willOpen);
      }
      t.addEventListener('click', toggle);
      t.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') toggle(e);
      });
    });
  }

  /* ---------- 收藏本站 ---------- */
  function initFav() {
    var btn = document.getElementById('favBtn');
    if (!btn) return;
    btn.addEventListener('click', function () {
      try {
        if (window.sidebar && window.sidebar.addPanel) {
          window.sidebar.addPanel(document.title, location.href, '');
        } else if (window.external && ('AddFavorite' in window.external)) {
          window.external.AddFavorite(location.href, document.title);
        } else {
          alert('请使用 Ctrl + D（Mac 为 Command + D）将本站加入收藏夹。');
        }
      } catch (e) {
        alert('请使用 Ctrl + D 将本站加入收藏夹。');
      }
    });
  }

  /* ---------- 浮动客服 + 回到顶部 ---------- */
  function initService() {
    var box = document.getElementById('onlineService');
    if (!box) return;
    var handle = document.getElementById('osHandle');
    if (handle) {
      handle.addEventListener('click', function () { box.classList.toggle('open'); });
      document.addEventListener('click', function (e) {
        if (!box.contains(e.target)) box.classList.remove('open');
      });
    }
    var top = document.getElementById('goTop');
    if (top) {
      top.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
      window.addEventListener('scroll', function () {
        top.classList.toggle('show', window.pageYOffset > 400);
      });
    }
  }

  /* ---------- 站内检索 ---------- */
  function initSearch() {
    var list = document.getElementById('searchResult');
    if (!list || !window.SEARCH_INDEX_URL) return;

    var stat = document.getElementById('searchStat');
    var input = document.getElementById('searchKeyword');
    var params = new URLSearchParams(location.search);
    var keyword = (params.get('s') || '').trim();
    var module = params.get('module') || 'all';
    if (input) input.value = keyword;

    function normalize(s) { return (s || '').toLowerCase().replace(/\s+/g, ''); }
    var kw = normalize(keyword);

    function esc(s) {
      return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
      });
    }

    fetch(window.SEARCH_INDEX_URL)
      .then(function (r) { return r.json(); })
      .then(function (data) {
        var products = data.products || [];
        var articles = data.articles || [];
        if (module === 'article') products = [];

        var hits = [];
        if (kw) {
          products.forEach(function (p) {
            if (normalize(p.n).indexOf(kw) > -1 || normalize(p.p).indexOf(kw) > -1 || normalize(p.v).indexOf(kw) > -1) {
              hits.push({ type: 'product', p: p });
            }
          });
          articles.forEach(function (a) {
            if (normalize(a.t).indexOf(kw) > -1) hits.push({ type: 'article', a: a });
          });
        }

        if (!kw) {
          stat.textContent = '请输入关键词开始检索，例如“唐县”“无极”“乾隆”。共收录 ' +
            data.products.length + ' 部书目、' + data.articles.length + ' 篇文章。';
          return;
        }

        stat.innerHTML = '关键词“<b>' + esc(keyword) + '</b>”匹配到 ' + hits.length +
          ' 条结果（书目 ' + products.length + ' 部、文章 ' + articles.length + ' 篇）。';

        if (!hits.length) {
          list.innerHTML = '<li class="empty">没有找到匹配的条目。可以尝试只输入地名（如“唐县”），或联系客服代查。</li>';
          return;
        }

        list.innerHTML = hits.slice(0, 60).map(function (h) {
          if (h.type === 'product') {
            var p = h.p;
            return '<li>' +
              '<span class="thumb"><img src="' + esc(p.t || p.c) + '" alt="' + esc(p.n) + '" loading="lazy"></span>' +
              '<p class="name"><a href="' + esc(p.u) + '">' + esc(p.n) + ' PDF下载</a></p>' +
              '<p class="meta">' + esc(p.p) + (p.v ? ' · ' + esc(p.v) : '') + ' · PDF 电子影印版</p>' +
              '</li>';
          }
          var a = h.a;
          return '<li>' +
            '<p class="name"><a href="' + esc(a.u) + '">' + esc(a.t) + '</a></p>' +
            '<p class="meta">' + esc(a.d) + ' · 县志资讯</p>' +
            '</li>';
        }).join('');
      })
      .catch(function () {
        if (stat) stat.textContent = '检索索引加载失败，请刷新页面重试。';
      });
  }


  /* ---------- 列表工具条：排序 / 价格区间（纯前端，只作用于当前页） ---------- */
  function initListBar() {
    var bar = document.querySelector('[data-list-bar]');
    var list = document.querySelector('.productList');
    if (!bar || !list) return;
    var items = [].slice.call(list.querySelectorAll('dl[data-price]'));
    if (!items.length) return;
    var empty = document.querySelector('[data-list-empty]');
    var countEl = document.querySelector('[data-list-count]');
    var state = { sort: 'default', band: 'all' };

    var order = items.slice();

    function priceOf(el) { return parseFloat(el.getAttribute('data-price')) || 0; }

    function apply() {
      var shown = 0;
      order.forEach(function (el) {
        var p = priceOf(el);
        var ok = true;
        if (state.band === '0-10') ok = p <= 10;
        else if (state.band === '10-25') ok = p > 10 && p <= 25;
        else if (state.band === '25-') ok = p > 25;
        el.classList.toggle('none', !ok);
        if (ok) shown++;
      });
      if (empty) empty.classList.toggle('none', shown > 0);
      if (countEl) countEl.textContent = '本页 ' + shown + ' / ' + items.length + ' 部';
    }

    function sortBy(kind) {
      if (kind === 'default') {
        items.forEach(function (el) { list.insertBefore(el, empty || null); });
        return;
      }
      var sorted = items.slice().sort(function (a, b) {
        return kind === 'price-asc' ? priceOf(a) - priceOf(b) : priceOf(b) - priceOf(a);
      });
      sorted.forEach(function (el) { list.insertBefore(el, empty || null); });
    }

    bar.addEventListener('click', function (e) {
      var chip = e.target.closest ? e.target.closest('.lbChip') : null;
      if (!chip) return;
      e.preventDefault();
      if (chip.hasAttribute('data-sort')) {
        state.sort = chip.getAttribute('data-sort');
        [].forEach.call(bar.querySelectorAll('[data-sort]'), function (c) {
          c.classList.toggle('isOn', c === chip);
        });
        sortBy(state.sort);
      } else if (chip.hasAttribute('data-price')) {
        state.band = chip.getAttribute('data-price');
        [].forEach.call(bar.querySelectorAll('[data-price]'), function (c) {
          c.classList.toggle('isOn', c === chip);
        });
      }
      apply();
    });

    apply();
  }

  /* ---------- 图片骨架：加载中给浅灰流光，加载完淡入 ---------- */
  function initImageSkeleton() {
    var imgs = [].slice.call(document.querySelectorAll('img'));
    imgs.forEach(function (img) {
      if (img.complete && img.naturalWidth > 0) { img.classList.add('isLoaded'); return; }
      img.classList.add('isLoading');
      function done() {
        img.classList.remove('isLoading');
        img.classList.add('isLoaded');
        img.removeEventListener('load', done);
        img.removeEventListener('error', done);
      }
      img.addEventListener('load', done);
      img.addEventListener('error', done);
    });
  }

  function boot() {
    initSlider();
    initNav();
    initFav();
    initService();
    initSearch();
    initListBar();
    initImageSkeleton();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
