"""Build the Fever Watch monsoon-season year-end report (1 Jun - 31 Oct) as one self-contained HTML page.

Inputs (all already in the repo, nothing proprietary):
  - data/archive/trend_series.json   weekly 2025 vs 2026 season lines (22 weeks from 1 Jun), re-derived under the
                                     current engine, so both years are like-for-like.
  - git history of data/grid.json    the committed daily grid = one snapshot per IST day of all 836 city x disease
                                     scores. Needs full history: run `git fetch --unshallow` first in a shallow clone.
  - config/cities.json               names, states, coordinates.

Outputs:
  - reports/season-2026/index.html     the report (inline SVG charts, hover tooltips, table views, no external JS)
  - reports/season-2026/insights.json  every number the page quotes, for copy / PR / social reuse

Guardrails honoured: risk-indicator framing only, no case counts, lab data only as the counts-free 0-100 index,
IST dates, no em/en dashes or middots in copy.

Run from the repo root:  python scripts/build_season_report.py [--year 2026] [--end 2026-10-31]
"""
import argparse
import collections
import datetime
import html
import json
import os
import statistics
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIS = ["dengue", "malaria", "chikungunya", "typhoid"]
DLABEL = {"dengue": "Dengue", "malaria": "Malaria", "chikungunya": "Chikungunya", "typhoid": "Typhoid"}
DCOLOR = {"dengue": "#D9577A", "malaria": "#6B5BD2", "chikungunya": "#0E9FB8", "typhoid": "#C98A12"}
FAMILY = {"dengue": "mosquito", "malaria": "mosquito", "chikungunya": "mosquito", "typhoid": "waterborne"}
NW = 22
LAB_LIVE = "2026-06-17"  # first day the grid read the real lab feed (before that positivity was mock)
REGIONS = {
    "North": ["Delhi", "Haryana", "Punjab", "Uttar Pradesh", "Uttarakhand", "Himachal Pradesh",
              "Jammu and Kashmir", "Chandigarh", "Rajasthan", "Ladakh"],
    "West": ["Maharashtra", "Gujarat", "Goa", "Dadra and Nagar Haveli and Daman and Diu"],
    "South": ["Karnataka", "Tamil Nadu", "Kerala", "Andhra Pradesh", "Telangana", "Puducherry",
              "Andaman and Nicobar Islands"],
    "East": ["West Bengal", "Bihar", "Odisha", "Jharkhand"],
    "Central": ["Madhya Pradesh", "Chhattisgarh"],
    "Northeast": ["Assam", "Meghalaya", "Tripura", "Manipur", "Mizoram", "Nagaland", "Arunachal Pradesh", "Sikkim"],
}
S2R = {s: r for r, ss in REGIONS.items() for s in ss}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def argmax(xs):
    return max(range(len(xs)), key=lambda i: xs[i])


def band(v):
    return "HIGH" if v >= 70 else "MODERATE" if v >= 45 else "LOW-MODERATE" if v >= 25 else "LOW"


# ---------------------------------------------------------------- data loading
def load_daily(year, end):
    """One grid snapshot per IST day (the latest build of that day), from the git history of data/grid.json."""
    log = subprocess.run(["git", "-C", ROOT, "log", "--format=%H", "--", "data/grid.json"],
                         capture_output=True, text=True, check=True).stdout.split()
    byday = {}
    for h in log:
        raw = subprocess.run(["git", "-C", ROOT, "show", "%s:data/grid.json" % h],
                             capture_output=True, text=True).stdout
        try:
            g = json.loads(raw)
        except ValueError:
            continue
        ga = g.get("generated_at") or ""
        ist = datetime.datetime.fromisoformat(ga.replace("Z", "+00:00")) + datetime.timedelta(hours=5, minutes=30)
        d = ist.date().isoformat()
        if not (LAB_LIVE <= d <= end) or g.get("positivity_provider") == "mock":
            continue
        if d not in byday or ga > byday[d]["generated_at"]:
            byday[d] = {
                "generated_at": ga,
                "cells": [{k: c.get(k) for k in ("city", "disease", "score", "mode", "signals")} for c in g["grid"]],
                "cities": [{"id": c["id"], "blend": (c.get("blend") or {}).get("score"),
                            "driver": (c.get("blend") or {}).get("driver"), "w": c.get("weather") or {}}
                           for c in g["cities"]],
            }
    if len(log) < 100:
        print("WARNING: only %d grid commits found; run `git fetch --unshallow` for the full season" % len(log))
    return byday


# ---------------------------------------------------------------- analysis
def analyse(arch, daily, meta, year, end):
    C, S = arch["cities"], arch["states"]
    ly, ty = "ly", "ty"
    wkdate = lambda w: datetime.date(year, 6, 1) + datetime.timedelta(days=7 * w)
    wklabel = lambda w: wkdate(w).strftime("%d %b").lstrip("0")
    F = {"year": year, "prev_year": year - 1, "end": end, "n_cities": len(C),
         "week_labels": [wklabel(w) for w in range(NW)]}

    # National weekly lines, both years (archive: same engine both years)
    nat = {}
    for m in ("weather", "search", "overall"):
        nat[m] = {yr: [round(mean([c[m][yr][w] for c in C.values()]), 1) for w in range(NW)] for yr in (ly, ty)}
    F["national"] = nat
    for m in nat:
        F["%s_mean" % m] = {yr: round(mean(nat[m][yr]), 1) for yr in (ly, ty)}
        F["%s_peak" % m] = {yr: {"week": wklabel(argmax(nat[m][yr])), "value": max(nat[m][yr])} for yr in (ly, ty)}
    F["weather_lower_cities"] = sum(1 for c in C.values() if mean(c["weather"][ty]) < mean(c["weather"][ly]))
    F["weather_june"] = {yr: round(mean(nat["weather"][yr][:5]), 1) for yr in (ly, ty)}
    F["overall_last_week"] = {yr: nat["overall"][yr][-1] for yr in (ly, ty)}

    # Per-disease national score + state search
    dis = {}
    for d in DIS:
        sc = {yr: [round(mean([c["byDisease"][d]["score"][yr][w] for c in C.values()]), 1) for w in range(NW)]
              for yr in (ly, ty)}
        se = {yr: [round(mean([S[s][d][yr][w] for s in S if d in S[s]]), 1) for w in range(NW)] for yr in (ly, ty)}
        dis[d] = {"score": sc, "search": se,
                  "score_mean": {yr: round(mean(sc[yr]), 1) for yr in (ly, ty)},
                  "search_mean": {yr: round(mean(se[yr]), 1) for yr in (ly, ty)},
                  "score_peak": {yr: wklabel(argmax(sc[yr])) for yr in (ly, ty)},
                  "search_peak": {yr: {"week": wklabel(argmax(se[yr])), "value": max(se[yr])} for yr in (ly, ty)}}
    F["disease"] = dis

    # Which fever led each city's score (weekly argmax over the 4 disease lines, both years)
    lead = {}
    for yr in (ly, ty):
        cnt = collections.Counter()
        for c in C.values():
            for w in range(NW):
                cnt[max(DIS, key=lambda d: c["byDisease"][d]["score"][yr][w])] += 1
        tot = sum(cnt.values())
        lead[yr] = {d: round(cnt[d] / tot * 100) for d in DIS}
    F["lead_share"] = lead

    # Lab index YoY (cities with a real, varying lab line in both years)
    labyoy = {}
    for d in DIS:
        rows = []
        for cid, c in C.items():
            L = c["byDisease"][d].get("labs") or {}
            if L.get(ly) and L.get(ty) and len(set(L[ly])) > 3 and len(set(L[ty])) > 3:
                rows.append({"city": meta[cid]["name"], "ly": round(mean(L[ly])), "ty": round(mean(L[ty])),
                             "delta": round(mean(L[ty]) - mean(L[ly]))})
        rows.sort(key=lambda r: r["delta"])
        labyoy[d] = rows
    F["lab_yoy"] = labyoy

    # Lead / lag: peak week of weather conditions, search and lab index per lab-backed city x disease
    lag = {}
    for yr in (ly, ty):
        rows = []
        for cid, c in C.items():
            for d in DIS:
                L = (c["byDisease"][d].get("labs") or {}).get(yr)
                if not L or len(set(L)) < 6:
                    continue
                W = c["byFamily"][FAMILY[d]][yr]
                Sx = (S.get(meta[cid]["state"], {}).get(d) or {}).get(yr)
                if not Sx:
                    continue
                rows.append((argmax(W), argmax(Sx), argmax(L)))
        lag[yr] = {"n": len(rows),
                   "lab_after_weather": statistics.median(r[2] - r[0] for r in rows),
                   "lab_after_search": statistics.median(r[2] - r[1] for r in rows),
                   "weather_peak": wklabel(int(statistics.median(r[0] for r in rows))),
                   "search_peak": wklabel(int(statistics.median(r[1] for r in rows))),
                   "lab_peak": wklabel(int(statistics.median(r[2] for r in rows)))}
    F["lag"] = lag

    # Regions
    reg = collections.defaultdict(list)
    for cid in C:
        reg[S2R.get(meta[cid]["state"], "Other")].append(cid)
    F["regions"] = []
    for r in ("North", "West", "Central", "East", "South", "Northeast"):
        ids = reg.get(r, [])
        o = {yr: [mean([C[i]["overall"][yr][w] for i in ids]) for w in range(NW)] for yr in (ly, ty)}
        wx = {yr: [mean([C[i]["weather"][yr][w] for i in ids]) for w in range(NW)] for yr in (ly, ty)}
        F["regions"].append({"region": r, "cities": len(ids),
                             "overall_ty": round(mean(o[ty]), 1), "overall_ly": round(mean(o[ly]), 1),
                             "peak_ty": wklabel(argmax(o[ty])), "peak_ly": wklabel(argmax(o[ly])),
                             "weather_ty": round(mean(wx[ty]), 1), "weather_ly": round(mean(wx[ly]), 1)})

    # State search YoY (mean over the 4 fevers)
    st = []
    for s, v in S.items():
        a = mean([mean(v[d][ty]) for d in DIS if d in v])
        b = mean([mean(v[d][ly]) for d in DIS if d in v])
        st.append({"state": s, "delta": round(a - b, 1)})
    st.sort(key=lambda r: r["delta"])
    F["state_search_yoy"] = st

    # ---------- daily (2026 only, from the committed grid history)
    days = sorted(daily)
    F["daily_from"], F["daily_to"], F["daily_days"] = days[0], days[-1], len(days)
    hi_days, peak, avg, cell_hi, dis_hi = collections.Counter(), {}, collections.defaultdict(list), \
        collections.Counter(), collections.Counter()
    confirmed_cells, confirmed_cities, hi_per_day = [], set(), []
    for d in days:
        o = daily[d]
        n_hi = 0
        for c in o["cities"]:
            b = c["blend"]
            if b is None:
                continue
            avg[c["id"]].append(b)
            if b >= 70:
                hi_days[c["id"]] += 1
                n_hi += 1
            if b > peak.get(c["id"], (-1, ""))[0]:
                peak[c["id"]] = (b, d)
        hi_per_day.append((d, n_hi))
        nconf = 0
        for c in o["cells"]:
            if c["mode"] == "confirmed":
                nconf += 1
                confirmed_cities.add(c["city"])
            if c["score"] is not None and c["score"] >= 70:
                cell_hi[(c["city"], c["disease"])] += 1
                dis_hi[c["disease"]] += 1
        confirmed_cells.append((d, nconf))
    F["city_days_total"] = sum(len(v) for v in avg.values())
    F["city_days_high"] = sum(hi_days.values())
    F["cities_ever_high"] = len(hi_days)
    F["confirmed_cities"] = len(confirmed_cities)
    F["confirmed_start"], F["confirmed_max"] = confirmed_cells[0][1], max(n for _, n in confirmed_cells)
    F["confirmed_max_day"] = max(confirmed_cells, key=lambda x: x[1])[0]
    F["max_high_day"] = max(hi_per_day, key=lambda x: x[1])
    F["high_by_disease"] = {d: dis_hi[d] for d in DIS}
    F["top_high_cells"] = [{"city": meta[c]["name"], "disease": d, "days": n} for (c, d), n in cell_hi.most_common(10)]
    F["monthly_high_pct"] = {}
    for mo in ("06", "07", "08", "09", "10"):
        vals = [c["blend"] for d in days if d[5:7] == mo for c in daily[d]["cities"] if c["blend"] is not None]
        F["monthly_high_pct"][mo] = {"HIGH": round(sum(v >= 70 for v in vals) / len(vals) * 100, 1),
                                     "MODERATE": round(sum(45 <= v < 70 for v in vals) / len(vals) * 100, 1),
                                     "LOWER": round(sum(v < 45 for v in vals) / len(vals) * 100, 1)}
    # Which fever led, by month: from the archive weeks (one engine for the whole season; the daily grid
    # before 16 Jul used the old hard-clip engine, whose score ties distort the leader)
    md = collections.defaultdict(collections.Counter)
    for c in C.values():
        for w in range(NW):
            md["%02d" % wkdate(w).month][max(DIS, key=lambda d: c["byDisease"][d]["score"][ty][w])] += 1
    F["monthly_driver"] = {mo: {d: round(md[mo][d] / sum(md[mo].values()) * 100) for d in DIS}
                           for mo in ("06", "07", "08", "09", "10")}
    lb = []
    for cid, v in avg.items():
        lb.append({"id": cid, "city": meta[cid]["name"], "state": meta[cid]["state"],
                   "avg": round(mean(C[cid]["overall"][ty]), 1),
                   "high_days": hi_days.get(cid, 0), "peak": peak[cid][0], "peak_day": peak[cid][1]})
    lb.sort(key=lambda r: (-r["avg"], -r["high_days"]))
    F["leaderboard"] = lb[:20]
    F["calmest"] = sorted(lb, key=lambda r: r["avg"])[:5]
    F["top_high_days"] = sorted(lb, key=lambda r: -r["high_days"])[:12]

    # National dengue news spike (the news_spike flag in the daily grid)
    spikes = collections.defaultdict(list)
    for d in days:
        for c in daily[d]["cells"]:
            if (c.get("signals") or {}).get("news_spike"):
                spikes[c["disease"]].append(d)
    F["news_spike_days"] = {k: sorted(set(v)) for k, v in spikes.items()}
    w7 = 7  # archive week starting 20 Jul
    F["dengue_spike_states"] = sum(1 for s in S if "dengue" in S[s] and
                                   S[s]["dengue"][ty][w7] - S[s]["dengue"][ty][w7 - 1] >= 20)

    # Rainfall: weekly 7-day totals stepped back from the end date (NOAA CPC gauge analysis via weather sub-block)
    rain = collections.defaultdict(float)
    dd = datetime.date.fromisoformat(end)
    stop = datetime.date(year, 6, 7)
    while dd >= stop:
        k = dd.isoformat()
        if k in daily:
            for c in daily[k]["cities"]:
                rain[c["id"]] += c["w"].get("rain_7d_mm") or 0
        else:  # missing snapshot: recover that week as the next week's 14-day minus 7-day total
            nk = (dd + datetime.timedelta(days=7)).isoformat()
            if nk in daily:
                for c in daily[nk]["cities"]:
                    rain[c["id"]] += max(0, (c["w"].get("rain_14d_mm") or 0) - (c["w"].get("rain_7d_mm") or 0))
        dd -= datetime.timedelta(days=7)
    wet = sorted(rain.items(), key=lambda x: -x[1])
    F["wettest"] = [{"city": meta[c]["name"], "state": meta[c]["state"], "mm": round(v)} for c, v in wet[:8]]
    F["rain_median_mm"] = round(statistics.median(rain.values()))
    return F


# ---------------------------------------------------------------- SVG charts
def esc(s):
    return html.escape(str(s), quote=True)


def line_chart(series, labels, title, ymax=100, height=260, end_labels=True, note=""):
    """series: list of dicts {name, values, color, dash}. One y-axis (0..ymax), weekly x-axis, hover crosshair."""
    W, H, L, R, T, B = 720, height, 40, 118 if end_labels else 16, 14, 30
    pw, ph = W - L - R, H - T - B
    n = len(labels)
    x = lambda i: L + pw * i / (n - 1)
    y = lambda v: T + ph * (1 - v / ymax)
    out = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, esc(title))]
    for g in range(0, ymax + 1, 25):
        out.append('<line class="grid" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (L, W - R, y(g), y(g)))
        out.append('<text class="ax" x="%d" y="%.1f" text-anchor="end">%d</text>' % (L - 6, y(g) + 4, g))
    for i in range(0, n, 4):
        out.append('<text class="ax" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x(i), H - 8, esc(labels[i])))
    ends = []
    for s in series:
        pts = " ".join("%.1f,%.1f" % (x(i), y(v)) for i, v in enumerate(s["values"]))
        out.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"%s '
                   'points="%s"/>' % (s["color"], ' stroke-dasharray="5 4"' if s.get("dash") else "", pts))
        ends.append([y(s["values"][-1]), s])
    if end_labels:  # nudge apart so end labels never collide
        ends.sort(key=lambda e: e[0])
        for i in range(1, len(ends)):
            if ends[i][0] - ends[i - 1][0] < 14:
                ends[i][0] = ends[i - 1][0] + 14
        for yy, s in ends:
            out.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#fff" stroke-width="2"/>'
                       % (x(n - 1), y(s["values"][-1]), s["color"]))
            out.append('<text class="lab" x="%.1f" y="%.1f">%s</text>' % (x(n - 1) + 9, yy + 4, esc(s["name"])))
    # hover columns
    for i in range(n):
        tip = "Week of %s" % labels[i] + "".join("|%s: %s" % (s["name"], round(s["values"][i])) for s in series)
        out.append('<rect class="hit" x="%.1f" y="%d" width="%.1f" height="%d" data-tip="%s" data-x="%.1f"/>'
                   % (x(i) - pw / (n - 1) / 2, T, pw / (n - 1), ph, esc(tip), x(i)))
    out.append('<line class="xhair" x1="0" x2="0" y1="%d" y2="%d"/>' % (T, T + ph))
    out.append("</svg>")
    tbl = table(["Week of"] + [s["name"] for s in series],
                [[labels[i]] + [round(s["values"][i]) for s in series] for i in range(n)])
    return '<figure>%s<details><summary>Show the numbers</summary>%s</details>%s</figure>' % (
        "".join(out), tbl, '<figcaption>%s</figcaption>' % note if note else "")


def hbar_chart(rows, title, color="#10847E", vmax=None, unit="", fmt=lambda v: str(v)):
    """rows: list of (label, value[, color]). Horizontal bars, values direct-labelled."""
    vmax = vmax or max(r[1] for r in rows)
    W, rh, L = 720, 26, 190
    H = rh * len(rows) + 8
    out = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, esc(title))]
    for i, r in enumerate(rows):
        lab, v = r[0], r[1]
        c = r[2] if len(r) > 2 else color
        yy = 4 + i * rh
        w = max(2, (W - L - 70) * v / vmax)
        out.append('<text class="lab" x="%d" y="%d" text-anchor="end">%s</text>' % (L - 8, yy + 16, esc(lab)))
        out.append('<rect x="%d" y="%d" width="%.1f" height="16" rx="4" fill="%s" data-tip="%s|%s%s"/>'
                   % (L, yy + 4, w, c, esc(lab), esc(fmt(v)), esc(unit)))
        out.append('<text class="val" x="%.1f" y="%d">%s%s</text>' % (L + w + 6, yy + 16, esc(fmt(v)), esc(unit)))
    out.append("</svg>")
    return "<figure>%s</figure>" % "".join(out)


def stack_chart(months, data, title):
    """100% stacked bars per month; data[mo][disease] = pct. 2px surface gaps, labels inside wide segments."""
    W, rh, L = 720, 34, 80
    H = rh * len(months) + 8
    out = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, esc(title))]
    pw = W - L - 10
    for i, (mo, name) in enumerate(months):
        yy = 4 + i * rh
        out.append('<text class="lab" x="%d" y="%d" text-anchor="end">%s</text>' % (L - 8, yy + 19, name))
        xx = L
        tot = sum(data[mo].values()) or 1
        for d in DIS:
            v = data[mo][d] / tot * 100
            w = pw * v / 100
            if w <= 0:
                continue
            out.append('<rect x="%.1f" y="%d" width="%.1f" height="24" rx="3" fill="%s" data-tip="%s|%s: %d%% of city-days"/>'
                       % (xx, yy + 2, max(0, w - 2), DCOLOR[d], name, DLABEL[d], round(v)))
            if w > 100:
                out.append('<text class="inbar" x="%.1f" y="%d">%s %d%%</text>' % (xx + 8, yy + 19, DLABEL[d], round(v)))
            xx += w
    out.append("</svg>")
    return "<figure>%s%s</figure>" % (legend(), "".join(out))


def legend():
    return '<div class="legend">%s</div>' % "".join(
        '<span><i style="background:%s"></i>%s</span>' % (DCOLOR[d], DLABEL[d]) for d in DIS)


def table(head, rows):
    first = rows[0] if rows else []
    isn = lambda i: i < len(first) and (isinstance(first[i], (int, float)) or str(first[i])[:1] in "+-0123456789")
    h = "".join('<th%s>%s</th>' % (' class="n"' if isn(i) else "", esc(x)) for i, x in enumerate(head))
    num = lambda x: isinstance(x, (int, float)) or (str(x)[:1] in "+-0123456789" and not str(x)[-3:].isalpha())
    b = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="n"' if num(x) else "", esc(x)) for x in r)
                for r in rows)
    return '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (h, b)


def fmt_day(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s" % (d.day, d.strftime("%b"))


# ---------------------------------------------------------------- page
def render(F):
    y, py = F["year"], F["prev_year"]
    D = F["disease"]
    wl = F["week_labels"]
    lead_ty, lead_ly = F["lead_share"]["ty"], F["lead_share"]["ly"]
    chik = D["chikungunya"]
    chik_down = sum(1 for r in F["lab_yoy"]["chikungunya"] if r["delta"] < 0)
    typh_up = sum(1 for r in F["lab_yoy"]["typhoid"] if r["delta"] > 0)
    den_up = sum(1 for r in F["lab_yoy"]["dengue"] if r["delta"] > 0)
    lag_ly, lag_ty = F["lag"]["ly"], F["lag"]["ty"]
    top = F["leaderboard"]
    jh = [r for r in top[:10] if r["state"] == "Jharkhand"]
    mx_day, mx_n = F["max_high_day"]
    typ_top = F["top_high_cells"][0]
    wk7 = datetime.date(y, 6, 1) + datetime.timedelta(days=49)  # archive week 7 (20 to 26 Jul)
    spike_days = [d for d in F["news_spike_days"].get("dengue", [])
                  if wk7.isoformat() <= d <= (wk7 + datetime.timedelta(days=6)).isoformat()]
    reg_sorted = sorted(F["regions"], key=lambda r: -r["overall_ty"])
    east = next(r for r in F["regions"] if r["region"] == "East")

    kpis = [
        (str(F["n_cities"]), "cities scored every day, for 4 monsoon fevers"),
        ("{:,}".format(F["city_days_total"] * 4), "daily city x fever risk readings, %s to %s" % (fmt_day(F["daily_from"]), fmt_day(F["daily_to"]))),
        (F["overall_peak"]["ty"]["week"], "week the national fever-risk score peaked (%s: %s)" % (py, F["overall_peak"]["ly"]["week"])),
        (str(F["cities_ever_high"]), "cities that reached the HIGH band, all lab-confirmed"),
    ]
    kpi_html = "".join('<div class="kpi"><b>%s</b><span>%s</span></div>' % (esc(a), esc(b)) for a, b in kpis)

    insights = [
        ("A late, softer monsoon set-up",
         "Weather conditions that favour mosquito breeding and water contamination were weaker than %s in "
         "<b>%d of %d cities</b>. June was the big gap: the national weather index averaged %s in the first five "
         "weeks versus %s in %s, so the fever season started slowly." % (
             py, F["weather_lower_cities"], F["n_cities"], F["weather_june"]["ty"], F["weather_june"]["ly"], py)),
        ("An earlier peak and a faster fade",
         "The national fever-risk score peaked in the week of <b>%s</b>, two weeks earlier than %s (%s). By the "
         "last week of October it had dropped to %s, against %s a year earlier, as conditions dried out sooner." % (
             F["overall_peak"]["ty"]["week"], py, F["overall_peak"]["ly"]["week"],
             round(F["overall_last_week"]["ty"]), round(F["overall_last_week"]["ly"]))),
        ("Malaria was the fever of the year",
         "Malaria was the top-scoring fever in <b>%d%% of city-weeks</b> (%d%% in %s), and in October it led the "
         "score in %d%% of city-weeks as other fevers eased off." % (
             lead_ty["malaria"], lead_ly["malaria"], py, F["monthly_driver"]["10"]["malaria"])),
        ("Typhoid ran hottest where labs could confirm it",
         "Typhoid produced the most lab-confirmed HIGH readings of any fever (<b>%s city-days</b>), led by %s "
         "(%d days at HIGH). Typhoid search interest also peaked higher than any other fever, in the week of %s." % (
             "{:,}".format(F["high_by_disease"]["typhoid"]), typ_top["city"], typ_top["days"],
             D["typhoid"]["search_peak"]["ty"]["week"])),
        ("Chikungunya was the quiet one",
         "Public attention and lab results both pointed down: search interest in chikungunya was <b>less than half</b> of %s (index %s vs %s), and lab positivity "
         "fell in %d of the %d cities with lab data for both years." % (
             py, chik["search_mean"]["ty"], chik["search_mean"]["ly"], chik_down, len(F["lab_yoy"]["chikungunya"]))),
        ("Dengue had one big national news moment",
         "On %s, dengue searches jumped in <b>%d states in the same week</b>, a nationwide news spike rather than a "
         "local outbreak signal, and settled within days. Lab positivity for dengue rose in %d of %d tracked cities." % (
             " and ".join(fmt_day(d) for d in spike_days[:2]) or "20 Jul", F["dengue_spike_states"], den_up,
             len(F["lab_yoy"]["dengue"]))),
        ("Rain today, positive tests next month",
         "Across lab-backed city and fever pairs, lab positivity peaked a median <b>%d weeks (%s) to %d weeks (%s) "
         "after</b> weather conditions peaked, and about %d to %d weeks after search interest peaked. Weather is "
         "the early warning; labs confirm it." % (
             lag_ly["lab_after_weather"], py, lag_ty["lab_after_weather"], y,
             min(lag_ly["lab_after_search"], lag_ty["lab_after_search"]),
             max(lag_ly["lab_after_search"], lag_ty["lab_after_search"]))),
        ("The East held on longest",
         "The East (West Bengal, Bihar, Odisha, Jharkhand) had the highest average regional score (%s) and was "
         "the last region to peak, in the week of %s. %d of the 10 highest-scoring cities of the season were in "
         "Jharkhand." % (east["overall_ty"], east["peak_ty"], len(jh))),
    ]
    ins_html = "".join('<div class="ins"><h3>%s</h3><p>%s</p></div>' % (t, p) for t, p in insights)

    nat_chart = line_chart([
        {"name": "%s score" % y, "values": F["national"]["overall"]["ty"], "color": "#10847E"},
        {"name": "%s score" % py, "values": F["national"]["overall"]["ly"], "color": "#8897A2", "dash": True},
        {"name": "%s weather" % y, "values": F["national"]["weather"]["ty"], "color": "#15ACA5"},
        {"name": "%s weather" % py, "values": F["national"]["weather"]["ly"], "color": "#B9C4CC", "dash": True},
    ], wl, "National fever-risk score and weather index by week, %s vs %s" % (y, py),
        note="Average across all %d cities, week starting on the date shown. Same scoring engine both years." % F["n_cities"])

    dis_chart = line_chart([{"name": DLABEL[d], "values": D[d]["score"]["ty"], "color": DCOLOR[d]} for d in DIS],
                           wl, "Average risk score by fever, %s" % y,
                           note="Average across all %d cities. Each fever has its own score; the city headline leans on the highest." % F["n_cities"])

    search_rows = []
    for d in DIS:
        search_rows.append(("%s %s" % (DLABEL[d], py), D[d]["search_mean"]["ly"], "#B9C4CC"))
        search_rows.append(("%s %s" % (DLABEL[d], y), D[d]["search_mean"]["ty"], DCOLOR[d]))
    search_chart = hbar_chart(search_rows, "Season-average search interest by fever", vmax=100, fmt=lambda v: "%.1f" % v)

    months = [("06", "June"), ("07", "July"), ("08", "August"), ("09", "September"), ("10", "October")]
    driver_chart = stack_chart(months, F["monthly_driver"], "Which fever led the city score, by month")

    high_chart = hbar_chart([(r["city"], r["high_days"]) for r in F["top_high_days"] if r["high_days"] > 0],
                            "Days at HIGH by city", color="#E4572E", unit=" days")

    lab_tables = ""
    for d in DIS:
        rows = F["lab_yoy"][d]
        if not rows:
            continue
        lab_tables += "<h4>%s</h4>" % DLABEL[d] + table(
            ["City", "%s lab index" % py, "%s lab index" % y, "Change"],
            [[r["city"], r["ly"], r["ty"], ("+%d" % r["delta"]) if r["delta"] > 0 else r["delta"]] for r in rows])

    reg_table = table(["Region", "Cities", "Score %s" % y, "Score %s" % py, "Peak %s" % y,
                       "Peak %s" % py, "Weather %s" % y, "Weather %s" % py],
                      [[r["region"], r["cities"], r["overall_ty"], r["overall_ly"], r["peak_ty"], r["peak_ly"],
                        r["weather_ty"], r["weather_ly"]] for r in F["regions"]])

    lb_table = table(["#", "City", "State", "Season avg", "Band", "Days at HIGH (lab-confirmed)"],
                     [[i + 1, r["city"], r["state"], r["avg"], band(r["avg"]), r["high_days"]]
                      for i, r in enumerate(top)])

    wet_chart = hbar_chart([(r["city"], r["mm"]) for r in F["wettest"]], "Wettest cities", color="#3661B0",
                           unit=" mm", fmt=lambda v: "{:,}".format(v))

    mh = F["monthly_high_pct"]
    month_rows = [[n, "%s%%" % mh[m]["HIGH"], "%s%%" % mh[m]["MODERATE"], "%s%%" % mh[m]["LOWER"]] for m, n in months]

    return PAGE.format(
        year=y, prev=py, kpis=kpi_html, insights=ins_html, nat_chart=nat_chart, dis_chart=dis_chart,
        search_chart=search_chart, driver_chart=driver_chart, high_chart=high_chart, lab_tables=lab_tables,
        reg_table=reg_table, lb_table=lb_table, wet_chart=wet_chart, month_table=table(
            ["Month", "HIGH", "MODERATE", "Below MODERATE"], month_rows),
        legend=legend(), n=F["n_cities"], dfrom=fmt_day(F["daily_from"]), dto=fmt_day(F["daily_to"]),
        conf_start=F["confirmed_start"], conf_max=F["confirmed_max"], conf_cities=F["confirmed_cities"],
        mx_day=fmt_day(mx_day), mx_n=mx_n, rain_med="{:,}".format(F["rain_median_mm"]),
        wet1=F["wettest"][0]["city"], lag_n=lag_ly["n"] + lag_ty["n"],
        w_peak=lag_ty["weather_peak"], s_peak=lag_ty["search_peak"], l_peak=lag_ty["lab_peak"],
        top1=top[0]["city"], top2=top[1]["city"], top3=top[2]["city"], calm=", ".join(r["city"] for r in F["calmest"][:3]),
        typh_up=typh_up, typh_n=len(F["lab_yoy"]["typhoid"]),
        high_total="{:,}".format(F["city_days_high"]),
    )


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fever Watch {year}: The Monsoon Fever Season in Review</title>
<meta name="description" content="How India's {year} monsoon fever season unfolded across {n} cities: dengue, malaria, chikungunya and typhoid, from 1 June to 31 October. A risk indicator, not a diagnosis.">
<style>
:root{{color-scheme:light;--g:#10847E;--gd:#0A534F;--gold:#EFD06C;--ink:#30363C;--ink2:#4F585E;--mut:#6E787E;--line:#D7DFE5;--bg:#F5F8FC;--blue:#3661B0}}
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg);line-height:1.55}}
header.hero{{background:linear-gradient(135deg,var(--gd),var(--g));color:#fff;padding:56px 20px 44px}}
.wrap{{max-width:880px;margin:0 auto;padding:0 20px}}
.eyebrow{{display:inline-block;background:var(--gold);color:var(--gd);font-weight:700;font-size:13px;padding:4px 12px;border-radius:999px;letter-spacing:.02em}}
h1{{font-size:clamp(30px,5vw,46px);line-height:1.12;margin:16px 0 12px;letter-spacing:-.01em}}
.hero p{{font-size:18px;max-width:640px;opacity:.92;margin:0}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:-28px auto 0;position:relative}}
.kpi{{background:#fff;border-radius:16px;padding:18px;box-shadow:0 3px 14px rgba(0,0,0,.07)}}
.kpi b{{display:block;font-size:28px;color:var(--gd);line-height:1.1}}.kpi span{{font-size:13.5px;color:var(--ink2)}}
section{{background:#fff;border-radius:20px;padding:28px;margin:22px 0;box-shadow:0 1px 3px rgba(0,0,0,.06)}}
h2{{font-size:24px;margin:0 0 6px;color:var(--gd)}}h3{{font-size:17px;margin:0 0 6px}}h4{{margin:18px 0 6px;font-size:15px}}
.lede{{color:var(--ink2);margin:0 0 16px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}
.ins{{border:1px solid var(--line);border-left:4px solid var(--g);border-radius:12px;padding:14px 16px}}
.ins p{{margin:0;color:var(--ink2);font-size:15px}}.ins b{{color:var(--ink)}}
figure{{margin:14px 0 6px;overflow-x:auto}}@media (max-width:640px){{svg.chart{{min-width:600px}}}}figcaption{{font-size:13px;color:var(--mut);margin-top:6px}}
svg.chart{{width:100%;height:auto;display:block;overflow:visible}}
.grid{{stroke:#EDF2F9;stroke-width:1}}.ax{{font-size:11px;fill:var(--mut)}}.lab{{font-size:12px;fill:var(--ink)}}.val{{font-size:12px;fill:var(--ink2)}}
.inbar{{font-size:11.5px;fill:#fff;font-weight:600}}
.hit{{fill:transparent}}.xhair{{stroke:var(--mut);stroke-width:1;opacity:0;pointer-events:none}}
svg [data-tip]{{cursor:default}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin-bottom:6px}}
.legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
details{{margin-top:8px}}summary{{cursor:pointer;color:var(--g);font-size:13.5px;font-weight:600}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px;margin-top:8px}}
th,td{{text-align:left;padding:7px 8px;font-size:13.5px;border-bottom:1px solid var(--line);white-space:nowrap}}th{{background:var(--bg);font-weight:600;color:var(--ink2)}}
td.n,th.n{{text-align:right}}
.callout{{background:#FBF6E3;border-radius:12px;padding:14px 16px;font-size:14.5px;color:var(--ink2)}}
.steps{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;text-align:center;margin:12px 0}}
.steps div{{background:var(--bg);border-radius:12px;padding:14px 8px}}.steps b{{display:block;font-size:20px;color:var(--gd)}}
.cta{{display:inline-block;background:var(--g);color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:999px;margin-top:8px}}
footer{{font-size:13px;color:var(--mut);padding:10px 0 50px}}
#tip{{position:fixed;pointer-events:none;background:#30363C;color:#fff;font-size:12.5px;padding:8px 10px;border-radius:8px;opacity:0;transition:opacity .1s;z-index:9;max-width:240px}}
#tip b{{display:block;margin-bottom:2px}}
@media (max-width:560px){{section{{padding:20px 16px}}.steps{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<header class="hero"><div class="wrap">
<span class="eyebrow">Fever Watch by PharmEasy - Season report</span>
<h1>The {year} monsoon fever season, in review</h1>
<p>Dengue, malaria, chikungunya and typhoid across {n} Indian cities, from 1 June to 31 October {year}, compared with {prev}.</p>
</div></header>
<div class="wrap">
<div class="kpis">{kpis}</div>

<section><h2>Eight things the {year} season told us</h2>
<p class="lede">Fever Watch blends three public and first-party signals into one daily risk score per city and fever: weather conditions (leading), search interest (coincident) and PharmEasy lab positivity (the ground truth, where available).</p>
<div class="grid2">{insights}</div></section>

<section><h2>The shape of the season</h2>
<p class="lede">The {year} season (green) started lower and later than {prev} (gray, dashed), caught up through July, peaked in early August and faded earlier into October. The weather index explains much of the gap.</p>
<div class="legend"><span><i style="background:#10847E"></i>{year} fever-risk score</span><span><i style="background:#8897A2"></i>{prev} fever-risk score (dashed)</span><span><i style="background:#15ACA5"></i>{year} weather index</span><span><i style="background:#B9C4CC"></i>{prev} weather index (dashed)</span></div>
{nat_chart}</section>

<section><h2>Fever by fever</h2>
<p class="lede">Mosquito-borne fevers tracked each other closely through the core monsoon; typhoid, a waterborne fever, rose and fell with heavy rain and dropped off sharply after September.</p>
{legend}{dis_chart}
<h3 style="margin-top:22px">Who led the score, month by month</h3>
<p class="lede">Share of city-weeks in which each fever had the highest score. Malaria led at both ends of the season; chikungunya took over in August at the monsoon peak, mostly on conditions in cities without lab data. Leading the score reflects relative risk signals, not the number of cases.</p>
{driver_chart}</section>

<section><h2>What India searched for</h2>
<p class="lede">Average Google search interest across the season, by fever (0 to 100, same normalisation both years). Typhoid and dengue held up; malaria and especially chikungunya drew less attention than in {prev}.</p>
{search_chart}</section>

<section><h2>Where labs confirmed HIGH risk</h2>
<p class="lede">A city can only reach the HIGH band when PharmEasy lab positivity agrees with the other signals; forecast-only reads are capped below HIGH by design. Between {dfrom} and {dto}, {high_total} city-days reached HIGH, peaking at {mx_n} cities at once on {mx_day}.</p>
{high_chart}
<h3 style="margin-top:22px">Share of city-days in each band</h3>{month_table}</section>

<section><h2>Rain today, positive tests next month</h2>
<p class="lede">Each signal sits at a different point in the illness pipeline. Looking at the {lag_n} city and fever pairs with real lab data, the median peaks came in the same order:</p>
<div class="steps"><div><b>{w_peak}</b>Weather conditions peaked</div><div><b>{s_peak}</b>Search interest peaked</div><div><b>{l_peak}</b>Lab positivity peaked</div></div>
<p class="callout">The practical takeaway: a run of hot, humid, rainy weeks is an early warning. The weeks that follow are when fevers show up in the lab, so that is when to keep an eye on symptoms and test early if a fever lasts.</p>
<details><summary>Lab positivity by city, {prev} vs {year}</summary>
<p class="lede" style="margin-top:8px">Season-average lab index (0 to 100, scored against each fever's own reference positivity; not a case count), for cities with lab data in both years. Typhoid rose in {typh_up} of {typh_n} cities.</p>{lab_tables}</details></section>

<section><h2>Regions and cities</h2>
<p class="lede">The East held the highest average and peaked last; the West and Northeast peaked earliest, in July. {top1}, {top2} and {top3} topped the season, while {calm} stayed calmest.</p>
{reg_table}
<h3 style="margin-top:22px">The 20 highest-scoring cities of the season</h3><p class="lede">Season average of the weekly city score, 1 June to 31 October. Days at HIGH from the daily grid; only cities with lab data can reach HIGH.</p>{lb_table}
<h3 style="margin-top:22px">The wettest cities</h3>
<p class="lede">Estimated rainfall from 7 June to 31 October (NOAA CPC gauge analysis). {wet1} led; the median city got about {rain_med} mm.</p>
{wet_chart}</section>

<section><h2>Before next monsoon</h2>
<p class="lede">Most monsoon fevers start the same way: a high temperature, body ache and fatigue. If a fever lasts more than two days, see a doctor; a fever panel test can help check for dengue, malaria, typhoid and chikungunya.</p>
<a class="cta" href="https://pharmeasy.in/diag-pwa/content/p_diag_lp_fever?src=feverwatch_report">Book a fever panel test</a>
<p class="lede" style="margin-top:14px">Check your city's score any day at <a href="https://pharmeasy.in/fever-watch/">pharmeasy.in/fever-watch</a>.</p></section>

<section><h2>How this report was made</h2>
<p class="lede">Weekly season lines (1 June to 31 October, both years) come from the Fever Watch season archive, re-scored for {prev} and {year} with the same engine so the comparison is like for like. Daily figures come from the published daily grid, {dfrom} to {dto} {year}. Lab-confirmed reads grew from {conf_start} to {conf_max} of 836 city and fever pairs as more cities passed the minimum test volume ({conf_cities} cities in total). Weather: NOAA CPC rainfall and NASA POWER temperature and humidity. Search: Google Trends via SerpApi. Labs: PharmEasy lab positivity, shown only as an aggregate 0 to 100 index.</p>
<p class="lede">Weather temperature here is air temperature, not body temperature. The {prev} overall score has less lab data behind it than {year}, so the weather and search comparisons are the cleanest year-on-year reads.</p></section>

<footer>Fever Watch is a risk indicator that blends weather conditions, search interest and lab positivity. It is not a diagnosis, a count of cases or mosquitoes, or medical advice. Consult a doctor for any health concern. &copy; PharmEasy.</footer>
</div>
<div id="tip"></div>
<script>
(function(){{var t=document.getElementById('tip');
function show(e,el){{var p=el.getAttribute('data-tip').split('|');t.innerHTML='<b>'+p[0]+'</b>'+p.slice(1).join('<br>');t.style.opacity=1;
var x=e.clientX+14,y=e.clientY+14;if(x+250>innerWidth)x=e.clientX-250;t.style.left=x+'px';t.style.top=y+'px';
var s=el.ownerSVGElement,h=s&&s.querySelector('.xhair');if(h&&el.hasAttribute('data-x')){{h.setAttribute('x1',el.getAttribute('data-x'));h.setAttribute('x2',el.getAttribute('data-x'));h.style.opacity=.5}}}}
function hide(el){{t.style.opacity=0;var s=el.ownerSVGElement,h=s&&s.querySelector('.xhair');if(h)h.style.opacity=0}}
document.querySelectorAll('[data-tip]').forEach(function(el){{el.addEventListener('mousemove',function(e){{show(e,el)}});el.addEventListener('mouseleave',function(){{hide(el)}})}});
}})();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--end", default=None, help="last IST day of the season (default 31 Oct)")
    a = ap.parse_args()
    end = a.end or "%d-10-31" % a.year
    arch = json.load(open(os.path.join(ROOT, "data/archive/trend_series.json")))
    cl = json.load(open(os.path.join(ROOT, "config/cities.json")))
    cl = cl["cities"] if isinstance(cl, dict) else cl
    meta = {c["id"]: c for c in cl}
    daily = load_daily(a.year, end)
    F = analyse(arch, daily, meta, a.year, end)
    out = os.path.join(ROOT, "reports", "season-%d" % a.year)
    os.makedirs(out, exist_ok=True)
    page = render(F)
    for bad in ("—", "–", "·", "&middot;", "&mdash;", "&ndash;"):
        assert bad not in page, "dash/middot found in copy"
    with open(os.path.join(out, "index.html"), "w") as f:
        f.write(page)
    with open(os.path.join(out, "insights.json"), "w") as f:
        json.dump({k: v for k, v in F.items() if k not in ("national",)}, f, indent=1)
    print("wrote %s (%d daily snapshots, %s..%s)" % (out, len(daily), F["daily_from"], F["daily_to"]))


if __name__ == "__main__":
    main()
