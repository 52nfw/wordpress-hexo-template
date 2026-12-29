/* 中国县志大全 · 数字方志馆 前端脚本
   模块：馆头吸顶 / 抽屉与检索开关 / 公告折叠 / 列表排序与价格筛选 / 站内检索 / 客服与回顶 / 图片骨架与源站兜底 */
(function () {
  'use strict';

  var mqMobile = function () { return window.matchMedia('(max-width: 720px)').matches; };

  /* ---------- 馆头吸顶阴影 ---------- */
  function initSticky() {
    var head = document.getElementById('masthead');
    if (!head) return;
    var on = false;
    function check() {
      var should = window.pageYOffset > 6;
      if (should !== on) { on = should; head.classList.toggle('isStuck', should); }
    }
    window.addEventListener('scroll', check, { passive: true });
    check();
  }

  /* ---------- 抽屉菜单 / 手机检索 ---------- */
  function initMast() {
    var menu = document.getElementById('menuBtn');
    var drawer = document.getElementById('drawer');
    var searchToggle = document.getElementById('searchToggle');
    var body = document.body;

    function setDrawer(open) {
      body.classList.toggle('drawerOpen', open);
      if (drawer) drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
      if (menu) menu.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        body.classList.remove('searchOpen');
        if (searchToggle) searchToggle.setAttribute('aria-expanded', 'false');
        var first = drawer && drawer.querySelector('input');
        if (first && mqMobile()) setTimeout(function () { first.focus(); }, 120);
      }
    }

    if (menu) {
      menu.addEventListener('click', function () {
        setDrawer(!body.classList.contains('drawerOpen'));
      });
    }

    if (searchToggle) {
      searchToggle.addEventListener('click', function () {
        var open = !body.classList.contains('searchOpen');
        body.classList.toggle('searchOpen', open);
        searchToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (open) {
          setDrawer(false);
          var input = document.querySelector('.mastSearch input');
          if (input) setTimeout(function () { input.focus(); }, 120);
        }
      });
    }

    document.addEventListener('click', function (e) {
      if (body.classList.contains('drawerOpen') && drawer && !drawer.contains(e.target) && menu && !menu.contains(e.target)) {
        setDrawer(false);
      }
      if (body.classList.contains('searchOpen')) {
        var box = document.querySelector('.mastSearch');
        if (box && !box.contains(e.target) && searchToggle && !searchToggle.contains(e.target)) {
          body.classList.remove('searchOpen');
          searchToggle.setAttribute('aria-expanded', 'false');
        }
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      setDrawer(false);
      body.classList.remove('searchOpen');
      if (searchToggle) searchToggle.setAttribute('aria-expanded', 'false');
    });

    // 视口回到桌面宽度时清掉移动态
    window.addEventListener('resize', function () {
      if (!mqMobile()) {
        setDrawer(false);
        body.classList.remove('searchOpen');
        if (searchToggle) searchToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /* ---------- 公告折叠（仅手机） ---------- */
  function initNotice() {
    var bar = document.querySelector('.noticeBar');
    var btn = document.getElementById('ntToggle');
    if (!bar || !btn) return;
    if (!mqMobile()) { btn.style.display = 'none'; return; }
    var text = bar.querySelector('.marquee span');
    if (text && text.scrollHeight <= text.clientHeight + 2) { btn.style.display = 'none'; return; }
    btn.addEventListener('click', function () {
      var open = bar.classList.toggle('open');
      btn.textContent = open ? '收起' : '展开';
    });
  }

  /* ---------- 浮动客服 + 回到顶部 ---------- */
  function initService() {
    var box = document.getElementById('onlineService');
    if (box) {
      var handle = document.getElementById('osHandle');
      if (handle) {
        handle.addEventListener('click', function (e) {
          e.stopPropagation();
          box.classList.toggle('open');
        });
        document.addEventListener('click', function (e) {
          if (!box.contains(e.target)) box.classList.remove('open');
        });
      }
    }
    var top = document.getElementById('goTop');
    if (top) {
      top.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
      window.addEventListener('scroll', function () {
        top.classList.toggle('show', window.pageYOffset > 460);
      }, { passive: true });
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

    function hl(s) {
      var safe = esc(s);
      if (!keyword) return safe;
      try {
        var re = new RegExp('(' + keyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
        return safe.replace(re, '<em>$1</em>');
      } catch (e) { return safe; }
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
          stat.textContent = '输入地名或书名开始检索，例如“唐县”“无极”“乾隆”。馆内现有 ' +
            data.products.length + ' 部书目、' + data.articles.length + ' 篇文章。';
          return;
        }

        stat.innerHTML = '关键词“<b>' + esc(keyword) + '</b>”匹配 <b>' + hits.length + '</b> 条 · 书目 ' +
          hits.filter(function (h) { return h.type === 'product'; }).length + ' 部 · 文章 ' +
          hits.filter(function (h) { return h.type === 'article'; }).length + ' 篇';

        if (!hits.length) {
          list.innerHTML = '<li class="empty">没有匹配的条目。可只输入地名（如“唐县”）再试，或联系客服代查代找。</li>';
          return;
        }

        list.innerHTML = hits.slice(0, 60).map(function (h) {
          if (h.type === 'product') {
            var p = h.p;
            return '<li>' +
              '<span class="thumb"><img src="' + esc(p.t || p.c) + '" alt="' + esc(p.n) + '" loading="lazy"></span>' +
              '<div>' +
              '<p class="name"><a href="' + esc(p.u) + '">' + hl(p.n) + ' PDF下载</a></p>' +
              '<p class="meta">' + esc(p.p) + (p.v ? ' · ' + esc(p.v) : '') + ' · PDF 电子影印版</p>' +
              '</div></li>';
          }
          var a = h.a;
          return '<li>' +
            '<span class="thumb"></span>' +
            '<div>' +
            '<p class="name"><a href="' + esc(a.u) + '">' + hl(a.t) + '</a></p>' +
            '<p class="meta">' + esc(a.d) + ' · 方志资讯</p>' +
            '</div></li>';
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
    // 价格筛选/排序已下线（2026-12-29），无胶囊时不再接管工具条
    if (!bar.querySelector('.lbChip')) return;
    var state = { sort: 'default', band: 'all' };

    function priceOf(el) { return parseFloat(el.getAttribute('data-price')) || 0; }

    function apply() {
      var shown = 0;
      items.forEach(function (el) {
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
      bar.classList.toggle('isFiltered', state.sort !== 'default' || state.band !== 'all');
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

  /* ---------- 图片：骨架 + 图床失败回退源站 ---------- */
  function initImageSkeleton() {
    var imgs = [].slice.call(document.querySelectorAll('img'));
    // 失败回退链（直链 → 302 短链 → 源站）统一由 layout 里的捕获式 error 监听处理，
    // 这里只负责骨架屏与渐显，避免两套回退互相抢 data-fallback 属性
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

  /* ---------- 导航当前栏目若被挤出可视区，横向滚到中间 ---------- */
  function initRegionBar() {
    [].forEach.call(document.querySelectorAll('[data-region]'), function (wrap) {
      var bar = wrap.querySelector('.regionBar');
      if (!bar) return;
      var prev = wrap.querySelector('.rbPrev');
      var next = wrap.querySelector('.rbNext');

      function maxScroll() {
        return Math.max(0, bar.scrollWidth - bar.clientWidth);
      }
      function sync() {
        var max = maxScroll();
        wrap.classList.toggle('isOverflow', max > 4);
        wrap.classList.toggle('atStart', bar.scrollLeft <= 2);
        wrap.classList.toggle('atEnd', bar.scrollLeft >= max - 2);
      }
      function step(dir) {
        bar.scrollBy({ left: dir * Math.max(240, bar.clientWidth * 0.7), behavior: 'smooth' });
      }
      if (prev) prev.addEventListener('click', function () { step(-1); });
      if (next) next.addEventListener('click', function () { step(1); });

      // 鼠标/触控板拖拽：按住左右拖动胶囊条
      var down = false, startX = 0, startLeft = 0, dragged = false, pid = null;
      bar.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'touch') return;           // 触屏交给原生横向滑动
        if (e.button !== 0) return;
        down = true;
        dragged = false;
        startX = e.clientX;
        startLeft = bar.scrollLeft;
        pid = e.pointerId;
      });
      bar.addEventListener('pointermove', function (e) {
        if (!down) return;
        var dx = e.clientX - startX;
        if (Math.abs(dx) > 4 && !dragged) { dragged = true; bar.classList.add('isDragging'); }
        bar.scrollLeft = startLeft - dx;
      });
      function stopDrag() {
        if (!down) return;
        down = false;
        bar.classList.remove('isDragging');
        if (pid !== null) { try { bar.releasePointerCapture(pid); } catch (err) {} pid = null; }
      }
      bar.addEventListener('pointerup', stopDrag);
      bar.addEventListener('pointercancel', stopDrag);
      bar.addEventListener('pointerleave', stopDrag);
      // 拖拽结束时抑制一次点击，避免误跳转
      bar.addEventListener('click', function (e) {
        if (dragged) { e.preventDefault(); e.stopPropagation(); dragged = false; }
      }, true);

      // 滚轮横移：竖向滚轮在可继续横移时转为横向，到头则放行页面滚动
      bar.addEventListener('wheel', function (e) {
        if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
        var before = bar.scrollLeft;
        bar.scrollLeft = before + e.deltaY;
        if (bar.scrollLeft !== before) e.preventDefault();
      }, { passive: false });

      bar.addEventListener('scroll', sync, { passive: true });
      window.addEventListener('resize', sync);

      // 当前选中省份滚到可视区中间
      var cur = bar.querySelector('a.cur');
      if (cur) {
        var b = cur.getBoundingClientRect();
        var w = bar.getBoundingClientRect();
        if (b.left < w.left || b.right > w.right) {
          bar.scrollLeft += (b.left - w.left) - (w.width - b.width) / 2;
        }
      }
      sync();
    });
  }

  function boot() {
    initSticky();
    initMast();
    initNotice();
    initService();
    initSearch();
    initListBar();
    initImageSkeleton();
    initRegionBar();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
