"""Draw watchface.xml with sample data, as an independent check on the generated markup.

This is NOT the watch's renderer. It reads the Watch Face Format file itself (not the
generator's geometry), evaluates its expressions with sample values and draws the result,
so a wrong box, angle, pivot or expression shows up before the face reaches a watch.

Usage:  python3 tools/render_xml.py watchface/src/main/res <out.png> [ambient] [key=value ...]
        e.g. BATTERY_PERCENT=5 STEP_PERCENT=0 HR=118 TIME=12:58:10
Needs:  rsvg-convert on PATH and the Jost fonts installed.
"""
import base64
import io
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from PIL import Image

RES, OUT = sys.argv[1], sys.argv[2]
AMBIENT = "ambient" in sys.argv[3:]
OVERRIDES = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)

DATA = {
    "BATTERY_PERCENT": 72, "STEP_COUNT": 6248, "STEP_PERCENT": 62, "STEP_GOAL": 10000,
    "DAY": 15, "DAY_OF_WEEK": 3, "DAY_OF_WEEK_S": "Tue",
    "WEATHER.IS_AVAILABLE": True, "WEATHER.DAYS.0.IS_AVAILABLE": True, "WEATHER.TEMPERATURE": 48,
    "WEATHER.DAYS.0.TEMPERATURE_LOW": 41, "WEATHER.DAYS.0.TEMPERATURE_HIGH": 52,
    "CONFIGURATION.theme.0": "#22D3EE",
}
CONFIG = {"seconds": "TRUE", "battery": "TRUE", "steps": "TRUE", "weather": "TRUE"}
SLOTS = {"2": ("SHORT_TEXT", {"COMPLICATION.TEXT": "64", "COMPLICATION.MONOCHROMATIC_IMAGE": None})}
TIME = (9, 26, 34)
for k, v in OVERRIDES.items():
    if k == "TIME":
        TIME = tuple(int(n) for n in v.split(":"))
    elif k == "HR":
        SLOTS["2"][1]["COMPLICATION.TEXT"] = v
    elif k in CONFIG:
        CONFIG[k] = v
    else:
        DATA[k] = int(v) if v.lstrip("-").isdigit() else (v == "true" if v in ("true", "false") else v)

WEIGHT = {"jost_light": 300, "jost_regular": 400, "jost_medium": 500}
out = []


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def rnd(v):
    return int(round(float(v)))


def evaluate(expr, scope):
    def sub(m):
        name = m.group(1)
        if name not in scope:
            raise KeyError(name)
        return repr(scope[name])
    py = re.sub(r"\[([A-Za-z0-9_.]+)\]", sub, expr)
    py = py.replace("&&", " and ").replace("||", " or ").replace("null", "None").replace("round(", "rnd(")
    return eval(py, {"clamp": clamp, "rnd": rnd})


def color(c, scope):
    c = c.strip()
    if c.startswith("["):
        return scope[c[1:-1]], 1.0
    if len(c) == 9:
        return "#" + c[3:], int(c[1:3], 16) / 255
    return c, 1.0


def num(v):
    return float(v)


def alpha_of(el, inherited=1.0):
    a = num(el.get("alpha", 255)) / 255
    for var in el.findall("Variant"):
        if var.get("mode") == "AMBIENT" and var.get("target") == "alpha" and AMBIENT:
            a = num(var.get("value")) / 255
    return a * inherited


def stroke_fill(shape, scope):
    st, fl = shape.find("Stroke"), shape.find("Fill")
    attrs = 'fill="none"'
    if fl is not None:
        c, a = color(fl.get("color"), scope)
        attrs = f'fill="{c}" fill-opacity="{a:.3f}"'
    if st is not None:
        c, a = color(st.get("color"), scope)
        cap = {"ROUND": "round", "SQUARE": "square"}.get(st.get("cap"), "butt")
        attrs += f' stroke="{c}" stroke-opacity="{a:.3f}" stroke-width="{st.get("thickness")}" stroke-linecap="{cap}"'
    return attrs


def pt(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def draw_part_draw(el, ox, oy, alpha, scope):
    x, y = ox + num(el.get("x")), oy + num(el.get("y"))
    a = alpha_of(el, alpha)
    body = []
    for sh in el:
        sf = stroke_fill(sh, scope)
        if sh.tag == "Line":
            body.append(f'<line x1="{x + num(sh.get("startX"))}" y1="{y + num(sh.get("startY"))}" '
                        f'x2="{x + num(sh.get("endX"))}" y2="{y + num(sh.get("endY"))}" {sf}/>')
        elif sh.tag == "Arc":
            vals = {"startAngle": num(sh.get("startAngle")), "endAngle": num(sh.get("endAngle"))}
            for tr in sh.findall("Transform"):
                vals[tr.get("target")] = float(evaluate(tr.get("value"), scope))
            cx, cy, r = x + num(sh.get("centerX")), y + num(sh.get("centerY")), num(sh.get("width")) / 2
            sweep = vals["endAngle"] - vals["startAngle"]
            assert 0 < sweep <= 360, f"arc sweep {sweep}"
            (x0, y0), (x1, y1) = pt(cx, cy, r, vals["startAngle"]), pt(cx, cy, r, vals["endAngle"])
            body.append(f'<path d="M {x0:.3f} {y0:.3f} A {r} {r} 0 {1 if sweep > 180 else 0} 1 {x1:.3f} {y1:.3f}" {sf}/>')
        elif sh.tag == "Ellipse":
            w, h = num(sh.get("width")), num(sh.get("height"))
            body.append(f'<ellipse cx="{x + num(sh.get("x")) + w / 2}" cy="{y + num(sh.get("y")) + h / 2}" rx="{w / 2}" ry="{h / 2}" {sf}/>')
        elif sh.tag == "RoundRectangle":
            body.append(f'<rect x="{x + num(sh.get("x"))}" y="{y + num(sh.get("y"))}" width="{sh.get("width")}" '
                        f'height="{sh.get("height")}" rx="{sh.get("cornerRadiusX")}" {sf}/>')
        else:
            raise ValueError(sh.tag)
    out.append(f'<g opacity="{a:.3f}">{"".join(body)}</g>')


def font_text(font, scope):
    """Text of one <Font> run."""
    def fmt(t):
        s = (t.text or "").strip()
        for p in t.findall("Parameter"):
            s = s.replace("%s", str(evaluate(p.get("expression"), scope)), 1)
        return s
    kids = list(font)
    if not kids:
        return (font.text or "").strip()
    k = kids[0]
    if k.tag == "Template":
        return fmt(k)
    if k.tag == "Upper":
        return fmt(k.find("Template")).upper()
    raise ValueError(k.tag)


def draw_text_box(x, y, w, h, runs, a):
    """runs: [(text, family, size, color, letterSpacing em)]. Centred both ways, as the format does."""
    size = runs[0][2]
    base = y + h / 2 + 0.3475 * size        # Jost: ascent 1.070, descent 0.375
    spans = ""
    for t, fam, sz, col, ls in runs:
        spans += (f'<tspan font-weight="{WEIGHT[fam]}" font-size="{sz}" fill="{col}"'
                  + (f' letter-spacing="{ls * sz}"' if ls else "") + f'>{t}</tspan>')
    shift = (runs[0][4] * size / 2) if runs[0][4] else 0   # trailing letter-space
    out.append(f'<text x="{x + w / 2 + shift}" y="{base}" text-anchor="middle" font-family="Jost" opacity="{a:.3f}">{spans}</text>')
    out.append(f'<!-- textbox {x} {y} {w} {h} -->')


def draw_part_text(el, ox, oy, alpha, scope):
    x, y, w, h = ox + num(el.get("x")), oy + num(el.get("y")), num(el.get("width")), num(el.get("height"))
    runs = []
    for fnt in el.find("Text").findall("Font"):
        c, _ = color(fnt.get("color"), scope)
        runs.append((font_text(fnt, scope), fnt.get("family"), num(fnt.get("size")), c, num(fnt.get("letterSpacing", 0))))
    draw_text_box(x, y, w, h, runs, alpha_of(el, alpha))


def image_uri(resource, tint):
    img = Image.open(f"{RES}/drawable/{resource}.png").convert("RGBA")
    if tint:
        r, g, b = (int(tint[i:i + 2], 16) for i in (1, 3, 5))
        px = img.load()
        for yy in range(img.height):
            for xx in range(img.width):
                pr, pg, pb, pa = px[xx, yy]
                px[xx, yy] = (pr * r // 255, pg * g // 255, pb * b // 255, pa)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), img.size


def draw_image(resource, x, y, w, h, tint, a, rotate=None):
    uri, size = image_uri(resource, tint)
    assert size == (int(w), int(h)), f"{resource}: image {size} != box {(w, h)}"
    tr = f' transform="rotate({rotate[0]:.4f} {rotate[1]:.4f} {rotate[2]:.4f})"' if rotate else ""
    out.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{uri}" opacity="{a:.3f}"{tr}/>')


def draw_part_image(el, ox, oy, alpha, scope):
    res = el.find("Image").get("resource")
    if res.startswith("["):
        return
    tint = color(el.get("tintColor"), scope)[0] if el.get("tintColor") else None
    draw_image(res, ox + num(el.get("x")), oy + num(el.get("y")), num(el.get("width")), num(el.get("height")), tint, alpha_of(el, alpha))


def draw_clock(el, ox, oy, alpha, scope):
    a = alpha_of(el, alpha)
    h, m, s = TIME
    angles = {"HourHand": ((h % 12) + m / 60 + s / 3600) * 30, "MinuteHand": m * 6 + s / 10, "SecondHand": s * 6}
    for hand in el:
        if hand.tag not in angles:
            continue
        x, y, w, hh = (num(hand.get(k)) for k in ("x", "y", "width", "height"))
        px, py = x + w * num(hand.get("pivotX")), y + hh * num(hand.get("pivotY"))
        assert abs(px - 233) < 0.01 and abs(py - 233) < 0.01, f"{hand.get('resource')} pivot {(px, py)}"
        tint = color(hand.get("tintColor"), scope)[0] if hand.get("tintColor") else None
        draw_image(hand.get("resource"), ox + x, oy + y, w, hh, tint, a * num(hand.get("alpha", 255)) / 255, (angles[hand.tag], ox + px, oy + py))


def draw_digital(el, ox, oy, alpha, scope):
    a = alpha_of(el, alpha)
    x, y = ox + num(el.get("x")), oy + num(el.get("y"))
    for tt in el.findall("TimeText"):
        assert tt.get("format") == "h:mm"
        fnt = tt.find("Font")
        c, _ = color(fnt.get("color"), scope)
        h, m, _s = TIME
        draw_text_box(x + num(tt.get("x")), y + num(tt.get("y")), num(tt.get("width")), num(tt.get("height")),
                      [(f"{(h - 1) % 12 + 1}:{m:02d}", fnt.get("family"), num(fnt.get("size")), c, 0)], a)


def walk(parent, ox, oy, alpha, scope):
    for el in parent:
        t = el.tag
        if t in ("Variant", "Metadata", "UserConfigurations", "DefaultProviderPolicy", "BoundingRoundBox", "Transform"):
            continue
        if t == "Group":
            walk(el, ox + num(el.get("x")), oy + num(el.get("y")), alpha_of(el, alpha), scope)
        elif t == "BooleanConfiguration":
            for opt in el.findall("BooleanOption"):
                if opt.get("id") == CONFIG[el.get("id")]:
                    walk(opt, ox, oy, alpha, scope)
        elif t == "Condition":
            names = {e.get("name"): e.text for e in el.find("Expressions")}
            for branch in el:
                if branch.tag == "Compare" and evaluate(names[branch.get("expression")], scope):
                    walk(branch, ox, oy, alpha, scope)
                    break
                if branch.tag == "Default":
                    walk(branch, ox, oy, alpha, scope)
        elif t == "ComplicationSlot":
            kind, data = SLOTS.get(el.get("slotId"), ("EMPTY", {}))
            for comp in el.findall("Complication"):
                if comp.get("type") == kind:
                    out.append(f'<!-- slot {el.get("slotId")} {el.get("x")} {el.get("y")} {el.get("width")} {el.get("height")} -->')
                    walk(comp, ox + num(el.get("x")), oy + num(el.get("y")), alpha_of(el, alpha), {**scope, **data})
        elif t == "PartDraw":
            draw_part_draw(el, ox, oy, alpha, scope)
        elif t == "PartText":
            draw_part_text(el, ox, oy, alpha, scope)
        elif t == "PartImage":
            draw_part_image(el, ox, oy, alpha, scope)
        elif t == "AnalogClock":
            draw_clock(el, ox, oy, alpha, scope)
        elif t == "DigitalClock":
            draw_digital(el, ox, oy, alpha, scope)
        else:
            raise ValueError(f"unhandled element {t}")


root = ET.parse(f"{RES}/raw/watchface.xml").getroot()
walk(root.find("Scene"), 0, 0, 1.0, DATA)
svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 466 466">'
       '<defs><clipPath id="c"><circle cx="233" cy="233" r="233"/></clipPath></defs>'
       '<g clip-path="url(#c)"><rect width="466" height="466" fill="#000"/>' + "".join(out).replace("href=", "xlink:href=") + "</g></svg>")
scale = 4
subprocess.run(["rsvg-convert", "-w", str(466 * scale), "-h", str(466 * scale), "-o", OUT], input=svg.encode(), check=True)
print("rendered", OUT, "ambient" if AMBIENT else "active", OVERRIDES or "")
