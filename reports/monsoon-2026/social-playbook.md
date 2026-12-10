---
title: "Social playbook: Monsoon 2026 Fever Watch Season Report"
subtitle: "Ideas, copy and assets for Instagram, LinkedIn, X, Facebook, WhatsApp and YouTube Shorts"
---

> **DRAFT for Brand + Compliance review.** All copy follows Fever Watch guardrails: risk indicator, not a diagnosis; no case counts;
> lab data only as a city-level index; no fear language; ASCII hyphens only (no long dashes). Ready-made images are in
> `reports/monsoon-2026/social/` (1080 x 1080 feed, 1080 x 1920 story) and `og.png` (link preview).

## 1. The one-line story

**"The rain stopped. Dengue didn't."** One of India's driest monsoons in years still brought a heavier late dengue season to many
western and southern cities. Every post ties back to that idea or one of the six supporting findings.

## 2. Content pillars

| Pillar | What it does | Findings it uses |
|---|---|---|
| **Myth-buster** | Turns a common belief on its head ("dry year = safe year") | Dry monsoon vs dengue up 39% |
| **Your city** | Local pride, local worry, very shareable | City dumbbell, fact sheet, 209 city pages |
| **Timing** | A useful "when to worry" calendar | Dengue after the rain, the monsoon wave |
| **Quiet wins** | Good news builds trust and stops fatigue | Chikungunya down 60% |
| **Habits** | Turns insight into action and a soft CTA | Typhoid after the rain, standing water |
| **Behind the data** | Credibility for LinkedIn and press | 3 signals, 1.19 lakh readings, "loud only when it counts" |

## 3. Post ideas with draft copy

### Idea 1. Hero carousel: "The rain stopped. Dengue didn't." (Instagram, LinkedIn, Facebook)
**Asset:** `social/01-dengue-after-rain.png` as the cover. Build the other slides from the report charts.
- Slide 1: The rain peaked in August. Dengue kept climbing into October.
- Slide 2: 2026 was one of India's driest monsoons since 2001 (IMD: 87% of normal rain).
- Slide 3: Yet from mid-Sep to late Oct, our dengue lab index ran 39% above 2025.
- Slide 4: The order: weather peaked first week of Aug, then searches ~21 Sep, then lab positivity, still rising end of Oct.
- Slide 5: Why it happens: the dengue mosquito breeds in clean standing water left after the rains.
- Slide 6: What to do: empty coolers, trays and tyres into November. Check your city at pharmeasy.in/fever-watch

**Caption:** The rain is gone. The risk isn't, yet. Our Fever Watch season report tracked 209 cities every day from June to
October. Dengue risk peaked weeks after the rain did. Swipe for what we found, then check your city (link in bio).
*Fever Watch is a risk indicator, not a diagnosis.* #FeverWatch #Dengue #MonsoonHealth #PharmEasy

### Idea 2. "Did your city make the list?" (Instagram, X, regional Facebook pages)
**Asset:** `social/02-dengue-west-south.png`
**Copy (X):** Dengue moved west and south in 2026. Our dengue lab positivity index, mid-Sep to late Oct, vs 2025:
Ahmedabad 11 to 95. Bhopal 12 to 81. Mumbai 39 to 91. Bengaluru 38 to 87. Patna and Kolkata went the other way.
Full report: [link] (Risk index, not case counts.)
**Variant:** one card per city for regional handles (Ahmedabad, Mumbai, Pune, Bengaluru, Hyderabad, Bhopal, Chennai, Delhi).
Use the fact sheet in `press-release.md`.

### Idea 3. Myth-buster reel: "Dry monsoon = safe from dengue?" (Reels, YouTube Shorts, 20 to 30 sec)
**Script:**
1. (0 to 3s) On-screen text: "Less rain this year. So less dengue, right?" Creator nods confidently.
2. (3 to 8s) Buzzer. "2026: one of India's driest monsoons since 2001."
3. (8 to 15s) Animate the 3-panel chart: weather peaks, then searches, then the lab line keeps climbing.
4. (15 to 22s) "Dengue risk peaked in October, weeks after the rain. Mosquitoes breed in leftover clean water."
5. (22 to 30s) Show emptying a cooler and a flower-pot tray. "Check your city's risk today: pharmeasy.in/fever-watch"
**Asset base:** `social/story-dengue-after-rain.png`, relay chart from the report.

### Idea 4. "Good news, for once": chikungunya's quiet year (Instagram, X)
**Asset:** `social/04-chikungunya-quiet.png`
**Copy:** Some good news from monsoon 2026: chikungunya searches were 60% lower than last year, and our lab positivity index was
down too (Delhi: 64 to 5). One to watch: it stirred again in October in Mumbai, Bengaluru and Pune.

### Idea 5. "The rain left. Typhoid didn't." (Instagram, Facebook, WhatsApp)
**Asset:** `social/05-typhoid-after-rain.png`
**Copy:** Waterborne-risk weather fell sharply from August to October. The typhoid lab positivity index across 18 cities rose
from 53 to 61. Safe water is a 12-month habit, not a monsoon one. Three easy wins: boil or filter, wash hands before eating,
skip raw street food after heavy rain.

### Idea 6. The monsoon wave, animated (Instagram Reel, LinkedIn video, X)
**Asset:** `social/06-monsoon-wave.png`. For motion, reveal the dots week by week (the report has each city's start date in
`findings.json` under `wave.cities`).
**Copy:** Watch monsoon fever weather roll across India in 2026. Kerala and coastal Karnataka were mosquito-friendly by early
June, central India by early July, and the north by late July. Where was your city?

### Idea 7. LinkedIn thought-leadership post (founder / health-data lead voice)
**Hook:** We tracked 209 cities every day this monsoon. The most useful finding was about timing, not volume.
**Body (approx. 150 words):** Three signals, three moments: weather peaked in early August, searches around 21 September, and
lab positivity was still rising at the end of October. Each signal alone would have misled. Searches spiked on news and faded in
days. Weather fell while typhoid positivity rose. All three agreed on only about 6% of lab-backed days. That is why Fever Watch
blends them and always shows the breakdown, and why it is built to be loud only when it counts: just 1.1% of city-days reached
HIGH. Full report: [link]
**Asset:** `og.png` or the relay chart.

### Idea 8. Interactive story stickers (Instagram Stories)
- **Quiz:** "Which month did dengue risk peak in 2026?" June / August / October (answer: October).
- **Poll:** "Do you still empty your cooler after the monsoon?" Yes / What cooler?
- **Slider:** "How worried are you about dengue right now?" then reveal "Check your city's real-time score" with a link sticker.

### Idea 9. "Your city's season" auto-cards (WhatsApp, regional pages)
A 209-card series: each city's 2026 season line vs 2025 plus its top fever, made from the existing share-card pipeline
(`src/build_share_cards.py`) with the season archive. Good for WhatsApp forwards and city-specific paid boosts.
*(Build effort: about half a day; can follow once the report is approved.)*

### Idea 10. Expert explainer (YouTube Shorts / Instagram, with a PharmEasy doctor)
"Why does dengue peak AFTER the monsoon?" A 45-second explainer on mosquito breeding cycles and the 1 to 2 week incubation
period, ending with "fever more than 2 days? See a doctor." *(Script needs Medical team sign-off.)*

### Idea 11. Media and creator seeding
Send the city fact sheet to regional health reporters and local creators in the 6 biggest-rise cities. Offer an embeddable chart
(the report's SVGs) with attribution: "Source: PharmEasy Fever Watch".

### Idea 12. Next-season teaser (post in late May 2027)
"Last year, dengue risk peaked in October. Fever Watch is back for monsoon 2027: daily risk for your city." Re-use card 01.

## 4. Suggested two-week rollout

| Day | Channel | Post |
|---|---|---|
| D0 | PR wire + website | Report live, press release out |
| D0 | LinkedIn, X | Idea 7 (thought leadership), Idea 1 carousel |
| D1 | Instagram, Facebook | Idea 1 carousel + Idea 8 quiz stories |
| D2 | X + regional pages | Idea 2 city list, then city-by-city cards |
| D4 | Reels, Shorts | Idea 3 myth-buster reel |
| D6 | Instagram, X | Idea 4 chikungunya good news |
| D8 | Instagram, WhatsApp | Idea 5 typhoid habits |
| D10 | Reels, LinkedIn | Idea 6 monsoon wave animation |
| D12 | Shorts | Idea 10 doctor explainer (after Medical sign-off) |

## 5. Hashtags and links
- Core: #FeverWatch #MonsoonHealth #Dengue #PharmEasy
- City: #MumbaiRains #DengueBengaluru #AhmedabadHealth (use only where the city is named in the post)
- Link with UTMs: `https://pharmeasy.in/fever-watch/report/monsoon-2026/?utm_source={platform}&utm_medium=social&utm_campaign=fw_season_2026`
- Test CTA (where allowed): `https://pharmeasy.in/diag-pwa/content/p_diag_lp_fever?src=feverwatch_report`

## 6. Compliance checklist (every post)
- [ ] Says "risk", "index" or "lab positivity", never "cases" or "patients".
- [ ] No claim that anyone has, or will get, a fever.
- [ ] Lab numbers are the 0 to 100 index, city level only; no test counts or raw percentages.
- [ ] Carries "A risk indicator, not a diagnosis" on the asset or in the caption.
- [ ] Weather temperature is never confused with body temperature.
- [ ] No long dashes or middots in copy.
- [ ] Medical advice lines ("see a doctor") approved by the Medical team.
- [ ] Rainfall facts credited to IMD.

## 7. Card library (all in `reports/monsoon-2026/social/`)

| Card | Hook | Suggested caption opener | Best for |
|---|---|---|---|
| 01-dengue-after-rain | Rain peaked in Aug, dengue kept climbing | The rain is gone. The risk isn't, yet. | Carousel cover |
| 02-dengue-west-south | City dumbbell, 2025 vs 2026 | Did your city make the list? | X, regional pages |
| 03-dry-monsoon | 87% of normal rain, dengue +39% | A dry year is not a safe year. | LinkedIn, press |
| 04-chikungunya-quiet | Searches down 60% | Some good news from monsoon 2026. | Instagram |
| 05-typhoid-after-rain | Weather fell, typhoid index rose | Safe water is a 12-month habit. | WhatsApp, Facebook |
| 06-monsoon-wave | Dot map of when fever weather set in | Where was your city on the wave? | Reel base |
| 07-dengue-map-flipped | East cooled, West and South surged | India's dengue map flipped this year. | Press hook, X |
| 08-dengue-october | Monthly bars, October highest | Dengue's favourite month isn't July. | Lead social post |
| 09-shorter-season | 16 wks vs 10 wks of fever weather | Shorter season, more dengue anyway. | LinkedIn |
| 10-goa-capital | Panaji tops all 209 cities | India's monsoon fever capital? Goa. | Goa / West press |
| 11-mumbai-malaria | 3 out of 4 days at HIGH malaria | Mumbai, this one's for you. | Mumbai handles |
| 12-ranchi-typhoid | 71 straight days at HIGH | The longest HIGH run of the season. | Jharkhand press |
| 13-bhopal-dengue | 4 in July to 92 in October | Bhopal, check your coolers. | MP regional |
| 14-bengaluru-dengue | Nearly doubled in a month | Bengaluru's October jump. | Bengaluru handles |
| 15-october-90-club | 7 of 21 cities at 90+ | The 90+ club nobody wants to join. | X, Instagram |
| 16-worry-vs-labs | Malaria searches vs lab index | Worry and risk live in different cities. | LinkedIn |
| 17-headlines-faster | One-week news spike in searches | Headlines travel faster than mosquitoes. | X, LinkedIn |
| 18-typhoid-persistent | Typhoid top-scoring on 62% of lab days | The quiet fever that never left. | Instagram |
| 19-trivia-rain | 1,354 mm in 14 days | Guess how much rain fell in 14 days? | Trivia, Stories |
| 20-trivia-humid | 88.5% vs 37.4% humidity | Same monsoon, two countries. | Trivia, Stories |
| 21a / 21b quiz | Which month did dengue peak? | Post 21a, answer with 21b in the next slide | Carousel, Stories |
| 22-signals-agree | Signals agreed on only 6% of days | Why we never trust one signal. | LinkedIn, brand |
| story-* | 9:16 versions of the hero, map-flipped and October hooks | | Stories, Reels covers |

**Notes for cards 10 to 12 and 18:** HIGH needs lab data, so "capital", "streak" and "top-scoring fever" rankings only cover the
53 cities with lab data. Keep "A risk indicator, not a diagnosis" on every post (it is already on each card's footer).
