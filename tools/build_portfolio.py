#!/usr/bin/env python3
"""Rebuild portfolio.html from audits-data.json (audit rows + right-side findings drawer)."""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "audits-data.json")


def esc(s):
    return html.escape(s or "", quote=True)


def line_count(code):
    return len([l for l in (code or "").splitlines()]) or 1


def finding_html(f, idx, slug):
    out = []
    out.append(f'<article class="finding" id="finding-{idx}">')
    out.append('  <div class="finding-head">')
    out.append(f'    <span class="finding-num">{idx:02d}</span>')
    out.append(f'    <h2>{esc(f.get("title", ""))}</h2>')
    out.append('  </div>')
    if f.get("summary"):
        out.append(f'  <div class="finding-summary">{f["summary"]}</div>')

    pre_sections = [s for s in f.get("sections", []) if s.get("label") != "fix"]
    fix_sections = [s for s in f.get("sections", []) if s.get("label") == "fix"]

    for sec in pre_sections:
        label = sec.get("label") or ""
        cls = "finding-section" + (" is-" + label.replace(" ", "-") if label else "")
        out.append(f'  <div class="{cls}">')
        if label:
            out.append(f'    <div class="finding-label">{esc(label)}</div>')
        out.append(f'    <div class="finding-html">{sec.get("html", "")}</div>')
        out.append('  </div>')

    for ci, code in enumerate(f.get("codes", []) or []):
        label = code.get("label", "code")
        lang = code.get("lang", "text")
        nlines = line_count(code.get("code", ""))
        panel_id = f"code-{slug}-{idx}-{ci}"
        out.append('  <div class="finding-code">')
        out.append(f'    <button class="code-toggle" type="button" aria-expanded="false" aria-controls="{panel_id}" data-label="{esc(label)}">')
        out.append(f'      <span class="toggle-text">show {esc(label)}</span>')
        out.append(f'      <span class="toggle-meta">{nlines} lines</span>')
        out.append('      <span class="toggle-chev" aria-hidden="true">▾</span>')
        out.append('    </button>')
        out.append(f'    <div class="finding-code-panel" id="{panel_id}" hidden>')
        out.append('      <div class="code-shell">')
        out.append(f'        <pre><code class="language-{esc(lang)}">{html.escape(code.get("code", ""))}</code></pre>')
        out.append('        <button class="code-copy" type="button" aria-label="Copy code to clipboard">copy</button>')
        out.append('      </div>')
        out.append('    </div>')
        out.append('  </div>')

    for sec in fix_sections:
        out.append('  <div class="finding-section is-fix">')
        out.append('    <div class="finding-label">fix</div>')
        out.append(f'    <div class="finding-html">{sec.get("html", "")}</div>')
        out.append('  </div>')

    out.append('</article>')
    return "\n".join(out)


def build():
    audits = json.load(open(DATA, encoding="utf-8"))
    ordered = audits

    rows = []
    templates = []
    n = len(ordered)
    for i, a in enumerate(ordered):
        slug = a["slug"]
        is_private = bool(a.get("private"))
        if is_private:
            rows.append(f'''        <article class="audit-row" id="{esc(slug)}" data-audit="{esc(slug)}">
          <div class="audit-head">
            <span class="pill {esc(a.get('pill', 'c-plum'))}">{esc(a.get('platform', 'NDA'))}</span>
            <h3><button class="audit-open" type="button" data-audit="{esc(slug)}">{esc(a.get('protocol', 'Private review'))}</button></h3>
            <span class="audit-rank">{esc(a.get('rank', ''))}</span>
          </div>
          <div class="audit-foot">
            <span class="audit-cta">open <span class="arrow">→</span></span>
          </div>
        </article>''')
            templates.append(f'''  <template id="audit-tpl-{esc(slug)}">
    <header class="audit-file-head">
      <div class="note-kind-row"><span class="pill c-plum">NDA</span></div>
      <h1>Private review</h1>
    </header>
    <div class="audit-private">
      <p>can't share :)</p>
    </div>
  </template>''')
            continue

        nfind = len(a.get("findings", []))
        fword = "finding" if nfind == 1 else "findings"
        rows.append(f'''        <article class="audit-row" id="{esc(slug)}" data-audit="{esc(slug)}">
          <div class="audit-head">
            <span class="pill {esc(a.get('pill', 'paper'))}">{esc(a.get('platform', ''))}</span>
            <h3><button class="audit-open" type="button" data-audit="{esc(slug)}">{esc(a.get('protocol', ''))}</button></h3>
            <span class="audit-rank">{esc(a.get('rank', ''))}</span>
          </div>
          <p class="audit-scope">{esc(a.get('scope', ''))}</p>
          <div class="audit-foot">
            <span class="findings">{nfind} validated {fword}</span>
            <span class="audit-cta">open {nfind} {fword} <span class="arrow">→</span></span>
            <a class="ext" href="{esc(a.get('writeup_url', ''))}" target="_blank" rel="noopener">writeup &amp; PoC</a>
          </div>
        </article>''')

        body = "\n".join(finding_html(f, j, slug) for j, f in enumerate(a.get("findings", []), 1))
        # next / prev buttons
        prev_a = ordered[i - 1] if i > 0 else None
        next_a = ordered[i + 1] if i + 1 < n else None
        nav = []
        if prev_a:
            nav.append(f'<button class="arrow-link" type="button" data-audit-jump="{esc(prev_a["slug"])}"><span class="arrow">←</span> {esc(prev_a["protocol"])}</button>')
        if next_a:
            nav.append(f'<button class="arrow-link" type="button" data-audit-jump="{esc(next_a["slug"])}">{esc(next_a["protocol"])} <span class="arrow">→</span></button>')
        nav_html = f'\n    <div class="audit-nav">{"".join(nav)}</div>' if nav else ""

        templates.append(f'''  <template id="audit-tpl-{esc(slug)}">
    <header class="audit-file-head">
      <div class="note-kind-row"><span class="pill {esc(a.get('pill', 'paper'))}">{esc(a.get('platform', ''))}</span></div>
      <h1>{esc(a.get('protocol', ''))}</h1>
      <p class="audit-drawer-scope">{esc(a.get('scope', ''))}</p>
      <div class="audit-file-meta">
        <span>{esc(a.get('rank', ''))}</span>
        <span class="dot">·</span>
        <span>{nfind} validated {fword}</span>
        <span class="dot">·</span>
        <a class="ext" href="{esc(a.get('writeup_url', ''))}" target="_blank" rel="noopener">writeup &amp; PoC</a>
      </div>
    </header>
    <div class="audit-findings">
{body}
    </div>{nav_html}
  </template>''')

    page = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script>try{{if(localStorage.getItem("ritik-theme")==="dark")document.documentElement.setAttribute("data-theme","dark");}}catch(e){{}}</script>
  <title>Security Audits &amp; Validated Findings — Ritik Agarwal</title>
  <meta name="description" content="Competitive audit record and validated smart contract security findings by Ritik Agarwal — 18 validated findings across 8 public competitions, including a 3rd / 723 podium finish on Cantina Kuru.">
  <link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="assets/main.css">
  <link rel="canonical" href="https://ritik-agarwal50.github.io/portfolio.html">
  <meta name="theme-color" content="#efe9dc">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Ritik Agarwal">
  <meta property="og:locale" content="en_US">
  <meta property="og:title" content="Security Audits &amp; Validated Findings">
  <meta property="og:description" content="Competitive audit record and validated smart contract security findings by Ritik Agarwal — 18 validated findings across 8 public competitions, including a 3rd / 723 podium finish on Cantina Kuru.">
  <meta property="og:url" content="https://ritik-agarwal50.github.io/portfolio.html">
  <meta property="og:image" content="https://ritik-agarwal50.github.io/assets/img/og/og-audits.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Security Audits &amp; Validated Findings — Ritik Agarwal">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Security Audits &amp; Validated Findings">
  <meta name="twitter:description" content="Competitive audit record and validated smart contract security findings by Ritik Agarwal — 18 validated findings across 8 public competitions, including a 3rd / 723 podium finish on Cantina Kuru.">
  <meta name="twitter:image" content="https://ritik-agarwal50.github.io/assets/img/og/og-audits.png">
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="index.html"><img class="pixel" src="assets/img/star.svg" alt="">ritik<span class="brand-dot">.</span>a.</a>
    <nav class="topnav" aria-label="Main">
      <a href="about.html">about</a>
      <a href="blog.html">writing</a>
      <a href="portfolio.html" class="active" aria-current="page">audits</a>
      <a href="bookshelf.html">bookshelf</a>
      <a href="timeline.html">timeline</a>
      <a href="cv.html">cv</a>
    </nav>
    <button class="theme-toggle" type="button" aria-label="Switch to dark mode" title="switch to dark mode" aria-pressed="false">
      <img class="pixel icon-sun" src="assets/img/sun.svg" alt="">
      <img class="pixel icon-moon" src="assets/img/moon.svg" alt="">
    </button>
    <a class="bug-link" href="bookshelf.html" aria-label="Visit the bookshelf" title="currently reading">
      <img class="pixel" src="assets/img/bug.svg" alt="">
    </a>
  </div>
</header>

<div class="page">
  <main id="main-content">
    <header class="page-head">
      <div class="page-art">
        <div class="art-wrap"><img class="pixel" src="assets/img/bug.svg" alt="Pixel-art beetle" width="136" height="136"></div>
      </div>
      <div>
        <div class="kicker">audits &amp; findings</div>
        <h1>things i've <em>broken</em>.</h1>
        <p class="lede">I audit smart contracts with an emphasis on protocol invariants, execution semantics and business logic. Every finding below is backed by a deterministic proof-of-concept, not a hunch.</p>
        <p class="status" style="margin-top:14px"><i></i>open to audits · research assistant &amp; fellowship roles</p>
      </div>
    </header>

    <div class="stats" aria-label="Audit record summary">
      <div class="stat">
        <div class="num">3rd <em>/ 723</em></div>
        <div class="lbl">Cantina — Kuru Protocol podium</div>
      </div>
      <div class="stat">
        <div class="num">18</div>
        <div class="lbl">validated security findings</div>
      </div>
      <div class="stat">
        <div class="num">8</div>
        <div class="lbl">public competitive audits</div>
      </div>
      <div class="stat">
        <div class="num">2</div>
        <div class="lbl">private engagements under NDA</div>
      </div>
    </div>

    <section class="block">
      <div class="section-kicker">01 — audit record</div>
      <h2 class="block-title">Audit record</h2>
      <div class="audit-list">
{chr(10).join(rows)}
      </div>
    </section>

    <section class="block" id="open-roles">
      <div class="section-kicker">02 — open to</div>
      <h2 class="block-title">Looking for research roles</h2>
      <p style="color:var(--ink-soft);max-width:64ch">I'm currently looking for <strong>research assistant</strong> and <strong>research fellowship</strong> roles with teams working on smart contract security, AI security, zero-knowledge cryptography or applied ML research.</p>
      <div class="contact-card" style="margin-top:16px">
        <a class="contact-email" href="mailto:ritikagarwal570@gmail.com">ritikagarwal570@gmail.com</a>
        <div class="social-row">
          <a href="assets/files/Ritik_Agarwal_Resume.pdf" target="_blank" rel="noopener">Résumé PDF</a>
          <a class="ext" href="https://github.com/Ritik-Agarwal50" target="_blank" rel="noopener">GitHub</a>
          <a class="ext" href="https://x.com/RitikkAgarwalll" target="_blank" rel="noopener">X</a>
          <a class="ext" href="https://www.linkedin.com/in/ritik-agarwal-bb0934182" target="_blank" rel="noopener">LinkedIn</a>
        </div>
      </div>
    </section>

    <div class="note-box" style="margin-top:10px">
      <strong>Have a protocol that needs a second pair of eyes?</strong> I take on a small number of independent reviews each quarter. <a href="mailto:ritikagarwal570@gmail.com">ritikagarwal570@gmail.com</a> · <a href="index.html#contact">more ways to reach me</a>.
    </div>
  </main>
</div>

<footer class="site-footer">
  <span class="foot-brand"><img class="pixel" src="assets/img/bug.svg" alt="">© 2026 Ritik Agarwal · built on paper &amp; ink</span>
  <nav aria-label="Footer">
    <a href="index.html">home</a>
    <a href="about.html">about</a>
    <a href="blog.html">writing</a>
    <a href="bookshelf.html">bookshelf</a>
    <a href="timeline.html">timeline</a>
    <a href="cv.html">cv</a>
    <a href="mailto:ritikagarwal570@gmail.com">email</a>
  </nav>
</footer>

<div class="note-backdrop" id="audit-backdrop" hidden></div>
<aside class="note-drawer audit-drawer" id="audit-drawer" role="dialog" aria-modal="true" aria-hidden="true" aria-label="Audit findings">
  <div class="note-drawer-bar">
    <span class="note-drawer-kicker">audit file</span>
    <button class="note-close" id="audit-close" type="button" aria-label="Close audit file">close <span aria-hidden="true">×</span></button>
  </div>
  <div class="note-drawer-content" id="audit-drawer-content"></div>
</aside>

{chr(10).join(templates)}

<script src="assets/audits.js"></script>
<script src="assets/palette.js"></script>
<script src="assets/theme.js"></script>
</body>
</html>
'''
    open(os.path.join(ROOT, "portfolio.html"), "w", encoding="utf-8").write(page)
    print("built portfolio.html with", len(audits), "audits,", sum(len(a.get("findings", [])) for a in audits), "findings")


if __name__ == "__main__":
    build()
