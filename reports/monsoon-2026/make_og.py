"""Render the Monsoon 2026 season report share card (og:image / twitter:image / Article image).

    python reports/monsoon-2026/make_og.py   ->  assets/img/og-monsoon-2026-report.jpg (1200x630)

Run by hand when the card's copy or season_data.json changes; the JPG is committed (the daily build does
not re-render it). Uses the build-only Inter TTFs in tools/fonts (same fonts as src/build_share_cards.py)
and the real season series from season_data.json. The two mini charts are small multiples, each on its
own scale (no dual axis), mirroring the page's first chart.
"""
from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FONTS = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "assets", "img", "og-monsoon-2026-report.jpg")
W, H, S = 1200, 630, 2  # render at 2x, downsample for clean edges

GREEN_DARK, GREEN, BRIGHT = (10, 83, 79), (16, 132, 126), (21, 172, 165)
GOLD, INK, MUTED, LINE = (239, 208, 108), (48, 54, 60), (110, 120, 126), (226, 232, 238)
WEATHER, DENGUE = (16, 150, 143), (214, 69, 106)


def font(weight: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONTS, "Inter-%s.ttf" % weight), int(size * S))


def p(*xy):
    return tuple(int(v * S) for v in xy)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= width * S:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def tracked(d, xy, text, f, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track * S
    return x


def tracked_len(d, text, f, track):
    return sum(d.textlength(ch, font=f) + track * S for ch in text) - track * S


def main() -> None:
    D = json.load(open(os.path.join(HERE, "season_data.json"), encoding="utf-8"))
    weeks = D["weeks"]

    # background: diagonal green gradient + a soft bright glow top-right
    img = Image.new("RGB", (W * S, H * S))
    px = img.load()
    for y in range(H * S):
        for x in range(0, W * S):
            t = min(1.0, max(0.0, (0.75 * x / (W * S) + 0.6 * y / (H * S)) / 1.1))
            c = [round(GREEN[i] + (GREEN_DARK[i] - GREEN[i]) * (0.25 + 0.75 * t)) for i in range(3)]
            px[x, y] = tuple(c)
    glow = Image.new("L", img.size, 0)
    ImageDraw.Draw(glow).ellipse(p(760, -260, 1460, 380), fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(90 * S))
    img = Image.composite(Image.new("RGB", img.size, BRIGHT), img, glow)
    img = img.convert("RGBA")

    # faint dot texture across the right half
    dots = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for gy in range(0, H, 16):
        for gx in range(620, W, 16):
            a = int(26 * min(1, (gx - 620) / 300))
            dd.ellipse(p(gx - 1.1, gy - 1.1, gx + 1.1, gy + 1.1), fill=(255, 255, 255, a))
    img.alpha_composite(dots)
    # Translucent pieces go on transparent layers composited onto the canvas: Pillow overwrites (rather
    # than blends) alpha when drawing straight onto an RGBA image.
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # logo lockup: PharmEasy | Fever Watch
    logo = Image.open(os.path.join(ROOT, "assets", "img", "pe_logo-white.png")).convert("RGBA")
    lh = 32
    logo = logo.resize((round(logo.width * lh / logo.height) * S, lh * S), Image.LANCZOS)
    ov.alpha_composite(logo, p(64, 54))
    lx = 64 + logo.width / S + 18
    d.line([p(lx, 56), p(lx, 84)], fill=(255, 255, 255, 110), width=S)
    d.text(p(lx + 18, 54), "Fever Watch", font=font("SemiBold", 24), fill="white")

    # eyebrow pill
    fe = font("Bold", 13.5)
    label = "SEASON REPORT: JUNE TO OCTOBER 2026"
    tw = tracked_len(d, label, fe, 1.1) / S
    pill = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([p(64, 122), p(64 + tw + 30, 152)], radius=15 * S, fill=(255, 255, 255, 40))
    img.alpha_composite(pill)
    tracked(d, p(79, 129.5), label, fe, (255, 255, 255, 255), 1.1)

    # title (the page H1)
    ft = font("ExtraBold", 47)
    y = 176
    for line in wrap(d, "Monsoon 2026: What PharmEasy's Fever Watch Revealed About India's Fever Trends", ft, 610):
        d.text(p(64, y), line, font=ft, fill="white")
        y += 58

    # stats row
    stats = [("209", "cities"), ("143", "days monitored"), ("4", "fevers tracked")]
    x, sy = 64, 462
    fn, fl = font("ExtraBold", 40), font("SemiBold", 17)
    for i, (num, lab) in enumerate(stats):
        if i:
            d.line([p(x - 22, sy + 6), p(x - 22, sy + 66)], fill=(255, 255, 255, 70), width=S)
        d.text(p(x, sy), num, font=fn, fill=GOLD)
        d.text(p(x, sy + 50), lab, font=fl, fill=(255, 255, 255, 215))
        x += max(d.textlength(num, font=fn), d.textlength(lab, font=fl)) / S + 46

    d.text(p(64, 566), "pharmeasy.in/fever-watch", font=font("SemiBold", 17), fill=(255, 255, 255, 170))

    img.alpha_composite(ov)

    # finding card (right)
    cx0, cy0, cx1, cy1 = 716, 112, 1136, 556
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([p(cx0, cy0 + 14), p(cx1, cy1 + 14)], radius=26 * S, fill=(0, 30, 28, 90))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18 * S)))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([p(cx0, cy0), p(cx1, cy1)], radius=24 * S, fill="white")
    ix0, ix1 = cx0 + 30, cx1 - 30
    tracked(d, p(ix0, cy0 + 28), "KEY FINDING", font("Bold", 12.5), GREEN, 1.2)
    fh = font("ExtraBold", 25)
    yy = cy0 + 50
    for line in wrap(d, "Dengue risk continued even after the rains", fh, ix1 - ix0):
        d.text(p(ix0, yy), line, font=fh, fill=INK)
        yy += 32

    def panel(top, series, color, title):
        pts = [(i, v) for i, v in enumerate(series) if v is not None]
        lo, hi = min(v for _, v in pts), max(v for _, v in pts)
        lo -= (hi - lo) * 0.15
        ph, pw = 66, ix1 - ix0
        d.text(p(ix0, top), title, font=font("Bold", 14), fill=INK)
        base = top + 50 + ph

        def X(i):
            return ix0 + pw * i / (len(weeks) - 1)

        def Y(v):
            return base - ph * (v - lo) / (hi - lo)

        d.line([p(ix0, base), p(ix1, base)], fill=LINE, width=S)
        area = [p(X(pts[0][0]), base)] + [p(X(i), Y(v)) for i, v in pts] + [p(X(pts[-1][0]), base)]
        fill = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(fill).polygon(area, fill=color + (34,))
        img.alpha_composite(fill)
        dr = ImageDraw.Draw(img, "RGBA")
        dr.line([p(X(i), Y(v)) for i, v in pts], fill=color, width=3 * S, joint="curve")
        pi, pv = max(pts, key=lambda t: t[1])
        r = 5.5
        dr.ellipse([p(X(pi) - r - 2, Y(pv) - r - 2), p(X(pi) + r + 2, Y(pv) + r + 2)], fill="white")
        dr.ellipse([p(X(pi) - r, Y(pv) - r), p(X(pi) + r, Y(pv) + r)], fill=color)
        tag = "Peak " + weeks[pi]
        fp = font("Bold", 13)
        tw2 = dr.textlength(tag, font=fp) / S
        tx = min(max(X(pi) - tw2 / 2, ix0), ix1 - tw2)
        dr.text(p(tx, Y(pv) - 26), tag, font=fp, fill=color)
        return base

    b1 = panel(yy + 14, D["weather_mosquito"]["ty"], WEATHER, "Mosquito-breeding weather")
    b2 = panel(b1 + 14, D["labs_dengue"]["ty"], DENGUE, "Dengue lab positivity index")
    d = ImageDraw.Draw(img, "RGBA")
    fm = font("SemiBold", 12.5)
    for wk, name in (("1 Jun", "Jun"), ("6 Jul", "Jul"), ("3 Aug", "Aug"), ("7 Sep", "Sep"), ("5 Oct", "Oct")):
        i = weeks.index(wk)
        x = ix0 + (ix1 - ix0) * i / (len(weeks) - 1)
        d.text(p(x, b2 + 8), name, font=fm, fill=MUTED)
    d.text(p(ix0, b2 + 32), "Weekly, 2026. Each panel on its own scale.", font=font("SemiBold", 12), fill=MUTED)

    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out.save(OUT, "JPEG", quality=86, optimize=True, progressive=True)
    print("wrote", os.path.relpath(OUT, ROOT), "%d KB" % (os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main()
