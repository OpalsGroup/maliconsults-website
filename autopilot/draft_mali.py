"""
MALI Consults draft writer. Turns a topic into a MALI-grade article spec for
generate.py. Dependency-free (urllib). Uses an OpenAI-compatible chat API with a
capable model (default gpt-4o) because this is cited, long-form, credibility-
sensitive writing, not light how-to content.

IMPORTANT: the model drafts prose and *candidate* sources. It can get facts and
citations wrong, so this is for the auto-draft -> human-approve flow only. The
reviewer verifies every source and adds/finishes figures before publishing.

Env: LLM_API_KEY (required), LLM_MODEL (default gpt-4o),
     LLM_BASE_URL (default https://api.openai.com/v1).
"""
import os, re, json, urllib.request

MODEL = os.environ.get("LLM_MODEL", "gpt-4o")
BASE = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")

SERIES = {
    "s-news": "AI news", "s-uc": "Use cases", "s-risk": "Risks and failures",
    "s-mis": "Misconceptions", "s-sec": "Security", "s-life": "Day-to-day life",
}

SYSTEM = """You are the drafting writer for MALI Consults (maliconsults.com), the
AI-advisory practice of Mostafa Ali, an ISO/IEC 42001 Certified AI Lead Auditor.
The audience is senior business and government leaders. House voice: calm,
precise, concrete, sceptical of hype, British spelling (organisation, recognise,
behaviour), no exclamation marks, no marketing adjectives, no first person plural
cheerleading. Every substantive claim must be grounded in a real, citable public
source.

Hard rules:
- 1,400 to 1,800 words of body.
- NO em dashes anywhere. Use commas, full stops or parentheses.
- NO income or outcome promises; no guarantees.
- NEVER name a real client. Companies may be named only when they are the public
  subject of a cited news event.
- Do not invent statistics, laws, dates or quotes. If you are not sure a fact is
  real, do not state it. Prefer fewer, solid, verifiable claims.
- Sources must be real, well-known publications or primary sources with a plausible
  real URL. Do not fabricate URLs. If unsure of the exact URL, give the publication
  home page and the article title so a human can find it.
- British date style "D Month YYYY".
- Body is clean semantic HTML using only <h2>, <p>, <b>, <i>, <sup>, <a>, <ol>/<ul>/<li>.
  Mark each sourced claim with a footnote like <sup><a href="#s1" aria-label="Source 1">[1]</a></sup>.
  Do NOT include <figure> tags (figures are added by a human). Do NOT include an H1,
  the Sources list, the CTA or author box; those are added by the template.

Return STRICT JSON only, no prose around it, with keys:
  title        (plain text headline, no site name)
  deck         (one or two sentence summary, plain text)
  series_class (one of: s-news, s-uc, s-risk, s-mis, s-sec, s-life)
  category     (short label shown on the card, e.g. "Security", "Misconceptions")
  hero_subtitle(a short sub-theme line, e.g. "Security by AI and for AI")
  body         (the HTML body as described above, footnotes referencing #s1..#sN)
  topics       (3 to 5 short topic words joined by " \u00b7 ")
  sources      (array; each item is an HTML string for an <li>, e.g.
                '\u201cTitle\u201d. Publisher, date. <a href="https://...">domain</a>. Opened <today>.'
                numbered to match the footnotes; keep them REAL)
  feed_description (one plain sentence for the RSS feed)
"""


def _post(url, payload, key):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def _strip_dashes(s):
    return s.replace("\u2014", ", ").replace(" \u2013 ", ", ").replace("--", ", ")


def draft(topic, series_class=None, today=None):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        raise SystemExit("LLM_API_KEY not set")
    hint = ""
    if series_class:
        hint = f"\nUse series_class exactly: {series_class} ({SERIES.get(series_class,'')})."
    user = (f"Write the next MALI Consults article on this topic:\n\n{topic}\n{hint}\n\n"
            f"Today's date for 'Opened' lines is {today}. Return the JSON object only.")
    data = _post(f"{BASE}/chat/completions", {
        "model": MODEL,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": user}],
        "temperature": 0.5,
        "response_format": {"type": "json_object"},
    }, key)
    raw = data["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", raw, re.S)
    spec = json.loads(m.group(0))
    # enforce house rules defensively
    for f in ("title", "deck", "body", "feed_description", "hero_subtitle", "topics"):
        if f in spec and isinstance(spec[f], str):
            spec[f] = _strip_dashes(spec[f])
    if spec.get("series_class") not in SERIES:
        spec["series_class"] = series_class or "s-news"
    spec.setdefault("category", SERIES[spec["series_class"]])
    # flag possible promotional / number claims for the reviewer
    warn = []
    for pat in (r"\bguarantee", r"\bROI\b", r"% (?:more|increase|growth)", r"\$\d"):
        if re.search(pat, spec.get("body", ""), re.I):
            warn.append(pat)
    spec["_warnings"] = warn
    return spec


if __name__ == "__main__":
    import sys, datetime
    s = draft(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None,
              datetime.date.today().strftime("%-d %B %Y"))
    print(json.dumps(s, indent=2)[:1500])
