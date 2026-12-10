"""Render the Monsoon 2026 social cards + the report's OG image (PNG) from findings.json.

Reuses the SVG chart builders in build_report.py so the cards and the web report can never disagree.
Output: reports/monsoon-2026/og.png (1200x630) and reports/monsoon-2026/social/*.png (1080x1080 feed,
1080x1920 story). Needs Playwright + Chromium (pre-installed in CI images / the agent sandbox).

Run:  python scripts/season_report/build_cards.py
"""
import importlib.util
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("build_report", os.path.join(HERE, "build_report.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

OUT = R.OUT_DIR
SOC = os.path.join(OUT, "social")
FONT = "file://" + os.path.join(R.ROOT, "assets", "fonts")
LOGO = "file://" + os.path.join(R.ROOT, "assets", "img", "pe_logo-white.svg")
e = R.e
F, Y, LB, SQ, SD, S, IMD = R.F, R.Y, R.LB, R.SQ, R.SD, R.S, R.IMD

BASE_CSS = """
@font-face{font-family:Inter;font-weight:400;src:url(%(f)s/inter-latin-400-normal.woff2)}
@font-face{font-family:Inter;font-weight:600;src:url(%(f)s/inter-latin-600-normal.woff2)}
@font-face{font-family:Inter;font-weight:700;src:url(%(f)s/inter-latin-700-normal.woff2)}
@font-face{font-family:Inter;font-weight:800;src:url(%(f)s/inter-latin-800-normal.woff2)}
*{box-sizing:border-box}body{margin:0;font-family:Inter,sans-serif;-webkit-font-smoothing:antialiased}
.card{width:%(w)dpx;height:%(h)dpx;background:linear-gradient(160deg,#0A534F 0%%,#10847E 75%%,#15ACA5 100%%);color:#fff;
 padding:%(pad)dpx;display:flex;flex-direction:column;position:relative;overflow:hidden}
.top{display:flex;align-items:center;gap:14px;font-weight:700;font-size:26px}.top img{height:34px}.top .r{width:2px;height:30px;background:rgba(255,255,255,.5)}
.tag{display:inline-block;background:#EFD06C;color:#30363C;font-weight:800;font-size:22px;letter-spacing:.05em;text-transform:uppercase;padding:8px 16px;border-radius:999px;margin-top:0;align-self:flex-start}
h1{font-size:%(h1)dpx;line-height:1.04;font-weight:800;letter-spacing:-.025em;margin:22px 0 0}
.sub{font-size:30px;line-height:1.35;color:#DDF1EF;margin-top:18px}
.panel{background:#fff;border-radius:28px;padding:30px 34px;margin-top:34px;color:#30363C}
.content{flex:1;display:flex;flex-direction:column;justify-content:center;padding-top:26px}
.panel .chart{width:100%%;height:auto;display:block}
.chart .grid{stroke:#E4EAEF;stroke-width:1}.chart .ax{font-size:13px;fill:#6E787E}.chart .lab{font-size:14px;fill:#30363C;font-weight:600}.chart .hit{fill:transparent}
.big{font-size:150px;font-weight:800;line-height:.9;letter-spacing:-.04em;color:#EFD06C}
.foot{font-size:20px;color:#CDEBE8;margin-top:22px;flex:none;display:flex;justify-content:space-between}
.stats{display:flex;gap:18px;margin-top:30px}.st{flex:1;background:rgba(255,255,255,.12);border:1.5px solid rgba(255,255,255,.25);border-radius:22px;padding:22px}
.st b{display:block;font-size:64px;font-weight:800;letter-spacing:-.03em}.st span{font-size:22px;color:#DDF1EF;line-height:1.3;display:block;margin-top:6px}
"""


def card(body, w=1080, h=1080, pad=64, h1=78, zoom=None):
    css = BASE_CSS % {"f": FONT, "w": w, "h": h, "pad": pad, "h1": h1}
    if zoom:
        css += ".content{zoom:%s}" % zoom
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>%s</style></head><body><div class="card">'
            '<div class="top"><img src="%s" alt=""><span class="r"></span>Fever Watch</div><div class="content">%s</div>'
            '<div class="foot"><span>pharmeasy.in/fever-watch</span><span>A risk indicator, not a diagnosis or case count</span></div>'
            '</div></body></html>') % (css, LOGO, body)


def cards():
    c = {}
    c["01-dengue-after-rain"] = card(
        '<span class="tag">Monsoon 2026 season report</span><h1>The rain peaked in August. Dengue kept climbing into October.</h1>'
        '<div class="panel">%s</div>' % R.relay(SQ), h1=66)
    top6 = [r for r in R.dyoy if r["chg"] >= 30][:6] + [R.kol, R.pat]
    c["02-dengue-west-south"] = card(
        '<span class="tag">Dengue, 2026 vs 2025</span><h1>Dengue moved west and south this year.</h1>'
        '<div class="sub">Dengue lab positivity index, mid-Sep to late Oct. Hollow = 2025, filled = 2026.</div>'
        '<div class="panel">%s</div>' % R.dumbbell(top6, "Dengue lab index by city"), h1=72)
    c["03-dry-monsoon"] = card(
        '<span class="tag">Monsoon 2026 season report</span><h1>One of the driest monsoons since 2001.</h1>'
        '<div class="stats"><div class="st"><b>%d%%</b><span>of normal rainfall, June to September (IMD)</span></div>'
        '<div class="st"><b>%d%%</b><span>June rainfall vs normal (IMD)</span></div>'
        '<div class="st"><b>%+d%%</b><span>Fever Watch weather index vs 2025</span></div></div>'
        '<div class="sub" style="margin-top:34px">And yet, mid-September to late October, the dengue lab index ran <b style="color:#EFD06C">%+d%%</b> above 2025.</div>'
        % (IMD["lpa"], IMD["june"], round(Y["weather"]["chg_pct"]), round(LB["dengue"]["sep_oct"]["chg_pct"])), h1=80)
    c["04-chikungunya-quiet"] = card(
        '<span class="tag">Chikungunya, 2026 vs 2025</span><div class="big" style="margin-top:40px">%d%%</div>'
        '<h1 style="margin-top:10px">fewer chikungunya searches than 2025.</h1>'
        '<div class="sub">Its lab positivity index was %d%% lower too. Delhi: %d to %d. But it stirred again in October in Mumbai, Bengaluru and Pune.</div>'
        % (-round(SD["chikungunya"]["chg_pct"]), -round(LB["chikungunya"]["sep_oct"]["chg_pct"]), R.chk_d["ly"], R.chk_d["ty"]), h1=64)
    c["05-typhoid-after-rain"] = card(
        '<span class="tag">Typhoid, 2026</span><h1>The rain left. Typhoid did not.</h1>'
        '<div class="stats"><div class="st"><b>%d to %d</b><span>typhoid-relevant weather index, Aug to Oct</span></div>'
        '<div class="st"><b style="color:#EFD06C">%d to %d</b><span>typhoid lab positivity index, Aug to Oct, %d cities</span></div></div>'
        '<div class="sub" style="margin-top:30px">Contaminated water and food outlast the rain. Safe water is a year-round habit.</div>'
        % (R.TYP["waterborne_aug"], R.TYP["waterborne_oct"], R.TYP["labs_aug"], R.TYP["labs_oct"], R.TYP["n_cities"]), h1=76)
    c["06-monsoon-wave"] = card(
        '<span class="tag">The monsoon wave</span><h1 style="font-size:58px">When mosquito-friendly weather set in, city by city.</h1>'
        '<div class="panel" style="padding:6px 200px;margin-top:24px">%s</div>' % R.wave_map(R.WV["cities"], w=560, h=600), h1=58)
    # story (9:16) version of the hero finding
    c["story-dengue-after-rain"] = card(
        '<span class="tag">Monsoon 2026</span><h1>The end of the rain is not the end of dengue.</h1>'
        '<div class="sub">Mosquito-friendly weather peaked in the week of %s. Dengue searches peaked in the week of %s. '
        'The dengue lab index was still rising at the end of October, %.1fx its August level.</div>'
        '<div class="panel">%s</div>' % (R.wlabel(SQ["weather_peak_wk"]), R.wlabel(SQ["search_peak_wk"]), SQ["aug_to_oct_x"], R.relay(SQ)),
        h=1920, pad=80, h1=92)
    og = card('<h1 style="font-size:60px;margin-top:0">Monsoon 2026: The Fever Watch Season Report</h1>'
              '<div class="sub" style="font-size:28px">Dengue came after the rain, and moved west and south.</div>'
              '<div class="stats" style="margin-top:26px"><div class="st" style="padding:14px 18px"><b style="font-size:40px">%d</b><span style="font-size:18px">cities</span></div>'
              '<div class="st" style="padding:14px 18px"><b style="font-size:40px">%d</b><span style="font-size:18px">days of daily readings</span></div>'
              '<div class="st" style="padding:14px 18px"><b style="font-size:40px">3</b><span style="font-size:18px">signals: weather, searches, labs</span></div></div>'
              % (S["cities"], S["days"]), w=1200, h=630, pad=56)
    return c, og


# ------------------------------------------------------------------ card-only charts (big type, one idea each)
X = F["extras"]
MON = {"6": "Jun", "7": "Jul", "8": "Aug", "9": "Sep", "10": "Oct"}
RISK_HIGH, SOFT = "#E4572E", "#B7C9C7"


def month_bars(vals, hl="10", w=640, h=330, cap=100):
    L, B, T = 20, 40, 34
    ks = [k for k in MON if k in vals]
    bw = (w - 2 * L) / len(ks)
    o = ['<svg viewBox="0 0 %d %d" class="chart">' % (w, h)]
    for i, k in enumerate(ks):
        v = vals[k]
        bh = (h - B - T) * v / cap
        x = L + i * bw + bw * 0.18
        c = R.GREEN_D if k == hl else SOFT
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="8" fill="%s"/>' % (x, h - B - bh, bw * 0.64, bh, c))
        o.append('<text x="%.1f" y="%.1f" text-anchor="middle" style="font-size:30px;font-weight:800;fill:#30363C">%d</text>'
                 % (x + bw * 0.32, h - B - bh - 10, int(v + 0.5)))
        o.append('<text x="%.1f" y="%d" text-anchor="middle" style="font-size:22px;font-weight:600;fill:#6E787E">%s</text>'
                 % (x + bw * 0.32, h - 8, MON[k]))
    o.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="#D7DFE5" stroke-width="2"/></svg>' % (L, w - L, h - B, h - B))
    return "".join(o)


def strip(key, w=880, h=170):
    d = X["high_strips"][key]
    n = len(d["dates"])
    cw = (w - 20) / n
    o = ['<svg viewBox="0 0 %d %d" class="chart">' % (w, h)]
    for i, (dt, hv) in enumerate(zip(d["dates"], d["high"])):
        o.append('<rect x="%.1f" y="20" width="%.1f" height="90" rx="2" fill="%s"/>' % (10 + i * cw, max(1.5, cw - 1.5), RISK_HIGH if hv else "#DCE4E9"))
        if dt.endswith("-01") or i == 0:
            o.append('<text x="%.1f" y="140" style="font-size:20px;font-weight:600;fill:#6E787E">%s</text>'
                     % (10 + i * cw, R.fmt_d(dt).split(" ")[1] if dt.endswith("-01") else R.fmt_d(dt)))
    o.append('<rect x="10" y="150" width="16" height="16" rx="3" fill="%s"/><text x="32" y="164" style="font-size:18px;fill:#4F585E">HIGH day</text>'
             '<rect x="130" y="150" width="16" height="16" rx="3" fill="#DCE4E9"/><text x="152" y="164" style="font-size:18px;fill:#4F585E">below HIGH</text></svg>' % RISK_HIGH)
    return "".join(o)


def pair_rows(rows, w=880):
    """rows: (name, search, lab). Two labelled bars per city; identity carried by the text label, not colour alone."""
    rh, L = 92, 190
    h = rh * len(rows) + 10
    pw = w - L - 200
    o = ['<svg viewBox="0 0 %d %d" class="chart">' % (w, h)]
    for k, (nm, sv_, lv) in enumerate(rows):
        y = 10 + k * rh
        o.append('<text x="%d" y="%d" text-anchor="end" style="font-size:28px;font-weight:700;fill:#30363C">%s</text>' % (L - 16, y + 46, R.e(nm)))
        for j, (lab, v, c) in enumerate([("Searches", sv_, "#5B4CB8"), ("Lab index", lv, R.BLUE)]):
            yy = y + 8 + j * 38
            bw = max(4, pw * v / 100)
            o.append('<rect x="%d" y="%d" width="%.1f" height="28" rx="6" fill="%s"%s/>'
                     % (L, yy, bw, c, ' fill-opacity=".35" stroke="%s" stroke-width="2"' % c if j == 0 else ""))
            o.append('<text x="%.1f" y="%d" style="font-size:22px;font-weight:600;fill:#30363C">%s %d</text>' % (L + bw + 10, yy + 22, lab, v))
    o.append("</svg>")
    return "".join(o)


def big_list(rows, w=880):
    """rows: (label, value_text). A simple ranked list for trivia cards."""
    o = ['<svg viewBox="0 0 %d %d" class="chart">' % (w, 64 * len(rows) + 6)]
    for k, (lab, val) in enumerate(rows):
        y = 48 + 64 * k
        o.append('<text x="10" y="%d" style="font-size:30px;font-weight:%d;fill:#30363C">%d. %s</text>' % (y, 800 if k == 0 else 600, k + 1, R.e(lab)))
        o.append('<text x="%d" y="%d" text-anchor="end" style="font-size:30px;font-weight:800;fill:#0A534F">%s</text>' % (w - 10, y, R.e(val)))
        if k < len(rows) - 1:
            o.append('<line x1="10" x2="%d" y1="%d" y2="%d" stroke="#EDF2F9" stroke-width="2"/>' % (w - 10, y + 18, y + 18))
    o.append("</svg>")
    return "".join(o)


def more_cards():
    c = {}
    sl = X["season_length"]
    east = [R.pat, R.kol]
    west = [R.ahm, R.bho, R.mum, R.blr]
    col = lambda title, rows, accent: (
        '<div class="st" style="padding:26px"><span style="font-size:24px;font-weight:800;color:%s;margin:0 0 14px">%s</span>%s</div>'
        % (accent, title, "".join('<div style="display:flex;justify-content:space-between;font-size:42px;font-weight:700;margin:14px 0">'
                                  '<span>%s</span><span>%d to %d</span></div>' % (r["name"], r["ly"], r["ty"]) for r in rows)))
    c["07-dengue-map-flipped"] = card(
        '<span class="tag">Dengue, 2026 vs 2025</span><h1>India\'s dengue map flipped this year.</h1>'
        '<div class="sub">Dengue lab positivity index, mid-September to late October.</div>'
        '<div class="stats">%s%s</div>'
        '<div class="sub" style="font-size:24px;margin-top:24px">IMD: East and Northeast India had their driest monsoon on record (%d%% of normal).</div>'
        % (col("COOLED: THE EAST", east, "#CDEBE8"), col("SURGED: WEST, CENTRAL, SOUTH", west, "#EFD06C"), IMD["east"]), h1=74)
    c["08-dengue-october"] = card(
        '<span class="tag">Dengue, 2026</span><h1>Dengue\'s favourite month isn\'t July. It\'s October.</h1>'
        '<div class="panel">%s<div style="font-size:20px;color:#6E787E;margin-top:8px">Average dengue lab positivity index by month, %d cities with steady lab data.</div></div>'
        % (month_bars(X["dengue_national_month"]), SQ["n_cities"]), h1=72)
    c["09-shorter-season"] = card(
        '<span class="tag">Monsoon 2026 vs 2025</span><h1>A shorter fever-weather season. More dengue anyway.</h1>'
        '<div class="stats"><div class="st"><b>%d wks</b><span>of high fever-friendly weather in 2025</span></div>'
        '<div class="st"><b>%d wks</b><span>in 2026: arrived about 3 weeks later, left about 2 earlier</span></div>'
        '<div class="st"><b style="color:#EFD06C">%+d%%</b><span>dengue lab index, mid-Sep to late Oct, vs 2025</span></div></div>'
        % (sl["weeks_national_75"]["ly"], sl["weeks_national_75"]["ty"], round(LB["dengue"]["sep_oct"]["chg_pct"])), h1=72)
    top5 = R.top[:5]
    c["10-goa-capital"] = card(
        '<span class="tag">Monsoon 2026</span><h1>India\'s monsoon fever capital this year? Goa.</h1>'
        '<div class="sub">Highest average Fever Watch score of all %d cities, and the most days at HIGH.</div>'
        '<div class="panel">%s</div>' % (S["cities"], big_list([("%s" % r["name"], "%.0f avg, %d HIGH days" % (r["mean"], r["high"])) for r in top5])), h1=76)
    mm = next(s for s in X["high_streaks"] if s["city"] == "mumbai" and s["disease"] == "malaria")
    c["11-mumbai-malaria"] = card(
        '<span class="tag">Mumbai, malaria</span><h1>Mumbai spent 3 out of 4 days this monsoon at HIGH malaria risk.</h1>'
        '<div class="sub">%d%% of days from 17 June to 31 October, including %d days straight from %s to %s.</div>'
        '<div class="panel">%s</div>' % (round(mm["share_high"]), mm["days"], R.fmt_d(mm["start"]), R.fmt_d(mm["end"]), strip("mumbai:malaria")), h1=70)
    rt = next(s for s in X["high_streaks"] if s["city"] == "ranchi" and s["disease"] == "typhoid")
    c["12-ranchi-typhoid"] = card(
        '<span class="tag">Ranchi, typhoid</span><div class="big" style="margin-top:10px">%d days</div>'
        '<h1 style="margin-top:12px">straight at HIGH typhoid risk in Ranchi.</h1>'
        '<div class="sub">%s to %s, the longest HIGH run of any city and fever this season.</div>'
        '<div class="panel">%s</div>' % (rt["days"], R.fmt_d(rt["start"]), R.fmt_d(rt["end"]), strip("ranchi:typhoid")), h1=66)
    bm = X["dengue_monthly_all"]["bhopal"]
    c["13-bhopal-dengue"] = card(
        '<span class="tag">Bhopal, dengue</span><h1>Bhopal\'s dengue index: %d in July. %d in October.</h1>'
        '<div class="panel">%s<div style="font-size:20px;color:#6E787E;margin-top:8px">Dengue lab positivity index (0 to 100), monthly average, 2026.</div></div>'
        % (bm["7"], bm["10"], month_bars(bm)), h1=72)
    bg = X["dengue_monthly_all"]["bengaluru"]
    c["14-bengaluru-dengue"] = card(
        '<span class="tag">Bengaluru, dengue</span><h1>Bengaluru\'s dengue index nearly doubled in one month.</h1>'
        '<div class="panel">%s<div style="font-size:20px;color:#6E787E;margin-top:8px">Dengue lab positivity index (0 to 100), monthly average, 2026. 100 = top of the scale.</div></div>'
        % month_bars(bg), h1=70)
    do = X["dengue_oct"]
    c["15-october-90-club"] = card(
        '<span class="tag">Dengue, October 2026</span><h1>The 90+ club: %d of %d cities hit 90 or more on our dengue lab index.</h1>'
        '<div class="sub">None of them in the East.</div><div class="panel">%s</div>'
        % (do["n90"], do["n"], big_list([(r["name"], "%d / 100" % r["v"]) for r in do["cities90"]])), h1=64)
    svm = {r["city"]: r for r in R.sv["malaria"]["rows"]}
    rows = [(svm[k]["name"], svm[k]["search"], svm[k]["lab"]) for k in ("ranchi", "patna", "kolkata", "mumbai") if k in svm]
    c["16-worry-vs-labs"] = card(
        '<span class="tag">Malaria, mid-Sep to Oct</span><h1>Where India searched for malaria wasn\'t where labs found it.</h1>'
        '<div class="panel">%s<div style="font-size:20px;color:#6E787E;margin-top:4px">Search interest and lab positivity index, both 0 to 100.</div></div>'
        % pair_rows(rows), h1=64)
    sp = R.SPK
    dsr = SD["dengue"]["ty"]
    c["17-headlines-faster"] = card(
        '<span class="tag">Searches vs labs</span><h1>Headlines travel faster than mosquitoes.</h1>'
        '<div class="sub">One news week in late July sent dengue searches from %d to %d. The next week they were back to %d. The dengue lab index barely moved that month.</div>'
        '<div class="panel">%s</div>' % (round(dsr[sp - 1]), round(dsr[sp]), round(dsr[sp + 1]),
                                         R.line_chart([{"name": "2026", "vals": dsr, "color": "#5B4CB8"}], "Dengue searches 2026", h=250)), h1=72)
    tf = X["top_fever_lab_days"]
    c["18-typhoid-persistent"] = card(
        '<span class="tag">Monsoon 2026</span><h1>India\'s most persistent monsoon fever wasn\'t dengue. It was typhoid.</h1>'
        '<div class="stats"><div class="st"><b style="color:#EFD06C">%d%%</b><span>of lab-backed city-days had typhoid as the top-scoring fever</span></div>'
        '<div class="st"><b>%d%%</b><span>dengue, rising to %d%% in October</span></div></div>'
        '<div class="sub" style="margin-top:26px">Typhoid spreads through unsafe water and food, and it does not stop when the rain does.</div>'
        % (round(tf["overall_pct"]["typhoid"]), round(tf["overall_pct"]["dengue"]), round(tf["by_month_pct"]["10"]["dengue"])), h1=66)
    ex = X["extremes"]
    r14 = ex["rain14_top"]
    c["19-trivia-rain"] = card(
        '<span class="tag">Monsoon 2026 trivia</span><div class="big" style="margin-top:10px">%s mm</div>'
        '<h1 style="margin-top:12px">of rain in just 14 days, in %s.</h1>'
        '<div class="sub">About %dx the national average at the monsoon\'s 14-day peak (%d mm). Gridded estimates.</div>'
        '<div class="panel">%s</div>' % (R.n(r14[0]["mm"]), r14[0]["name"], round(r14[0]["mm"] / F["weather_facts"]["national_rain14_peak"]["mm"]),
                                         round(F["weather_facts"]["national_rain14_peak"]["mm"]), big_list([(r["name"], "%s mm" % R.n(r["mm"])) for r in r14[:4]])), h1=60)
    ht, hb = ex["humid_avg_top"][0], ex["humid_avg_bottom"][0]
    c["20-trivia-humid"] = card(
        '<span class="tag">Monsoon 2026 trivia</span><h1>Same monsoon. Two different countries.</h1>'
        '<div class="stats"><div class="st"><b>%.1f%%</b><span>average humidity in %s, the most humid city</span></div>'
        '<div class="st"><b>%.1f%%</b><span>in %s, the driest</span></div></div>'
        '<div class="sub" style="margin-top:26px">Most humid day: %s, %.1f%% on %s. Hottest day: %s, a %.1f&deg;C daily average air temperature on %s.</div>'
        % (ht["pct"], ht["name"], hb["pct"], hb["name"], ex["most_humid_day"]["name"], ex["most_humid_day"]["pct"],
           R.fmt_d(ex["most_humid_day"]["date"]), ex["hottest"]["name"], ex["hottest"]["c"], R.fmt_d(ex["hottest"]["date"])), h1=76)
    opt = lambda t, on=False: ('<div style="font-size:42px;font-weight:800;padding:24px 30px;border-radius:22px;margin-top:18px;%s">%s</div>'
                               % ("background:#EFD06C;color:#30363C" if on else "background:rgba(255,255,255,.12);border:2px solid rgba(255,255,255,.3)", t))
    q = '<span class="tag">Quiz</span><h1>In which month did dengue risk peak in 2026?</h1>'
    c["21a-quiz-question"] = card(q + opt("A. July") + opt("B. August") + opt("C. October") +
                                  '<div class="sub" style="margin-top:24px">Swipe for the answer.</div>', h1=72)
    c["21b-quiz-answer"] = card(q + opt("A. July") + opt("B. August") + opt("C. October: still rising at month end", True) +
                                '<div class="sub" style="margin-top:24px">Mosquito-friendly weather peaked in early August. The dengue lab index kept climbing through October.</div>', h1=72)
    c["22-signals-agree"] = card(
        '<span class="tag">How Fever Watch works</span><h1>Weather, searches and labs agreed on only %d%% of days.</h1>'
        '<div class="stats"><div class="st"><b>%d%%</b><span>of lab-backed city-days where all three signals lined up</span></div>'
        '<div class="st"><b>%.1f%%</b><span>of %s city-fever-days reached HIGH</span></div></div>'
        '<div class="sub" style="margin-top:26px">That is why we blend all three, show the breakdown, and stay quiet unless the labs back it up.</div>'
        % (round(S["all_three_agree_pct"]), round(S["all_three_agree_pct"]), S["high_share_pct"], R.n(S["cell_days"])), h1=70)
    # 9:16 story versions of the two strongest new hooks
    c["story-dengue-map-flipped"] = card(c["07-dengue-map-flipped"].split('<div class="content">')[1].rsplit('</div><div class="foot">')[0]
                                         , h=1920, pad=70, h1=74, zoom=1.45)
    c["story-dengue-october"] = card(c["08-dengue-october"].split('<div class="content">')[1].rsplit('</div><div class="foot">')[0]
                                     , h=1920, pad=70, h1=72, zoom=1.45)
    return c


def render(pages):
    with tempfile.TemporaryDirectory() as td:
        jobs = []
        for name, (html, w, h, out) in pages.items():
            fp = os.path.join(td, name + ".html")
            open(fp, "w", encoding="utf-8").write(html)
            jobs.append((fp, w, h, out))
        js = os.path.join(td, "r.js")
        open(js, "w").write(
            "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const J=%s;"
            "for(const [f,w,h,o] of J){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:1});"
            "await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(150);"
            "await p.screenshot({path:o});await p.close();}await b.close();})();" % repr(jobs).replace("(", "[").replace(")", "]"))
        subprocess.run(["node", js], check=True, cwd=td)


def main():
    os.makedirs(SOC, exist_ok=True)
    c, og = cards()
    c.update(more_cards())
    pages = {k: (v, 1080, 1920 if k.startswith("story") else 1080, os.path.join(SOC, k + ".png")) for k, v in c.items()}
    pages["og"] = (og, 1200, 630, os.path.join(OUT, "og.png"))
    for k, (html, *_x) in pages.items():
        for bad in ("\u2014", "\u2013", "\u00b7"):
            assert bad not in html, (k, bad)
    render(pages)
    print("wrote %d images" % len(pages))


if __name__ == "__main__":
    main()
