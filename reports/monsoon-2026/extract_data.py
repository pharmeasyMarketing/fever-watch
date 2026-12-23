"""Pull the season numbers behind the report charts from the Fever Watch archive.

Source: data/archive/trend_series.json (weekly 0-100 signals,
this year (2026) vs last year (2025), weeks anchored on 1 Jun). Usage:
    python3 reports/monsoon-2026/extract_data.py data/archive/trend_series.json
Writes reports/monsoon-2026/season_data.json (frozen; only re-run to fix the season numbers). Rules baked in:
  - Week 22 (26 Oct) is excluded: the live daily feed keeps overwriting it after the season.
  - 2026 lab lines start at week 6 (6 Jul): earlier 2026 lab values are a back-filled constant.
  - Kolkata is left out of the chikungunya lab average (constant-fill series, see EXCLUDE).
  - Lab values are positivity mapped to 0-100 (100 = the per-disease reference positivity, capped).
"""
import json, sys, datetime as dt, pathlib

src = sys.argv[1]
t = json.load(open(src)); C = t["cities"]; S = t["states"]
NW, L0 = 21, 5
REF = {"dengue": 25, "malaria": 4, "chikungunya": 15, "typhoid": 45}
weeks = [(dt.date(2026, 6, 1) + dt.timedelta(7 * i)).strftime("%-d %b") for i in range(NW)]
MONTHS = {"Jun": range(0, 5), "Jul": range(5, 9), "Aug": range(9, 13), "Sep": range(13, 18), "Oct": range(18, 21)}
SEPOCT = range(13, 21)
NAMES = {"bengaluru": "Bengaluru", "bhubaneswar": "Bhubaneswar"}

def nm(c): return NAMES.get(c, c.title())
def get(c, path, yr):
    o = C[c]
    for p in path:
        o = o.get(p) if isinstance(o, dict) else None
        if o is None: return None
    return ((o.get(yr) or []) + [None] * 22)[:NW]
def has(c, path): s = get(c, path, "ly"); return bool(s and any(s))
def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None
def nat(path, cities, yr, start=0):
    rows = [r for r in (get(c, path, yr) for c in cities) if r]
    return [mean([r[w] for r in rows]) if w >= start else None for w in range(NW)]
# Kolkata's chikungunya series is a constant fill (100 every week in 2025, 0 every week in 2026): not comparable.
EXCLUDE = {"chikungunya": {"kolkata"}}
def lab_cities(d): return [c for c in C if has(c, ["byDisease", d, "labs"]) and c not in EXCLUDE.get(d, ())]

out = {"source": "pharmeasyMarketing/fever-watch data/archive/trend_series.json",
       "generated_at": t["generated_at"], "weeks": weeks, "lab_start_week": L0,
       "ref_positivity_pct": REF, "cities_total": len(C)}

allc = list(C)
out["weather_mosquito"] = {"ty": nat(["byFamily", "mosquito"], allc, "ty"), "ly": nat(["byFamily", "mosquito"], allc, "ly"), "n": len(allc)}
out["weather_waterborne"] = {"ty": nat(["byFamily", "waterborne"], allc, "ty"), "ly": nat(["byFamily", "waterborne"], allc, "ly"), "n": len(allc)}
for d in REF:
    cs = lab_cities(d)
    out[f"labs_{d}"] = {"ty": nat(["byDisease", d, "labs"], cs, "ty", L0), "ly": nat(["byDisease", d, "labs"], cs, "ly"),
                        "n": len(cs), "cities": [nm(c) for c in cs]}
out["lab_cities_any"] = len([c for c in C if has(c, ["labs"])])

# Dengue by lab city, Sep-Oct average, this year vs last
rows = []
for c in lab_cities("dengue"):
    ty, ly = get(c, ["byDisease", "dengue", "labs"], "ty"), get(c, ["byDisease", "dengue", "labs"], "ly")
    a, b = mean([ty[w] for w in SEPOCT]), mean([ly[w] for w in SEPOCT])
    pk = max(range(L0, NW), key=lambda w: ty[w] or -1)
    pm = next(m for m, r in MONTHS.items() if pk in r)
    rows.append({"city": nm(c), "ty": a, "ly": b, "change": round(a - b, 1), "peak_week": weeks[pk], "peak_month": pm})
out["dengue_cities_sepoct"] = sorted(rows, key=lambda r: -r["change"])
out["dengue_peak_month_counts"] = {m: sum(r["peak_month"] == m for r in rows) for m in MONTHS}
band = lambda x: "higher" if x > 10 else ("lower" if x < -10 else "similar")
out["dengue_direction_counts"] = {k: sum(band(r["change"]) == k for r in rows) for k in ("higher", "similar", "lower")}

SHORT = {"Dadra and Nagar Haveli and Daman and Diu": "DNH and Daman and Diu", "Andaman and Nicobar Islands": "Andaman and Nicobar"}
# Dengue search by state, season average, this year vs last (states with search data both years)
st = []
for s, d in S.items():
    ty, ly = (d["dengue"]["ty"] + [None] * 22)[:NW], (d["dengue"]["ly"] + [None] * 22)[:NW]
    a, b = mean(ty), mean(ly)
    if not a or not b: continue
    st.append({"state": SHORT.get(s, s), "ty": a, "ly": b, "change": round(a - b, 1)})
out["dengue_search_states"] = sorted(st, key=lambda r: -r["change"])
sband = lambda x: "rising" if x > 5 else ("falling" if x < -5 else "steady")
out["dengue_search_direction_counts"] = {k: sum(sband(r["change"]) == k for r in st) for k in ("rising", "steady", "falling")}
out["states_total"] = len(S)

# Chikungunya monthly by city (named in the report)
chik = {}
for c in ("delhi", "mumbai", "bengaluru", "pune"):
    ty, ly = get(c, ["byDisease", "chikungunya", "labs"], "ty"), get(c, ["byDisease", "chikungunya", "labs"], "ly")
    chik[nm(c)] = {m: {"ty": mean([ty[w] for w in r]), "ly": mean([ly[w] for w in r])} for m, r in MONTHS.items() if m != "Jun"}
out["chik_city_monthly"] = chik

# Malaria by lab city, Sep-Oct average (this year)
mal = [{"city": nm(c), "ty": mean([get(c, ["byDisease", "malaria", "labs"], "ty")[w] for w in SEPOCT])} for c in lab_cities("malaria")]
out["malaria_cities_sepoct"] = sorted(mal, key=lambda r: -r["ty"])

pathlib.Path(__file__).resolve().parent.joinpath("season_data.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("dengue_peak_month_counts", "dengue_direction_counts", "dengue_search_direction_counts", "states_total", "lab_cities_any")}, indent=1))
for k in ("weather_mosquito", "labs_dengue", "labs_chikungunya", "labs_typhoid", "weather_waterborne"):
    s = out[k]; pk = max(range(NW), key=lambda w: s["ty"][w] or -1)
    print(k, "n", s["n"], "TY peak", weeks[pk], s["ty"][pk])
