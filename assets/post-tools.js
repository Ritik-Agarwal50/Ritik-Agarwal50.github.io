/* Long-form post tools: reading progress bar + copy buttons on code blocks. */
(function () {
  /* reading progress bar */
  var bar = document.createElement('div');
  bar.className = 'read-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(bar);

  function updateProgress() {
    var doc = document.documentElement;
    var max = doc.scrollHeight - doc.clientHeight;
    var top = window.pageYOffset || doc.scrollTop || 0;
    var p = max > 0 ? Math.min(1, Math.max(0, top / max)) : 0;
    bar.style.transform = 'scaleX(' + p + ')';
  }
  window.addEventListener('scroll', updateProgress, { passive: true });
  window.addEventListener('resize', updateProgress);
  updateProgress();

  /* copy buttons for code blocks */
  function fallbackCopy(text, done) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) {}
    ta.parentNode.removeChild(ta);
  }

  var blocks = document.querySelectorAll('.post-body pre');
  Array.prototype.forEach.call(blocks, function (pre) {
    if (pre.parentNode && pre.parentNode.className && pre.parentNode.className.indexOf('code-shell') !== -1) return;
    var shell = document.createElement('div');
    shell.className = 'code-shell';
    pre.parentNode.insertBefore(shell, pre);
    shell.appendChild(pre);

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'code-copy';
    btn.textContent = 'copy';
    btn.setAttribute('aria-label', 'Copy code to clipboard');
    shell.appendChild(btn);

    btn.addEventListener('click', function () {
      var codeEl = pre.querySelector('code');
      var text = codeEl ? codeEl.innerText : pre.innerText;
      function done() {
        btn.textContent = 'copied ✓';
        btn.classList.add('is-copied');
        window.setTimeout(function () {
          btn.textContent = 'copy';
          btn.classList.remove('is-copied');
        }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function () { fallbackCopy(text, done); });
      } else {
        fallbackCopy(text, done);
      }
    });
  });
})();
