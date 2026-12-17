#!/usr/bin/env python3
"""Generate assets/search-index.js for the site-wide command palette."""
import glob
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_meta(path):
    s = open(path, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    desc = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    def clean(x):
        return html.unescape(re.sub(r"<[^>]+>", "", x or "")).strip()
    return clean(title.group(1) if title else ""), clean(desc.group(1) if desc else ""), clean(h1.group(1) if h1 else "")


entries = []

PAGES = [
    ("index.html", "Home", "home start hello ritik contact cold email status"),
    ("about.html", "About", "about me photos currently occasionally dota ceb journey timeline"),
    ("blog.html", "Writing", "writing blog posts articles essays"),
    ("portfolio.html", "Audits & findings", "audits findings security reviews portfolio kuru ammplify research roles"),
    ("bookshelf.html", "Bookshelf", "bookshelf reading notes papers books essays ratings favorites"),
    ("timeline.html", "Timeline", "timeline journey research log history"),
    ("cv.html", "Curriculum Vitae", "cv resume experience education skills"),
]
for rel, label, tags in PAGES:
    title, desc, _ = read_meta(os.path.join(ROOT, rel))
    entries.append({
        "title": title,
        "url": rel,
        "kind": "page",
        "description": desc,
        "tags": f"{label} {tags}",
    })

POST_META = {
    "posts/fake-recruiter-captcha-real-command.html": "clickfix threat intel social engineering security phishing mls",
    "posts/notional-finance-exploit.html": "notional defi exploit evm safecast solidity",
    "posts/timber-merkle-tree.html": "timber merkle tree cryptography evm data structures",
    "posts/circuits-p-vs-np-zk.html": "circuits zero knowledge p vs np arithmetization r1cs complexity",
    "posts/p-vs-np.html": "p vs np complexity theory sudoku intuition",
}
for rel in sorted(glob.glob(os.path.join(ROOT, "posts", "*.html"))):
    rel_url = "posts/" + os.path.basename(rel)
    title, desc, h1 = read_meta(rel)
    entries.append({
        "title": h1 or title,
        "url": rel_url,
        "kind": "post",
        "description": desc,
        "tags": POST_META.get(rel_url, ""),
    })

data = json.load(open(os.path.join(ROOT, "bookshelf-data.json"), encoding="utf-8"))
for e in data:
    cat = e.get("category") or {}
    status = "currently reading" if e.get("status") == "reading" else "read"
    tags = " ".join([
        e.get("kind", ""),
        cat.get("label", ""),
        status,
        "favorite" if e.get("favorite") else "",
        " ".join(e.get("tags", [])),
    ])
    entries.append({
        "title": e.get("title", ""),
        "url": f"bookshelf/{e['slug']}.html",
        "kind": "note",
        "description": re.sub(r"<[^>]+>", "", e.get("tldr", "")),
        "tags": tags,
    })

# audit findings from the portfolio drawers
audits_path = os.path.join(ROOT, "audits-data.json")
if os.path.exists(audits_path):
    audits = json.load(open(audits_path, encoding="utf-8"))
    strip = lambda x: html.unescape(re.sub(r"<[^>]+>", " ", x or "")).strip()
    for a in audits:
        if a.get("private"):
            entries.append({
                "title": "Private review (NDA)",
                "url": f"portfolio.html?audit={a['slug']}",
                "kind": "audit",
                "description": "Private review — can't share :)",
                "tags": "audit nda private review engagements",
            })
            continue
        for idx, f in enumerate(a.get("findings", []), 1):
            summary = strip(f.get("summary", ""))
            if not summary:
                for sec in f.get("sections", []):
                    summary = strip(sec.get("html", ""))
                    if summary:
                        break
            # include full finding text in tags so palette search matches technical terms
            all_text = " ".join(
                [strip(f.get("summary", ""))]
                + [strip(sec.get("html", "")) for sec in f.get("sections", [])]
            )
            entries.append({
                "title": f"{a.get('protocol', '')} — {f.get('title', '')}",
                "url": f"portfolio.html?audit={a['slug']}#finding-{idx}",
                "kind": "finding",
                "description": summary[:220],
                "tags": " ".join([
                    "audit", "finding", a.get("platform", ""), a.get("protocol", ""),
                    a.get("scope", ""), all_text,
                ]),
            })

out = os.path.join(ROOT, "assets", "search-index.js")
with open(out, "w", encoding="utf-8") as fh:
    fh.write("window.SITE_SEARCH = ")
    json.dump(entries, fh, ensure_ascii=False, indent=2)
    fh.write(";\n")
print(f"wrote {len(entries)} entries to {out}")
