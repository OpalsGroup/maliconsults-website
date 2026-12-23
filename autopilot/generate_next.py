"""
MALI Consults draft orchestrator (runs in GitHub Actions, from the repo root).

Pops the next topic from autopilot/queue.json, drafts a MALI-grade article with a
capable model, builds a branded placeholder figure (so no card image is broken),
runs the safe generator (adds the article + updates publications/feed/sitemap/
homepage), moves the topic to autopilot/done.json, and writes autopilot/PR_BODY.md
with a source-verification checklist for the reviewer.

Nothing is published here. The workflow opens a pull request; merging it deploys.
"""
import os, re, sys, json, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import generate as G
import draft_mali as D


def slugify(title):
    s = title.lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return re.sub(r"-{2,}", "-", s)[:70]


def placeholder_svg(title, category):
    # a clean branded title card in the MALI palette; a human replaces it with a
    # real diagram before or after merge. Not a fake data figure.
    t = (title[:70] + "...") if len(title) > 73 else title
    words = t.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 30:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    lines = lines[:4]
    tspans = "".join(
        f'<tspan x="80" dy="{0 if i==0 else 64}">{l}</tspan>' for i, l in enumerate(lines))
    y0 = 300 - (len(lines) - 1) * 32
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630" role="img" aria-label="{title}">
<rect width="1200" height="630" fill="#3d1220"/>
<rect x="80" y="120" width="70" height="8" fill="#d9b36c"/>
<text x="80" y="104" font-family="Georgia,serif" font-size="26" fill="#d9b36c" letter-spacing="2">MALI CONSULTS &#183; {category.upper()}</text>
<text x="80" y="{y0}" font-family="Georgia,serif" font-weight="700" font-size="56" fill="#ffffff">{tspans}</text>
<text x="80" y="560" font-family="Georgia,serif" font-size="24" fill="#d9b36c">Placeholder figure &#183; replace before publishing</text>
</svg>'''


def recent_readnext(n=2, exclude_slug=None):
    """Pick the n most recent existing articles from feed.xml for Read next."""
    feed = open(os.path.join(REPO, "feed.xml")).read()
    out = []
    for m in re.finditer(r"<item>.*?</item>", feed, re.S):
        it = m.group(0)
        link = re.search(r"<link>([^<]+)</link>", it).group(1)
        title = re.search(r"<title>([^<]*)</title>", it).group(1)
        cat = re.search(r"<category>([^<]*)</category>", it)
        cat = cat.group(1) if cat else ""
        fname = link.rsplit("/", 1)[-1]
        if exclude_slug and exclude_slug in fname:
            continue
        out.append([cat, fname, title])
        if len(out) >= n:
            break
    return out


def main():
    qpath = os.path.join(HERE, "queue.json")
    queue = json.load(open(qpath)) if os.path.exists(qpath) else []
    if not queue:
        print("[mali] queue empty, nothing to draft.")
        return 0
    item = queue[0]
    topic = item["topic"]; series_class = item.get("series_class")
    today = datetime.date.today()
    iso = today.isoformat()
    human_today = f"{today.day} {G.MONTHS[today.month-1]} {today.year}"

    print(f"[mali] drafting: {topic}")
    spec = D.draft(topic, series_class, human_today)
    spec["date"] = iso
    spec["slug"] = slugify(spec["title"])
    base = f'{iso}-{spec["slug"]}'

    # branded placeholder figure for the card thumbnail
    os.makedirs(os.path.join(REPO, "insights", "img"), exist_ok=True)
    fig_rel = f"insights/img/{base}-figure.svg"
    open(os.path.join(REPO, fig_rel), "w").write(
        placeholder_svg(spec["title"], spec.get("category", "Insight")))
    spec["thumb"] = fig_rel

    spec["readnext"] = recent_readnext(2, exclude_slug=spec["slug"])

    changed = G.apply(REPO, spec)
    changed.append(fig_rel)

    # advance the queue
    done_path = os.path.join(HERE, "done.json")
    done = json.load(open(done_path)) if os.path.exists(done_path) else []
    done.append({**item, "published_slug": base})
    json.dump(done, open(done_path, "w"), indent=2)
    json.dump(queue[1:], open(qpath, "w"), indent=2)

    # PR body: the human's verification checklist
    srcs = "\n".join(f"- [ ] Source [{i+1}]: {s}" for i, s in enumerate(spec.get("sources", [])))
    warn = spec.get("_warnings") or []
    warnline = ("\n**Auto-flags to double-check:** " + ", ".join(warn)) if warn else ""
    body = f"""## Draft for review: {spec['title']}

**This is an AI draft. Do not merge until you have checked it.**

Series: {spec['series_class']} ({spec.get('category')}) \u00b7 Date: {iso}

### Before merging, please:
- [ ] Read the article for accuracy and tone.
- [ ] **Verify every source below** (open each link; confirm it says what the article claims). AI can invent or misattribute sources.
{srcs}
- [ ] Replace the placeholder figure(s) with a real diagram, or remove the figure reference.
- [ ] Confirm no client is named and no outcome is promised.
{warnline}

Merging this PR publishes the article live to maliconsults.com and flushes nothing automatically, so flush the SiteGround Dynamic Cache afterwards.
"""
    open(os.path.join(HERE, "PR_BODY.md"), "w").write(body)
    print(f"[mali] drafted {base}; changed: {changed}")
    print(f"[mali] {len(queue)-1} topics left in queue.")
    return 0


if __name__ == "__main__":
    main()
