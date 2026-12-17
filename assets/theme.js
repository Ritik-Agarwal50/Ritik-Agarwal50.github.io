/* Theme toggle with an ink-spread transition.
   Preference is stored in localStorage under "ritik-theme".
   The initial data-theme attribute is set by a tiny inline script in <head>. */
(function () {
  var KEY = 'ritik-theme';
  var root = document.documentElement;

  function current() {
    return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  function syncButtons() {
    var dark = current() === 'dark';
    var buttons = document.querySelectorAll('.theme-toggle');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
      buttons[i].setAttribute('title', dark ? 'switch to light mode' : 'switch to dark mode');
      buttons[i].setAttribute('aria-pressed', dark ? 'true' : 'false');
    }
  }

  function applyTheme(theme) {
    if (theme === 'dark') {
      root.setAttribute('data-theme', 'dark');
    } else {
      root.removeAttribute('data-theme');
    }
    try { localStorage.setItem(KEY, theme); } catch (e) {}
    syncButtons();
  }

  var busy = false;

  function spread(theme, x, y) {
    if (busy) return;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce || !document.body) { applyTheme(theme); return; }
    busy = true;

    var vw = window.innerWidth;
    var vh = window.innerHeight;
    var dx = Math.max(x, vw - x);
    var dy = Math.max(y, vh - y);
    var radius = Math.sqrt(dx * dx + dy * dy);
    var size = Math.ceil(radius * 2.35 + 140);

    var ink = document.createElement('div');
    ink.className = 'ink-spread';
    ink.setAttribute('aria-hidden', 'true');
    ink.style.setProperty('--ink-color', theme === 'dark' ? '#161310' : '#efe9dc');
    ink.style.width = size + 'px';
    ink.style.height = size + 'px';
    ink.style.left = (x - size / 2) + 'px';
    ink.style.top = (y - size / 2) + 'px';
    document.body.appendChild(ink);

    /* force layout so the initial scale(0) is committed before transitioning */
    void ink.offsetWidth;
    ink.classList.add('is-spreading');

    var finished = false;
    function reveal() {
      if (finished) return;
      finished = true;
      applyTheme(theme);
      ink.classList.add('is-revealing');
      window.setTimeout(function () {
        if (ink.parentNode) { ink.parentNode.removeChild(ink); }
        busy = false;
      }, 420);
    }

    ink.addEventListener('transitionend', function (ev) {
      if (ev.target === ink && ev.propertyName === 'transform') { reveal(); }
    });
    /* safety net if transitionend never fires */
    window.setTimeout(reveal, 920);
  }

  document.addEventListener('click', function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest('.theme-toggle') : null;
    if (!btn) return;
    ev.preventDefault();
    var rect = btn.getBoundingClientRect();
    var x = rect.left + rect.width / 2;
    var y = rect.top + rect.height / 2;
    spread(current() === 'dark' ? 'light' : 'dark', x, y);
  });

  syncButtons();
})();
