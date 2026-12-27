#!/usr/bin/env python3
"""Rebuild bookshelf.html and bookshelf/<slug>.html from bookshelf-data.json.

Run from the project root:  python3 tools/build_bookshelf.py
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "bookshelf-data.json")
OUT_DIR = os.path.join(ROOT, "bookshelf")

KIND_LABEL = {"paper": "paper", "book": "book", "essay": "essay", "course": "course"}
BADGE_CLASS = {
    "essential": "badge-essential",
    "must-read": "badge-must",
    "seminal": "badge-seminal",
    "practical": "badge-practical",
}

FILE_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
             '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/>'
             '<path d="M16 17H8"/></svg>')


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s or "")


def badge_html(e):
    badge = e.get("badge")
    if not badge:
        return ""
    cls = BADGE_CLASS.get(badge.lower(), "badge-practical")
    return f'<span class="badge {cls}">{html.escape(badge)}</span>'


def kind_pill(e):
    k = e.get("kind", "essay")
    cls = {"paper": "paper", "book": "book", "essay": "essay", "course": "c-sage"}.get(k, k)
    return f'<span class="pill {cls}">{KIND_LABEL.get(k, k)}</span>'


def status_pill_html(e):
    label = {"reading": "reading now", "in progress": "in progress"}.get(e.get("status", ""), "")
    return f'<span class="pill c-amber">{label}</span>' if label else ""


CLOCK_ICON = ('<svg class="rt-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
              'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>')


def reading_time_text(e):
    rt = e.get("reading_time")
    if rt in (None, ""):
        return ""
    if isinstance(rt, str):
        return rt
    return f"{rt} min read"


def reading_time_html(e):
    txt = reading_time_text(e)
    if not txt:
        return ""
    return f'<span class="rt">{CLOCK_ICON}{html.escape(txt)}</span>'


def rating_html(e):
    try:
        r = int(e.get("rating") or 0)
    except (TypeError, ValueError):
        return ""
    if not r:
        return ""
    r = max(1, min(5, r))
    return (f'<span class="rating-chip" title="Rated {r} out of 5" aria-label="Rated {r} out of 5">'
            f'<span class="rating-stars" aria-hidden="true">{"★" * r}{"☆" * (5 - r)}</span>'
            f'<span class="rating-num">{r}/5</span></span>')


def favorite_html(e):
    if e.get("favorite"):
        return '<span class="fav-seal" title="favorite" aria-label="favorite">♥</span>'
    return ""


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def date_added_label(e):
    raw = (e.get("date_added") or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", raw)
    if not m:
        return ""
    y, mo, d = m.groups()
    return f"added {mo}.{d}.{y}"


def note_content_html(e, by_slug, prefix="", show_back=True):
    title = html.escape(e["title"])
    kind = e.get("kind", "essay")
    ext = bool(e.get("external", True))
    target = ' target="_blank" rel="noopener"' if ext else ""
    arrow = "↗" if ext else "→"
    label = html.escape(e.get("source_label") or "read the original")

    src_url = e.get("source_url", "")
    if not ext and prefix == "" and src_url.startswith("../"):
        src_url = src_url[3:]

    kind_pill_html = kind_pill(e)
    pin_html = '<span class="pill c-amber" title="Pinned to the top">pinned</span>' if e.get("pinned") else ""
    badge = badge_html(e)
    reading_html = status_pill_html(e)
    marks = "\n      ".join([x for x in [reading_html, rating_html(e), favorite_html(e)] if x])

    tags_html = "\n        ".join(
        f'<a class="tag" href="{prefix}bookshelf.html?q={html.escape(t, quote=True)}">#{html.escape(t)}</a>'
        for t in e.get("tags", [])
    )

    byline_parts = []
    if e.get("author"):
        byline_parts.append(f'<span>{html.escape(e["author"])}</span>')
    if e.get("year"):
        byline_parts.append(f'<span class="sep">·</span> <span>{html.escape(str(e["year"]))}</span>')
    rt_html = reading_time_html(e)
    if rt_html:
        byline_parts.append(f'<span class="sep">·</span> {rt_html}')
    added = date_added_label(e)
    if added:
        byline_parts.append(f'<span class="sep">·</span> <span class="note-added">{html.escape(added)}</span>')
    byline_html = " ".join(byline_parts)

    one_cent = (e.get("one_cent") or "").strip()
    if one_cent:
        cent_section = f'''
      <section class="note-section">
        <div class="note-k">1 cent</div>
        <div class="note-prose one-cent"><p>{one_cent}</p></div>
      </section>'''
    else:
        cent_section = ""

    tldr = (e.get("tldr") or "").strip()
    if tldr:
        tldr_section = f'''
      <section class="note-section">
        <div class="note-k">tl;dr</div>
        <p class="note-tldr">{tldr}</p>
      </section>'''
    else:
        tldr_section = ""

    notes = [n for n in e.get("notes", []) if n and n.strip()]
    if notes:
        notes_html = "\n".join(f"          <p>{n}</p>" for n in notes)
    else:
        notes_html = '          <p class="note-empty">No notes yet.</p>'

    related = [r for r in e.get("related", []) if r in by_slug]
    if related:
        rel_links = "\n".join(
            f'        <a href="{prefix}bookshelf/{r}.html"><span class="arrow">→</span> <span>{html.escape(by_slug[r]["title"])}</span></a>'
            for r in related
        )
        related_html = f'''
      <div class="note-related">
        <div class="rel-title">keep reading</div>
        <div class="rel-list">
{rel_links}
        </div>
      </div>'''
    else:
        related_html = ""

    back_html = (f'<a class="back-link" href="{prefix}bookshelf.html"><span class="arrow">←</span> all notes</a>\n    '
                 if show_back else "")

    return f'''<header class="note-head">
    {back_html}<div class="note-kind-row">
      {kind_pill_html}
      {pin_html}
      {badge}
      {marks}
    </div>
    <h1>{title}</h1>
    <div class="note-byline">
      {byline_html}
    </div>
    <div class="note-source-row">
      <div class="note-tags">
        {tags_html}
      </div>
      <a class="source-btn" href="{html.escape(src_url, quote=True)}"{target}>{label} <span class="arrow">{arrow}</span></a>
    </div>
  </header>

  <div class="note-body">{tldr_section}
{cent_section}
      <section class="note-section">
        <div class="note-k">notes</div>
        <div class="note-prose">
{notes_html}
        </div>
      </section>{related_html}
  </div>'''


def note_page(e, by_slug):
    title = html.escape(e["title"])
    desc_raw = strip_tags(e.get("tldr", "")).strip()
    if not desc_raw:
        desc_raw = f'A bookshelf note on {e["title"]}' + (f' by {e["author"]}.' if e.get("author") else '.')
    desc = html.escape(desc_raw, quote=True)
    content = note_content_html(e, by_slug, "../", True)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script>try{{if(localStorage.getItem("ritik-theme")==="dark")document.documentElement.setAttribute("data-theme","dark");}}catch(e){{}}</script>
  <title>{title} — Bookshelf — Ritik Agarwal</title>
  <meta name="description" content="{desc}">
  <link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../assets/main.css">
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="../index.html"><img class="pixel" src="../assets/img/star.svg" alt="">ritik<span class="brand-dot">.</span>a.</a>
    <nav class="topnav" aria-label="Main">
      <a href="../about.html">about</a>
      <a href="../blog.html">writing</a>
      <a href="../portfolio.html">audits</a>
      <a href="../bookshelf.html" class="active" aria-current="page">bookshelf</a>
      <a href="../timeline.html">timeline</a>
      <a href="../cv.html">cv</a>
    </nav>
    <button class="theme-toggle" type="button" aria-label="Switch to dark mode" title="switch to dark mode" aria-pressed="false">
      <img class="pixel icon-sun" src="../assets/img/sun.svg" alt="">
      <img class="pixel icon-moon" src="../assets/img/moon.svg" alt="">
    </button>
    <a class="bug-link" href="../bookshelf.html" aria-label="All bookshelf notes" title="back to the shelf">
      <img class="pixel" src="../assets/img/bug.svg" alt="">
    </a>
  </div>
</header>

<main id="main-content" class="note-shell">
{content}
</main>

<footer class="site-footer">
  <span class="foot-brand"><img class="pixel" src="../assets/img/bug.svg" alt="">© 2026 Ritik Agarwal · built on paper &amp; ink</span>
  <nav aria-label="Footer">
    <a href="../index.html">home</a>
    <a href="../about.html">about</a>
    <a href="../blog.html">writing</a>
    <a href="../portfolio.html">audits</a>
    <a href="../bookshelf.html">bookshelf</a>
    <a href="../timeline.html">timeline</a>
    <a href="../cv.html">cv</a>
  </nav>
</footer>

<script src="../assets/palette.js"></script>
<script src="../assets/theme.js"></script>
</body>
</html>
'''


def list_page(entries, by_slug):
    total = len(entries)
    fav_count = sum(1 for e in entries if e.get("favorite"))
    reading_entries = [e for e in entries if e.get("status") == "reading"]

    cat_counts = {}
    for e in entries:
        c = e.get("category") or {"slug": "other", "label": "other"}
        cat_counts[(c["slug"], c["label"])] = cat_counts.get((c["slug"], c["label"]), 0) + 1
    cats = sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0][1]))

    color_map = {
        "ai-ml": "c-plum",
        "ethereum-evm": "c-sky",
        "hardware-systems": "c-sage",
        "research-craft": "c-rose",
        "life-craft": "c-amber",
        "protocols": "c-sky",
        "ai-safety": "c-rose",
    }
    fallback = ["c-sky", "c-sage", "c-plum", "c-rose", "c-amber"]

    def cat_color(slug):
        if slug in color_map:
            return color_map[slug]
        return fallback[sum(ord(ch) for ch in slug) % len(fallback)]

    def year_of(e):
        try:
            return int(e.get("year") or 0)
        except (TypeError, ValueError):
            return 0

    ordered = sorted(entries, key=lambda e: (0 if e.get("pinned") else 1, -year_of(e)))

    rows = []
    for e in ordered:
        kind = e.get("kind", "essay")
        cat = e.get("category") or {"slug": "other", "label": "other"}
        year = str(e.get("year") or "")
        author = e.get("author") or ""
        pills = [f'<a class="pill {cat_color(cat["slug"])}" href="bookshelf.html?c={html.escape(cat["slug"], quote=True)}">{html.escape(cat["label"])}</a>']
        if e.get("pinned"):
            pills.append('<span class="pill c-amber" title="Pinned to the top">pinned</span>')
        sp = status_pill_html(e)
        if sp:
            pills.append(sp)
        for t in e.get("tags", [])[:3]:
            pills.append(f'<a class="pill ghost" href="bookshelf.html?q={html.escape(t, quote=True)}">#{html.escape(t)}</a>')
        for mark in (rating_html(e), favorite_html(e)):
            if mark:
                pills.append(mark)
        kw = " ".join(
            [e.get("title", ""), author, year, e.get("badge", ""), cat["label"], e.get("source_label", ""), e.get("date_added", ""), reading_time_text(e)]
            + list(e.get("tags", []))
            + [strip_tags(e.get("one_cent", ""))]
            + [strip_tags(e.get("tldr", ""))]
            + [strip_tags(n) for n in e.get("notes", [])]
        )
        kw_attr = html.escape(kw, quote=True)
        fav_attr = "1" if e.get("favorite") else "0"
        pin_attr = "1" if e.get("pinned") else "0"
        slug = e["slug"]
        byline_parts = []
        if author:
            byline_parts.append(html.escape(author))
        if year:
            byline_parts.append(f'<time datetime="{html.escape(year)}">{html.escape(year)}</time>')
        rt_html = reading_time_html(e)
        if rt_html:
            byline_parts.append(rt_html)
        byline_html = ' <span class="sep">·</span> '.join(byline_parts)
        rows.append(f'''        <div class="lib-row" data-kind="{kind}" data-category="{html.escape(cat["slug"], quote=True)}" data-favorite="{fav_attr}" data-pinned="{pin_attr}" data-time="{year_of(e)}" data-keywords="{kw_attr}">
          <a class="lib-link" data-note="{slug}" href="bookshelf/{slug}.html">
            {FILE_ICON}
            <span class="lib-main">
              <span class="lib-title">{html.escape(e["title"])}</span>
              <span class="lib-byline">{byline_html}</span>
            </span>
          </a>
          <div class="lib-pills">
            {' '.join(pills)}
          </div>
        </div>''')

    templates = []
    for e in ordered:
        templates.append(
            f'  <template id="note-tpl-{e["slug"]}">{note_content_html(e, by_slug, "", False)}</template>'
        )
    templates_html = "\n".join(templates)

    chips = [f'<button class="chip is-active" data-filter="all" type="button">all <span class="chip-count">{total}</span></button>']
    if fav_count:
        chips.append(f'<button class="chip chip-fav" data-filter="favorite" type="button"><span class="chip-heart">♥</span> favorites <span class="chip-count">{fav_count}</span></button>')
    for (slug, label), n in cats:
        chips.append(f'<button class="chip" data-filter="cat:{html.escape(slug, quote=True)}" type="button">{html.escape(label)} <span class="chip-count">{n}</span></button>')

    reading_html = ""
    if reading_entries:
        items = []
        for e in reading_entries:
            by = " · ".join(str(x) for x in [e.get("author", ""), e.get("year", "")] if x)
            slug = e["slug"]
            items.append(
                f'<a class="reading-item" data-note="{slug}" href="bookshelf/{slug}.html">'
                f'<span class="reading-title">{html.escape(e["title"])}</span>'
                f'<span class="reading-by">{html.escape(by)}</span>'
                f'<span class="reading-cta">notes <span class="arrow">→</span></span></a>'
            )
        reading_html = f'''
    <section class="reading-now" aria-label="Currently reading">
      <div class="reading-k"><i></i>on the desk right now</div>
      <div class="reading-list">
        {chr(10).join("        " + x for x in items)}
      </div>
    </section>
'''

    stat_bits = [plural(total, "note")]
    kind_counts = {}
    for e in entries:
        k = e.get("kind", "essay")
        kind_counts[k] = kind_counts.get(k, 0) + 1
    for k, w in (("paper", "paper"), ("book", "book"), ("essay", "essay"), ("course", "course")):
        if kind_counts.get(k, 0):
            stat_bits.append(plural(kind_counts[k], w))
    stats_html = ' <span class="dot">⋅</span> '.join(stat_bits)

    lede = ("A living database of papers, books and essays I study across smart contract security, "
            "zero-knowledge proofs, AI security and distributed systems.")
    lede2 = ("Every note gets a one-line <strong>tl;dr</strong>, my personal <strong>notes</strong>, "
             "and a <strong>read the original</strong> button so you can read the whole thing yourself.")

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script>try{{if(localStorage.getItem("ritik-theme")==="dark")document.documentElement.setAttribute("data-theme","dark");}}catch(e){{}}</script>
  <title>Bookshelf &amp; Reading Notes — Ritik Agarwal</title>
  <meta name="description" content="A living notebook of papers, books and essays on smart contract security, zero-knowledge proofs and distributed systems. Each note has a TL;DR, personal notes and a link to the original source.">
  <link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="assets/main.css">
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="index.html"><img class="pixel" src="assets/img/star.svg" alt="">ritik<span class="brand-dot">.</span>a.</a>
    <nav class="topnav" aria-label="Main">
      <a href="about.html">about</a>
      <a href="blog.html">writing</a>
      <a href="portfolio.html">audits</a>
      <a href="bookshelf.html" class="active" aria-current="page">bookshelf</a>
      <a href="timeline.html">timeline</a>
      <a href="cv.html">cv</a>
    </nav>
    <button class="theme-toggle" type="button" aria-label="Switch to dark mode" title="switch to dark mode" aria-pressed="false">
      <img class="pixel icon-sun" src="assets/img/sun.svg" alt="">
      <img class="pixel icon-moon" src="assets/img/moon.svg" alt="">
    </button>
    <a class="bug-link" href="index.html" aria-label="Back to home" title="back to the notebook">
      <img class="pixel" src="assets/img/bug.svg" alt="">
    </a>
  </div>
</header>

<div class="page narrow">
  <main id="main-content">
    <header class="page-head">
      <div class="page-art">
        <div class="art-wrap"><img class="pixel" src="assets/img/shelf.svg" alt="Pixel-art bookshelf" width="136" height="136"></div>
      </div>
      <div>
        <div class="kicker">reading log</div>
        <h1>the <em>bookshelf</em>.</h1>
        <p class="lede">{lede}</p>
        <p class="lede" style="margin-top:8px;color:var(--muted);font-size:12.5px">{lede2}</p>
        <p class="head-meta meta" style="margin-top:12px">{stats_html}</p>
      </div>
    </header>
    <div class="shelf-toolbar" role="group" aria-label="Filter the bookshelf">
      <div class="filter-chips">
        {' '.join(chips)}
      </div>
      <div class="shelf-controls">
        <label class="shelf-search">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>
          <input id="shelf-search" type="search" placeholder="search titles, authors, tags, notes…" aria-label="Search the bookshelf" autocomplete="off">
        </label>
        <label class="sort-control">
          <span>sort</span>
          <select id="shelf-sort" aria-label="Sort notes by time">
            <option value="newest">time: newest</option>
            <option value="oldest">time: oldest</option>
          </select>
        </label>
      </div>
    </div>
    <p class="shelf-status" id="shelf-status" aria-live="polite">showing {total} of {total} {"note" if total == 1 else "notes"}</p>
    <div class="shelf-empty" id="shelf-empty">
      <p>Nothing on this shelf matches that. <button class="tag" id="clear-search" type="button">clear search</button></p>
    </div>
    <div class="lib-list" id="lib-list">
{chr(10).join(rows)}
    </div>
  </main>
</div>

<footer class="site-footer">
  <span class="foot-brand"><img class="pixel" src="assets/img/bug.svg" alt="">© 2026 Ritik Agarwal · built on paper &amp; ink</span>
  <nav aria-label="Footer">
    <a href="index.html">home</a>
    <a href="about.html">about</a>
    <a href="blog.html">writing</a>
    <a href="portfolio.html">audits</a>
    <a href="timeline.html">timeline</a>
    <a href="cv.html">cv</a>
    <a href="mailto:ritikagarwal570@gmail.com">email</a>
  </nav>
</footer>

<div class="note-backdrop" id="note-backdrop" hidden></div>
<aside class="note-drawer" id="note-drawer" role="dialog" aria-modal="true" aria-hidden="true" aria-label="Reading note">
  <div class="note-drawer-bar">
    <span class="note-drawer-kicker">from the bookshelf</span>
    <button class="note-close" id="note-close" type="button" aria-label="Close note">close <span aria-hidden="true">×</span></button>
  </div>
  <div class="note-drawer-content" id="note-drawer-content"></div>
</aside>

{templates_html}

<script src="assets/bookshelf.js"></script>
<script src="assets/palette.js"></script>
<script src="assets/theme.js"></script>
</body>
</html>
'''


def main():
    entries = json.load(open(DATA, encoding="utf-8"))
    os.makedirs(OUT_DIR, exist_ok=True)
    by_slug = {e["slug"]: e for e in entries}
    keep = {e["slug"] + ".html" for e in entries}
    for f in os.listdir(OUT_DIR):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join(OUT_DIR, f))
    for e in entries:
        with open(os.path.join(OUT_DIR, e["slug"] + ".html"), "w", encoding="utf-8") as fh:
            fh.write(note_page(e, by_slug))
    with open(os.path.join(ROOT, "bookshelf.html"), "w", encoding="utf-8") as fh:
        fh.write(list_page(entries, by_slug))
    print(f"built bookshelf with {len(entries)} notes")


if __name__ == "__main__":
    main()
