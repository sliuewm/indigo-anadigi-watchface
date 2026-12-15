"""Make small static Jost fonts (Light/Regular/Medium) for the watch face.

Usage: python3 -I make_fonts.py <Jost[wght].ttf> <out_dir>
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

src, out_dir = sys.argv[1], sys.argv[2]
unicodes = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [
    0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2212,
]
for name, wght in (("jost_light", 300), ("jost_regular", 400), ("jost_medium", 500)):
    vf = TTFont(src)
    static = instancer.instantiateVariableFont(vf, {"wght": wght})
    opts = subset.Options()
    opts.layout_features = ["kern", "liga", "tnum", "lnum"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.hinting = False
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=unicodes)
    sub.subset(static)
    path = f"{out_dir}/{name}.ttf"
    static.save(path)
    print(path)
