"""Render the Monsoon 2026 season report page from reports/monsoon-2026/findings.json.

Output: reports/monsoon-2026/index.html - one self-contained page (inline SVG charts, inline CSS, a tiny
tooltip script, no external JS/CSS). Asset paths are RELATIVE (../../assets/...), so the same file works
from the repo root preview AND at https://pharmeasy.in/fever-watch/report/monsoon-2026/ once build_site
copies it into dist (FW_REPORT=1).

Copy guardrails (CLAUDE.md): risk-indicator framing, no case counts, lab data only as a city-level 0-100
index TREND, no em/en dashes or middots, no medical schema. Every number is read from findings.json.

Run:  python scripts/season_report/analyze.py && python scripts/season_report/build_report.py
"""
import datetime
import html
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "reports", "monsoon-2026")
F = json.load(open(os.path.join(OUT_DIR, "findings.json"), encoding="utf-8"))
SITE = json.load(open(os.path.join(ROOT, "config", "site.json"), encoding="utf-8"))
CANON = SITE["base_url"] + "report/monsoon-2026/"
WEEKS = [datetime.date.fromisoformat(w) for w in F["weeks"]]
NW = len(WEEKS)

INK, INK2, MUTED, LINE, BG = "#30363C", "#4F585E", "#6E787E", "#D7DFE5", "#F5F8FC"
GREEN, GREEN_D, GOLD, BLUE = "#10847E", "#0A534F", "#EFD06C", "#3661B0"
LY_C = "#A3AEB6"     # last year: neutral gray, always dashed
TY_C = GREEN_D       # this year: dark porcelain green, solid (passes 3:1 on white)
SIG = {"weather": "#0E7C77", "search": "#5B4CB8", "labs": BLUE}  # each used ALONE per panel, never side by side

e = html.escape


def wlabel(i):
    d = WEEKS[i] if i < NW else WEEKS[0] + datetime.timedelta(days=7 * i)
    return "%d %s" % (d.day, d.strftime("%b"))


def fmt_d(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s" % (d.day, d.strftime("%b"))


def n(x, nd=0):
    return ("{:,.%df}" % nd).format(x)


# ------------------------------------------------------------------ chart primitives (inline SVG)
def line_chart(series, title, ymax=100, h=240, w=640, yfmt="{:.0f}", tick=4):
    """series: list of dicts {name, vals, color, dash, label_end}. One y-axis, 0..ymax. Hover columns per week."""
    L, R, T, B = 44, 92, 14, 34
    pw, ph = w - L - R, h - T - B
    nx = max(len(s["vals"]) for s in series)
    X = lambda i: L + pw * i / (nx - 1)
    Y = lambda v: T + ph * (1 - v / ymax)
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" class="chart">' % (w, h, e(title))]
    for t in range(0, ymax + 1, ymax // 4):
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grid"/>' % (L, L + pw, Y(t), Y(t)))
        o.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">%s</text>' % (L - 8, Y(t) + 4, yfmt.format(t)))
    for i in range(0, nx, tick):
        o.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (X(i), h - 10, wlabel(i)))
    ends = []
    for s in series:
        pts = [(X(i), Y(v)) for i, v in enumerate(s["vals"]) if v is not None]
        if not pts:
            continue
        d = "M" + " L".join("%.1f,%.1f" % p for p in pts)
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.25" stroke-linejoin="round" stroke-linecap="round"%s/>'
                 % (d, s["color"], ' stroke-dasharray="5 4"' if s.get("dash") else ""))
        ends.append([pts[-1][1], s, pts[-1]])
    ends.sort(key=lambda z: z[0])  # de-collide end labels
    for k in range(1, len(ends)):
        if ends[k][0] - ends[k - 1][0] < 15:
            ends[k][0] = ends[k - 1][0] + 15
    for y, s, p in ends:
        o.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s" stroke="#fff" stroke-width="2"/>' % (p[0], p[1], s["color"]))
        o.append('<text x="%.1f" y="%.1f" class="lab">%s</text>' % (p[0] + 8, y + 4, e(s["name"])))
    # hover columns
    for i in range(nx):
        rows = "".join("<br>%s: <b>%s</b>" % (e(s["name"]), "n/a" if (i >= len(s["vals"]) or s["vals"][i] is None)
                                               else yfmt.format(s["vals"][i])) for s in series)
        x0 = X(i) - pw / (nx - 1) / 2
        o.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="hit" data-tip="Week of %s%s"/>'
                 % (max(L, x0), T, pw / (nx - 1), ph, wlabel(i), e(rows, quote=True)))
    o.append("</svg>")
    return "".join(o)


def table(headers, rows, cls="dt"):
    h = "".join("<th>%s</th>" % e(x) for x in headers)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % e(str(c)) for c in r) for r in rows)
    return '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, h, b)


def data_details(label, headers, rows):
    return '<details class="data"><summary>%s</summary>%s</details>' % (e(label), table(headers, rows))


def dumbbell(rows, title, w=640):
    """rows: {name, ly, ty}. Hollow gray = 2025, filled ink = 2026; connector carries direction."""
    L, R, rh, T = 150, 64, 32, 30
    h = T + rh * len(rows) + 26
    pw = w - L - R
    X = lambda v: L + pw * v / 100
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" class="chart">' % (w, h, e(title))]
    for t in (0, 25, 50, 75, 100):
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(t), X(t), T - 8, h - 22))
        o.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%d</text>' % (X(t), h - 6, t))
    o.append('<circle cx="%d" cy="12" r="5" fill="#fff" stroke="%s" stroke-width="2"/><text x="%d" y="16" class="ax">2025</text>'
             % (L, LY_C, L + 10))
    o.append('<circle cx="%d" cy="12" r="5.5" fill="%s"/><text x="%d" y="16" class="ax">2026</text>' % (L + 90, INK, L + 101))
    for k, r in enumerate(rows):
        y = T + rh * k + 8
        up = r["ty"] >= r["ly"]
        o.append('<text x="%d" y="%d" class="lab" text-anchor="end">%s</text>' % (L - 12, y + 4, e(r["name"])))
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="3" stroke-linecap="round"/>'
                 % (X(r["ly"]), X(r["ty"]), y, y, "#E8923A" if up and r["ty"] - r["ly"] >= 10 else "#9DB8B6"))
        o.append('<circle cx="%.1f" cy="%d" r="5.5" fill="#fff" stroke="%s" stroke-width="2"/>' % (X(r["ly"]), y, LY_C))
        o.append('<circle cx="%.1f" cy="%d" r="6" fill="%s" stroke="#fff" stroke-width="1.5"/>' % (X(r["ty"]), y, INK))
        d = r["ty"] - r["ly"]
        o.append('<text x="%d" y="%d" class="lab num" text-anchor="end">%s%d</text>' % (w - 6, y + 4, "+" if d > 0 else "", d))
        o.append('<rect x="0" y="%d" width="%d" height="%d" class="hit" data-tip="%s"/>'
                 % (y - rh / 2, w, rh, e("%s (%s)<br>2025: <b>%d</b><br>2026: <b>%d</b>" % (r["name"], r["state"], r["ly"], r["ty"]), quote=True)))
    o.append("</svg>")
    return "".join(o)


def hbars(rows, title, color=GREEN, w=640, maxv=100, valfmt="{:.0f}", extra=None):
    L, R, rh = 175, 56, 28
    h = rh * len(rows) + 8
    pw = w - L - R
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" class="chart">' % (w, h, e(title))]
    for k, (lab, v, tip) in enumerate(rows):
        y = 4 + rh * k
        bw = max(3, pw * v / maxv)
        o.append('<text x="%d" y="%d" class="lab" text-anchor="end">%s</text>' % (L - 10, y + 15, e(lab)))
        o.append('<rect x="%d" y="%d" width="%.1f" height="16" rx="4" fill="%s"/>' % (L, y + 3, bw, color))
        o.append('<text x="%.1f" y="%d" class="lab num">%s</text>' % (L + bw + 6, y + 15, valfmt.format(v)))
        o.append('<rect x="0" y="%d" width="%d" height="%d" class="hit" data-tip="%s"/>' % (y, w, rh, e(tip, quote=True)))
    o.append("</svg>")
    return "".join(o)


def wave_map(cities, w=560, h=620):
    """Dot map of the 209 cities (lon/lat, equirectangular), coloured by the date mosquito-friendly weather
    set in. One-hue sequential (dark = early, light = late), gray = never sustained."""
    lon0, lon1, lat0, lat1 = 67.5, 97.8, 6.5, 35.5
    X = lambda lo: 20 + (w - 40) * (lo - lon0) / (lon1 - lon0)
    Y = lambda la: 20 + (h - 40) * (lat1 - la) / (lat1 - lat0)
    d0 = datetime.date(2026, 6, 6)
    span = 70.0
    ramp = ["#063F3C", "#0A534F", "#0E6B66", "#10847E", "#3FA39E", "#7DC3BF", "#B9E0DD"]

    def col(c):
        if not c["onset"]:
            return "#C9D1D7"
        t = min(1.0, (datetime.date.fromisoformat(c["onset"]) - d0).days / span)
        return ramp[min(len(ramp) - 1, int(t * len(ramp)))]
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Dot map: when mosquito-friendly weather set in, by city" class="chart map">' % (w, h)]
    for la in (10, 15, 20, 25, 30):
        o.append('<line x1="14" x2="%d" y1="%.1f" y2="%.1f" class="grid" stroke-dasharray="2 4"/>' % (w - 14, Y(la), Y(la)))
        o.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">%dN</text>' % (w - 14, Y(la) - 4, la))
    for c in sorted(cities, key=lambda c: c["onset"] or "9999", reverse=True):
        tip = "%s (%s)<br>%s<br>%d of %d days at 80+" % (c["name"], c["state"],
              ("From " + fmt_d(c["onset"])) if c["onset"] else "Never sustained a week at 80+", c["days80"], c["days"])
        o.append('<circle cx="%.1f" cy="%.1f" r="6" fill="%s" stroke="#fff" stroke-width="1.5" class="dot" data-tip="%s"/>'
                 % (X(c["lon"]), Y(c["lat"]), col(c), e(tip, quote=True)))
    # legend
    lx, ly = w - 200, 46
    o.append('<text x="%d" y="%d" class="lab">Set in</text>' % (lx, ly - 8))
    for k, c in enumerate(ramp):
        o.append('<rect x="%d" y="%d" width="22" height="12" rx="3" fill="%s"/>' % (lx + 24 * k, ly, c))
    o.append('<text x="%d" y="%d" class="ax">early Jun</text>' % (lx, ly + 28))
    o.append('<text x="%d" y="%d" class="ax" text-anchor="end">mid Aug</text>' % (lx + 24 * 7 - 2, ly + 28))
    o.append('<circle cx="%d" cy="%d" r="6" fill="#C9D1D7"/><text x="%d" y="%d" class="ax">never sustained</text>'
             % (lx + 6, ly + 48, lx + 18, ly + 52))
    o.append("</svg>")
    return "".join(o)


def relay(seq):
    """Three stacked strips (one signal each, own panel, shared week axis), each with its 2026 peak marked."""
    mw = F["yoy"]["mosquito_weather"]["ty"]
    sd = F["yoy"]["search_by_disease"]["dengue"]["ty"]
    lb = F["labs"]["dengue"]["stable_weekly_2026"][:NW]
    rows = [("Weather conditions", "Mosquito-friendly weather index, 209 cities", mw, SIG["weather"], seq["weather_peak_wk"]),
            ("Searches", "Dengue search interest, all states", sd, SIG["search"], seq["search_peak_wk"]),
            ("Lab tests", "Dengue lab positivity index, %d cities" % seq["n_cities"], lb, SIG["labs"], seq["labs_peak_wk"])]
    w, L, R, ph, gap = 640, 44, 20, 80, 34
    h = len(rows) * (ph + gap) + 24
    pw = w - L - R
    X = lambda i: L + pw * i / (NW - 1)
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Dengue in 2026: weather peaked first, searches next, lab positivity last" class="chart">' % (w, h)]
    for k, (name, sub, vals, c, pk) in enumerate(rows):
        top = k * (ph + gap) + 18
        Y = lambda v: top + ph * (1 - v / 100)
        o.append('<text x="%d" y="%d" class="lab"><tspan font-weight="700">%s</tspan><tspan class="ax sub" dx="8">%s</tspan></text>' % (L, top - 4, e(name), e(sub)))
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grid"/>' % (L, L + pw, Y(0), Y(0)))
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grid"/>' % (L, L + pw, Y(50), Y(50)))
        o.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">50</text>' % (L - 8, Y(50) + 4))
        pts = [(X(i), Y(v)) for i, v in enumerate(vals) if v is not None]
        area = "M%.1f,%.1f L" % (pts[0][0], Y(0)) + " L".join("%.1f,%.1f" % p for p in pts) + " L%.1f,%.1f Z" % (pts[-1][0], Y(0))
        o.append('<path d="%s" fill="%s" opacity=".12"/>' % (area, c))
        o.append('<path d="M%s" fill="none" stroke="%s" stroke-width="2.25" stroke-linejoin="round"/>' % (" L".join("%.1f,%.1f" % p for p in pts), c))
        o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-dasharray="3 3"/>' % (X(pk), X(pk), top, Y(0), INK))
        lbl = "Peak: week of %s" % wlabel(pk) if k < 2 else "Still rising at end of October"
        anchor = "end" if pk > NW * 0.7 else "start"
        o.append('<text x="%.1f" y="%.1f" class="lab pk" text-anchor="%s">%s</text>' % (X(pk) + (-6 if anchor == "end" else 6), Y(0) - 8, anchor, e(lbl)))
        if k == 1:
            sp = max(range(NW), key=lambda i: (vals[i] or 0) - (vals[i - 1] or 0) if i else -1)
            o.append('<text x="%.1f" y="%.1f" class="ax" text-anchor="middle">news spike</text>' % (X(sp), Y(vals[sp]) - 6))
        for i, v in enumerate(vals):
            if v is not None:
                o.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="hit" data-tip="%s"/>'
                         % (X(i) - pw / (NW - 1) / 2, top, pw / (NW - 1), ph, e("%s, week of %s<br><b>%.0f</b> / 100" % (name, wlabel(i), v), quote=True)))
    for i in range(0, NW, 4):
        o.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (X(i), h - 4, wlabel(i)))
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------------ content
S, Y, LB, SQ, WV = F["scope"], F["yoy"], F["labs"], F["dengue_sequence"], F["wave"]
SD = Y["search_by_disease"]
dyoy = LB["dengue"]["cities_yoy"]
chik = LB["chikungunya"]["cities_yoy"]
mal = LB["malaria"]["cities_yoy"]
TYP = {k: (int(v + 0.5) if isinstance(v, float) else v) for k, v in F["typhoid"].items()}  # round half up, never truncate
LBD = F["leaderboard"]
WF = F["weather_facts"]

IMD = {"lpa": 87, "june": 65, "july": 101, "aug": 84, "sep": 92, "east": 74, "south": 76, "nw": 94, "central": 97,
       "kerala": "4 June", "country": "9 July", "withdraw": "19 September", "ly_lpa": 108,
       "src": "https://mausam.imd.gov.in/Forecast/marquee_data/Salient_Features_SW_MONSOON%20_2026_30_sep.pdf"}


def city(rows, cid):
    return next(r for r in rows if r["city"] == cid)


ahm, bho, mum, blr, pun, hyd = (city(dyoy, c) for c in ("ahmedabad", "bhopal", "mumbai", "bengaluru", "pune", "hyderabad"))
pat, kol, luc, dli = (city(dyoy, c) for c in ("patna", "kolkata", "lucknow", "delhi"))
up_cities = [r for r in dyoy if r["chg"] >= 10]
st_dengue = {s["state"]: {"state": s["state"], "ly": int(s["ly"] + 0.5), "ty": int(s["ty"] + 0.5)} for s in SD["dengue"]["states_sep_oct"]}
mh, gj, tg, ka = (st_dengue[s] for s in ("Maharashtra", "Gujarat", "Telangana", "Karnataka"))
kol_m = city(mal, "kolkata")
chk_d, chk_m = city(chik, "delhi"), city(chik, "mumbai")
top = LBD["top"]
mh_days = LBD["most_high_days"]
sv = F["search_vs_labs"]
ran_mal = next(r for r in sv["malaria"]["rows"] if r["city"] == "ranchi")
kol_mal = next(r for r in sv["malaria"]["rows"] if r["city"] == "kolkata")
mum_mal = next(r for r in sv["malaria"]["rows"] if r["city"] == "mumbai")
pan_mal = next(r for r in sv["malaria"]["rows"] if r["city"] == "panaji")
bands = WV["bands"]
dlab_m = LB["dengue"]["monthly_2026"]
SPK = max(range(1, NW), key=lambda i: SD["dengue"]["ty"][i] - SD["dengue"]["ty"][i - 1])

KEY = [
    ("A dry monsoon, measured",
     "India's 2026 monsoon delivered %d%% of normal rainfall (IMD), its 4th lowest since 2001. Our weather-conditions index "
     "ran %d%% below 2025 across the season and %d%% below in June." % (IMD["lpa"], -round(Y["weather"]["chg_pct"]),
                                                                          -round(100 * (Y["weather"]["june"]["ty"] / Y["weather"]["june"]["ly"] - 1)))),
    ("Less rain did not mean less dengue",
     "In mid-September to late October, the dengue lab positivity index across %d cities ran %d%% above the same weeks of 2025, "
     "and dengue searches ran %d%% higher." % (LB["dengue"]["n_both_years"], round(LB["dengue"]["sep_oct"]["chg_pct"]),
                                              round(SD["dengue"]["sep_oct_chg_pct"]))),
    ("Dengue came after the rain",
     "Mosquito-friendly weather peaked in the week of %s, dengue searches in the week of %s, and the lab index was still "
     "climbing at the end of October, %.1fx its August level." % (wlabel(SQ["weather_peak_wk"]), wlabel(SQ["search_peak_wk"]), SQ["aug_to_oct_x"])),
    ("Dengue moved west and south",
     "Ahmedabad (%d to %d), Mumbai (%d to %d), Bengaluru (%d to %d) and Pune (%d to %d) rose sharply year on year, while "
     "Patna (%d to %d) and Kolkata (%d to %d) cooled." % (ahm["ly"], ahm["ty"], mum["ly"], mum["ty"], blr["ly"], blr["ty"],
                                                          pun["ly"], pun["ty"], pat["ly"], pat["ty"], kol["ly"], kol["ty"])),
    ("Chikungunya had a quiet year",
     "Chikungunya searches fell %d%% and its lab index fell %d%% versus 2025. Delhi's index dropped from %d to %d." %
     (-round(SD["chikungunya"]["chg_pct"]), -round(LB["chikungunya"]["sep_oct"]["chg_pct"]), chk_d["ly"], chk_d["ty"])),
    ("Typhoid did not dry up with the rain",
     "Contamination-prone weather fell from %d in August to %d in October, yet the typhoid lab index rose from %d to %d." %
     (TYP["waterborne_aug"], TYP["waterborne_oct"], TYP["labs_aug"], TYP["labs_oct"])),
    ("Loud only when it counts",
     "Only %.1f%% of %s city-disease-days reached HIGH, in %d of %d cities. %s led the season." %
     (S["high_share_pct"], n(S["cell_days"]), LBD["cities_ever_high"], S["cities"], top[0]["name"])),
]

TITLE = "Monsoon 2026: The Fever Watch Season Report"
DESC = ("What %d days of weather, search and lab signals across %d Indian cities say about dengue, malaria, chikungunya "
        "and typhoid from June to October 2026, compared with 2025. A risk-indicator analysis, not a case count." % (S["days"], S["cities"]))


def section(id_, kicker, h, body):
    return '<section id="%s"><div class="kicker">%s</div><h2>%s</h2>%s</section>' % (id_, e(kicker), e(h), body)


def p(t):
    return "<p>%s</p>" % t


def fig(svg, cap, details=""):
    return '<figure>%s<figcaption>%s</figcaption>%s</figure>' % (svg, cap, details)


parts = []

# 1. dry monsoon
wchart = line_chart([
    {"name": "2025", "vals": Y["weather"]["ly"], "color": LY_C, "dash": True},
    {"name": "2026", "vals": Y["weather"]["ty"], "color": TY_C}],
    "Weather-conditions index, 2026 vs 2025, weekly national average")
parts.append(section("dry-monsoon", "01  The season", "A dry monsoon, measured two ways", "".join([
    p("The India Meteorological Department closed the 2026 southwest monsoon at <b>%d%% of its long period average</b>, "
      "the 4th lowest since 2001. June was the weak month at %d%% of normal; July recovered to %d%%. East and Northeast India "
      "received %d%% of normal, the lowest on record since 1901. 2025, for comparison, ended at %d%% of normal."
      % (IMD["lpa"], IMD["june"], IMD["july"], IMD["east"], IMD["ly_lpa"])),
    p("Fever Watch does not measure rainfall totals. It scores how favourable each day's temperature, humidity and recent rain are "
      "for monsoon fevers. That index told the same story independently: <b>%d%% lower than 2025</b> across the season, "
      "<b>%d%% lower in June</b>, with conditions peaking in the week of %s (2025 peaked in the week of %s)."
      % (-round(Y["weather"]["chg_pct"]), -round(100 * (Y["weather"]["june"]["ty"] / Y["weather"]["june"]["ly"] - 1)),
         wlabel(Y["weather"]["ty_peak_wk"]), wlabel(Y["weather"]["ly_peak_wk"]))),
    fig(wchart, "Weekly average across all %d cities. Index 0 to 100, higher means weather more favourable for monsoon fevers. "
        "Weeks start 1 June." % S["cities"],
        data_details("See the data", ["Week of", "2025", "2026"],
                     [[wlabel(i), Y["weather"]["ly"][i], Y["weather"]["ty"][i]] for i in range(NW)])),
    '<div class="tiles">%s</div>' % "".join('<div class="tile"><div class="big">%s</div><div class="small">%s</div></div>' % (a, b) for a, b in [
        ("%s mm" % n(WF["max_rain14"]["mm"]), "wettest 14 days on our grid: %s, to %s (gridded estimate)" % (WF["max_rain14"]["name"], fmt_d(WF["max_rain14"]["date"]))),
        ("%s" % fmt_d(WF["national_rain14_peak"]["date"]), "national 14-day rainfall peaked (%s mm average per city)" % n(WF["national_rain14_peak"]["mm"])),
        ("%.1f&deg;C to %.1f&deg;C" % (WF["temp_jun"], WF["temp_aug"]), "average daily air temperature, June vs August (air, not body temperature)"),
    ]),
])))

# 2. wave
wave_rows = [[b["label"], b["n"], fmt_d(b["median_onset"]), b["mean_days80"]] for b in bands]
parts.append(section("wave", "02  Timing", "The monsoon wave, city by city", "".join([
    p("We marked the first day each city held mosquito-friendly weather (index 80 or more) for a full week. The result is a clean "
      "south-to-north wave: <b>coastal Karnataka, Kerala and the Andamans by %s</b>, the 15N to 20N belt by %s, central India by %s, "
      "and the north by %s. Latitude alone explains most of the timing (correlation %.2f)."
      % (fmt_d(bands[0]["median_onset"]), fmt_d(bands[1]["median_onset"]), fmt_d(bands[2]["median_onset"]),
         fmt_d(bands[3]["median_onset"]), WV["corr_lat_onset"])),
    p("This lines up with IMD's record: the monsoon reached Kerala on %s and covered the country by %s. Our dates trail the rain by "
      "a week or two, which is expected; standing water and humidity need time to build. %s never held a full week at that level."
      % (IMD["kerala"], IMD["country"], ", ".join(WV["never"][:-1]) + " and " + WV["never"][-1])),
    '<div class="two">%s%s</div>' % (
        fig(wave_map(WV["cities"]), "Each dot is one of %d cities, placed by its coordinates. Darker = earlier. Hover for dates." % S["cities"]),
        '<div>' + table(["Latitude band", "Cities", "Median start", "Avg days at 80+"], wave_rows) +
        '<h3>Most days of mosquito-friendly weather</h3>' +
        table(["City", "State", "Days at 80+"], [[r["name"], r["state"], r["days80"]] for r in WV["most_days80"][:6]]) + '</div>'),
])))

# 3. dengue relay + labs yoy
dchart = line_chart([
    {"name": "2025", "vals": LB["dengue"]["ly"], "color": LY_C, "dash": True},
    {"name": "2026", "vals": LB["dengue"]["ty"], "color": TY_C}],
    "Dengue lab positivity index, 2026 vs 2025, same %d cities" % LB["dengue"]["n_both_years"])
parts.append(section("dengue-timing", "03  Dengue", "Dengue arrived after the rain", "".join([
    p("Three signals, three moments. In 2026, mosquito-friendly weather peaked in the <b>week of %s</b>. Dengue searches peaked "
      "about seven weeks later, in the <b>week of %s</b>. The dengue lab positivity index across %d cities kept climbing through "
      "October, from an August average of %d to <b>%d in the last weeks of October</b>, %.1fx higher."
      % (wlabel(SQ["weather_peak_wk"]), wlabel(SQ["search_peak_wk"]), SQ["n_cities"], round(SQ["labs_aug"]),
         round(SQ["labs_late_oct"]), SQ["aug_to_oct_x"])),
    p("This is the classic post-monsoon dengue pattern: the mosquito that carries dengue breeds in clean standing water left behind "
      "after the rains, and the virus needs time to cycle through mosquitoes and people. 2025 showed the same late climb. The practical "
      "read: <b>the end of the rain is not the end of dengue risk</b>."),
    fig(relay(SQ), "Each panel is one signal on its own 0 to 100 scale. The lab index is a rolling 28-day read, so it trails real "
        "time by about two weeks. Signals are shown separately because they measure different things."),
    p("Against last year, the late season was clearly heavier. Across the %d cities with lab data in both years, the dengue lab index "
      "for 14 September to 25 October averaged <b>%d in 2026 vs %d in 2025</b> (%+d%%)."
      % (LB["dengue"]["n_both_years"], round(LB["dengue"]["sep_oct"]["ty"]), round(LB["dengue"]["sep_oct"]["ly"]),
         round(LB["dengue"]["sep_oct"]["chg_pct"]))),
    fig(dchart, "Weekly average of the dengue lab positivity index (0 to 100; 100 means positivity at or above the dengue "
        "reference level). Same cities both years. 2026 lab data begins 17 June.",
        data_details("See the data", ["Week of", "2025", "2026"],
                     [[wlabel(i), LB["dengue"]["ly"][i], "" if LB["dengue"]["ty"][i] is None else LB["dengue"]["ty"][i]] for i in range(NW)])),
])))

# 4. west and south
st_rows = sorted([s for s in SD["dengue"]["states_sep_oct"] if s["state"] in
                  ("Maharashtra", "Gujarat", "Telangana", "Karnataka", "Tamil Nadu", "Madhya Pradesh", "Delhi", "West Bengal", "Bihar", "Uttar Pradesh")],
                 key=lambda s: -(s["ty"] - s["ly"]))
parts.append(section("dengue-shift", "04  Dengue", "Dengue moved west and south", "".join([
    p("The year-on-year picture splits the country. Western, central and southern metros saw the dengue lab index jump: "
      "<b>Ahmedabad %d to %d, Bhopal %d to %d, Mumbai %d to %d, Bengaluru %d to %d</b>, with Pune and Hyderabad near the top of the scale. "
      "In the East, it went the other way: <b>Patna %d to %d, Kolkata %d to %d</b>. Delhi held level (%d to %d)."
      % (ahm["ly"], ahm["ty"], bho["ly"], bho["ty"], mum["ly"], mum["ty"], blr["ly"], blr["ty"], pat["ly"], pat["ty"],
         kol["ly"], kol["ty"], dli["ly"], dli["ty"])),
    fig(dumbbell(dyoy, "Dengue lab positivity index by city, 2025 vs 2026"),
        "Average dengue lab positivity index, 14 September to 25 October, 2025 (hollow) vs 2026 (filled). Orange connectors mark rises "
        "of 10 points or more. Cities with lab data in both years only."),
    p("Searches drew the same map, from a completely separate source. In September and October, dengue search interest rose most in "
      "<b>Maharashtra (%d to %d), Gujarat (%d to %d), Telangana (%d to %d) and Karnataka (%d to %d)</b>."
      % (mh["ly"], mh["ty"], gj["ly"], gj["ty"], tg["ly"], tg["ty"], ka["ly"], ka["ty"])),
    fig(hbars([(s["state"], max(0, s["ty"] - s["ly"]) if s["ty"] >= s["ly"] else 0,
                "%s<br>2025: <b>%.0f</b><br>2026: <b>%.0f</b>" % (s["state"], s["ly"], s["ty"])) for s in st_rows if s["ty"] > s["ly"]],
              "Rise in dengue search interest by state", color=SIG["search"], maxv=60, valfmt="+{:.0f}"),
        "Points of increase in average dengue search interest (Google Trends, 0 to 100), September to October 2026 vs 2025. "
        "Both years come from one pull, so they share a scale. States shown: the larger states in our footprint that rose.",
        data_details("See the data", ["State", "2025", "2026"], [[s["state"], s["ly"], s["ty"]] for s in st_rows])),
    p("Why the split? We cannot say from this data alone, and we are careful not to claim cause. It is worth noting that IMD rated East "
      "and Northeast India at %d%% of normal rainfall, the driest in its records, while Central and Northwest India were near normal "
      "(%d%% and %d%%). Fewer breeding sites in a very dry East is one plausible part of the story." % (IMD["east"], IMD["central"], IMD["nw"])),
])))

# 5. chikungunya / malaria / typhoid
cchart = line_chart([
    {"name": "2025", "vals": SD["chikungunya"]["ly"], "color": LY_C, "dash": True},
    {"name": "2026", "vals": SD["chikungunya"]["ty"], "color": TY_C}],
    "Chikungunya search interest, 2026 vs 2025", h=200)
tchart_w = line_chart([{"name": "Weather", "vals": Y["waterborne_weather"]["ty"], "color": SIG["weather"]}],
                      "Typhoid-relevant weather index, 2026", h=200, w=340, tick=8)
tchart_l = line_chart([{"name": "Labs", "vals": LB["typhoid"]["stable_weekly_2026"][:NW], "color": SIG["labs"]}],
                      "Typhoid lab positivity index, 2026", h=200, w=340, tick=8)
parts.append(section("other-fevers", "05  The other three", "Chikungunya, malaria and typhoid each told a different story", "".join([
    "<h3>Chikungunya: a quiet year, with a late stir</h3>",
    p("Chikungunya searches ran <b>%d%% below 2025</b> across the season, and its lab index ran %d%% lower in September and October. "
      "Delhi fell from %d to %d and Mumbai from %d to %d. The one caution: the index started rising again in October in Mumbai, "
      "Bengaluru and Pune, so it is worth watching early next season."
      % (-round(SD["chikungunya"]["chg_pct"]), -round(LB["chikungunya"]["sep_oct"]["chg_pct"]), chk_d["ly"], chk_d["ty"], chk_m["ly"], chk_m["ty"])),
    fig(cchart, "Weighted national average of state-level chikungunya search interest (0 to 100)."),
    "<h3>Malaria: concentrated in a few coastal metros</h3>",
    p("Malaria was the most local of the four. <b>Mumbai, Kolkata and Panaji</b> sat at or near the top of the malaria lab scale for "
      "much of the season and logged %d, %d and %d HIGH malaria days. Kolkata rose from %d to %d year on year. Most other cities with "
      "lab data stayed low. Malaria searches were %d%% below 2025."
      % (next(x["days"] for x in LBD["high_cells"] if x["city"] == "mumbai" and x["disease"] == "malaria"),
         next(x["days"] for x in LBD["high_cells"] if x["city"] == "kolkata" and x["disease"] == "malaria"),
         next(x["days"] for x in LBD["high_cells"] if x["city"] == "panaji" and x["disease"] == "malaria"),
         kol_m["ly"], kol_m["ty"], -round(SD["malaria"]["chg_pct"]))),
    "<h3>Typhoid: it did not dry up with the rain</h3>",
    p("Typhoid is waterborne, so our weather model for it leans on recent and lagged rainfall. That index fell from <b>%d in August to "
      "%d in October</b> as the rains withdrew. The typhoid lab index across %d cities did not follow: it rose from <b>%d to %d</b>. "
      "Contaminated water and food outlast the rain. Ranchi logged the most HIGH typhoid days of any city (%d)."
      % (TYP["waterborne_aug"], TYP["waterborne_oct"], TYP["n_cities"], TYP["labs_aug"], TYP["labs_oct"],
         next(x["days"] for x in LBD["high_cells"] if x["city"] == "ranchi" and x["disease"] == "typhoid"))),
    '<div class="two">%s%s</div>' % (fig(tchart_w, "Typhoid-relevant weather index, 2026, all cities."),
                                     fig(tchart_l, "Typhoid lab positivity index, 2026, %d cities." % TYP["n_cities"])),
])))

# 6. leaderboard
parts.append(section("leaderboard", "06  Where", "Where the season ran hottest", "".join([
    p("Ranked by the average daily Fever Watch city score from 17 June (when lab data went live) to 31 October. <b>%s</b> led the "
      "country and spent the most days in the HIGH band (%d). Jharkhand placed %d cities in the top ten, on long stretches of "
      "fever-friendly weather and, in Ranchi, the most HIGH typhoid days of any city." % (top[0]["name"], top[0]["high"],
      sum(1 for r in top[:10] if r["state"] == "Jharkhand"))),
    '<div class="two">%s%s</div>' % (
        '<div><h3>Highest season average</h3>' + table(["#", "City", "State", "Avg score", "HIGH days"],
              [[k + 1, r["name"], r["state"], "%.1f" % r["mean"], r["high"]] for k, r in enumerate(top[:10])]) + '</div>',
        '<div><h3>States, by average city score</h3>' + table(["State", "Avg score"],
              [[s["state"], "%.1f" % s["mean"]] for s in LBD["states"][:8]]) +
        '<p class="note">Lowest: %s.</p></div>' % ", ".join("%s (%.1f)" % (s["state"], s["mean"]) for s in LBD["states"][-3:])),
    p("A HIGH reading needs lab confirmation. Cities without enough lab tests are scored from weather and searches alone and are held "
      "below HIGH by design, so this table favours cities where we have lab data. That is deliberate: we would rather be quiet than wrong."),
])))

# 7. search vs labs
sv_rows = [[r["name"], r["state"], r["lab"], r["search"]] for r in sv["malaria"]["rows"]]
parts.append(section("worry-gap", "07  Signals", "What people searched vs what the labs saw", "".join([
    p("Searches and lab results only loosely moved together across cities (rank correlation %.1f for dengue, %.1f for malaria, "
      "mid-September to October). The clearest gap was malaria in the East: in Ranchi, malaria search interest stood at <b>%d</b> "
      "while the malaria lab index read <b>%d</b>. The reverse held in Kolkata (%d search, %d lab), Mumbai (%d, %d) and Panaji (%d, %d)."
      % (sv["dengue"]["spearman"], sv["malaria"]["spearman"], ran_mal["search"], ran_mal["lab"], kol_mal["search"], kol_mal["lab"],
         mum_mal["search"], mum_mal["lab"], pan_mal["search"], pan_mal["lab"])),
    p("All three signals landed within a close range of each other on only <b>%.1f%%</b> of lab-backed city-disease-days. That is "
      "exactly why Fever Watch blends them and shows the breakdown: weather tells you what is coming, searches tell you what people are "
      "worried about, and lab results tell you what is actually being found. Any one of them alone would mislead." % S["all_three_agree_pct"]),
    data_details("Malaria: lab index vs search interest by city (15 Sep to 31 Oct)", ["City", "State", "Lab index", "Search interest"], sv_rows),
    p("Search spikes also follow the news. On %d days this season the engine flagged a nationwide news-driven search spike. The "
      "biggest, for dengue in the week of %s, pushed weekly dengue searches to %d, then they fell back to %d the next week. The dengue "
      "lab index barely moved that month. Worry reacts to headlines in days; lab positivity moves over weeks."
      % (len(F["news_spikes"]), wlabel(SPK), SD["dengue"]["ty"][SPK], SD["dengue"]["ty"][SPK + 1])),
])))

# 8. what to do
parts.append(section("what-to-do", "08  Next", "What this means for next monsoon", "".join([
    "<ul class='list'>"
    "<li><b>Keep guard up after the rain.</b> Dengue risk in 2026 peaked weeks after the rain did. Keep clearing standing water "
    "(coolers, plant trays, tyres) into October and November.</li>"
    "<li><b>Dry years are not safe years.</b> One of the driest monsoons in recent years still produced a heavier late dengue season "
    "in many western and southern cities.</li>"
    "<li><b>Typhoid is a year-round habit, not a monsoon one.</b> Safe water and food hygiene matter after the rains too.</li>"
    "<li><b>Fever that lasts more than a day or two deserves a doctor and, if advised, a test.</b> Fever Watch is a local risk "
    "read, not a diagnosis.</li></ul>",
    '<p><a class="cta" href="https://pharmeasy.in/diag-pwa/content/p_diag_lp_fever?src=feverwatch_report">Book a fever panel test</a> '
    '<a class="cta ghost" href="../../">Check your city on Fever Watch</a></p>',
])))

# 9. method
parts.append(section("method", "09  Method", "How we read the season", "".join([
    "<ul class='list small'>"
    "<li><b>Coverage.</b> %d cities across %d states and UTs, 4 fevers, %d daily readings from %s to %s (%s daily scores). "
    "Lab data from %d cities via PharmEasy partner labs, live from 17 June 2026.</li>"
    % (S["cities"], S["states"], S["days"], fmt_d(S["first_day"]), fmt_d(S["last_day"]), n(S["daily_scores"]), S["lab_cities_any"]) +
    "<li><b>Signals.</b> Weather: NOAA CPC gauge rainfall and NASA POWER temperature and humidity, shaped per fever family. Searches: "
    "Google Trends state-level search interest via SerpApi. Labs: share of positive tests over a rolling 28 days, scaled to a "
    "per-fever reference (dengue 25%%, malaria 4%%, chikungunya 15%%, typhoid 45%% = 100 on the index). A city needs 30 or more tests to "
    "get a lab reading.</li>"
    "<li><b>Year on year.</b> Lab comparisons use only cities with lab data in both 2025 and 2026. 2025 and 2026 search lines come from "
    "one Google Trends pull, so they share a scale. Weather for both years uses the same sources and model.</li>"
    "<li><b>One engine.</b> Every daily reading was re-scored with the current Fever Watch engine, so mid-season model updates do not "
    "create false jumps.</li>"
    "<li><b>Limits.</b> Lab results reflect people who chose to get tested, not the whole population, and capture positivity, not case "
    "counts. The index caps at 100, so very high cities can be understated. Rainfall on our grid is a gridded estimate, not a gauge "
    "reading. Correlation is not cause.</li>"
    "<li><b>External reference.</b> Rainfall versus normal and monsoon dates: <a href='%s'>IMD, Salient features of the Southwest "
    "Monsoon 2026</a>.</li></ul>" % IMD["src"],
    '<p class="disc">%s</p>' % e("Fever Watch is a risk indicator that blends weather conditions, search interest and lab positivity "
                                 "into one score per city and fever. It is not a diagnosis, a count of actual cases or mosquitoes, or "
                                 "medical advice. If you have a fever, consult a doctor."),
])))

# ------------------------------------------------------------------ page
key_html = "".join('<li><span class="kn">%d</span><div><b>%s</b><br>%s</div></li>' % (k + 1, e(h), e(t)) for k, (h, t) in enumerate(KEY))
toc = "".join('<a href="#%s">%s</a>' % (i, t) for i, t in [("dry-monsoon", "The season"), ("wave", "Timing"),
                                                          ("dengue-timing", "Dengue timing"), ("dengue-shift", "Dengue map"),
                                                          ("other-fevers", "Other fevers"), ("leaderboard", "Where"),
                                                          ("worry-gap", "Signals"), ("method", "Method")])
jsonld = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": TITLE, "description": DESC,
                     "datePublished": F["generated"], "dateModified": F["generated"], "url": CANON, "inLanguage": "en-IN",
                     "author": {"@type": "Organization", "name": "PharmEasy"},
                     "publisher": {"@type": "Organization", "name": "PharmEasy", "url": "https://pharmeasy.in",
                                   "logo": {"@type": "ImageObject", "url": SITE["publisher"]["logo"]}},
                     "isPartOf": {"@type": "WebSite", "name": "Fever Watch", "url": SITE["base_url"]}}, ensure_ascii=False)

CSS = """
@font-face{font-family:Inter;font-weight:400;font-display:swap;src:url(../../assets/fonts/inter-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:Inter;font-weight:600;font-display:swap;src:url(../../assets/fonts/inter-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:Inter;font-weight:700;font-display:swap;src:url(../../assets/fonts/inter-latin-700-normal.woff2) format('woff2')}
@font-face{font-family:Inter;font-weight:800;font-display:swap;src:url(../../assets/fonts/inter-latin-800-normal.woff2) format('woff2')}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#30363C;background:#F5F8FC;-webkit-font-smoothing:antialiased}
a{color:#10847E}.nav{background:#0A534F;color:#fff}.nav .in{max-width:1040px;margin:0 auto;padding:12px 20px;display:flex;align-items:center;gap:12px}
.nav img{height:22px}.nav .rule{width:1px;height:20px;background:rgba(255,255,255,.4)}.nav .fw{font-weight:700;font-size:15px;color:#fff;text-decoration:none}
.hero{background:linear-gradient(160deg,#0A534F 0%,#10847E 70%,#15ACA5 100%);color:#fff;padding:48px 20px 56px}
.hero .in{max-width:1040px;margin:0 auto}.eyebrow{display:inline-block;background:#EFD06C;color:#30363C;font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;padding:5px 10px;border-radius:999px}
h1{font-size:clamp(30px,5vw,48px);line-height:1.08;margin:16px 0 14px;font-weight:800;letter-spacing:-.02em;max-width:820px}
.hero p{font-size:17px;line-height:1.55;max-width:720px;color:#E6F4F3;margin:0}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:28px;max-width:820px}
.stat{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);border-radius:14px;padding:14px}
.stat b{display:block;font-size:26px;font-weight:800}.stat span{font-size:12.5px;color:#D6EEEC}
.toc{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #D7DFE5}.toc .in{max-width:1040px;margin:0 auto;padding:10px 20px;display:flex;gap:18px;overflow-x:auto;white-space:nowrap}
.toc a{font-size:13px;font-weight:600;color:#4F585E;text-decoration:none}.toc a:hover{color:#10847E}
main{max-width:1040px;margin:0 auto;padding:8px 20px 60px}
.keys{background:#fff;border-radius:20px;padding:26px 28px;margin:22px 0 10px;box-shadow:0 5px 5px rgba(0,0,0,.05),0 3px 14px rgba(0,0,0,.04);position:relative}
.keys h2{margin:0 0 14px;font-size:20px}.keys ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:14px 28px}
.keys li{display:flex;gap:12px;font-size:14.5px;line-height:1.5;color:#4F585E}.keys li b{color:#30363C}
.kn{flex:none;width:28px;height:28px;border-radius:50%;background:#CEEAE8;color:#0A534F;font-weight:800;display:grid;place-items:center;font-size:13px}
section{background:#fff;border-radius:20px;padding:30px 32px;margin:22px 0;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.kicker{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#10847E;white-space:pre}
h2{font-size:clamp(22px,3vw,28px);margin:6px 0 14px;letter-spacing:-.01em;line-height:1.2}h3{font-size:16px;margin:22px 0 8px}
section p,section li{font-size:15.5px;line-height:1.65;color:#4F585E}section p b,section li b{color:#30363C}
figure{margin:18px 0;padding:0}figcaption{font-size:12.5px;color:#6E787E;line-height:1.5;margin-top:6px}
.chart{width:100%;height:auto;display:block;overflow:visible}.chart .grid{stroke:#E4EAEF;stroke-width:1}
.chart .ax{font-size:11px;fill:#6E787E}.chart .lab{font-size:12px;fill:#30363C;font-weight:600}.chart .num{font-variant-numeric:tabular-nums}
.chart .hit{fill:transparent;cursor:crosshair}.chart .hit:hover{fill:rgba(16,132,126,.06)}.chart .dot{cursor:pointer}.chart .dot:hover{stroke:#30363C}
.map{max-width:520px}
.two{display:grid;grid-template-columns:1.1fr 1fr;gap:28px;align-items:start}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:8px 0}th{text-align:left;font-weight:700;color:#6E787E;font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid #D7DFE5;padding:7px 8px}
td{padding:7px 8px;border-bottom:1px solid #EDF2F9;font-variant-numeric:tabular-nums}
details.data{margin-top:8px}details.data summary{cursor:pointer;font-size:12.5px;color:#10847E;font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:8px}.tile{background:#F5F8FC;border-radius:14px;padding:14px 16px}
.tile .big{font-size:22px;font-weight:800;color:#0A534F}.tile .small{font-size:12.5px;color:#6E787E;line-height:1.45;margin-top:4px}
.list{padding-left:18px}.list li{margin:8px 0}.small li{font-size:14px}.note{font-size:13px;color:#6E787E}
.cta{display:inline-block;background:#10847E;color:#fff;font-weight:700;padding:12px 18px;border-radius:12px;text-decoration:none;margin:6px 8px 0 0}
.cta.ghost{background:#fff;color:#10847E;border:1.5px solid #10847E}
.disc{font-size:12.5px;color:#6E787E;border-top:1px solid #EDF2F9;padding-top:12px}
#tip{position:fixed;pointer-events:none;background:#30363C;color:#fff;font-size:12.5px;line-height:1.45;padding:8px 10px;border-radius:8px;opacity:0;transition:opacity .08s;z-index:50;max-width:240px}
footer{text-align:center;font-size:12.5px;color:#6E787E;padding:0 20px 40px}
@media (max-width:760px){.chart .ax{font-size:22px}.chart .lab{font-size:23px}.chart .sub{display:none}.map .ax{font-size:15px}.map .lab{font-size:16px}.stats{grid-template-columns:1fr 1fr}.keys ol,.two,.tiles{grid-template-columns:1fr}section{padding:22px 18px}.keys{padding:20px}}
"""

JS = """(function(){var t=document.getElementById('tip');function show(ev){var el=ev.target.closest('[data-tip]');if(!el){t.style.opacity=0;return}
t.innerHTML=el.getAttribute('data-tip');t.style.opacity=1;var x=ev.clientX+14,y=ev.clientY+14,r=t.getBoundingClientRect();
if(x+r.width>innerWidth-8)x=ev.clientX-r.width-14;if(y+r.height>innerHeight-8)y=ev.clientY-r.height-14;t.style.left=x+'px';t.style.top=y+'px'}
document.addEventListener('mousemove',show);document.addEventListener('touchstart',function(ev){show(ev.touches[0]?{target:ev.target,clientX:ev.touches[0].clientX,clientY:ev.touches[0].clientY}:ev)},{passive:true});})();"""

GTM_HEAD = ("<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
            "var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;"
            "j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})"
            "(window,document,'script','dataLayer','GTM-W5PR55Z');</script>")
GTM_BODY = ('<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-W5PR55Z" height="0" width="0" '
            'style="display:none;visibility:hidden"></iframe></noscript>')

PAGE = """<!DOCTYPE html>
<html lang="en-IN"><head><meta charset="utf-8">
{gtm}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | PharmEasy</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="article"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{og}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../../assets/img/favicon.svg" type="image/svg+xml">
<link rel="preload" href="../../assets/fonts/inter-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{css}</style>
<script type="application/ld+json">{jsonld}</script>
</head><body>
{gtmb}
<header class="nav"><div class="in"><a href="https://pharmeasy.in/"><img src="../../assets/img/pe_logo-white.svg" alt="PharmEasy"></a><span class="rule"></span><a class="fw" href="../../">Fever Watch</a></div></header>
<div class="hero"><div class="in">
<span class="eyebrow">Season report, June to October 2026</span>
<h1>{title}</h1>
<p>{desc}</p>
<div class="stats">
<div class="stat"><b>{cities}</b><span>cities tracked daily</span></div>
<div class="stat"><b>{days}</b><span>days of readings</span></div>
<div class="stat"><b>{scores}</b><span>city and fever scores</span></div>
<div class="stat"><b>3</b><span>signals: weather, searches, labs</span></div>
</div></div></div>
<nav class="toc" aria-label="Report sections"><div class="in">{toc}</div></nav>
<main>
<div class="keys"><h2>The season in seven findings</h2><ol>{keys}</ol></div>
{body}
</main>
<footer>Published by PharmEasy Fever Watch, {pub}. Data: NOAA CPC, NASA POWER, Google Trends via SerpApi, PharmEasy partner lab aggregates (city-level index only), IMD.</footer>
<div id="tip" role="status" aria-live="polite"></div>
<script>{js}</script>
</body></html>
"""


def main():
    pub = datetime.date.fromisoformat(F["generated"])
    out = PAGE.format(gtm=GTM_HEAD, gtmb=GTM_BODY, title=e(TITLE), desc=e(DESC), canon=CANON,
                      og=SITE["base_url"] + "report/monsoon-2026/og.png", css=CSS, jsonld=jsonld,
                      cities=S["cities"], days=S["days"], scores=n(S["daily_scores"]), toc=toc, keys=key_html,
                      body="\n".join(parts), pub="%d %s %d" % (pub.day, pub.strftime("%B"), pub.year), js=JS)
    for bad in ("\u2014", "\u2013", "\u00b7"):
        assert bad not in out, "forbidden dash/middot in copy: %r" % bad
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(out)
    print("wrote", os.path.join(OUT_DIR, "index.html"), "%d KB" % (len(out) // 1024))


if __name__ == "__main__":
    main()
