/* Audit record: right slide-over drawer with findings, collapsible code blocks and copy buttons. */
(function () {
  var drawer = document.getElementById('audit-drawer');
  var backdrop = document.getElementById('audit-backdrop');
  var content = document.getElementById('audit-drawer-content');
  var closeBtn = document.getElementById('audit-close');
  if (!drawer || !backdrop || !content) return;

  var lastFocus = null;
  var closeTimer = null;

  function setBackgroundInert(on) {
    var els = document.querySelectorAll('.topbar, .page, .site-footer');
    for (var i = 0; i < els.length; i++) {
      if (on) { els[i].setAttribute('inert', ''); }
      else { els[i].removeAttribute('inert'); }
    }
  }

  function clearUrl() {
    try {
      var u = new URL(window.location.href);
      u.searchParams.delete('audit');
      if (/^#finding-\d+$/.test(u.hash)) { u.hash = ''; }
      window.history.replaceState(null, '', u.pathname + u.search + u.hash);
    } catch (e) {}
  }

  function openAudit(slug, trigger) {
    var tpl = document.getElementById('audit-tpl-' + slug);
    if (!tpl) return;
    if (closeTimer) { window.clearTimeout(closeTimer); closeTimer = null; }
    var alreadyOpen = drawer.classList.contains('is-open');
    if (!alreadyOpen) { lastFocus = trigger || document.activeElement; }
    content.innerHTML = '';
    content.appendChild(tpl.content.cloneNode(true));
    content.scrollTop = 0;
    backdrop.hidden = false;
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
    try {
      var u = new URL(window.location.href);
      u.searchParams.set('audit', slug);
      if (!/^#finding-\d+$/.test(u.hash)) { u.hash = ''; }
      window.history.replaceState(null, '', u.pathname + u.search + u.hash);
    } catch (e) {}
    window.setTimeout(function () {
      var hm = (window.location.hash || '').match(/^#finding-(\d+)$/);
      if (hm) {
        var target = content.querySelector('#finding-' + hm[1]);
        if (target) { content.scrollTop = Math.max(0, target.offsetTop - 14); }
      }
    }, 60);
  }

  function closeAudit() {
    if (!drawer.classList.contains('is-open')) return;
    drawer.classList.remove('is-open');
    backdrop.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('drawer-open');
    setBackgroundInert(false);
    clearUrl();
    if (closeTimer) window.clearTimeout(closeTimer);
    closeTimer = window.setTimeout(function () {
      if (!drawer.classList.contains('is-open')) {
        backdrop.hidden = true;
        content.innerHTML = '';
      }
      closeTimer = null;
    }, 430);
    if (lastFocus && typeof lastFocus.focus === 'function') {
      try { lastFocus.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (e) {}
      ta.parentNode.removeChild(ta);
    }
  }

  document.addEventListener('click', function (ev) {
    if (!ev.target || !ev.target.closest) return;

    /* expand / collapse a code block */
    var toggle = ev.target.closest('.code-toggle');
    if (toggle) {
      var panelId = toggle.getAttribute('aria-controls');
      var panel = panelId ? document.getElementById(panelId) : null;
      if (panel) {
        var isOpen = toggle.getAttribute('aria-expanded') === 'true';
        toggle.setAttribute('aria-expanded', isOpen ? 'false' : 'true');
        panel.hidden = isOpen;
        var label = toggle.getAttribute('data-label') || 'code';
        var txt = toggle.querySelector('.toggle-text');
        if (txt) { txt.textContent = (isOpen ? 'show ' : 'hide ') + label; }
      }
      return;
    }

    /* copy code inside the drawer */
    var copyBtn = ev.target.closest('.audit-drawer .code-copy');
    if (copyBtn) {
      var pre = copyBtn.parentNode.querySelector('pre code') || copyBtn.parentNode.querySelector('pre');
      if (pre) {
        copyText(pre.innerText, function () {
          copyBtn.textContent = 'copied ✓';
          copyBtn.classList.add('is-copied');
          window.setTimeout(function () {
            copyBtn.textContent = 'copy';
            copyBtn.classList.remove('is-copied');
          }, 1600);
        });
      }
      return;
    }

    /* next / previous audit inside drawer */
    var jump = ev.target.closest('[data-audit-jump]');
    if (jump) {
      ev.preventDefault();
      openAudit(jump.getAttribute('data-audit-jump'), null);
      return;
    }

    /* let real links (GitHub writeup, etc.) behave normally */
    if (ev.target.closest('a[href]')) return;

    /* open via title button / row click */
    var openBtn = ev.target.closest('.audit-open');
    if (openBtn) {
      ev.preventDefault();
      openAudit(openBtn.getAttribute('data-audit'), openBtn);
      return;
    }
    var row = ev.target.closest('.audit-row[data-audit]');
    if (row) {
      ev.preventDefault();
      openAudit(row.getAttribute('data-audit'), row.querySelector('.audit-open') || row);
    }
  });

  if (closeBtn) closeBtn.addEventListener('click', closeAudit);
  if (backdrop) backdrop.addEventListener('click', closeAudit);

  document.addEventListener('keydown', function (ev) {
    if (!drawer.classList.contains('is-open')) return;
    if (ev.key === 'Escape' || ev.key === 'Esc') {
      if (ev.defaultPrevented) return;
      ev.preventDefault();
      closeAudit();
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
      } else if (document.activeElement === last || !drawer.contains(document.activeElement)) {
        ev.preventDefault();
        first.focus();
      }
    }
  });

  /* Deep link: ?audit=kuru#finding-2 */
  var params = new URLSearchParams(window.location.search);
  var initial = params.get('audit');
  if (initial && document.getElementById('audit-tpl-' + initial)) {
    window.setTimeout(function () { openAudit(initial, null); }, 80);
  }
})();
