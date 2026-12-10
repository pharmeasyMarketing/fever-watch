"""Monsoon 2026 season report: analysis (June to October, 2026 vs 2025).

Builds reports/monsoon-2026/findings.json - every number the web report, the press release and the social
kit quote. COUNTS-FREE by construction: it reads only what is already public (the daily committed
data/grid.json snapshots in git history + the committed data/archive/trend_series.json), so lab data appears
only as the 0-100 city-level positivity INDEX, never tests / positives / raw percentages.

Inputs
  - git history of data/grid.json (one snapshot per IST day, 1 Jun - 31 Oct 2026). Needs a FULL clone:
    `git fetch --unshallow` first if the checkout is shallow. Cached to data/backfill/ (gitignored).
  - data/archive/trend_series.json (weekly 2025 + 2026 lines, one Google normalisation for search).
  - config/cities.json, config/consolidation.json, src/consolidate.py (the CURRENT engine).

Method notes (also printed into findings.json["method"])
  - Every daily cell is RE-SCORED with the current engine (src/consolidate.py) from its stored signals, so a
    mid-season engine change (e.g. the 2026-07-15 soft knee) does not create a fake step in the season.
  - Lab signal = 28-day rolling positivity scaled to a per-disease reference (25/4/15/45 %), capped at 100.
    A rolling window smooths and delays the lab line by ~2 weeks; peaks are read with that in mind.
  - 2026 weekly lab lines come from the daily snapshots (labs went live 17 Jun 2026). The archive's early 2026
    lab weeks are carry-forward padding, so they are NOT used for YoY.
  - Year-on-year lab comparisons use ONLY cities with real lab data in BOTH years (same-city sets).
  - Week w = the 7 days starting 1 Jun + 7w (w = 0..20 covers 1 Jun - 25 Oct). The archive's final week is
    pinned to the live grid (December) and is excluded.

Run:  python scripts/season_report/analyze.py
"""
import datetime
import gzip
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from consolidate import consolidate  # noqa: E402

DISEASES = ["dengue", "malaria", "chikungunya", "typhoid"]
SEASON = ("2026-06-01", "2026-10-31")
LABS_LIVE = "2026-06-17"
NW = 21  # weeks 0..20 (1 Jun - 25 Oct); archive week 21 is pinned to the live grid, so excluded
CACHE = os.path.join(ROOT, "data", "backfill", "season_daily_2026.json.gz")
OUT_DIR = os.path.join(ROOT, "reports", "monsoon-2026")
WK = [datetime.date(2026, 6, 1) + datetime.timedelta(days=7 * i) for i in range(22)]


def r1(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)


def ri(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else int(np.floor(float(x) + 0.5))


# ---------------------------------------------------------------- extraction
def extract():
    if os.path.exists(CACHE):
        return json.load(gzip.open(CACHE, "rt"))
    if subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT,
                      capture_output=True, text=True).stdout.strip() == "true":
        sys.exit("Shallow clone: run `git fetch --unshallow origin` first.")
    log = subprocess.run(["git", "log", "--format=%H", "--", "data/grid.json"], cwd=ROOT,
                         capture_output=True, text=True).stdout.split()
    out = {}
    for h in reversed(log):  # oldest first, so the last commit of an IST day wins
        raw = subprocess.run(["git", "show", h + ":data/grid.json"], cwd=ROOT, capture_output=True, text=True).stdout
        try:
            g = json.loads(raw)
        except ValueError:
            continue
        ga = g.get("generated_at") or ""
        ist = (datetime.datetime.fromisoformat(ga.replace("Z", "+00:00"))
               + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
        if not (SEASON[0] <= ist <= SEASON[1]):
            continue
        out[ist] = {
            "pos_provider": g.get("positivity_provider"), "trends_provider": g.get("trends_provider"),
            "cities": {c["id"]: {"name": c.get("name"), "state": c.get("state"), "lat": c.get("lat"),
                                 "lon": c.get("lon"), "w": c.get("weather")} for c in g["cities"]},
            "cells": [{k: x.get(k) for k in ("city", "disease", "signals")} for x in g["grid"]],
        }
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(out, gzip.open(CACHE, "wt"))
    return out


def frames(D):
    cfg = json.load(open(os.path.join(ROOT, "config", "consolidation.json")))
    cc = json.load(open(os.path.join(ROOT, "config", "cities.json")))
    ids = {c["id"] for c in (cc["cities"] if isinstance(cc, dict) else cc)}
    rows, crow = [], []
    for d, rec in sorted(D.items()):
        if rec["trends_provider"] == "mock":
            continue
        live = rec["pos_provider"] == "gsheet_api" and d >= LABS_LIVE
        for cid, c in rec["cities"].items():
            if cid in ids:
                w = c["w"] or {}
                crow.append(dict(date=d, city=cid, name=c["name"], state=c["state"], lat=c["lat"], lon=c["lon"],
                                 temp=w.get("temp_mean_c"), hum=w.get("humidity_pct"), rain14=w.get("rain_14d_mm")))
        for x in rec["cells"]:
            if x["city"] not in ids or x["disease"] not in DISEASES:
                continue
            s = x["signals"] or {}
            pos = s.get("positivity") if live else None
            r = consolidate({"weather": s.get("weather"), "trends": s.get("trends"), "positivity": pos,
                             "news_spike": s.get("news_spike")}, cfg)
            rows.append(dict(date=d, city=x["city"], disease=x["disease"], weather=s.get("weather"),
                             trends=s.get("trends"), positivity=pos, news=bool(s.get("news_spike")),
                             score=r["score"], mode=r["mode"]))
    cells, cities = pd.DataFrame(rows), pd.DataFrame(crow)
    cells["date"] = pd.to_datetime(cells.date)
    cities["date"] = pd.to_datetime(cities.date)
    return cells, cities, cfg


def week_of(dates):
    return ((dates - pd.Timestamp("2026-06-01")).dt.days // 7).astype(int)


# ---------------------------------------------------------------- analysis
def main():
    D = extract()
    cells, cities, cfg = frames(D)
    A = json.load(open(os.path.join(ROOT, "data", "archive", "trend_series.json")))
    AC, AS = A["cities"], A["states"]
    names = cities.drop_duplicates("city").set_index("city")[["name", "state", "lat", "lon"]]
    cells["wk"] = week_of(cells.date)
    F = {"generated": datetime.date.today().isoformat(),
         "weeks": [d.isoformat() for d in WK[:NW]]}

    # ---- scope
    L = cells[cells.date >= LABS_LIVE]
    F["scope"] = {
        "cities": int(cells.city.nunique()), "states": int(names.state.nunique()), "diseases": len(DISEASES),
        "days": int(cells.date.nunique()), "first_day": cells.date.min().date().isoformat(),
        "last_day": cells.date.max().date().isoformat(), "daily_scores": int(len(cells)),
        "lab_cities_by_disease": {d: int(L[(L.disease == d) & L.positivity.notna()].city.nunique()) for d in DISEASES},
        "lab_cities_any": int(L[L.positivity.notna()].city.nunique()),
        "confirmed_share_pct": r1(100 * (L["mode"] == "confirmed").mean()),
        "high_cell_days": int((L.score >= 70).sum()), "cell_days": int(len(L)),
        "high_share_pct": r1(100 * (L.score >= 70).mean()),
    }
    conf = L[L["mode"] == "confirmed"]
    spread = conf[["weather", "trends", "positivity"]].max(axis=1) - conf[["weather", "trends", "positivity"]].min(axis=1)
    F["scope"]["all_three_agree_pct"] = r1(100 * (spread < cfg["with_positivity"]["agreement_spread_max"]).mean())

    # ---- national weekly YoY: weather (overall + family), search (overall + per disease), overall score
    def arr(get):
        ly, ty = [], []
        for cid, c in AC.items():
            v = get(c)
            if v and len(v.get("ly") or []) >= NW and len(v.get("ty") or []) >= NW:
                ly.append(v["ly"][:NW]); ty.append(v["ty"][:NW])
        return np.array(ly, float), np.array(ty, float)

    yoy = {}
    for key, get in [("weather", lambda c: c.get("weather")),
                     ("mosquito_weather", lambda c: c.get("byFamily", {}).get("mosquito")),
                     ("waterborne_weather", lambda c: c.get("byFamily", {}).get("waterborne")),
                     ("search", lambda c: c.get("search")), ("overall", lambda c: c.get("overall"))]:
        ly, ty = arr(get)
        yoy[key] = {"ly": [r1(x) for x in ly.mean(0)], "ty": [r1(x) for x in ty.mean(0)],
                    "ly_mean": r1(ly.mean()), "ty_mean": r1(ty.mean()),
                    "chg_pct": r1(100 * (ty.mean() / ly.mean() - 1)),
                    "ly_peak_wk": int(ly.mean(0).argmax()), "ty_peak_wk": int(ty.mean(0).argmax())}
        # June-only and Sep-Oct-only means (weeks 0-4 and 13-20)
        yoy[key]["june"] = {"ly": r1(ly[:, :5].mean()), "ty": r1(ty[:, :5].mean())}
        yoy[key]["sep_oct"] = {"ly": r1(ly[:, 13:].mean()), "ty": r1(ty[:, 13:].mean())}
    # search per disease (state blocks, weighted by how many of our cities sit in each state)
    stc = names.state.value_counts()
    sw = {}
    for d in DISEASES:
        sts = [s for s in stc.index if s in AS and len(AS[s][d]["ty"]) >= NW]
        w = np.array([stc[s] for s in sts], float)
        ly = (np.array([AS[s][d]["ly"][:NW] for s in sts]) * w[:, None]).sum(0) / w.sum()
        ty = (np.array([AS[s][d]["ty"][:NW] for s in sts]) * w[:, None]).sum(0) / w.sum()
        sm = pd.Series(ty).rolling(3, center=True, min_periods=1).mean()  # 3-wk smoothing for the peak read
        sw[d] = {"ly": [r1(x) for x in ly], "ty": [r1(x) for x in ty], "ly_mean": r1(ly.mean()),
                 "ty_mean": r1(ty.mean()), "chg_pct": r1(100 * (ty.mean() / ly.mean() - 1)),
                 "sep_oct_chg_pct": r1(100 * (ty[13:].mean() / ly[13:].mean() - 1)),
                 "ty_peak_wk_smoothed": int(sm.values.argmax()),
                 "ly_peak_wk_smoothed": int(pd.Series(ly).rolling(3, center=True, min_periods=1).mean().values.argmax())}
        # state search YoY Sep-Oct for the report's state table
        sw[d]["states_sep_oct"] = sorted(
            [{"state": s, "ly": r1(np.mean(AS[s][d]["ly"][13:NW])), "ty": r1(np.mean(AS[s][d]["ty"][13:NW]))}
             for s in sts], key=lambda x: -(x["ty"] - x["ly"]))
    yoy["search_by_disease"] = sw
    F["yoy"] = yoy

    # ---- lab index: 2026 weekly from daily snapshots; 2025 from archive; same-city sets
    def real(v):
        return bool(v) and len(set(v)) >= 2

    labs = {}
    for d in DISEASES:
        both = []
        for cid, c in AC.items():
            v = c.get("byDisease", {}).get(d, {}).get("labs") or {}
            if real(v.get("ly")) and real((v.get("ty") or [])[:NW]):
                both.append(cid)
        dl = L[(L.disease == d) & L.positivity.notna() & L.city.isin(both)]
        tyw = dl.groupby("wk").positivity.mean().reindex(range(NW))
        lyw = np.array([AC[c]["byDisease"][d]["labs"]["ly"][:NW] for c in both], float).mean(0) if both else None
        # city table: Sep 14 - 25 Oct (weeks 15-20) mean, both years (archive weeks 15-20 are daily-appended, real)
        rows = []
        for cid in both:
            v = AC[cid]["byDisease"][d]["labs"]
            ly15, ty15 = np.mean(v["ly"][15:NW]), np.mean(v["ty"][15:NW])
            rows.append({"city": cid, "name": names.name.get(cid, cid), "state": names.state.get(cid, ""),
                         "ly": ri(ly15), "ty": ri(ty15), "chg": ri(ty15) - ri(ly15)})
        rows.sort(key=lambda r: -r["chg"])
        # monthly 2026 per city (all cities with >= 80% lab coverage since 17 Jun)
        cov = L[L.disease == d].groupby("city").positivity.apply(lambda s: s.notna().mean())
        stable = cov[cov >= 0.8].index.tolist()
        ds = L[(L.disease == d) & L.city.isin(stable)]
        monthly = ds.groupby(["city", ds.date.dt.month]).positivity.mean().unstack()
        stable_w = ds.groupby("wk").positivity.mean().reindex(range(NW + 1))
        labs[d] = {
            "n_both_years": len(both),
            "ly": [r1(x) for x in lyw] if lyw is not None else None,
            "ty": [r1(x) for x in tyw.values],
            "sep_oct": {"ly": r1(np.mean([r["ly"] for r in rows])) if rows else None,
                        "ty": r1(np.mean([r["ty"] for r in rows])) if rows else None},
            "cities_yoy": rows,
            "stable_cities": stable,
            "stable_weekly_2026": [r1(x) for x in stable_w.values],
            "monthly_2026": {cid: {str(m): ri(monthly.loc[cid, m]) for m in monthly.columns
                                   if not np.isnan(monthly.loc[cid, m])} for cid in monthly.index},
        }
        if rows:
            labs[d]["sep_oct"]["chg_pct"] = r1(100 * (labs[d]["sep_oct"]["ty"] / labs[d]["sep_oct"]["ly"] - 1))
    F["labs"] = labs

    # ---- dengue sequence 2026: conditions -> searches -> lab index (3-week smoothed peaks)
    mw = pd.Series(yoy["mosquito_weather"]["ty"]).rolling(3, center=True, min_periods=1).mean()
    dl = pd.Series(labs["dengue"]["stable_weekly_2026"][:NW]).rolling(3, center=True, min_periods=1).mean()
    F["dengue_sequence"] = {
        "weather_peak_wk": int(mw.values.argmax()),
        "search_peak_wk": sw["dengue"]["ty_peak_wk_smoothed"],
        "labs_peak_wk": int(np.nanargmax(dl.values)),
        "labs_aug": r1(np.nanmean(labs["dengue"]["stable_weekly_2026"][9:13])),     # 3 - 30 Aug
        "labs_late_oct": r1(np.nanmean(labs["dengue"]["stable_weekly_2026"][19:22])),  # 12 Oct - 1 Nov
        "labs_mid_jun": r1(labs["dengue"]["stable_weekly_2026"][2]),
        "n_cities": len(labs["dengue"]["stable_cities"]),
    }
    s = F["dengue_sequence"]
    s["aug_to_oct_x"] = r1(s["labs_late_oct"] / s["labs_aug"])

    # ---- news-driven search spikes (the engine's news_spike flag)
    ns = cells[cells.news].groupby(["date", "disease"]).size().reset_index()
    F["news_spikes"] = [{"date": r.date.date().isoformat(), "disease": r.disease} for r in ns.itertuples()]

    # ---- monsoon wave: first day mosquito-weather index >= 80 for 7 straight days, per city
    W = cells[cells.disease == "dengue"][["date", "city", "weather"]].sort_values("date")
    wave = []
    for cid, g in W.groupby("city"):
        x = (g.weather >= 80).astype(int).rolling(7).sum().values
        idx = np.where(x >= 7)[0]
        wave.append({"city": cid, "name": names.name[cid], "state": names.state[cid], "lat": names.lat[cid],
                     "lon": names.lon[cid],
                     "onset": g.date.iloc[idx[0] - 6].date().isoformat() if len(idx) else None,
                     "days80": int((g.weather >= 80).sum()), "days90": int((g.weather >= 90).sum()),
                     "days": int(len(g))})
    wv = pd.DataFrame(wave)
    wv["on"] = pd.to_datetime(wv.onset)
    ok = wv.dropna(subset=["on"])
    bands = [(0, 15, "South of 15N"), (15, 20, "15N to 20N"), (20, 25, "20N to 25N"), (25, 40, "North of 25N")]
    F["wave"] = {
        "corr_lat_onset": r1(np.corrcoef(ok.lat, ok.on.dt.dayofyear)[0, 1] * 100) / 100,
        "bands": [{"label": lab, "n": int(((wv.lat >= a) & (wv.lat < b)).sum()),
                   "median_onset": ok[(ok.lat >= a) & (ok.lat < b)].on.median().date().isoformat(),
                   "mean_days80": r1(wv[(wv.lat >= a) & (wv.lat < b)].days80.mean())} for a, b, lab in bands],
        "never": wv[wv.on.isna()].name.tolist(),
        "cities": [{k: v for k, v in w.items()} for w in wave],
        "most_days80": wv.sort_values("days80", ascending=False).head(10)[["name", "state", "days80"]].to_dict("records"),
        "fewest_days80": wv.sort_values("days80").head(8)[["name", "state", "days80"]].to_dict("records"),
    }

    # ---- city leaderboard (headline blend, 80/20 max-dominant, from 17 Jun)
    tw, rw = cfg["city_blend"]["top_weight"], cfg["city_blend"]["rest_weight"]
    piv = L.pivot_table(index=["date", "city"], columns="disease", values="score")
    vals = np.sort(piv.values, axis=1)[:, ::-1]
    bl = pd.DataFrame({"blend": np.floor(tw * vals[:, 0] + rw * vals[:, 1:].mean(1) + 0.5)}, index=piv.index).reset_index()
    lb = bl.groupby("city").agg(mean=("blend", "mean"), high=("blend", lambda s: int((s >= 70).sum())),
                                days=("blend", "size")).join(names).reset_index()
    F["leaderboard"] = {
        "top": lb.sort_values("mean", ascending=False).head(12).assign(mean=lambda x: x["mean"].round(1))
                 [["city", "name", "state", "mean", "high"]].to_dict("records"),
        "most_high_days": lb.sort_values(["high", "mean"], ascending=False).head(10)
                            [["city", "name", "state", "high"]].to_dict("records"),
        "cities_ever_high": int((lb.high > 0).sum()),
        "states": [{"state": s, "mean": r1(m)} for s, m in
                   bl.merge(names, left_on="city", right_index=True).groupby("state").blend.mean()
                   .sort_values(ascending=False).items()],
    }
    hc = L[L.score >= 70].groupby(["disease", "city"]).size().sort_values(ascending=False).head(12)
    F["leaderboard"]["high_cells"] = [{"disease": d, "city": c, "name": names.name[c], "days": int(n)}
                                      for (d, c), n in hc.items()]

    # ---- searches vs lab index, mid-Sep to end-Oct (cross-section; search = cross-state relative share)
    gap = {}
    late = L[(L.date >= "2026-09-15") & L.positivity.notna()]
    for d in DISEASES:
        g = late[late.disease == d].groupby("city").agg(lab=("positivity", "mean"), search=("trends", "mean"),
                                                        n=("date", "size"))
        g = g[g.n >= 20].join(names[["name", "state"]])
        if len(g) >= 5:
            rho = g[["lab", "search"]].rank().corr().iloc[0, 1]
        else:
            rho = None
        gap[d] = {"spearman": r1(rho), "n": int(len(g)),
                  "rows": [{"city": c, "name": r["name"], "state": r["state"], "lab": ri(r.lab), "search": ri(r.search)}
                           for c, r in g.sort_values("lab", ascending=False).iterrows()]}
    F["search_vs_labs"] = gap

    # ---- typhoid vs the rain: waterborne weather index fell, typhoid lab index did not
    ty_stable = labs["typhoid"]["stable_weekly_2026"]
    F["typhoid"] = {"waterborne_aug": r1(np.mean(yoy["waterborne_weather"]["ty"][9:13])),
                    "waterborne_oct": r1(np.mean(yoy["waterborne_weather"]["ty"][17:NW])),
                    "labs_aug": r1(np.nanmean(ty_stable[9:13])), "labs_oct": r1(np.nanmean(ty_stable[17:NW])),
                    "n_cities": len(labs["typhoid"]["stable_cities"])}

    # ---- weather fun facts
    c = cities
    i = c.rain14.idxmax()
    natw = c.groupby("date").agg(r14=("rain14", "mean"), hum=("hum", "mean"), temp=("temp", "mean"))
    F["weather_facts"] = {
        "max_rain14": {"name": c.loc[i, "name"], "state": c.loc[i, "state"], "mm": r1(c.loc[i, "rain14"]),
                       "date": c.loc[i, "date"].date().isoformat()},
        "national_rain14_peak": {"mm": r1(natw.r14.max()), "date": natw.r14.idxmax().date().isoformat()},
        "national_hum_peak": {"pct": r1(natw.hum.max()), "date": natw.hum.idxmax().date().isoformat()},
        "temp_jun": r1(natw.temp[:"2026-06-30"].mean()), "temp_aug": r1(natw.temp["2026-08-01":"2026-08-31"].mean()),
        "weekly_rain14": [r1(x) for x in natw.r14.resample("W-SUN").mean().values],
    }

    # ---- extras for headlines / social cards
    X = {}
    hi = L[L.score >= 70]
    streaks = []
    for (cid, d), g in hi.groupby(["city", "disease"]):
        ds = sorted(g.date)
        run, best, st, bst = 1, 1, ds[0], (ds[0], ds[0])
        for a, b in zip(ds, ds[1:]):
            run, st = (run + 1, st) if (b - a).days <= 2 else (1, b)  # a 1-day snapshot gap does not break a run
            if run > best:
                best, bst = run, (st, b)
        streaks.append({"city": cid, "name": names.name[cid], "disease": d, "days": int((bst[1] - bst[0]).days + 1),
                        "start": bst[0].date().isoformat(), "end": bst[1].date().isoformat(),
                        "share_high": r1(100 * (L[(L.city == cid) & (L.disease == d)].score >= 70).mean())})
    X["high_streaks"] = sorted(streaks, key=lambda s: -s["days"])[:8]
    # daily HIGH strip for the top city-disease pairs (1 = HIGH), for calendar-strip cards
    X["high_strips"] = {}
    for s in X["high_streaks"][:4]:
        g = L[(L.city == s["city"]) & (L.disease == s["disease"])].sort_values("date")
        X["high_strips"][s["city"] + ":" + s["disease"]] = {"dates": [d.date().isoformat() for d in g.date],
                                                            "high": [int(v >= 70) for v in g.score]}
    # fever-weather season length (national weekly index), and city-weeks of strongly favourable weather
    wl, wt = np.array([AC[c]["weather"]["ly"][:NW] for c in AC]), np.array([AC[c]["weather"]["ty"][:NW] for c in AC])
    ml = np.array([AC[c]["byFamily"]["mosquito"]["ly"][:NW] for c in AC])
    mt = np.array([AC[c]["byFamily"]["mosquito"]["ty"][:NW] for c in AC])
    on_l, on_t = ml.mean(0) >= 80, mt.mean(0) >= 80
    X["season_length"] = {
        "weeks_national_75": {"ly": int((wl.mean(0) >= 75).sum()), "ty": int((wt.mean(0) >= 75).sum())},
        "city_weeks_80": {"ly": int((wl >= 80).sum()), "ty": int((wt >= 80).sum()),
                          "chg_pct": r1(100 * ((wt >= 80).sum() / (wl >= 80).sum() - 1))},
        "mosquito_80": {"ly_first": int(np.argmax(on_l)), "ly_last": int(NW - 1 - np.argmax(on_l[::-1])),
                        "ty_first": int(np.argmax(on_t)), "ty_last": int(NW - 1 - np.argmax(on_t[::-1]))},
    }
    # which fever topped lab-backed city-days
    conf_all = L[L["mode"] == "confirmed"]
    top_d = conf_all.loc[conf_all.groupby(["date", "city"]).score.idxmax()]
    X["top_fever_lab_days"] = {
        "overall_pct": {d: r1(100 * v) for d, v in top_d.disease.value_counts(normalize=True).items()},
        "by_month_pct": {str(m): {d: r1(100 * v) for d, v in g.disease.value_counts(normalize=True).items()}
                         for m, g in top_d.groupby(top_d.date.dt.month)}}
    # dengue lab index by month, every city with >= 10 lab days in that month
    dlab = L[(L.disease == "dengue") & L.positivity.notna()]
    gm = dlab.groupby(["city", dlab.date.dt.month]).positivity.agg(["mean", "size"])
    gm = gm[gm["size"] >= 10]["mean"].unstack()
    X["dengue_monthly_all"] = {c: {str(m): ri(gm.loc[c, m]) for m in gm.columns if not np.isnan(gm.loc[c, m])}
                               for c in gm.index}
    octv = gm[10].dropna() if 10 in gm.columns else pd.Series(dtype=float)
    X["dengue_oct"] = {"n": int(len(octv)), "n90": int((octv >= 90).sum()),
                       "cities90": [{"city": c, "name": names.name[c], "state": names.state[c], "v": ri(v)}
                                    for c, v in octv[octv >= 90].sort_values(ascending=False).items()]}
    # national dengue lab index by month (stable-coverage cities)
    st = L[(L.disease == "dengue") & L.city.isin(labs["dengue"]["stable_cities"]) & L.positivity.notna()]
    X["dengue_national_month"] = {str(m): r1(v) for m, v in st.groupby(st.date.dt.month).positivity.mean().items()}
    # first day each city reached HIGH (any fever)
    fh = hi.groupby("city").date.min().sort_values()
    X["first_high"] = [{"city": c, "name": names.name[c], "date": d.date().isoformat()} for c, d in fh.items()]
    # weather extremes
    X["extremes"] = {
        "hottest": {"name": c.loc[c.temp.idxmax(), "name"], "c": r1(c.temp.max()), "date": c.loc[c.temp.idxmax(), "date"].date().isoformat()},
        "most_humid_day": {"name": c.loc[c.hum.idxmax(), "name"], "pct": r1(c.hum.max()), "date": c.loc[c.hum.idxmax(), "date"].date().isoformat()},
        "humid_avg_top": [{"name": k, "pct": r1(v)} for k, v in c.groupby("name").hum.mean().sort_values(ascending=False).head(3).items()],
        "humid_avg_bottom": [{"name": k, "pct": r1(v)} for k, v in c.groupby("name").hum.mean().sort_values().head(3).items()],
        "rain14_top": [{"name": k, "mm": r1(v)} for k, v in c.groupby("name").rain14.max().sort_values(ascending=False).head(5).items()],
    }
    F["extras"] = X

    F["method"] = __doc__.split("Method notes")[1].split("Run:")[0].strip()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "findings.json"), "w", encoding="utf-8") as f:
        json.dump(F, f, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("wrote", os.path.join(OUT_DIR, "findings.json"))
    return F


if __name__ == "__main__":
    main()
