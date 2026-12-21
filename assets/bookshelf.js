/* Bookshelf index: category / favorites filters, search, time sort, and the right slide-over note drawer. */
(function () {
  var list = document.getElementById('lib-list');
  var rows = Array.prototype.slice.call(document.querySelectorAll('.lib-row'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip[data-filter]'));
  var search = document.getElementById('shelf-search');
  var status = document.getElementById('shelf-status');
  var empty = document.getElementById('shelf-empty');
  var clear = document.getElementById('clear-search');
  var sortSel = document.getElementById('shelf-sort');
  var filter = 'all';
  var query = '';

  /* background content made inert while the note drawer is open */
  function setBackgroundInert(on) {
    var els = document.querySelectorAll('.topbar, .page, .site-footer');
    for (var i = 0; i < els.length; i++) {
      if (on) { els[i].setAttribute('inert', ''); }
      else { els[i].removeAttribute('inert'); }
    }
  }

  var params = new URLSearchParams(window.location.search);
  var f = params.get('f');
  var c = params.get('c');
  if (f === 'favorite') { filter = 'favorite'; }
  else if (f === 'paper' || f === 'book' || f === 'essay') { filter = 'kind:' + f; }
  else if (c) { filter = 'cat:' + c; }
  if (params.get('q')) { query = params.get('q'); if (search) { search.value = query; } }

  function matchesFilter(el) {
    if (filter === 'all') return true;
    if (filter === 'favorite') return el.getAttribute('data-favorite') === '1';
    if (filter.indexOf('cat:') === 0) return el.getAttribute('data-category') === filter.slice(4);
    if (filter.indexOf('kind:') === 0) return el.getAttribute('data-kind') === filter.slice(5);
    return true;
  }

  function apply() {
    var shown = 0;
    var needle = query.trim().toLowerCase();
    rows.forEach(function (el) {
      var hay = (el.textContent + ' ' + (el.getAttribute('data-keywords') || '')).toLowerCase();
      var show = matchesFilter(el) && (!needle || hay.indexOf(needle) !== -1);
      el.hidden = !show;
      if (show) { shown++; }
    });
    chips.forEach(function (ch) {
      var active = ch.getAttribute('data-filter') === filter;
      ch.classList.toggle('is-active', active);
      ch.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    if (status) { status.textContent = 'showing ' + shown + ' of ' + rows.length + (rows.length === 1 ? ' note' : ' notes'); }
    if (empty) { empty.classList.toggle('is-visible', shown === 0); }
  }

  function sortRows(direction) {
    if (!list) return;
    var factor = direction === 'oldest' ? 1 : -1;
    rows.sort(function (a, b) {
      var pa = a.getAttribute('data-pinned') === '1' ? 1 : 0;
      var pb = b.getAttribute('data-pinned') === '1' ? 1 : 0;
      if (pa !== pb) return pb - pa;
      var ta = parseInt(a.getAttribute('data-time') || '0', 10);
      var tb = parseInt(b.getAttribute('data-time') || '0', 10);
      if (ta === tb) return 0;
      return (ta - tb) * factor;
    });
    rows.forEach(function (r) { list.appendChild(r); });
  }

  chips.forEach(function (ch) {
    ch.addEventListener('click', function () { filter = ch.getAttribute('data-filter'); apply(); });
  });
  if (search) {
    search.addEventListener('input', function () { query = search.value; apply(); });
  }
  if (clear) {
    clear.addEventListener('click', function () {
      query = ''; filter = 'all';
      if (search) { search.value = ''; }
      apply();
    });
  }
  if (sortSel) {
    sortSel.addEventListener('change', function () { sortRows(sortSel.value); });
  }

  /* ---------- right slide-over note drawer ---------- */
  var drawer = document.getElementById('note-drawer');
  var backdrop = document.getElementById('note-backdrop');
  var drawerContent = document.getElementById('note-drawer-content');
  var closeBtn = document.getElementById('note-close');
  var lastFocus = null;
  var closeTimer = null;

  function openNote(slug, trigger) {
    if (!drawer || !drawerContent) return;
    var tpl = document.getElementById('note-tpl-' + slug);
    if (!tpl) return;
    if (closeTimer) { window.clearTimeout(closeTimer); closeTimer = null; }
    drawerContent.innerHTML = '';
    drawerContent.appendChild(tpl.content.cloneNode(true));
    drawerContent.scrollTop = 0;
    backdrop.hidden = false;
    lastFocus = trigger || document.activeElement;
    document.body.classList.add('drawer-open');
    setBackgroundInert(true);
    void drawer.offsetWidth;
    drawer.classList.add('is-open');
    backdrop.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    if (closeBtn) {
      window.setTimeout(function () {
        try { closeBtn.focus({ preventScroll: true }); } catch (e) {}
      }, 130);
    }
    if (window.location.hash !== '#note-' + slug) {
      try { window.history.replaceState(null, '', '#note-' + slug); } catch (e) {}
    }
  }

  function clearNoteUrl() {
    try {
      var u = new URL(window.location.href);
      u.hash = '';
      u.searchParams.delete('note');
      window.history.replaceState(null, '', u.pathname + u.search);
    } catch (e) {}
  }

  function closeNote() {
    if (!drawer || !drawer.classList.contains('is-open')) return;
    drawer.classList.remove('is-open');
    backdrop.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('drawer-open');
    setBackgroundInert(false);
    clearNoteUrl();
    if (closeTimer) window.clearTimeout(closeTimer);
    closeTimer = window.setTimeout(function () {
      if (!drawer.classList.contains('is-open')) {
        backdrop.hidden = true;
        drawerContent.innerHTML = '';
      }
      closeTimer = null;
    }, 430);
    if (lastFocus && typeof lastFocus.focus === 'function') {
      try { lastFocus.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  if (drawer) {
    document.addEventListener('click', function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest('[data-note]') : null;
      if (!link) return;
      if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      openNote(link.getAttribute('data-note'), link);
    });
    if (closeBtn) closeBtn.addEventListener('click', closeNote);
    if (backdrop) backdrop.addEventListener('click', closeNote);
    document.addEventListener('keydown', function (ev) {
      if (!drawer.classList.contains('is-open')) return;
      if (ev.key === 'Escape' || ev.key === 'Esc') {
        ev.preventDefault();
        closeNote();
        return;
      }
      if (ev.key === 'Tab') {
        var focusables = Array.prototype.filter.call(
          drawer.querySelectorAll('a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])'),
          function (el) { return el.offsetParent !== null; }
        );
        if (!focusables.length) { ev.preventDefault(); return; }
        var first = focusables[0];
        var last = focusables[focusables.length - 1];
        if (ev.shiftKey) {
          if (document.activeElement === first || !drawer.contains(document.activeElement)) {
            ev.preventDefault();
            last.focus();
          }
        } else {
          if (document.activeElement === last || !drawer.contains(document.activeElement)) {
            ev.preventDefault();
            first.focus();
          }
        }
      }
    });
    var hashMatch = (window.location.hash || '').match(/^#note-([a-z0-9-]+)$/);
    var noteParam = params.get('note');
    var initialSlug = hashMatch ? hashMatch[1] : noteParam;
    if (initialSlug) {
      window.setTimeout(function () { openNote(initialSlug, null); }, 80);
    }
  }

  sortRows('newest');
  apply();
})();
