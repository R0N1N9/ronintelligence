#!/usr/bin/env python3
"""Build the Ronintelligence site.

Reads Markdown briefs from reports/ and pages from pages/, writes a static
site to _site/. Run:  python3 build.py
Needs the 'markdown' package (pip install markdown).
"""
import datetime as dt
import html
import math
import os
import random
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE_URL = os.environ.get("SITE_URL", "https://r0n1n9.github.io/ronintelligence").rstrip("/")
SITE_NAME = "Ronintelligence"
TAGLINE = "Field briefs on land, water, air and the wider world, researched from the road."
AUTHOR = "Ronin"

# Legend: each topic gets a map colour. Add a line here to add a topic.
TOPICS = {
    "Land": "contour",
    "Water": "water",
    "Air": "haze",
    "World": "revision",
    "Organizations": "orgs",
}


def read_doc(path):
    """Split 'key: value' front matter from the Markdown body."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---"):
        _, front, text = text.split("---", 2)
        for line in front.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, text.strip()


def render(body):
    md = markdown.Markdown(extensions=["tables", "toc", "sane_lists", "smarty", "footnotes", "attr_list"])
    out = md.convert(body)
    out = out.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    # The bottom line gets its own panel: it is the part most readers need.
    out = re.sub(
        r'(<h2 id="bottom-line">.*?</h2>)(.*?)(?=<h2 |\Z)',
        r'<section class="bottom-line">\1\2</section>',
        out,
        count=1,
        flags=re.S,
    )
    out = out.replace('<div class="footnote">\n<hr />', '<div class="footnote">\n<h2 id="sources">Sources</h2>')
    sections = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
    if 'id="sources"' in out and "sources" not in dict(sections):
        sections.append(("sources", "Sources"))
    return out, sections


def first_paragraph(page_html):
    m = re.search(r"<p>(.*?)</p>", page_html, flags=re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""


def long_date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def contours(seed, width, height, peaks):
    """Draw contour lines the way a topo sheet does: every fifth line heavier."""
    rnd = random.Random(seed)
    paths = []
    for cx, cy, top in peaks:
        waves = [(rnd.uniform(0.05, 0.16), rnd.randint(2, 5), rnd.uniform(0, 6.28)) for _ in range(4)]
        for i in range(1, top + 1):
            r = i * 26
            pts = []
            for step in range(72):
                a = step / 72 * 2 * math.pi
                wobble = 1 + sum(amp * math.sin(k * a + ph + i * 0.11) for amp, k, ph in waves)
                pts.append((cx + r * wobble * math.cos(a) * 1.5, cy + r * wobble * math.sin(a)))
            d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts) + "Z"
            cls = "index" if i % 5 == 0 else "line"
            paths.append(f'<path class="{cls}" d="{d}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
        "<style>path{fill:none;stroke:#000;stroke-linejoin:round}"
        ".line{stroke-width:1;opacity:.45}.index{stroke-width:2.2;opacity:.9}</style>"
        + "".join(paths)
        + "</svg>"
    )


THEME_BOOT = """<script>
(function () {
  var t = null;
  try { t = localStorage.getItem("theme"); } catch (e) {}
  if (t !== "light" && t !== "dark") {
    t = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  document.documentElement.setAttribute("data-theme", t);
})();
</script>"""

THEME_UI = """<script>
(function () {
  var root = document.documentElement;
  var btn = document.getElementById("theme-toggle");
  function label() {
    var dark = root.getAttribute("data-theme") === "dark";
    btn.textContent = dark ? "Light mode" : "Dark mode";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
  }
  btn.hidden = false;
  label();
  btn.addEventListener("click", function () {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) {}
    label();
  });
  var clock = document.getElementById("zulu");
  function tick() {
    var d = new Date();
    function p(n) { return (n < 10 ? "0" : "") + n; }
    clock.textContent = p(d.getUTCHours()) + ":" + p(d.getUTCMinutes()) + " UTC";
    clock.hidden = false;
  }
  tick();
  setInterval(tick, 20000);
})();
</script>"""


def page(title, description, body, root, path, kind="website", extra_head=""):
    full_title = SITE_NAME if path == "" else f"{title} | {SITE_NAME}"
    url = f"{SITE_URL}/{path}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark light">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(description, quote=True)}">
<meta property="og:url" content="{url}">
<link rel="alternate" type="application/atom+xml" title="{SITE_NAME} briefs" href="{SITE_URL}/feed.xml">
{THEME_BOOT}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:ital,wght@0,400;0,600;1,400&family=IBM+Plex+Sans+Condensed:wght@600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/site.css">
{extra_head}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="brand">
    <a class="wordmark" href="{root}">Ronintelligence</a>
    <a class="by" href="https://roninsec.org/">by <b class="rs">Ronin<span>Sec</span></b></a>
  </div>
  <nav aria-label="Site">
    <a href="{root}">Board</a>
    <a href="{root}about/">Method</a>
  </nav>
  <div class="tools">
    <span class="zulu" id="zulu" hidden></span>
    <button type="button" id="theme-toggle" hidden>Light mode</button>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <p>Ronintelligence is by <a href="https://roninsec.org/">RoninSec</a>, written from the road by Ronin, the photographer and drone pilot behind <a href="https://roninrecon.com">RoninRecon</a>. Every brief is built from open sources.</p>
  <p><a href="{root}feed.xml">Subscribe by RSS</a> <a href="https://github.com/R0N1N9/ronintelligence/issues">Report an error</a> <a href="{root}about/">How briefs are made</a></p>
</footer>
{THEME_UI}
</body>
</html>
"""


def legend(topic):
    return f'<span class="legend legend-{TOPICS.get(topic, "contour")}">{html.escape(topic)}</span>'


def basis(b):
    n = b.get("sources_checked")
    if not n:
        return "Open sources, linked below"
    return f"{html.escape(n)} open source{'' if n == '1' else 's'}, quoted below"


def panel_head(b):
    return f'<div class="panel-head">{legend(b["topic"])}<span class="ref">{html.escape(b.get("ref", ""))}</span></div>'


def write(path, text):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "site.css", OUT / "assets" / "site.css")
    write("assets/contours.svg", contours(42, 1600, 520, [(380, 300, 14), (1180, 160, 11), (1500, 470, 7)]))
    write(".nojekyll", "")

    briefs = []
    for src in sorted((ROOT / "reports").glob("*.md")):
        meta, body = read_doc(src)
        content, sections = render(body)
        briefs.append({**meta, "slug": src.stem, "html": content, "sections": sections,
                       "lead": first_paragraph(content)})
    # Newest first; a brief marked 'featured: yes' leads among same-day briefs.
    briefs.sort(key=lambda b: (b["date"], b.get("featured") == "yes"), reverse=True)

    # Brief pages
    for b in briefs:
        contents = "".join(f'<li><a href="#{i}">{html.escape(n)}</a></li>' for i, n in b["sections"])
        ld = (
            '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article",'
            f'"headline":{json_str(b["title"])},"description":{json_str(b["summary"])},'
            f'"datePublished":"{b["date"]}","dateModified":"{b.get("updated", b["date"])}",'
            f'"author":{{"@type":"Person","name":"{AUTHOR}"}},'
            f'"publisher":{{"@type":"Organization","name":"{SITE_NAME}"}},'
            f'"mainEntityOfPage":"{SITE_URL}/{b["slug"]}/"}}</script>\n'
        )
        body = f"""<article class="brief">
  <header class="brief-header panel">
    {panel_head(b)}
    <h1>{html.escape(b["title"])}</h1>
    <dl class="readout">
      <div><dt>Information as of</dt><dd><time datetime="{b["date"]}">{b["date"]}</time></dd></div>
      <div><dt>Basis</dt><dd>{basis(b)}</dd></div>
      <div><dt>Drafted with</dt><dd>{html.escape(b.get("drafted_with", "Claude (AI)"))}, checked by Ronin</dd></div>
    </dl>
  </header>
  <div class="brief-layout">
    <nav class="contents panel" aria-label="In this brief">
      <h2>In this brief</h2>
      <ol>{contents}</ol>
    </nav>
    <div class="prose">
{b["html"]}
    </div>
  </div>
</article>"""
        write(f'{b["slug"]}/index.html',
              page(b["title"], b["summary"], body, "../", f'{b["slug"]}/', "article", ld))

    # Home
    def card(b, cls=""):
        return f"""<li class="panel card {cls}">
      {panel_head(b)}
      <h3><a href="{b["slug"]}/">{html.escape(b["title"])}</a></h3>
      <p>{html.escape(b["summary"])}</p>
      <p class="as-of">As of <time datetime="{b["date"]}">{b["date"]}</time></p>
    </li>"""

    cards = card(briefs[0], "card-lead") + "".join(card(b) for b in briefs[1:])
    keys = "".join(f"<li>{legend(t)}</li>" for t in TOPICS if any(b["topic"] == t for b in briefs))
    home = f"""<section class="masthead panel">
  <div class="terrain" aria-hidden="true"></div>
  <div class="masthead-text">
    <h1>Ronintelligence</h1>
    <p>{TAGLINE}</p>
  </div>
  <dl class="readout">
    <div><dt>Briefs on the board</dt><dd>{len(briefs)}</dd></div>
    <div><dt>Latest information</dt><dd>{briefs[0]["date"]}</dd></div>
    <div><dt>Basis</dt><dd>Open sources</dd></div>
  </dl>
</section>
<div class="board">
  <section aria-labelledby="board-title">
    <h2 id="board-title">Current briefs</h2>
    <ul class="cards">
    {cards}
    </ul>
  </section>
  <aside class="panel key" aria-label="Reading the board">
    <h2>Reading the board</h2>
    <ul class="key-list">{keys}</ul>
    <p>Every brief opens with the bottom line, carries the date its information was gathered, links its sources, and ends with what it could not confirm.</p>
    <p>Briefs are researched and drafted with Claude, an AI model, and checked by Ronin before they go up. <a href="about/">More on the method</a></p>
  </aside>
</div>"""
    write("index.html", page(SITE_NAME, TAGLINE, home, "./", ""))

    # Plain pages
    for src in sorted((ROOT / "pages").glob("*.md")):
        meta, body = read_doc(src)
        content, _ = render(body)
        inner = f'<article class="brief"><header class="brief-header panel"><h1>{html.escape(meta["title"])}</h1></header><div class="prose plain">{content}</div></article>'
        write(f"{src.stem}/index.html", page(meta["title"], meta.get("summary", TAGLINE), inner, "../", f"{src.stem}/"))

    missing = '<article class="brief"><header class="brief-header panel"><h1>That page is not on the board</h1></header><div class="prose plain"><p>The link may be old or mistyped. <a href="{0}/">See all briefs</a>.</p></div></article>'.format(SITE_URL)
    write("404.html", page("Page not found", TAGLINE, missing, SITE_URL + "/", "404.html"))

    # Feed, sitemap, robots
    entries = "".join(
        f"""<entry><title>{html.escape(b["title"])}</title><link href="{SITE_URL}/{b["slug"]}/"/>
<id>{SITE_URL}/{b["slug"]}/</id><updated>{b.get("updated", b["date"])}T00:00:00Z</updated>
<summary>{html.escape(b["summary"])}</summary></entry>"""
        for b in briefs
    )
    write("feed.xml", f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>{SITE_NAME}</title><subtitle>{html.escape(TAGLINE)}</subtitle>
<link href="{SITE_URL}/"/><link rel="self" href="{SITE_URL}/feed.xml"/><id>{SITE_URL}/</id>
<updated>{briefs[0]["date"]}T00:00:00Z</updated><author><name>{AUTHOR}</name></author>
{entries}</feed>
""")
    urls = [""] + [f'{b["slug"]}/' for b in briefs] + [f"{p.stem}/" for p in (ROOT / "pages").glob("*.md")]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"Built {len(briefs)} briefs into {OUT}")


def json_str(s):
    import json
    return json.dumps(s)


if __name__ == "__main__":
    main()
