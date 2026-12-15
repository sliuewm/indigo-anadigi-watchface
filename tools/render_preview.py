"""Approximate preview of the Indigo Ana-Digi face, built from the same geometry as watchface.xml
and the real hand images (rotated about their XML pivots).

Usage: python3 -I render_preview.py <project_res_dir> <out_dir>
"""
import math
import sys
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

RES, OUT = sys.argv[1], sys.argv[2]
C = 233
THEME = "#22D3EE"
HANDS = {
    "hand_hour": dict(x=222, y=105, w=22, h=158, py=0.810127),
    "hand_minute": dict(x=225, y=21, w=16, h=244, py=0.868852),
    "hand_second": dict(x=231, y=20, w=4, h=248, py=0.858871),
    "hand_hour_aod": dict(x=222, y=105, w=22, h=154, py=0.831169),
    "hand_minute_aod": dict(x=225, y=21, w=16, h=240, py=0.883333),
}


def rgb(h, a=1.0):
    h = h.lstrip("#")[-6:]
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def pt(deg, r, cx=C, cy=C):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def seg(ctx, deg, r0, r1, color, w, a=1.0):
    ctx.set_source_rgba(*rgb(color, a))
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*pt(deg, r0))
    ctx.line_to(*pt(deg, r1))
    ctx.stroke()


def arc(ctx, cx, cy, r, a0, a1, color, w, a=1.0):
    ctx.set_source_rgba(*rgb(color, a))
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.new_path()
    ctx.arc(cx, cy, r, math.radians(a0 - 90), math.radians(a1 - 90))
    ctx.stroke()


def font(name, size, S):
    return ImageFont.truetype(f"{RES}/font/{name}.ttf", round(size * S))


def text_center(d, s, cx, cy, fnt, color, S, spacing_em=0.0, alpha=255):
    """Centre the glyph box (cap-height based) on (cx, cy), like a vertically centred text box."""
    asc, desc = fnt.getmetrics()
    col = tuple(int(c * 255) for c in rgb(color)[:3]) + (alpha,)
    gap = spacing_em * fnt.size
    widths = [fnt.getlength(ch) for ch in s]
    total = sum(widths) + gap * (len(s) - 1)
    bbox = fnt.getbbox("H0")
    cap_top, base = bbox[1], asc
    y = cy * S - (cap_top + base) / 2
    x = cx * S - total / 2
    for ch, w in zip(s, widths):
        d.text((x, y), ch, font=fnt, fill=col)
        x += w + gap


def paste_hand(img, name, angle, tint, S, alpha=1.0):
    h = HANDS[name]
    hand = Image.open(f"{RES}/drawable/{name}.png").convert("RGBA")
    hand = hand.resize((round(hand.width * S), round(hand.height * S)), Image.LANCZOS)
    r, g, b, _ = [int(c * 255) for c in rgb(tint)]
    a = hand.getchannel("A").point(lambda v: int(v * alpha))
    solid = Image.new("RGBA", hand.size, (r, g, b, 255))
    solid.putalpha(a)
    # Pad so the pivot sits at the centre of the canvas, then rotate about it.
    px, py = 0.5 * hand.width, h["py"] * hand.height
    R = int(max(py, hand.height - py, hand.width) + 4)
    pad = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    pad.paste(solid, (int(R - px), int(R - py)), solid)
    rot = pad.rotate(-angle, resample=Image.BICUBIC, center=(R, R))
    img.alpha_composite(rot, (int(C * S - R), int(C * S - R)))


def icon_battery(ctx, x, y, col):
    ctx.set_source_rgba(*rgb(col)); ctx.set_line_width(1.3)
    ctx.rectangle(x + 1, y + 3.5, 10, 7); ctx.stroke()
    ctx.rectangle(x + 11.5, y + 5.5, 1.5, 3); ctx.fill()
    ctx.rectangle(x + 2.5, y + 5, 6, 4); ctx.fill()


def icon_steps(ctx, x, y, col):
    ctx.set_source_rgba(*rgb(col))
    for dx, dy in ((4, 4), (9.5, 8)):
        ctx.save(); ctx.translate(x + dx, y + dy); ctx.scale(2.2, 3.4)
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()


def icon_heart(ctx, x, y, col):
    ctx.set_source_rgba(*rgb(col))
    cx, cy = x + 7, y + 7
    ctx.move_to(cx, cy + 5)
    ctx.curve_to(cx - 8, cy - 1, cx - 4, cy - 7, cx, cy - 3)
    ctx.curve_to(cx + 4, cy - 7, cx + 8, cy - 1, cx, cy + 5)
    ctx.fill()


def render(ambient, S):
    W = round(466 * S)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, W)
    ctx = cairo.Context(surf)
    ctx.scale(S, S)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    label = "#8A90EC"
    if not ambient:
        for i in range(60):
            if i % 5:
                seg(ctx, i * 6, 214, 223, THEME, 1.6)
        for hr in (1, 2, 4, 5, 7, 8, 10, 11):
            seg(ctx, hr * 30, 190, 215, THEME, 14, 51 / 255)
            seg(ctx, hr * 30, 190, 215, THEME, 6)
        gauges = [(153, 153, 0.72, icon_battery), (313, 153, None, icon_steps),
                  (153, 313, 0.636, None), (313, 313, None, icon_heart)]
        for cx, cy, p, icon in gauges:
            ctx.set_source_rgb(*rgb("#07081A")[:3]); ctx.arc(cx, cy, 36, 0, 2 * math.pi); ctx.fill()
            arc(ctx, cx, cy, 40, -135, 135, "#1C1F52", 3)
            if p is not None:
                arc(ctx, cx, cy, 40, -135, -135 + p * 270, THEME, 7, 56 / 255)
                arc(ctx, cx, cy, 40, -135, -135 + p * 270, THEME, 3)
            if icon:
                icon(ctx, cx - 7, cy + 24, label)
        # thermometer glyph (weather gauge)
        tx, ty = 107 + 40, 267 + 69
        ctx.set_source_rgba(*rgb(label)); ctx.set_line_width(1.3)
        r = 2
        ctx.new_sub_path()
        ctx.arc(tx + 6, ty + 0.6 + r, r, math.pi, 0)
        ctx.line_to(tx + 8, ty + 10.6); ctx.line_to(tx + 4, ty + 10.6); ctx.close_path(); ctx.stroke()
        ctx.arc(tx + 6, ty + 12, 4, 0, 2 * math.pi); ctx.fill()
        # LCD window
        x0, y0, w, h, rr = 303, 214, 112, 38, 11
        def rrect(x, y, w, h, r):
            ctx.new_sub_path()
            ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
            ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
            ctx.close_path()
        rrect(x0, y0, w, h, rr); ctx.set_source_rgba(*rgb("#06071A")); ctx.fill()
        rrect(x0 + 0.6, y0 + 0.6, w - 1.2, h - 1.2, 10.5); ctx.set_source_rgba(*rgb(THEME, 140 / 255))
        ctx.set_line_width(1.25); ctx.stroke()
        ctx.set_source_rgba(*rgb("#24276A")); ctx.set_line_width(1)
        ctx.move_to(340, 222); ctx.line_to(340, 244); ctx.stroke()
    else:
        for hr in range(12):
            seg(ctx, hr * 30, 196, 214, "#716FFF", 2.5, 140 / 255)

    img = Image.frombuffer("RGBA", (W, W), bytes(surf.get_data()), "raw", "BGRA", 0, 1).copy()
    d = ImageDraw.Draw(img)
    if not ambient:
        txt = "#DDE0FF"
        for s, cx, cy in (("12", 233, 63), ("6", 233, 402), ("9", 61, 233)):
            text_center(d, s, cx, cy, font("jost_light", 40, S), txt, S)
        for s, cx, cy in (("72%", 153, 153), ("6,248", 313, 153), ("48°", 153, 313), ("64", 313, 313)):
            text_center(d, s, cx, cy, font("jost_regular", 19, S), txt, S)
        text_center(d, "MON", 322, 225, font("jost_medium", 8.5, S), label, S, 0.16)
        text_center(d, "14", 322, 241, font("jost_regular", 14, S), "#C9CDFF", S)
        text_center(d, "9:28", 378, 233, font("jost_regular", 26, S), THEME, S)
        paste_hand(img, "hand_hour", (9 + 28 / 60) * 30, THEME, S)
        paste_hand(img, "hand_minute", 28 * 6, THEME, S)
        paste_hand(img, "hand_second", 2 * 6, THEME, S)
        cap = ImageDraw.Draw(img)
        for r, col in ((10.5, "#000000"), (8, THEME), (2.6, "#000000")):
            c = tuple(int(v * 255) for v in rgb(col)[:3])
            cap.ellipse(((C - r) * S, (C - r) * S, (C + r) * S, (C + r) * S), fill=c)
    else:
        text_center(d, "MON 14", 360, 234, font("jost_medium", 13, S), "#6A70CF", S, 0.19)
        paste_hand(img, "hand_hour_aod", (9 + 28 / 60) * 30, THEME, S, 0.8)
        paste_hand(img, "hand_minute_aod", 28 * 6, THEME, S, 0.8)
        cap = ImageDraw.Draw(img)
        c = tuple(int(v * 255) for v in rgb(THEME)[:3]) + (204,)
        cap.ellipse(((C - 7) * S, (C - 7) * S, (C + 7) * S, (C + 7) * S), fill=(0, 0, 0, 255), outline=c,
                    width=max(1, round(1.6 * S)))
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, W - 1, W - 1), fill=255)
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


if __name__ == "__main__":
    # Picker preview (opaque, native size)
    p = render(False, 1)
    bg = Image.new("RGB", p.size, "black"); bg.paste(p, (0, 0), p)
    bg.save(f"{RES}/drawable/preview.png")
    # Side-by-side sheet for review
    a, b = render(False, 2), render(True, 2)
    pad, lab = 60, 80
    sheet = Image.new("RGB", (pad * 3 + a.width * 2, pad * 2 + a.height + lab), "#0C0C12")
    d = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype(f"{RES}/font/jost_medium.ttf", 40)
    for i, (name, t) in enumerate((("Active", a), ("Always-on", b))):
        x = pad + i * (a.width + pad)
        d.ellipse((x - 14, pad - 14, x + t.width + 14, pad + t.height + 14), fill="#1A1B24")
        sheet.paste(t, (x, pad), t)
        tw = d.textlength(name, font=lf)
        d.text((x + (t.width - tw) / 2, pad + t.height + 24), name, font=lf, fill="#C9CCE8")
    sheet.save(f"{OUT}/Indigo-AnaDigi-preview.png")
    print("ok")
