/* Site-wide command palette: Ctrl/Cmd+K or the search icon in the top bar. */
(function () {
  var current = document.currentScript;
  var base = '';
  if (current && current.src) {
    base = current.src.replace(/assets\/palette\.js(?:\?.*)?$/, '');
  }

  var overlay, input, resultsEl;
  var isOpen = false;
  var lastFocus = null;
  var items = [];
  var active = -1;
  var indexCache = null;
  var indexLoading = false;
  var pendingRender = null;

  function setBgInert(on) {
    var els = document.querySelectorAll('.topbar, .page, .site-footer, .note-drawer, .note-backdrop');
    for (var i = 0; i < els.length; i++) {
      if (on) { els[i].setAttribute('inert', ''); }
      else { els[i].removeAttribute('inert'); }
    }
  }

  function loadIndex(cb) {
    if (indexCache) { cb(indexCache); return; }
    if (window.SITE_SEARCH) { indexCache = window.SITE_SEARCH; cb(indexCache); return; }
    if (indexLoading) { pendingRender = cb; return; }
    indexLoading = true;
    var s = document.createElement('script');
    s.src = base + 'assets/search-index.js';
    s.onload = function () {
      indexCache = window.SITE_SEARCH || [];
      indexLoading = false;
      if (pendingRender) { var p = pendingRender; pendingRender = null; p(indexCache); }
    };
    s.onerror = function () {
      indexCache = [];
      indexLoading = false;
      if (pendingRender) { var p = pendingRender; pendingRender = null; p(indexCache); }
    };
    document.head.appendChild(s);
  }

  function esc(s) {
    return (s || '').replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function build() {
    overlay = document.createElement('div');
    overlay.id = 'site-palette';
    overlay.className = 'palette-overlay';
    overlay.hidden = true;
    overlay.innerHTML =
      '<div class="palette" role="dialog" aria-modal="true" aria-label="Search the site">' +
        '<div class="palette-input-row">' +
          '<svg class="palette-search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>' +
          '<input id="palette-input" class="palette-input" type="text" placeholder="search pages, posts, bookshelf notes…" autocomplete="off" spellcheck="false" aria-label="Search the site">' +
          '<kbd class="palette-esc">esc</kbd>' +
        '</div>' +
        '<div class="palette-results" id="palette-results" role="listbox" aria-label="Search results"></div>' +
        '<div class="palette-foot"><span><kbd>↑</kbd><kbd>↓</kbd> navigate</span><span><kbd>↵</kbd> open</span><span><kbd>esc</kbd> close</span><span class="palette-foot-brand">ritik.a. search</span></div>' +
      '</div>';
    document.body.appendChild(overlay);
    input = overlay.querySelector('#palette-input');
    resultsEl = overlay.querySelector('#palette-results');
    overlay.addEventListener('mousedown', function (ev) { if (ev.target === overlay) close(); });
    input.addEventListener('input', function () { render(input.value); });
    input.addEventListener('keydown', function (ev) {
      if (ev.key === 'ArrowDown') { ev.preventDefault(); move(1); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); move(-1); }
      else if (ev.key === 'Enter') { ev.preventDefault(); if (items[active]) go(items[active]); }
      else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); close(); }
    });
  }

  function render(q) {
    var query = (q || '').trim();
    var lower = query.toLowerCase();
    loadIndex(function (data) {
      if (input && input.value.trim() !== query) { render(input.value); return; }
      var terms = lower.split(/\s+/).filter(Boolean);
      var scored = [];
      data.forEach(function (item, idx) {
        var title = (item.title || '').toLowerCase();
        var desc = (item.description || '').toLowerCase();
        var kind = (item.kind || '').toLowerCase();
        var tags = (item.tags || '').toLowerCase();
        var hay = title + ' ' + desc + ' ' + kind + ' ' + tags;
        var ok = terms.every(function (t) { return hay.indexOf(t) !== -1; });
        if (!ok) return;
        var score = 0;
        if (!terms.length) {
          score = 100 - Math.min(idx, 60);
        } else {
          if (title.indexOf(terms[0]) === 0) score += 50;
          else if (title.indexOf(terms[0]) !== -1) score += 25;
          terms.forEach(function (t) {
            if (title.indexOf(t) !== -1) score += 8;
            if (tags.indexOf(t) !== -1) score += 3;
          });
        }
        scored.push({ item: item, score: score, idx: idx });
      });
      scored.sort(function (a, b) { return b.score - a.score || a.idx - b.idx; });
      items = scored.slice(0, 10).map(function (x) { return x.item; });
      active = items.length ? 0 : -1;
      if (!items.length) {
        resultsEl.innerHTML = '<div class="palette-empty">No matches for “' + esc(query) + '”. Try “bookshelf”, “clickfix”, “audit” or “rfc”.</div>';
        return;
      }
      resultsEl.innerHTML = items.map(function (item, i) {
        return '<a class="palette-result' + (i === active ? ' is-active' : '') + '" role="option" aria-selected="' + (i === active ? 'true' : 'false') + '" data-idx="' + i + '" href="' + esc(base + item.url) + '">' +
          '<span class="palette-result-main">' +
            '<span class="palette-result-title">' + esc(item.title) + '</span>' +
            '<span class="palette-result-desc">' + esc(item.description || '') + '</span>' +
          '</span>' +
          '<span class="palette-kind">' + esc(item.kind || 'page') + '</span>' +
        '</a>';
      }).join('');
      Array.prototype.forEach.call(resultsEl.querySelectorAll('.palette-result'), function (el) {
        el.addEventListener('mousemove', function () {
          var i = parseInt(el.getAttribute('data-idx'), 10);
          if (i !== active) { active = i; highlight(); }
        });
        el.addEventListener('click', function (ev) {
          ev.preventDefault();
          var i = parseInt(el.getAttribute('data-idx'), 10);
          if (items[i]) go(items[i]);
        });
      });
    });
  }

  function highlight() {
    Array.prototype.forEach.call(resultsEl.querySelectorAll('.palette-result'), function (el, i) {
      var on = i === active;
      el.classList.toggle('is-active', on);
      el.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }

  function move(delta) {
    if (!items.length) return;
    active = (active + delta + items.length) % items.length;
    highlight();
    var el = resultsEl.querySelectorAll('.palette-result')[active];
    if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' });
  }

  function go(item) {
    if (!item) return;
    close();
    window.location.href = base + item.url;
  }

  function open() {
    if (document.body.classList.contains('drawer-open')) return;
    if (!overlay) build();
    isOpen = true;
    lastFocus = document.activeElement;
    overlay.hidden = false;
    document.body.classList.add('palette-open');
    setBgInert(true);
    Array.prototype.forEach.call(document.querySelectorAll('.palette-toggle'), function (b) { b.setAttribute('aria-expanded', 'true'); });
    void overlay.offsetWidth;
    overlay.classList.add('is-open');
    input.value = '';
    render('');
    window.setTimeout(function () { try { input.focus(); } catch (e) {} }, 30);
  }

  function close() {
    if (!overlay || !isOpen) return;
    isOpen = false;
    overlay.classList.remove('is-open');
    document.body.classList.remove('palette-open');
    setBgInert(false);
    Array.prototype.forEach.call(document.querySelectorAll('.palette-toggle'), function (b) { b.setAttribute('aria-expanded', 'false'); });
    window.setTimeout(function () { if (!isOpen) overlay.hidden = true; }, 220);
    if (lastFocus && lastFocus.focus) {
      try { lastFocus.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  function injectButton() {
    var bar = document.querySelector('.topbar-inner');
    if (!bar || bar.querySelector('.palette-toggle')) return;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'palette-toggle';
    btn.setAttribute('aria-label', 'Search the site (Ctrl+K)');
    btn.setAttribute('aria-haspopup', 'dialog');
    btn.setAttribute('aria-controls', 'site-palette');
    btn.setAttribute('aria-expanded', 'false');
    btn.title = 'search (Ctrl+K)';
    btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>';
    btn.addEventListener('click', open);
    var toggle = bar.querySelector('.theme-toggle');
    if (toggle) bar.insertBefore(btn, toggle); else bar.appendChild(btn);
  }

  document.addEventListener('keydown', function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && (ev.key === 'k' || ev.key === 'K')) {
      if (!isOpen && document.body.classList.contains('drawer-open')) return;
      ev.preventDefault();
      if (isOpen) close(); else open();
    } else if (ev.key === 'Escape' && isOpen) {
      if (ev.defaultPrevented) return;
      ev.preventDefault();
      close();
    } else if (ev.key === 'Tab' && isOpen && overlay) {
      var focusables = Array.prototype.filter.call(
        overlay.querySelectorAll('a[href], button:not([disabled]), input, [tabindex]:not([tabindex="-1"])'),
        function (el) { return el.offsetParent !== null; }
      );
      if (!focusables.length) return;
      var first = focusables[0];
      var last = focusables[focusables.length - 1];
      if (ev.shiftKey) {
        if (document.activeElement === first || !overlay.contains(document.activeElement)) {
          ev.preventDefault();
          last.focus();
        }
      } else if (document.activeElement === last || !overlay.contains(document.activeElement)) {
        ev.preventDefault();
        first.focus();
      }
    }
  });

  injectButton();
})();
