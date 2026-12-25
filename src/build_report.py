"""Monsoon 2026 season report -> dist/fever-watch/monsoon-2026-report/index.html.

Called from build_site.main(). Sources live in reports/monsoon-2026/:
  template.html      page copy + layout (placeholders filled here)
  charts.js          vanilla inline-SVG charts (no library), inlined into the page
  season_data.json   frozen season numbers, made by extract_data.py from data/archive/trend_series.json
  chrome.css/nav.js  the city page header/footer styles + menu script (copied from assets/css + desktop.js)
The header and footer markup come from build_site.nav_html()/footer_html(), so their links stay in step with
the city pages. Robots follow the same SITE_ENV rule as every other page (staging = noindex).
"""
from __future__ import annotations

import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "reports", "monsoon-2026")
SLUG = "monsoon-2026-report"
PUBLISHED = "2026-12-24"  # first published; the visible "Published on" line in template.html must match
# HELD until 1 Jan 2027 (requested 25 Dec 2026): False = robots noindex + left out of the sitemap, even in
# production. Set True on/after 1 Jan 2027 to make the report indexable again.
INDEXABLE = False


def _read(name: str) -> str:
    with open(os.path.join(SRC, name), encoding="utf-8") as fh:
        return fh.read()


def _f(v):
    return "" if v is None else ("%g" % round(v, 1))


def _sg(v):
    return ("+" if v > 0 else "") + "%g" % round(v, 1)


def _table(head, rows):
    h = "".join("<th>%s</th>" % html.escape(c) for c in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % html.escape(str(c)) for c in r) for r in rows)
    return '<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (h, b)


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs))


def render(cfg: dict, env: str, header_html: str, footer_html: str, gtm_head: str = "", gtm_body: str = "",
           reviewers: list | None = None) -> str:
    D = json.loads(_read("season_data.json"))
    src = _read("template.html")
    W = D["weeks"]

    def weekly(a, b, la, lb):
        return _table(["Week of", la + " 2026", la + " 2025", lb + " 2026", lb + " 2025"],
                      [[W[i], _f(a["ty"][i]), _f(a["ly"][i]), _f(b["ty"][i]), _f(b["ly"][i])] for i in range(len(W))])

    tables = {
        "dengue_timing": weekly(D["weather_mosquito"], D["labs_dengue"], "Breeding weather", "Dengue lab index"),
        "typhoid_timing": weekly(D["weather_waterborne"], D["labs_typhoid"], "Waterborne weather", "Typhoid lab index"),
        "dengue_cities": _table(["City", "2025 (Sep to Oct)", "2026 (Sep to Oct)", "Change", "2026 peak week"],
                                [[r["city"], _f(r["ly"]), _f(r["ty"]), _sg(r["change"]), r["peak_week"]] for r in D["dengue_cities_sepoct"]]),
        "search_states": _table(["State", "2025 average", "2026 average", "Change"],
                                [[r["state"], _f(r["ly"]), _f(r["ty"]), _sg(r["change"])] for r in D["dengue_search_states"]]),
        "chik_national": _table(["Week of", "Chikungunya lab index 2026", "2025"],
                                [[W[i], _f(D["labs_chikungunya"]["ty"][i]), _f(D["labs_chikungunya"]["ly"][i])] for i in range(len(W))]),
        "chik_cities": _table(["City", "Month", "2025", "2026"],
                              [[c, m, _f(v["ly"]), _f(v["ty"])] for c, ms in D["chik_city_monthly"].items() for m, v in ms.items()]),
        "malaria": _table(["City", "Lab index (Sep to Oct 2026)", "Approx. positivity"],
                          [[r["city"], _f(r["ty"]), ("%.2f%%" % (r["ty"] * D["ref_positivity_pct"]["malaria"] / 100)) + (" or more" if r["ty"] >= 100 else "")]
                           for r in D["malaria_cities_sepoct"]]),
    }
    for k, v in tables.items():
        src = src.replace("__TABLE_%s__" % k, v)

    nums = {
        "N_CITIES": D["cities_total"], "N_DENGUE": D["labs_dengue"]["n"], "N_CHIK": D["labs_chikungunya"]["n"],
        "N_TYPHOID": D["labs_typhoid"]["n"], "N_MALARIA": len(D["malaria_cities_sepoct"]),
        "PEAK_SEP": D["dengue_peak_month_counts"]["Sep"], "PEAK_OCT": D["dengue_peak_month_counts"]["Oct"],
        "CHIK_SO_TY": _avg(D["labs_chikungunya"]["ty"][13:]), "CHIK_SO_LY": _avg(D["labs_chikungunya"]["ly"][13:]),
        "N_LABCITIES": D["lab_cities_any"], "N_NOLAB": D["cities_total"] - D["lab_cities_any"],
    }
    if sum(D["dengue_peak_month_counts"][m] for m in ("Jun", "Jul", "Aug")):
        raise ValueError("chart note says no dengue peak before September, but the data has one")
    for k, v in nums.items():
        src = src.replace("__%s__" % k, str(v))

    canonical = cfg["base_url"] + SLUG + "/"
    robots = ("index,follow,max-image-preview:large" if INDEXABLE else "noindex,follow") if env == "production" else "noindex,nofollow"
    e = html.escape
    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1).strip()
    # Dedicated share card, made by reports/monsoon-2026/make_og.py (committed; re-run it if the copy changes)
    og_rel = "assets/img/og-monsoon-2026-report.jpg"
    if not os.path.exists(os.path.join(ROOT, og_rel)):
        raise ValueError("missing share card %s: run reports/monsoon-2026/make_og.py" % og_rel)
    og_img = cfg["base_url"] + og_rel
    og_alt = ("Monsoon 2026 Fever Watch season report by PharmEasy: dengue risk continued even after the rains, "
              "tracked across 209 cities for 143 days")
    og_desc_m = re.search(r'<meta property="og:description" content="([^"]*)">', src)
    og_desc = og_desc_m.group(1) if og_desc_m else ""
    ts = PUBLISHED + "T09:00:00+05:30"
    seo = ('<link rel="canonical" href="' + e(canonical) + '">\n'
           '<meta name="robots" content="' + robots + '">\n'
           '<meta name="author" content="PharmEasy">\n'
           '<meta property="og:type" content="article">\n'
           '<meta property="og:site_name" content="' + e(cfg["site_name"]) + '">\n'
           '<meta property="og:locale" content="' + cfg.get("locale", "en_IN") + '">\n'
           '<meta property="og:title" content="' + title + '">\n'
           '<meta property="og:url" content="' + e(canonical) + '">\n'
           '<meta property="og:image" content="' + e(og_img) + '">\n'
           '<meta property="og:image:type" content="image/jpeg">\n'
           '<meta property="og:image:width" content="1200">\n'
           '<meta property="og:image:height" content="630">\n'
           '<meta property="og:image:alt" content="' + e(og_alt) + '">\n'
           '<meta property="article:published_time" content="' + ts + '">\n'
           '<meta property="article:modified_time" content="' + ts + '">\n'
           '<meta property="article:publisher" content="' + e(cfg["publisher"]["url"]) + '">\n'
           '<meta name="twitter:card" content="summary_large_image">\n'
           '<meta name="twitter:title" content="' + title + '">\n'
           '<meta name="twitter:description" content="' + og_desc + '">\n'
           '<meta name="twitter:image" content="' + e(og_img) + '">\n'
           '<meta name="twitter:image:alt" content="' + e(og_alt) + '">\n'
           '<link rel="icon" href="../assets/img/favicon.ico" sizes="any">\n'
           '<link rel="icon" type="image/svg+xml" href="../assets/img/favicon.svg">\n'
           '<link rel="apple-touch-icon" href="../assets/img/apple-touch-icon.png">')
    # Byline + JSON-LD: an Article with datePublished and the same generic reviewedBy Person entities the city
    # pages carry (non-medical schema, per the repo guardrail). The visible byline is static in template.html.
    reviewers = reviewers or []
    if '<time datetime="%s">' % PUBLISHED not in src:
        raise ValueError("template 'Published on' date does not match PUBLISHED")
    for r in reviewers:
        if r["url"] not in src or r["name"] not in src:
            raise ValueError("template byline is missing reviewer %s" % r["name"])
    base = cfg["base_url"]
    pub = cfg["publisher"]
    org = {"@type": "Organization", "@id": base + "#organization", "name": pub["name"], "url": pub["url"],
           "logo": pub.get("logo"), "sameAs": list(pub.get("sameAs", []))}
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', src)
    article = {"@type": "Article", "@id": canonical + "#article", "mainEntityOfPage": canonical, "url": canonical,
               "headline": html.unescape(title), "inLanguage": cfg.get("language", "en-IN"),
               "datePublished": ts, "dateModified": ts,
               "image": {"@type": "ImageObject", "url": og_img, "width": 1200, "height": 630},
               "breadcrumb": {"@id": canonical + "#breadcrumb"},
               "author": {"@id": base + "#organization"}, "publisher": {"@id": base + "#organization"},
               "isPartOf": {"@id": base + "#website"},
               "reviewedBy": [{"@type": "Person", "@id": r["url"] + "#person", "name": r["name"], "url": r["url"],
                               "jobTitle": "Doctor", "worksFor": {"@id": base + "#organization"}} for r in reviewers]}
    if desc_m:
        article["description"] = html.unescape(desc_m.group(1))
    website = {"@type": "WebSite", "@id": base + "#website", "name": cfg["site_name"], "url": base,
               "inLanguage": cfg.get("language", "en-IN"),
               "publisher": {"@id": base + "#organization"}}
    crumbs = {"@type": "BreadcrumbList", "@id": canonical + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": pub["name"], "item": pub["url"] + "/"},
        {"@type": "ListItem", "position": 2, "name": cfg["site_name"], "item": base},
        {"@type": "ListItem", "position": 3, "name": "Monsoon 2026 season report", "item": canonical}]}
    ld = json.dumps({"@context": "https://schema.org", "@graph": [org, website, article, crumbs]},
                    ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    seo += '\n<script type="application/ld+json">' + ld + "</script>"
    src = src.replace("__HEAD_SEO__", seo)
    # Google Tag Manager, placed exactly as on the city pages (loader high in <head>, noscript right after <body>)
    if gtm_head:
        src = src.replace('<meta name="viewport" content="width=device-width, initial-scale=1">\n',
                          '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + gtm_head + "\n", 1)
    if gtm_body:
        src = src.replace("<body>\n", "<body>\n" + gtm_body + "\n", 1)
    for w in (400, 600, 700, 800):
        src = src.replace("__FONT%d__" % w, "../assets/fonts/inter-latin-%d-normal.woff2" % w)

    src = src.replace("__DATA__", json.dumps(D, separators=(",", ":")).replace("</", "<\\/"))
    src = src.replace("__CHARTS_JS__", _read("charts.js"))
    src = src.replace("__CHROME_HEADER__", header_html)
    src = src.replace("__CHROME_FOOTER__", footer_html)
    src = src.replace("__CHROME_CSS__", _read("chrome.css"))
    src = src.replace("__CHROME_JS__", _read("nav.js"))

    bad = re.findall("[–—·]|&middot;|__[A-Z0-9_]+__", src)
    if bad:
        raise ValueError("report has dashes, middots or unfilled placeholders: %s" % sorted(set(bad)))
    return src
