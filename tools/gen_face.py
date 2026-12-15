"""Indigo Ana-Digi, "integrated ring" design: one source of truth for the watch face.

Writes, from the same geometry:
  - res/raw/watchface.xml        (Watch Face Format v2)
  - res/drawable/hand_*.png      (hands, their black edges and the always-on outlines)
  - res/drawable/icon_*.png      (battery, steps, heart, thermometer)
  - res/drawable/preview.png     (watch-face picker preview)
  - <out>/preview-active.svg, preview-aod.svg, preview-sheet.png, svg-body.txt

Usage:  python3 tools/gen_face.py watchface/src/main/res <out_dir>
Needs:  rsvg-convert (librsvg) on PATH, and the Jost fonts installed for the previews.

All geometry is in 466-px dial units (the OnePlus Watch 3's native resolution), centre (233, 233).
Angles follow the Watch Face Format: 0 = 12 o'clock, clockwise.
"""
import math
import os
import subprocess
import sys

RES, OUT = sys.argv[1], sys.argv[2]
C = 233

# ======================================================================================
# Geometry
# ======================================================================================
R_TICK0, R_TICK1 = 216, 222              # minute ticks
R_CARD0 = 210                            # cardinal ticks (12 / 3 / 6 / 9) start here
R_MARK0, R_MARK1 = 194, 220              # hour markers
R_RING = 150                             # gauge ring radius
RING_W, RING_GLOW = 7, 15                # ring stroke and its halo
MIN_SWEEP = 0.01                         # degrees: keeps every fill arc well-defined
R_NUM_OUT = 189                          # outer edge shared by 12 / 6 / 9 and the digital window

# Four gauges on one ring: (start, end, +1 fills clockwise from start / -1 fills back from end).
# Each fills away from the 3-9 axis, so the four mirror each other.
SEG = {"battery": (285, 345, 1), "steps": (15, 75, -1), "heart": (105, 165, 1), "weather": (195, 255, -1)}

# Value + icon clusters, exact mirrors about both axes.
DX = 65                                  # cluster centre line, from the vertical axis
DY_VAL, DY_ICON = 57, 86                 # value centre / icon centre, from the horizontal axis
VAL, ICON = 30, 26                       # value font size, icon size
CAP = 0.700                              # Jost cap / digit height, em
XL, XR = C - DX, C + DX
QUAD = {  # value centre (x, y), icon top-left (x, y)
    "battery": ((XL, C - DY_VAL), (XL - ICON // 2, int(C - DY_ICON - ICON / 2))),
    "steps": ((XR, C - DY_VAL), (XR - ICON // 2, int(C - DY_ICON - ICON / 2))),
    "heart": ((XR, C + DY_VAL), (XR - ICON // 2, int(C + DY_ICON - ICON / 2))),
    "weather": ((XL, C + DY_VAL), (XL - ICON // 2, int(C + DY_ICON - ICON / 2))),
}
VBOX_W = 120                             # value text box width (text is centred in it)

# Digital window at 3 o'clock.
WX0, WX1, WY0, WY1 = 298, C + R_NUM_OUT, C - 20, C + 20
DIV = 342
DAY, DATE, TIME, AOD_TEXT = 13, 17, 28, 14
DAY_BOX_W, TIME_BOX_W = 56, 88           # text boxes are wider than their slot of the window: room to spare, never clipped
PAD = (40 - DAY * CAP - DATE * CAP) / 3  # equal space above, between and below day and date

# Hands: name -> (box width, tip y, tail y, core width, halo width or None)
HANDS = {
    "hour": (22, C - 118, C + 20, 10, 20),     # ends inside the ring so its glow never touches it
    "minute": (16, C - 208, C + 24, 6, 15),    # reaches the minute track
    "second": (6, C - 219, C + 34, 1.4, None),
}
EDGE = {"hour": 16, "minute": 12, "second": 4.5}   # black edge under each hand
AOD_HANDS = {"hour": (14, 10), "minute": (10, 6.5)}  # box width, outline width

# Preview state: hands sit clear of every value, icon and numeral.
PV_H, PV_M, PV_S = 9, 26, 34
PV = {"battery": 0.72, "steps": 0.62, "heart": (64 - 40) / 140, "weather": 0.636}

# ======================================================================================
# Colors
# ======================================================================================
THEME = "[CONFIGURATION.theme.0]"
C_VALUE, C_NUM, C_LABEL, C_DAY = "EEF0FF", "DDE0FF", "A9AEF5", "B4B9F8"
C_TRACK, C_WINDOW, C_DIVIDER = "1C1F52", "06071A", "2A2D6E"
C_AOD_MARK, C_AOD_TEXT = "716FFF", "6A70CF"


def f(n):
    return f"{n:.2f}".rstrip("0").rstrip(".")


def pt(deg, r, cx=C, cy=C):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def hand_box(name, aod=False):
    """x, y, width, height and pivotY of a hand image (pivotX is always 0.5)."""
    w, tip, tail, core, halo = HANDS[name]
    if aod:
        w, core = AOD_HANDS[name]
        top, bottom = math.floor(tip - core / 2 - 2), math.ceil(tail + core / 2 + 2)
    else:
        reach = max(core, halo or 0, EDGE[name]) / 2
        top, bottom = math.floor(tip - reach), math.ceil(tail + reach)
    h = bottom - top
    return dict(x=C - w // 2, y=top, w=w, h=h, pivot=round((C - top) / h, 6), tip=tip - top, tail=tail - top, core=core)


# ======================================================================================
# Raster assets (rendered from SVG with rsvg-convert)
# ======================================================================================
def rsvg(svg, path, w, h):
    subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), "-o", path], input=svg.encode(), check=True)


def svg_wrap(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'


def make_hands():
    for name, (w, tip, tail, core, halo) in HANDS.items():
        b = hand_box(name)
        x = b["w"] / 2
        ln = f'x1="{x}" y1="{b["tip"]}" x2="{x}" y2="{b["tail"]}" stroke-linecap="round"'
        main = (f'<line {ln} stroke="#fff" stroke-opacity="0.18" stroke-width="{halo}"/>' if halo else "")
        main += f'<line {ln} stroke="#fff" stroke-width="{core}"/>'
        rsvg(svg_wrap(b["w"], b["h"], main), f"{RES}/drawable/hand_{name}.png", b["w"], b["h"])
        edge = f'<line {ln} stroke="#000" stroke-width="{EDGE[name]}"/>'
        rsvg(svg_wrap(b["w"], b["h"], edge), f"{RES}/drawable/hand_{name}_edge.png", b["w"], b["h"])
    for name in AOD_HANDS:
        b = hand_box(name, aod=True)
        core = b["core"]
        body = (f'<rect x="{(b["w"] - core) / 2 + 0.75}" y="{b["tip"] - core / 2 + 0.75}" width="{core - 1.5}" '
                f'height="{b["tail"] - b["tip"] + core - 1.5}" rx="{(core - 1.5) / 2}" fill="none" stroke="#fff" stroke-width="1.5"/>')
        rsvg(svg_wrap(b["w"], b["h"], body), f"{RES}/drawable/hand_{name}_aod.png", b["w"], b["h"])


ICON_PATHS = {  # drawn on a 24-unit grid, 2-unit round strokes, optically centred
    "battery": ('<rect x="2.25" y="6.5" width="17" height="11" rx="2.5"/><path d="M 21.75 10 L 21.75 14"/>'
                '<rect x="4.75" y="9" width="8.5" height="6" rx="1" fill="INK" stroke="none"/>'),
    "steps": ('<path d="M 7 3 C 4.6 3 3.6 5.4 3.6 8.2 C 3.6 11 4.6 12.8 7 12.8 C 9.4 12.8 10.4 11 10.4 8.2 C 10.4 5.4 9.4 3 7 3 Z"/>'
              '<path d="M 5 15.6 L 9 15.6 L 9 16.8 A 2 2 0 0 1 5 16.8 Z"/>'
              '<path d="M 17 5.4 C 14.6 5.4 13.6 7.8 13.6 10.6 C 13.6 13.4 14.6 15.2 17 15.2 C 19.4 15.2 20.4 13.4 20.4 10.6 C 20.4 7.8 19.4 5.4 17 5.4 Z"/>'
              '<path d="M 15 18 L 19 18 L 19 19.2 A 2 2 0 0 1 15 19.2 Z"/>'),
    "heart": '<path d="M 12 19.2 C 12 19.2 4 14.4 4 9 A 4.2 4.2 0 0 1 12 7 A 4.2 4.2 0 0 1 20 9 C 20 14.4 12 19.2 12 19.2 Z"/>',
    "weather": ('<path d="M 10.2 5 A 1.8 1.8 0 0 1 13.8 5 L 13.8 13.4 A 4 4 0 1 1 10.2 13.4 Z"/>'
                '<circle cx="12" cy="17" r="1.5" fill="INK" stroke="none"/><path d="M 12 9.5 L 12 15.5"/>'),
}


def icon_group(name, ink, x=0, y=0):
    return (f'<g transform="translate({f(x)} {f(y)}) scale({f(ICON / 24)})" fill="none" stroke="{ink}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICON_PATHS[name].replace("INK", ink)}</g>')


def make_icons():
    for name in ICON_PATHS:
        rsvg(svg_wrap(ICON, ICON, icon_group(name, "#fff")), f"{RES}/drawable/icon_{name}.png", ICON, ICON)


# ======================================================================================
# Watch Face Format XML
# ======================================================================================
def line(deg, r0, r1, color, th, ind):
    (x0, y0), (x1, y1) = pt(deg, r0), pt(deg, r1)
    return (f'{ind}<Line startX="{f(x0)}" startY="{f(y0)}" endX="{f(x1)}" endY="{f(y1)}">'
            f'<Stroke color="{color}" thickness="{th}" cap="ROUND"/></Line>')


def arc(start, end, color, th, transform=None, cx=C, cy=C):
    t = f'<Transform target="{transform[0]}" value="{transform[1]}"/>' if transform else ""
    d = 2 * R_RING
    return (f'<Arc centerX="{cx}" centerY="{cy}" width="{d}" height="{d}" startAngle="{start}" endAngle="{end}">'
            f'<Stroke color="{color}" thickness="{th}" cap="ROUND"/>{t}</Arc>')


def cdata(s):
    return f"<![CDATA[{s}]]>"


def tmpl(fmt, *exprs):
    return f'<Template>{cdata(fmt)}{"".join(f"""<Parameter expression="{e}"/>""" for e in exprs)}</Template>'


def font(family, size, color, inner, spacing=None):
    ls = f' letterSpacing="{spacing}"' if spacing else ""
    return f'<Font family="{family}" size="{size}" color="#FF{color}"{ls}>{inner}</Font>'


def text(x, y, w, h, runs, ind, extra=""):
    return (f'{ind}<PartText x="{x}" y="{y}" width="{w}" height="{h}"{extra}>\n'
            f'{ind}  <Text align="CENTER" ellipsis="TRUE" maxLines="1">{runs}</Text>\n'
            f'{ind}</PartText>')


def line_box(size):
    """Height of one line of Jost at this size (ascent 1.070 + descent 0.375 em), rounded up to even."""
    return 2 * math.ceil(1.445 * size / 2)


def text_centered(cx, cy, w, size, runs, ind, extra=""):
    """A one-line text box centred on (cx, cy). The box is exactly one line tall, so the text lands
    in the same place whether a renderer centres it in the box or starts it at the top. Jost's line
    box and its digits share a centre, so digits end up centred on cy."""
    h = line_box(size)
    return text(round(cx - w / 2), round(cy - h / 2), w, h, runs, ind, extra)


def condition(named_exprs, branches, default, ind):
    """named_exprs: [(name, expression)], branches: [(name, body)], default: body or None."""
    i2 = ind + "  "
    out = [f"{ind}<Condition>", f"{i2}<Expressions>"]
    out += [f'{i2}  <Expression name="{n}">{cdata(e)}</Expression>' for n, e in named_exprs]
    out += [f"{i2}</Expressions>"]
    for n, body in branches:
        out += [f'{i2}<Compare expression="{n}">', body, f"{i2}</Compare>"]
    if default:
        out += [f"{i2}<Default>", default, f"{i2}</Default>"]
    out += [f"{ind}</Condition>"]
    return "\n".join(out)


def fill(seg, fraction, ind, ox=0, oy=0, w=466, h=466):
    """Halo + core arc for one gauge. `fraction` is an expression from 0 to 1.
    The arc is never exactly zero-length (MIN_SWEEP), so an empty gauge is a dot at its origin,
    and if a transform ever fails the gauge shows that dot plus its track, never a full ring."""
    a0, a1, direction = seg
    if direction > 0:
        s0, s1, tr = a0, a0 + MIN_SWEEP, ("endAngle", f"{a0 + MIN_SWEEP} + ({fraction}) * 60")
    else:
        s0, s1, tr = a1 - MIN_SWEEP, a1, ("startAngle", f"{a1 - MIN_SWEEP} - ({fraction}) * 60")
    cx, cy = C - ox, C - oy
    return (f'{ind}<PartDraw x="0" y="0" width="{w}" height="{h}" alpha="51">\n'
            f'{ind}  {arc(s0, s1, THEME, RING_GLOW, tr, cx, cy)}\n'
            f'{ind}</PartDraw>\n'
            f'{ind}<PartDraw x="0" y="0" width="{w}" height="{h}">\n'
            f'{ind}  {arc(s0, s1, THEME, RING_W, tr, cx, cy)}\n'
            f'{ind}</PartDraw>')


def value_text(name, runs, ind, ox=0, oy=0, shift=0):
    (vx, vy), _ = QUAD[name]
    return text_centered(vx - ox + shift, vy - oy, VBOX_W, VAL, runs, ind)


def icon_image(name, resource, ind, ox=0, oy=0):
    _, (ix, iy) = QUAD[name]
    return (f'{ind}<PartImage x="{ix - ox}" y="{iy - oy}" width="{ICON}" height="{ICON}" tintColor="#FF{C_LABEL}">'
            f'<Image resource="{resource}"/></PartImage>')


def val_font(inner):
    return font("jost_regular", VAL, C_VALUE, inner)


def builtin(name, body):
    """A built-in gauge, shown while its setting is on and hidden in always-on mode."""
    return (f'    <BooleanConfiguration id="{name}">\n'
            f'      <BooleanOption id="TRUE">\n'
            f'        <Group name="{name}Gauge" x="0" y="0" width="466" height="466">\n'
            f'          <Variant mode="AMBIENT" target="alpha" value="0"/>\n'
            f'{body}\n'
            f'        </Group>\n'
            f'      </BooleanOption>\n'
            f'    </BooleanConfiguration>')


I = "          "   # indent inside a built-in gauge group

# ---- built-in gauges -----------------------------------------------------------------
battery = builtin("battery", "\n".join([
    fill(SEG["battery"], "clamp([BATTERY_PERCENT], 0, 100) * 0.01", I),
    value_text("battery", val_font(tmpl("%s", "[BATTERY_PERCENT]")) + val_font(cdata("%")), I),
    icon_image("battery", "icon_battery", I),
]))

steps = builtin("steps", "\n".join([
    fill(SEG["steps"], "clamp([STEP_PERCENT], 0, 100) * 0.01", I),
    value_text("steps", val_font(tmpl("%s", "[STEP_COUNT]")), I),
    icon_image("steps", "icon_steps", I),
]))

T, T_LO, T_HI = "[WEATHER.TEMPERATURE]", "[WEATHER.DAYS.0.TEMPERATURE_LOW]", "[WEATHER.DAYS.0.TEMPERATURE_HIGH]"
weather = builtin("weather", "\n".join([
    condition([("rangeReady", f"[WEATHER.IS_AVAILABLE] && [WEATHER.DAYS.0.IS_AVAILABLE] && ({T_HI} > {T_LO})")],
              [("rangeReady", fill(SEG["weather"], f"(clamp({T}, {T_LO}, {T_HI}) - {T_LO}) * 1.0 / ({T_HI} - {T_LO})", I + "    "))],
              None, I),
    # The degree sign hangs: the box is shifted so the digits sit on the cluster's centre line.
    condition([("tempReady", "[WEATHER.IS_AVAILABLE]")],
              [("tempReady", value_text("weather", val_font(tmpl("%s°", T)), I + "    ", shift=4))],
              value_text("weather", val_font(cdata("--")), I + "    "), I),
    icon_image("weather", "icon_weather", I),
]))

# ---- complication slots -----------------------------------------------------------------
# Heart rate is a complication on purpose: the watch's own heart-rate service supplies it on its
# own schedule, so this face never switches the heart-rate sensor on. The other three slots are
# empty spares for when a built-in gauge is switched off.
SLOT_W, SLOT_H, SLOT_M = 154, 132, 76
SLOT_POS = {"battery": (SLOT_M, SLOT_M), "steps": (466 - SLOT_M - SLOT_W, SLOT_M),
            "heart": (466 - SLOT_M - SLOT_W, 466 - SLOT_M - SLOT_H), "weather": (SLOT_M, 466 - SLOT_M - SLOT_H)}
RANGED = ("(clamp([COMPLICATION.RANGED_VALUE_VALUE], [COMPLICATION.RANGED_VALUE_MIN], [COMPLICATION.RANGED_VALUE_MAX]) "
          "- [COMPLICATION.RANGED_VALUE_MIN]) / ([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN])")
GOAL = "clamp([COMPLICATION.GOAL_PROGRESS_VALUE] / [COMPLICATION.GOAL_PROGRESS_TARGET_VALUE], 0, 1)"
BPM_LO, BPM_HI = 40, 180                 # heart-rate arc scale when the complication gives only a number
BPM = f"(clamp(round([COMPLICATION.TEXT]), {BPM_LO}, {BPM_HI}) - {BPM_LO}) / {BPM_HI - BPM_LO}.0"


def slot(slot_id, name, provider="EMPTY", provider_type="EMPTY", own_icon=None, text_arc=None):
    ox, oy = SLOT_POS[name]
    i2, i3 = "      ", "        "

    def content():
        value = value_text(name, val_font(tmpl("%s", "[COMPLICATION.TEXT]")), i3, ox, oy)
        if own_icon:
            return value + "\n" + icon_image(name, own_icon, i3, ox, oy)
        return value + "\n" + condition(
            [("hasIcon", "[COMPLICATION.MONOCHROMATIC_IMAGE] != null")],
            [("hasIcon", icon_image(name, "[COMPLICATION.MONOCHROMATIC_IMAGE]", i3 + "    ", ox, oy))], None, i3)

    def guarded(expr_name, guard, fraction):
        return condition([(expr_name, guard)],
                         [(expr_name, fill(SEG[name], fraction, i3 + "    ", ox, oy, SLOT_W, SLOT_H))], None, i3)

    short = [fill(SEG[name], text_arc, i3, ox, oy, SLOT_W, SLOT_H)] if text_arc else []
    return "\n".join([
        f'    <ComplicationSlot slotId="{slot_id}" displayName="slot_{name}" x="{ox}" y="{oy}" width="{SLOT_W}" height="{SLOT_H}"',
        f'        supportedTypes="RANGED_VALUE GOAL_PROGRESS SHORT_TEXT EMPTY" isCustomizable="TRUE">',
        f'{i2}<DefaultProviderPolicy defaultSystemProvider="{provider}" defaultSystemProviderType="{provider_type}"/>',
        f'{i2}<BoundingRoundBox x="0" y="0" width="{SLOT_W}" height="{SLOT_H}" cornerRadius="24"/>',
        f'{i2}<Variant mode="AMBIENT" target="alpha" value="0"/>',
        f'{i2}<Complication type="RANGED_VALUE">',
        guarded("rangeOk", "[COMPLICATION.RANGED_VALUE_MAX] > [COMPLICATION.RANGED_VALUE_MIN]", RANGED),
        content(),
        f'{i2}</Complication>',
        f'{i2}<Complication type="GOAL_PROGRESS">',
        guarded("goalOk", "[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE] > 0", GOAL),
        content(),
        f'{i2}</Complication>',
        f'{i2}<Complication type="SHORT_TEXT">',
        *short,
        content(),
        f'{i2}</Complication>',
        f'    </ComplicationSlot>',
    ])


# ---- dial furniture ----------------------------------------------------------------------
ticks = "\n".join(line(i * 6, R_TICK0, R_TICK1, THEME, 1, "        ") for i in range(60) if i % 5)
cardinals = "\n".join(line(d, R_CARD0, R_TICK1, THEME, 2.2, "        ") for d in (0, 90, 180, 270))
HOURS = (1, 2, 4, 5, 7, 8, 10, 11)
marker_glow = "\n".join(line(h * 30, R_MARK0, R_MARK1, THEME, 12, "        ") for h in HOURS)
marker_core = "\n".join(line(h * 30, R_MARK0, R_MARK1, THEME, 4.5, "        ") for h in HOURS)
track = "\n".join("        " + arc(a0, a1, f"#FF{C_TRACK}", RING_W) for a0, a1, _ in SEG.values())
aod_marks = "\n".join(line(h * 30, 196, 214, f"#8C{C_AOD_MARK}", 2.5, "        ") for h in range(12))

NUM, NUM_INK_H = 40, 28.4                          # numeral size, and the ink height of "12" / "9" at that size
num = lambda s: font("jost_light", NUM, C_NUM, cdata(s))
numerals = "\n".join([
    text_centered(232, C - R_NUM_OUT + NUM_INK_H / 2, 100, NUM, num("12"), "      "),
    text_centered(233, C + R_NUM_OUT - NUM_INK_H / 2, 100, NUM, num("6"), "      "),
    text_centered(C - R_NUM_OUT + 9.2, C, 100, NUM, num("9"), "      "),
])

# Day and date. Sizes are whole pixels: the first version's 8.5 px weekday was the one label
# that did not show on the watch.
day_cx, day_cy = (WX0 + DIV) / 2, WY0 + PAD + DAY * CAP / 2
date_cy = WY0 + 2 * PAD + DAY * CAP + DATE * CAP / 2
upper = lambda fmt, *e: f"<Upper>{tmpl(fmt, *e)}</Upper>"
weekday = text_centered(day_cx, day_cy, DAY_BOX_W, DAY,
                        font("jost_medium", DAY, C_DAY, upper("%s", "[DAY_OF_WEEK_S]"), spacing=0.1), "      ")
aod_cx = (WX0 + WX1) / 2
aod_date = text_centered(aod_cx, C, WX1 - WX0, AOD_TEXT,
                         font("jost_medium", AOD_TEXT, C_AOD_TEXT, upper("%s %s", "[DAY_OF_WEEK_S]", "[DAY]"), spacing=0.16), "      ")


def hand_el(tag, name, ind, variant="", tint=True, alpha=None, inner=""):
    b = hand_box(name, aod=(variant == "_aod"))
    attrs = (f'resource="hand_{name}{variant}" x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" '
             f'pivotX="0.5" pivotY="{b["pivot"]}"')
    if tint:
        attrs += f' tintColor="{THEME}"'
    if alpha is not None:
        attrs += f' alpha="{alpha}"'
    return f"{ind}<{tag} {attrs}>{inner}</{tag}>" if inner else f"{ind}<{tag} {attrs}/>"


TICK = '<Tick strength="0" duration="0.1"/>'

xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
  Indigo Ana-Digi ("integrated ring"): analog-digital face for the OnePlus Watch 3
  (Wear OS 5, Watch Face Format v2). Canvas is 466 x 466, the watch's native resolution.
  Generated by tools/gen_face.py: edit that script, not this file.

  Battery choices:
   - True-black dial, so unused OLED pixels stay off.
   - Battery, steps and temperature read values the watch already tracks. Heart rate comes
     from the watch's own heart-rate complication, so this face never runs the sensor itself.
   - The minute hand steps once a minute. The seconds hand is a setting, ticks once a second
     (no sweep) and is never drawn in always-on mode.
   - Vector shapes, two small subset fonts, and small images for the hands and icons only.
   - Always-on shows outlined hands, 12 dim markers and the date: everything else is hidden.
-->
<WatchFace width="466" height="466" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="{PV_H:02d}:{PV_M:02d}:{PV_S:02d}"/>

  <UserConfigurations>
    <ColorConfiguration id="theme" displayName="theme_label" screenReaderText="theme_label" defaultValue="0">
      <ColorOption id="0" displayName="theme_teal" colors="#22D3EE"/>
      <ColorOption id="1" displayName="theme_turquoise" colors="#40E0D0"/>
      <ColorOption id="2" displayName="theme_aqua" colors="#3FF2C6"/>
      <ColorOption id="3" displayName="theme_periwinkle" colors="#8C9BFF"/>
    </ColorConfiguration>
    <BooleanConfiguration id="seconds" displayName="seconds_label" screenReaderText="seconds_label" defaultValue="TRUE"/>
    <BooleanConfiguration id="battery" displayName="battery_label" screenReaderText="battery_label" defaultValue="TRUE"/>
    <BooleanConfiguration id="steps" displayName="steps_label" screenReaderText="steps_label" defaultValue="TRUE"/>
    <BooleanConfiguration id="weather" displayName="weather_label" screenReaderText="weather_label" defaultValue="TRUE"/>
  </UserConfigurations>

  <Scene backgroundColor="#FF000000">

    <!-- ===== Minute track: 48 hairline ticks + 4 cardinal ticks ===== -->
    <Group name="ticks" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="466" height="466" alpha="140">
{ticks}
      </PartDraw>
      <PartDraw x="0" y="0" width="466" height="466">
{cardinals}
      </PartDraw>
    </Group>

    <!-- ===== Hour markers (halo + core), skipping 12, 3, 6 and 9 ===== -->
    <Group name="markers" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="466" height="466" alpha="46">
{marker_glow}
      </PartDraw>
      <PartDraw x="0" y="0" width="466" height="466">
{marker_core}
      </PartDraw>
    </Group>

    <!-- ===== Numerals 12, 6, 9 (outer edges on one circle with the digital window) ===== -->
    <Group name="numerals" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{numerals}
    </Group>

    <!-- ===== Gauge ring: the four dim tracks ===== -->
    <Group name="ringTrack" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="466" height="466">
{track}
      </PartDraw>
    </Group>

    <!-- ===== Built-in gauges: each can be switched off in Customize ===== -->
{battery}
{steps}
{weather}

    <!-- ===== Complication slots =====
         Slot 2 is heart rate: the watch's own heart-rate complication, drawn in this face's style.
         Slots 0, 1 and 3 are empty spares: switch the matching built-in gauge off before using one. -->
{slot(0, "battery")}
{slot(1, "steps")}
{slot(2, "heart", "HEART_RATE", "SHORT_TEXT", own_icon="icon_heart", text_arc=BPM)}
{slot(3, "weather")}

    <!-- ===== Digital window at 3 o'clock: day, date, time ===== -->
    <Group name="window" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}">
        <RoundRectangle x="0" y="0" width="{WX1 - WX0}" height="{WY1 - WY0}" cornerRadiusX="11" cornerRadiusY="11">
          <Fill color="#FF{C_WINDOW}"/>
        </RoundRectangle>
      </PartDraw>
      <PartDraw x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" alpha="153">
        <RoundRectangle x="0.6" y="0.6" width="{WX1 - WX0 - 1.2}" height="{WY1 - WY0 - 1.2}" cornerRadiusX="10.5" cornerRadiusY="10.5">
          <Stroke color="{THEME}" thickness="1.25"/>
        </RoundRectangle>
      </PartDraw>
{weekday}
{text_centered(day_cx, date_cy, DAY_BOX_W, DATE, font("jost_regular", DATE, C_NUM, tmpl("%s", "[DAY]")), "      ")}
      <PartDraw x="{DIV - 1}" y="{WY0 + 8}" width="2" height="{WY1 - WY0 - 16}">
        <Line startX="1" startY="0" endX="1" endY="{WY1 - WY0 - 16}"><Stroke color="#FF{C_DIVIDER}" thickness="1"/></Line>
      </PartDraw>
      <DigitalClock x="{(DIV + WX1 - TIME_BOX_W) // 2}" y="{C - line_box(TIME) // 2}" width="{TIME_BOX_W}" height="{line_box(TIME)}">
        <TimeText format="h:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="{TIME_BOX_W}" height="{line_box(TIME)}">
          <Font family="jost_regular" size="{TIME}" color="{THEME}"/>
        </TimeText>
      </DigitalClock>
    </Group>

    <!-- ===== Always-on layer: 12 dim markers + date ===== -->
    <Group name="aod" x="0" y="0" width="466" height="466" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartDraw x="0" y="0" width="466" height="466">
{aod_marks}
      </PartDraw>
{aod_date}
    </Group>

    <!-- ===== Hands: a black edge under each keeps them crisp over the ring ===== -->
    <AnalogClock x="0" y="0" width="466" height="466" alpha="255">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{hand_el("HourHand", "hour", "      ", "_edge", tint=False)}
{hand_el("HourHand", "hour", "      ")}
{hand_el("MinuteHand", "minute", "      ", "_edge", tint=False)}
{hand_el("MinuteHand", "minute", "      ")}
    </AnalogClock>
    <BooleanConfiguration id="seconds">
      <BooleanOption id="TRUE">
        <AnalogClock x="0" y="0" width="466" height="466" alpha="255">
          <Variant mode="AMBIENT" target="alpha" value="0"/>
{hand_el("SecondHand", "second", "          ", "_edge", tint=False, inner=TICK)}
{hand_el("SecondHand", "second", "          ", inner=TICK)}
        </AnalogClock>
      </BooleanOption>
    </BooleanConfiguration>
    <AnalogClock x="0" y="0" width="466" height="466" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{hand_el("HourHand", "hour", "      ", "_aod", alpha=204)}
{hand_el("MinuteHand", "minute", "      ", "_aod", alpha=204)}
    </AnalogClock>

    <!-- ===== Center cap ===== -->
    <Group name="cap" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="222" y="222" width="22" height="22">
        <Ellipse x="0.5" y="0.5" width="21" height="21"><Fill color="#FF000000"/></Ellipse>
        <Ellipse x="3" y="3" width="16" height="16"><Fill color="{THEME}"/></Ellipse>
        <Ellipse x="8.4" y="8.4" width="5.2" height="5.2"><Fill color="#FF000000"/></Ellipse>
      </PartDraw>
    </Group>
    <Group name="capAod" x="0" y="0" width="466" height="466" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartDraw x="225" y="225" width="16" height="16" alpha="204">
        <Ellipse x="1" y="1" width="14" height="14">
          <Fill color="#FF000000"/>
          <Stroke color="{THEME}" thickness="1.6"/>
        </Ellipse>
      </PartDraw>
    </Group>

  </Scene>
</WatchFace>
'''

# ======================================================================================
# Previews (same geometry, drawn as SVG)
# ======================================================================================
FONT = 'font-family="Jost, sans-serif"'


def spath(segments):
    return " ".join(f"M {f(a[0])} {f(a[1])} L {f(b[0])} {f(b[1])}" for a, b in segments)


def sarc(a0, a1):
    (x0, y0), (x1, y1) = pt(a0, R_RING), pt(a1, R_RING)
    return f"M {f(x0)} {f(y0)} A {R_RING} {R_RING} 0 {1 if a1 - a0 > 180 else 0} 1 {f(x1)} {f(y1)}"


def stext(x, y_centre, size, weight, fill_, s, spacing=None, ink_shift=0.0):
    """Text whose digits are vertically centred on y_centre."""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{f(x + ink_shift)}" y="{f(y_centre + size * CAP / 2)}" text-anchor="middle" {FONT} '
            f'font-weight="{weight}" font-size="{size}"{ls} fill="{fill_}">{s}</text>')


def shand(name, angle, accent, aod=False):
    w, tip, tail, core, halo = HANDS[name]
    if aod:
        core = AOD_HANDS[name][1]
        return (f'<g transform="rotate({f(angle)} 233 233)"><rect x="{f(C - core / 2 + 0.75)}" y="{f(tip - core / 2 + 0.75)}" '
                f'width="{f(core - 1.5)}" height="{f(tail - tip + core - 1.5)}" rx="{f((core - 1.5) / 2)}" fill="none" '
                f'stroke="{accent}" stroke-opacity="0.8" stroke-width="1.5"/></g>')
    ln = f'd="M 233 {tail} L 233 {tip}" stroke-linecap="round"'
    out = f'<g transform="rotate({f(angle)} 233 233)"><path {ln} stroke="#000000" stroke-width="{EDGE[name]}"/>'
    if halo:
        out += f'<path {ln} stroke="{accent}" stroke-opacity="0.18" stroke-width="{halo}"/>'
    return out + f'<path {ln} stroke="{accent}" stroke-width="{core}"/></g>'


hour_angle = ((PV_H % 12) + PV_M / 60 + PV_S / 3600) * 30
minute_angle = PV_M * 6 + PV_S / 10
second_angle = PV_S * 6


def svg_active(accent, time_color):
    fills = []
    for name, (a0, a1, d) in SEG.items():
        p = PV[name] * 60
        fills.append(sarc(a0, a0 + p) if d > 0 else sarc(a1 - p, a1))
    fills = " ".join(fills)
    tracks = " ".join(sarc(a0, a1) for a0, a1, _ in SEG.values())
    vals = {"battery": ("72%", 0), "steps": ("6248", 0), "heart": ("64", 0), "weather": ("48°", 4.15)}
    parts = [
        '<circle cx="233" cy="233" r="233" fill="#000000"></circle>',
        f'<path d="{spath((pt(i * 6, R_TICK0), pt(i * 6, R_TICK1)) for i in range(60) if i % 5)}" stroke="{accent}" stroke-opacity="0.55" stroke-width="1" stroke-linecap="round" fill="none"></path>',
        f'<path d="{spath((pt(d, R_CARD0), pt(d, R_TICK1)) for d in (0, 90, 180, 270))}" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" fill="none"></path>',
        f'<path d="{spath((pt(h * 30, R_MARK0), pt(h * 30, R_MARK1)) for h in HOURS)}" stroke="{accent}" stroke-opacity="0.18" stroke-width="12" stroke-linecap="round" fill="none"></path>',
        f'<path d="{spath((pt(h * 30, R_MARK0), pt(h * 30, R_MARK1)) for h in HOURS)}" stroke="{accent}" stroke-width="4.5" stroke-linecap="round" fill="none"></path>',
        stext(232, C - R_NUM_OUT + NUM_INK_H / 2, 40, 300, f"#{C_NUM}", "12", ink_shift=0.2),
        stext(233, C + R_NUM_OUT - NUM_INK_H / 2, 40, 300, f"#{C_NUM}", "6"),
        stext(C - R_NUM_OUT + 9.2, C, 40, 300, f"#{C_NUM}", "9"),
        f'<path d="{tracks}" fill="none" stroke="#{C_TRACK}" stroke-width="{RING_W}" stroke-linecap="round"></path>',
        f'<path d="{fills}" fill="none" stroke="{accent}" stroke-opacity="0.2" stroke-width="{RING_GLOW}" stroke-linecap="round"></path>',
        f'<path d="{fills}" fill="none" stroke="{accent}" stroke-width="{RING_W}" stroke-linecap="round"></path>',
    ]
    for name, ((vx, vy), (ix, iy)) in QUAD.items():
        s, shift = vals[name]
        parts.append(stext(vx, vy, VAL, 400, f"#{C_VALUE}", s, ink_shift=shift))
        parts.append(icon_group(name, f"#{C_LABEL}", ix, iy))
    parts += [
        f'<rect x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" rx="11" fill="#{C_WINDOW}" stroke="{accent}" stroke-opacity="0.6" stroke-width="1.25"></rect>',
        stext(day_cx, day_cy, DAY, 500, f"#{C_DAY}", "TUE", spacing=1.3, ink_shift=0.65),
        stext(day_cx, date_cy, DATE, 400, f"#{C_NUM}", "15"),
        f'<path d="M {DIV} {WY0 + 8} L {DIV} {WY1 - 8}" stroke="#{C_DIVIDER}" stroke-width="1"></path>',
        stext((DIV + WX1) / 2, C, TIME, 400, time_color, f"{PV_H}:{PV_M:02d}"),
        shand("hour", hour_angle, time_color), shand("minute", minute_angle, time_color), shand("second", second_angle, time_color),
        '<circle cx="233" cy="233" r="10.5" fill="#000000"></circle>',
        f'<circle cx="233" cy="233" r="8" fill="{time_color}"></circle>',
        '<circle cx="233" cy="233" r="2.6" fill="#000000"></circle>',
    ]
    return "\n".join(p.replace("/>", "></path>") if p.startswith("<path") and p.endswith("/>") else p for p in parts)


def svg_aod(accent):
    parts = [
        '<circle cx="233" cy="233" r="233" fill="#000000"></circle>',
        f'<path d="{spath((pt(h * 30, 196), pt(h * 30, 214)) for h in range(12))}" stroke="#{C_AOD_MARK}" stroke-opacity="0.55" stroke-width="2.5" stroke-linecap="round" fill="none"></path>',
        stext(aod_cx, C, AOD_TEXT, 500, f"#{C_AOD_TEXT}", "TUE 15", spacing=2.24, ink_shift=1.12),
        shand("hour", hour_angle, accent, aod=True), shand("minute", minute_angle, accent, aod=True),
        f'<circle cx="233" cy="233" r="7" fill="#000000" stroke="{accent}" stroke-opacity="0.8" stroke-width="1.6"></circle>',
    ]
    return "\n".join(parts)


def dial_svg(body, clip=True):
    inner = f'<defs><clipPath id="c"><circle cx="233" cy="233" r="233"/></clipPath></defs><g clip-path="url(#c)">{body}</g>' if clip else body
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 466 466">{inner}</svg>'


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with open(f"{RES}/raw/watchface.xml", "w") as fh:
        fh.write(xml)
    make_hands()
    make_icons()
    teal = "#22D3EE"
    active, aod = svg_active(teal, teal), svg_aod(teal)
    with open(f"{OUT}/svg-body.txt", "w") as fh:          # for design mockups: colors as placeholders
        fh.write(svg_active("ACCENT", "TIMECOLOR"))
    with open(f"{OUT}/preview-active.svg", "w") as fh:
        fh.write(dial_svg(active))
    with open(f"{OUT}/preview-aod.svg", "w") as fh:
        fh.write(dial_svg(aod))
    rsvg(dial_svg(active, clip=False), f"{RES}/drawable/preview.png", 466, 466)
    sheet = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 600"><rect width="1100" height="600" fill="#0C0C12"/>'
             + "".join(f'<circle cx="{x + 233}" cy="273" r="247" fill="#1A1B24"/><svg x="{x}" y="40" width="466" height="466" viewBox="0 0 466 466">'
                       f'<defs><clipPath id="c{i}"><circle cx="233" cy="233" r="233"/></clipPath></defs><g clip-path="url(#c{i})">{b}</g></svg>'
                       f'<text x="{x + 233}" y="572" text-anchor="middle" {FONT} font-weight="400" font-size="24" fill="#C9CCE8">{lab}</text>'
                       for i, (x, b, lab) in enumerate(((56, active, "Active"), (578, aod, "Always-on"))))
             + "</svg>")
    rsvg(sheet, f"{OUT}/preview-sheet.png", 2200, 1200)
    print("wrote watchface.xml:", len(xml.splitlines()), "lines")
    for n in HANDS:
        print("hand", n, hand_box(n))
    for n in AOD_HANDS:
        print("aod ", n, hand_box(n, aod=True))
