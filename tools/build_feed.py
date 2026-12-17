#!/usr/bin/env python3
"""Generate feed.xml (RSS 2.0) from the post pages."""
import glob
import html
import os
import re
from datetime import datetime, timezone
from email.utils import format_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://ritik-agarwal50.github.io/"


def clean_title(s):
    return html.unescape(re.sub(r"\s+—\s+Ritik Agarwal$", "", s or "")).strip()


def read_post(path):
    s = open(path, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    desc = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    tm = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', s)
    art = re.search(r'<article class="post-body">(.*?)</article>', s, re.S)
    body = art.group(1).strip() if art else ""
    d = datetime.strptime(tm.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc) if tm else datetime.now(timezone.utc)
    return {
        "title": html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else clean_title(title.group(1) if title else ""),
        "desc": html.unescape(desc.group(1)) if desc else "",
        "date": d,
        "url": BASE + "posts/" + os.path.basename(path),
        "body": body,
    }


posts = [read_post(p) for p in glob.glob(os.path.join(ROOT, "posts", "*.html"))]
posts.sort(key=lambda p: p["date"], reverse=True)
now = format_datetime(datetime.now(timezone.utc))

items = []
for p in posts:
    body = p["body"].replace("]]>", "]]&gt;")
    # make relative links/images in the content absolute for feed readers
    body = re.sub(r'(src|href)="\.\./', r'\1="' + BASE, body)
    items.append(f'''    <item>
      <title>{html.escape(p["title"])}</title>
      <link>{p["url"]}</link>
      <guid isPermaLink="true">{p["url"]}</guid>
      <pubDate>{format_datetime(p["date"])}</pubDate>
      <description>{html.escape(p["desc"])}</description>
      <content:encoded><![CDATA[{body}]]></content:encoded>
    </item>''')

feed = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Ritik Agarwal — Writing</title>
    <link>{BASE}blog.html</link>
    <atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>
    <description>Exploit post-mortems, threat intel, cryptography, complexity theory and technical notes by Ritik Agarwal.</description>
    <language>en-us</language>
    <lastBuildDate>{now}</lastBuildDate>
    <generator>tools/build_feed.py</generator>
{chr(10).join(items)}
  </channel>
</rss>
'''
out = os.path.join(ROOT, "feed.xml")
open(out, "w", encoding="utf-8").write(feed)
print(f"wrote feed.xml with {len(items)} items")
