# Monsoon 2026 season report

Built by `src/build_site.py` (via `src/build_report.py`) to `dist/fever-watch/monsoon-2026-report/`,
so it ships with every staging and production deploy. Live URL: `https://pharmeasy.in/fever-watch/monsoon-2026-report/`.

- `template.html`: copy + layout. Placeholders (`__TABLE_x__`, `__N_x__`, `__CHROME_x__`, `__FONTn__`,
  `__HEAD_SEO__`, `__DATA__`, `__CHARTS_JS__`) are filled at build time.
- `charts.js`: the 11 inline-SVG charts (vanilla JS, no library), inlined into the page.
- `season_data.json`: frozen season numbers. Regenerate only to fix them:
  `python3 reports/monsoon-2026/extract_data.py data/archive/trend_series.json`
- `chrome.css` / `nav.js`: the city page header + footer styles and menu script (copied from
  `assets/css/desktop.css`, `assets/css/mobile.css` and `assets/js/desktop.js`). The header and footer
  MARKUP comes from `nav_html()` / `footer_html()`, so links stay in step with the city pages.

Robots follow `SITE_ENV` like every page (staging = noindex). GTM is copied from `PAGE`. A build error here
prints a WARNING and skips the report; it never blocks the daily city deploy. No em/en dashes or middots
(the builder refuses them).

## Share card

`make_og.py` renders `assets/img/og-monsoon-2026-report.jpg` (1200x630), used for og:image, twitter:image and the Article schema image. It is committed, not rebuilt daily: re-run `python3 reports/monsoon-2026/make_og.py` if the title, finding or season data change. It needs Pillow and the build-only Inter fonts in `tools/fonts/`.
