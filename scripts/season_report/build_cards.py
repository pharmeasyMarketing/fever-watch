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


def card(body, w=1080, h=1080, pad=64, h1=78):
    css = BASE_CSS % {"f": FONT, "w": w, "h": h, "pad": pad, "h1": h1}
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
    pages = {k: (v, 1080, 1920 if k.startswith("story") else 1080, os.path.join(SOC, k + ".png")) for k, v in c.items()}
    pages["og"] = (og, 1200, 630, os.path.join(OUT, "og.png"))
    for k, (html, *_x) in pages.items():
        for bad in ("\u2014", "\u2013", "\u00b7"):
            assert bad not in html, (k, bad)
    render(pages)
    print("wrote %d images" % len(pages))


if __name__ == "__main__":
    main()
