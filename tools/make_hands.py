"""White hand images for tinting (WFF tintColor recolors them to the theme color).

Geometry is in 466-px dial units with the pivot at (233, 233). Each image is
cropped tight around its hand; the XML places it with x/y/width/height/pivot.
"""
import sys
import cairocffi as cairo

OUT = sys.argv[1]
C = 233

def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    return s, ctx

def stroke_line(ctx, x, y0, y1, width, alpha=1.0, clear=False):
    ctx.save()
    if clear:
        ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.set_source_rgba(1, 1, 1, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x, y0)
    ctx.line_to(x, y1)
    ctx.stroke()
    ctx.restore()

specs = {}

def hand(name, w, top, tip, tail, core, halo=None, outline=None):
    """top = dial y of the image's top edge; tip/tail = dial y of the hand ends."""
    h_px = int(round((tail - top) + (max(core, halo or 0) / 2) + 0.5))
    s, ctx = surface(w, h_px)
    x = w / 2
    y0, y1 = tip - top, tail - top
    if halo:
        stroke_line(ctx, x, y0, y1, halo, alpha=0.18)
    stroke_line(ctx, x, y0, y1, core)
    if outline:
        stroke_line(ctx, x, y0, y1, core - 2 * outline, clear=True)
    s.write_to_png(f"{OUT}/{name}.png")
    specs[name] = dict(x=C - w / 2, y=top, width=w, height=h_px, pivotY=round((C - top) / h_px, 6))

# Active hands (core + soft glow)
hand("hand_hour", 22, 105, 115, 253, core=10, halo=20)
hand("hand_minute", 16, 21, 29, 257, core=6, halo=15)
hand("hand_second", 4, 20, 21, 267, core=1.4)
# Always-on hands: 1.5 px outlines with a transparent middle
hand("hand_hour_aod", 22, 105, 115, 253, core=10, outline=1.5)
hand("hand_minute_aod", 16, 21, 29, 257, core=6.5, outline=1.5)

for k, v in specs.items():
    print(k, v)
