"""
MALI Consults article generator.

Renders a new /insights/ article page that matches the existing site template
exactly, and surgically inserts it into publications.html, feed.xml, sitemap.xml
and the homepage (index.html) count + "Latest article" card. It only ADDS; it
never rewrites the existing 16 articles, so the live site cannot be damaged.

Operates on a working copy of the maliconsults-website repo (the repo already
holds every existing article). Give it a spec dict (see SPEC_EXAMPLE); it writes
insights/<date>-<slug>.html and edits the four index files in place.

Series classes: s-news (AI news), s-uc (Use cases), s-risk (Risks and failures),
s-mis (Misconceptions), s-sec (Security), s-life (Day-to-day life).
"""
import os, re, sys, json, datetime

SERIES = {
    "s-news": "AI news", "s-uc": "Use cases", "s-risk": "Risks and failures",
    "s-mis": "Misconceptions", "s-sec": "Security", "s-life": "Day-to-day life",
}
MONTHS = ["January","February","March","April","May","June","July","August",
          "September","October","November","December"]


def human_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS[m-1]} {y}"


def rfc822(iso):
    dt = datetime.datetime.strptime(iso, "%Y-%m-%d")
    return dt.strftime("%a, %d %b %Y 06:00:00 GMT")


# --------------------------- article page render ---------------------------
def render_article(spec):
    slug = spec["slug"]; date = spec["date"]
    base = f"{date}-{slug}"
    url = f"https://maliconsults.com/insights/{base}.html"
    og_image = f"https://maliconsults.com/img/share-{base}.png"
    series_class = spec["series_class"]
    category = spec.get("category") or SERIES[series_class]
    title = spec["title"]; deck = spec["deck"]
    hero_sub = spec.get("hero_subtitle", category)

    # sources list items
    src_items = "\n".join(
        f'        <li id="s{i+1}">{s}</li>' for i, s in enumerate(spec.get("sources", []))
    )
    # read-next list items: [(series_label, href, title), ...]
    rn = "".join(
        f'<li><span>{lbl}</span><a href="{href}">{t}</a></li>'
        for lbl, href, t in spec.get("readnext", [])
    )
    topics = spec.get("topics", "")
    topics_html = f'<p class="topics"><b>Topics:</b> {topics}</p>\n      ' if topics else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' https://gc.zgo.at; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://maliconsults.goatcounter.com; connect-src https://maliconsults.goatcounter.com; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="MALI Consults">
<meta property="og:type" content="article">
<meta property="og:title" content="{title} — Mostafa Ali">
<meta property="og:description" content="{deck}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<title>{title} — Mostafa Ali</title>
<meta name="description" content="{deck}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%233d1220'/%3E%3Ctext x='32' y='45' text-anchor='middle' font-family='Georgia,serif' font-weight='700' font-size='38' fill='%23d9b36c'%3EM%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="../site.css">
</head>
<body class="{series_class}">

<header>
  <div class="wrap bar">
    <a class="logo" href="../index.html"><span class="mark"><i></i></span>MALI Consults</a>
    <nav aria-label="Main">
      <a href="../index.html#profile">Profile</a>
      <a href="../index.html#advisory">Advisory</a>
      <a href="../services.html">Services</a>
      <a href="../publications.html" aria-current="page">Writing</a>
      <a href="../book.html">Book a call</a>
      <a href="../index.html#contact">Contact</a>
    </nav>
  </div>
</header>

<main>
<article>
<div class="hero article">
  <div class="wrap">
    <p class="eyebrow"><a href="../publications.html" style="color:inherit;text-decoration:none">AI for Enterprise Leaders</a> · {hero_sub}</p>
    <h1>{title}</h1>
    <p>{deck}</p>
    <p class="byline">By <a href="../index.html">Mostafa Ali</a> · <time datetime="{date}">{human_date(date)}</time></p>
  </div>
</div>

<section>
  <div class="wrap">
    <div class="prose">
{spec["body"]}

      {topics_html}<h2 id="sources">Sources</h2>
      <ol class="sources">
{src_items}
      </ol>
      <p class="small">Found a mistake? Write to <a href="mailto:contact@maliconsults.com">contact@maliconsults.com</a> and it will be corrected.</p>
      <div class="cta"><h3>Planning AI in your organisation?</h3><p>Book a 30-minute consultation with Mostafa Ali on AI use cases, strategy or governance.</p><p><a class="go" href="../book.html">Book a 30-minute consultation</a></p></div>
      <h3 class="rn">Read next</h3>
      <ul class="readnext">{rn}</ul>
    </div>
    <aside class="card author" aria-label="About the author">
      <h3>About the author</h3>
      <p>Mostafa Ali has spent 22 years in technology leadership, and works on AI from three sides at once: inside a large organisation, across the table as an adviser, and against a standard as an auditor. He is an <b>ISO/IEC 42001:2023 Certified AI Lead Auditor</b>, and has advised government entities and regulated organisations on business strategy, enterprise PMO, digital transformation and AI. Clients are never named.</p>
      <p><a href="../index.html">Read his profile</a> · <a href="../publications.html">All articles</a> · <a href="https://www.linkedin.com/in/mostafafali/" rel="noopener">LinkedIn</a> · <a href="https://x.com/MAliConsults" rel="noopener">X</a></p>
    </aside>
  </div>
</section>
</article>
</main>

<footer>
  <div class="wrap">
    <div>© 2026 Opals Group Holdings LLC. All rights reserved.</div>
    <div>maliconsults.com · A service of <a href="https://opals-group.com/" style="color:inherit">Opals Group Holdings LLC</a> · This site sets no cookies. Visits are counted anonymously.</div>
  </div>
</footer>

<script data-goatcounter="https://maliconsults.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
"""


# --------------------------- surgical inserts ---------------------------
def insert_publications(html, spec):
    date, slug = spec["date"], spec["slug"]
    base = f"{date}-{slug}"
    cat = spec.get("category") or SERIES[spec["series_class"]]
    thumb = spec.get("thumb", f"insights/img/{base}-figure.svg")
    li = (
        f'      <li class="pic {spec["series_class"]}">\n'
        f'       <a href="insights/{base}.html"><img class="thumb" src="{thumb}" width="1200" height="630" alt=""></a>\n'
        f'       <div>\n'
        f'        <p class="meta"><time datetime="{date}">{human_date(date)}</time><span class="cat">{cat}</span></p>\n'
        f'        <h3><a href="insights/{base}.html">{spec["title"]}</a></h3>\n'
        f'        <p>{spec["deck"]}</p>\n'
        f'       </div>\n'
        f'      </li>'
    )
    anchor = "<!-- NEW ARTICLES GO HERE:"
    i = html.find(anchor)
    if i < 0:
        raise SystemExit("publications.html: insertion anchor not found")
    eol = html.find("\n", i)
    return html[:eol+1] + li + "\n" + html[eol+1:]


def insert_feed(xml, spec):
    date, slug = spec["date"], spec["slug"]
    url = f"https://maliconsults.com/insights/{date}-{slug}.html"
    cat = spec.get("category") or SERIES[spec["series_class"]]
    desc = spec.get("feed_description", spec["deck"])
    item = (
        f'<item><title>{spec["title"]}</title><link>{url}</link>'
        f'<guid isPermaLink="true">{url}</guid>'
        f'<pubDate>{rfc822(date)}</pubDate><category>{cat}</category>'
        f'<description>{desc}</description></item>'
    )
    # insert right before the first existing <item>
    i = xml.find("<item>")
    if i < 0:
        raise SystemExit("feed.xml: no existing <item> to anchor on")
    return xml[:i] + item + xml[i:]


def insert_sitemap(xml, spec):
    date, slug = spec["date"], spec["slug"]
    url = f"https://maliconsults.com/insights/{date}-{slug}.html"
    entry = f"<url><loc>{url}</loc><lastmod>{date}</lastmod></url>"
    i = xml.rfind("</urlset>")
    if i < 0:
        raise SystemExit("sitemap.xml: </urlset> not found")
    return xml[:i] + entry + "\n" + xml[i:]


def update_index(html, spec):
    date, slug = spec["date"], spec["slug"]
    url = f"insights/{date}-{slug}.html"
    # 1) bump the "<N> articles" count
    m = re.search(r"<b>(\d+) articles</b>", html)
    if not m:
        raise SystemExit("index.html: article count not found")
    html = html[:m.start(1)] + str(int(m.group(1)) + 1) + html[m.end(1):]
    # 2) replace the Latest article card (first card after 'Latest article')
    la = html.find("Latest article")
    if la < 0:
        raise SystemExit("index.html: 'Latest article' card not found")
    h3s = html.find("<h3", la)
    h3e = html.find("</h3>", h3s) + len("</h3>")
    new_h3 = f'<h3 style="margin-top:12px"><a href="{url}">{spec["title"]}</a></h3>'
    html = html[:h3s] + new_h3 + html[h3e:]
    # the <p> right after that h3 is the description
    ps = html.find("<p>", h3e - (h3e - h3s) + len(new_h3))
    ps = html.find("<p>", html.find(new_h3))
    pe = html.find("</p>", ps) + len("</p>")
    html = html[:ps] + f'<p>{spec["deck"]}</p>' + html[pe:]
    return html


def apply(repo_dir, spec):
    """Write the new article and edit the four index files in repo_dir. Returns
    the list of changed/created paths (relative)."""
    changed = []
    base = f'{spec["date"]}-{spec["slug"]}'
    art_rel = f"insights/{base}.html"
    with open(os.path.join(repo_dir, art_rel), "w") as f:
        f.write(render_article(spec))
    changed.append(art_rel)
    for name, fn in [("publications.html", insert_publications),
                     ("feed.xml", insert_feed),
                     ("sitemap.xml", insert_sitemap),
                     ("index.html", update_index)]:
        p = os.path.join(repo_dir, name)
        txt = open(p).read()
        open(p, "w").write(fn(txt, spec))
        changed.append(name)
    return changed


SPEC_EXAMPLE = {
    "date": "2026-12-23", "slug": "example-slug", "series_class": "s-sec",
    "category": "Security", "hero_subtitle": "Security by AI and for AI",
    "title": "Example title", "deck": "Example deck sentence.",
    "body": "      <h2>Heading</h2>\n      <p>Body paragraph.</p>",
    "topics": "One · Two", "sources": ['&ldquo;Src&rdquo;. <a href="https://example.com">example.com</a>. Opened 23 December 2026.'],
    "readnext": [["Security", "2026-12-21-the-ai-vendor-you-connected.html", "The AI vendor you connected is a way in"]],
    "thumb": "insights/img/2026-12-23-example-slug-figure.svg",
}

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    repo = sys.argv[2] if len(sys.argv) > 2 else "."
    print("changed:", apply(repo, spec))
