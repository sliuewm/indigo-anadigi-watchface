"""Generate watchface.xml for the Indigo Ana-Digi face (WFF v2, 466 x 466 canvas).

Usage: python3 -I gen_watchface.py <out.xml>
"""
import math
import sys

C = 233
OUT = sys.argv[1]

LABEL = "#FF8A90EC"
TEXT = "#FFDDE0FF"
TRACK = "#FF1C1F52"
DISC = "#FF07081A"
THEME = "[CONFIGURATION.theme.0]"

# Hand image placement. Must match the specs printed by make_hands.py (re-run both together).
HANDS = {
    "hand_hour": dict(x=222, y=105, w=22, h=158, py=0.810127),
    "hand_minute": dict(x=225, y=21, w=16, h=244, py=0.868852),
    "hand_second": dict(x=231, y=20, w=4, h=248, py=0.858871),
    "hand_hour_aod": dict(x=222, y=105, w=22, h=154, py=0.831169),
    "hand_minute_aod": dict(x=225, y=21, w=16, h=240, py=0.883333),
}


def pt(deg, r):
    a = math.radians(deg)
    return round(C + r * math.sin(a), 2), round(C - r * math.cos(a), 2)


def line(deg, r0, r1, color, thickness, ind):
    x0, y0 = pt(deg, r0)
    x1, y1 = pt(deg, r1)
    return (f'{ind}<Line startX="{x0}" startY="{y0}" endX="{x1}" endY="{y1}">'
            f'<Stroke color="{color}" thickness="{thickness}" cap="ROUND"/></Line>')


def text(x, y, w, h, family, size, color, body, ind, spacing=None, extra=""):
    ls = f' letterSpacing="{spacing}"' if spacing else ""
    return (f'{ind}<PartText x="{x}" y="{y}" width="{w}" height="{h}"{extra}>\n'
            f'{ind}  <Text align="CENTER" ellipsis="TRUE" maxLines="1">\n'
            f'{ind}    <Font family="{family}" size="{size}" color="{color}"{ls}>{body}</Font>\n'
            f'{ind}  </Text>\n'
            f'{ind}</PartText>')


def tmpl(fmt, *exprs, upper=False):
    if not exprs:  # static text: a Template needs at least one Parameter
        return fmt.upper() if upper else fmt
    params = "".join(f'<Parameter expression="{e}"/>' for e in exprs)
    t = f"<Template><![CDATA[{fmt}]]>{params}</Template>"
    return f"<Upper>{t}</Upper>" if upper else t


def gauge_base(ind):
    return (f'{ind}<PartDraw x="0" y="0" width="92" height="92">\n'
            f'{ind}  <Ellipse x="10" y="10" width="72" height="72"><Fill color="{DISC}"/></Ellipse>\n'
            f'{ind}  <Arc centerX="46" centerY="46" width="80" height="80" startAngle="-135" endAngle="135">'
            f'<Stroke color="{TRACK}" thickness="3" cap="ROUND"/></Arc>\n'
            f'{ind}</PartDraw>')


def gauge_fill(expr, ind):
    arc = ('<Arc centerX="46" centerY="46" width="80" height="80" startAngle="-135" endAngle="135">'
           '<Stroke color="{c}" thickness="{t}" cap="ROUND"/><Transform target="endAngle" value="{e}"/></Arc>')
    return (f'{ind}<PartDraw x="0" y="0" width="92" height="92" alpha="56">\n'
            f'{ind}  {arc.format(c=THEME, t=7, e=expr)}\n'
            f'{ind}</PartDraw>\n'
            f'{ind}<PartDraw x="0" y="0" width="92" height="92">\n'
            f'{ind}  {arc.format(c=THEME, t=3, e=expr)}\n'
            f'{ind}</PartDraw>')


def guarded_fill(name, guard, expr, ind):
    """Only draw the fill arc when its range is valid, so a zero-width range (max == min,
    or a goal target of 0) can't divide by zero and leave the arc in an undefined state."""
    i2 = ind + "  "
    return (f'{ind}<Condition>\n'
            f'{i2}<Expressions>\n'
            f'{i2}  <Expression name="{name}"><![CDATA[{guard}]]></Expression>\n'
            f'{i2}</Expressions>\n'
            f'{i2}<Compare expression="{name}">\n'
            f'{gauge_fill(expr, i2 + "  ")}\n'
            f'{i2}</Compare>\n'
            f'{ind}</Condition>')


RANGED_OK = "[COMPLICATION.RANGED_VALUE_MAX] > [COMPLICATION.RANGED_VALUE_MIN]"
GOAL_OK = "[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE] > 0"


def gauge_value(ind, expr="[COMPLICATION.TEXT]", fmt="%s"):
    return text(8, 32, 76, 28, "jost_regular", 19, TEXT, tmpl(fmt, expr), ind)


def gauge_gap(ind):
    i2 = ind + "  "
    return (f'{ind}<Condition>\n'
            f'{i2}<Expressions>\n'
            f'{i2}  <Expression name="hasIcon"><![CDATA[[COMPLICATION.MONOCHROMATIC_IMAGE] != null]]></Expression>\n'
            f'{i2}  <Expression name="hasTitle"><![CDATA[[COMPLICATION.TITLE] != null]]></Expression>\n'
            f'{i2}</Expressions>\n'
            f'{i2}<Compare expression="hasIcon">\n'
            f'{i2}  <PartImage x="39" y="70" width="14" height="14" tintColor="{LABEL}">'
            f'<Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/></PartImage>\n'
            f'{i2}</Compare>\n'
            f'{i2}<Compare expression="hasTitle">\n'
            f'{text(14, 69, 64, 16, "jost_medium", 9, LABEL, tmpl("%s", "[COMPLICATION.TITLE]", upper=True), i2 + "  ", spacing=0.15)}\n'
            f'{i2}</Compare>\n'
            f'{ind}</Condition>')


RANGED = ("-135 + (((clamp(([COMPLICATION.RANGED_VALUE_VALUE]), ([COMPLICATION.RANGED_VALUE_MIN]), "
          "([COMPLICATION.RANGED_VALUE_MAX])) - ([COMPLICATION.RANGED_VALUE_MIN])) / "
          "(([COMPLICATION.RANGED_VALUE_MAX]) - ([COMPLICATION.RANGED_VALUE_MIN]))) * (270))")
GOAL = ("-135 + ((clamp(([COMPLICATION.GOAL_PROGRESS_VALUE]) / ([COMPLICATION.GOAL_PROGRESS_TARGET_VALUE]), 0, 1)) * (270))")
WEATHER = ("-135 + (((clamp(([WEATHER.TEMPERATURE]), ([WEATHER.DAYS.0.TEMPERATURE_LOW]), "
           "([WEATHER.DAYS.0.TEMPERATURE_HIGH])) - ([WEATHER.DAYS.0.TEMPERATURE_LOW])) * 1.0 / "
           "(([WEATHER.DAYS.0.TEMPERATURE_HIGH]) - ([WEATHER.DAYS.0.TEMPERATURE_LOW]))) * (270))")


def gauge_slot(slot_id, name, x, y, provider, ptype):
    i = "    "
    i2 = i + "  "
    i3 = i2 + "  "
    supported = "RANGED_VALUE GOAL_PROGRESS SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY"
    parts = [
        f'{i}<ComplicationSlot slotId="{slot_id}" displayName="{name}" x="{x}" y="{y}" width="92" height="92"',
        f'{i}    supportedTypes="{supported}" isCustomizable="TRUE">',
        f'{i2}<DefaultProviderPolicy defaultSystemProvider="{provider}" defaultSystemProviderType="{ptype}"/>',
        f'{i2}<BoundingOval x="4" y="4" width="84" height="84"/>',
        f'{i2}<Variant mode="AMBIENT" target="alpha" value="0"/>',
        f'{i2}<Complication type="RANGED_VALUE">',
        gauge_base(i3), guarded_fill("rangeOk", RANGED_OK, RANGED, i3), gauge_value(i3), gauge_gap(i3),
        f'{i2}</Complication>',
        f'{i2}<Complication type="GOAL_PROGRESS">',
        gauge_base(i3), guarded_fill("goalOk", GOAL_OK, GOAL, i3), gauge_value(i3), gauge_gap(i3),
        f'{i2}</Complication>',
        f'{i2}<Complication type="SHORT_TEXT">',
        gauge_base(i3), gauge_value(i3), gauge_gap(i3),
        f'{i2}</Complication>',
        f'{i2}<Complication type="MONOCHROMATIC_IMAGE">',
        gauge_base(i3),
        f'{i3}<PartImage x="30" y="30" width="32" height="32" tintColor="{TEXT}">'
        f'<Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/></PartImage>',
        f'{i2}</Complication>',
        f'{i}</ComplicationSlot>',
    ]
    return "\n".join(parts)


def hand_el(tag, res, tint, ind, alpha=None, inner=""):
    h = HANDS[res]
    a = f' alpha="{alpha}"' if alpha is not None else ""
    open_tag = (f'{ind}<{tag} resource="{res}" x="{h["x"]}" y="{h["y"]}" width="{h["w"]}" height="{h["h"]}" '
                f'pivotX="0.5" pivotY="{h["py"]}" tintColor="{tint}"{a}')
    if inner:
        return f'{open_tag}>\n{ind}  {inner}\n{ind}</{tag}>'
    return open_tag + "/>"


ticks = "\n".join(line(i * 6, 214, 223, THEME, 1.6, "        ") for i in range(60) if i % 5)
baton_hours = [1, 2, 4, 5, 7, 8, 10, 11]
baton_glow = "\n".join(line(h * 30, 190, 215, THEME, 14, "        ") for h in baton_hours)
baton_core = "\n".join(line(h * 30, 190, 215, THEME, 6, "        ") for h in baton_hours)
aod_batons = "\n".join(line(h * 30, 196, 214, "#8C716FFF", 2.5, "        ") for h in range(12))

weather_ready = ("[WEATHER.IS_AVAILABLE] && [WEATHER.DAYS.0.IS_AVAILABLE] && "
                 "([WEATHER.DAYS.0.TEMPERATURE_HIGH] > [WEATHER.DAYS.0.TEMPERATURE_LOW])")

xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!--
  Indigo Ana-Digi: analog-digital face for the OnePlus Watch 3 (Wear OS 5, Watch Face Format v2).
  Canvas is 466 x 466, the Watch 3's native resolution.

  Battery choices:
   - True-black dial, so unused OLED pixels stay off.
   - Minute hand steps once a minute; the seconds hand is a settings toggle and is never drawn
     in always-on mode. It ticks once a second with a 0.1 s settle, not a continuous sweep.
   - Vector shapes and three small subset fonts (about 24 KB each); the only images are the hands.
   - Always-on shows outlined hands, 12 dim markers and the date: everything else is hidden.
   - Temperature uses the system weather feed (no extra app or sensor polling).
   - Complications are hidden in always-on mode, so their providers update less often.

  Generated by gen_watchface.py. Theme color: [CONFIGURATION.theme.0].
-->
<WatchFace width="466" height="466" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="09:28:02"/>

  <UserConfigurations>
    <ColorConfiguration id="theme" displayName="theme_label" screenReaderText="theme_label" defaultValue="0">
      <ColorOption id="0" displayName="theme_teal" colors="#22D3EE"/>
      <ColorOption id="1" displayName="theme_turquoise" colors="#40E0D0"/>
      <ColorOption id="2" displayName="theme_aqua" colors="#3FF2C6"/>
      <ColorOption id="3" displayName="theme_periwinkle" colors="#8C9BFF"/>
    </ColorConfiguration>
    <BooleanConfiguration id="seconds" displayName="seconds_label" screenReaderText="seconds_label" defaultValue="TRUE"/>
    <BooleanConfiguration id="weather" displayName="weather_label" screenReaderText="weather_label" defaultValue="TRUE"/>
  </UserConfigurations>

  <Scene backgroundColor="#FF000000">

    <!-- ===== Minute track (48 ticks) ===== -->
    <Group name="ticks" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="466" height="466">
{ticks}
      </PartDraw>
    </Group>

    <!-- ===== Hour markers (glow + core), skipping 12, 3, 6 and 9 ===== -->
    <Group name="markers" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="466" height="466" alpha="51">
{baton_glow}
      </PartDraw>
      <PartDraw x="0" y="0" width="466" height="466">
{baton_core}
      </PartDraw>
    </Group>

    <!-- ===== Numerals 12, 6, 9 ===== -->
    <Group name="numerals" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{text(183, 43, 100, 40, "jost_light", 40, TEXT, tmpl("12"), "      ")}
{text(183, 382, 100, 40, "jost_light", 40, TEXT, tmpl("6"), "      ")}
{text(21, 213, 80, 40, "jost_light", 40, TEXT, tmpl("9"), "      ")}
    </Group>

    <!-- ===== Digital window at 3 o'clock ===== -->
    <Group name="lcd" x="0" y="0" width="466" height="466">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="303" y="214" width="112" height="38">
        <RoundRectangle x="0" y="0" width="112" height="38" cornerRadiusX="11" cornerRadiusY="11">
          <Fill color="#FF06071A"/>
        </RoundRectangle>
      </PartDraw>
      <PartDraw x="303" y="214" width="112" height="38" alpha="140">
        <RoundRectangle x="0.6" y="0.6" width="110.8" height="36.8" cornerRadiusX="10.5" cornerRadiusY="10.5">
          <Stroke color="{THEME}" thickness="1.25"/>
        </RoundRectangle>
      </PartDraw>
{text(305, 218, 34, 14, "jost_medium", 8.5, LABEL, tmpl("%s", "[DAY_OF_WEEK_S]", upper=True), "      ", spacing=0.16)}
{text(305, 232, 34, 18, "jost_regular", 14, "#FFC9CDFF", tmpl("%s", "[DAY]"), "      ")}
      <PartDraw x="339" y="222" width="2" height="22">
        <Line startX="1" startY="0" endX="1" endY="22"><Stroke color="#FF24276A" thickness="1"/></Line>
      </PartDraw>
      <DigitalClock x="341" y="217" width="74" height="32">
        <TimeText format="h:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="74" height="32">
          <Font family="jost_regular" size="26" color="{THEME}"/>
        </TimeText>
      </DigitalClock>
    </Group>

    <!-- ===== Lower-left: built-in temperature gauge (settings toggle) ===== -->
    <BooleanConfiguration id="weather">
      <BooleanOption id="TRUE">
        <Group name="weatherGauge" x="107" y="267" width="92" height="92">
          <Variant mode="AMBIENT" target="alpha" value="0"/>
{gauge_base("          ")}
          <Condition>
            <Expressions>
              <Expression name="rangeReady"><![CDATA[{weather_ready}]]></Expression>
            </Expressions>
            <Compare expression="rangeReady">
{gauge_fill(WEATHER, "              ")}
            </Compare>
          </Condition>
          <Condition>
            <Expressions>
              <Expression name="tempReady"><![CDATA[[WEATHER.IS_AVAILABLE]]]></Expression>
            </Expressions>
            <Compare expression="tempReady">
{gauge_value("              ", "[WEATHER.TEMPERATURE]", "%s°")}
            </Compare>
            <Default>
{text(8, 32, 76, 28, "jost_regular", 19, TEXT, tmpl("--"), "              ")}
            </Default>
          </Condition>
          <PartDraw x="40" y="69" width="12" height="17">
            <RoundRectangle x="4" y="0.6" width="4" height="10" cornerRadiusX="2" cornerRadiusY="2">
              <Stroke color="{LABEL}" thickness="1.3"/>
            </RoundRectangle>
            <Ellipse x="2" y="8" width="8" height="8"><Fill color="{LABEL}"/></Ellipse>
          </PartDraw>
        </Group>
      </BooleanOption>
    </BooleanConfiguration>

    <!-- ===== Complication gauges ===== -->
{gauge_slot(0, "slot_top_left", 107, 107, "WATCH_BATTERY", "RANGED_VALUE")}

{gauge_slot(1, "slot_top_right", 267, 107, "STEP_COUNT", "SHORT_TEXT")}

{gauge_slot(2, "slot_bottom_right", 267, 267, "HEART_RATE", "SHORT_TEXT")}

    <!-- Lower-left complication: empty by default. Turn off "Built-in temperature" first if you use it. -->
{gauge_slot(3, "slot_bottom_left", 107, 267, "EMPTY", "EMPTY")}

    <!-- ===== Always-on layer: 12 dim markers + date ===== -->
    <Group name="aod" x="0" y="0" width="466" height="466" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartDraw x="0" y="0" width="466" height="466">
{aod_batons}
      </PartDraw>
{text(300, 224, 120, 20, "jost_medium", 13, "#FF6A70CF", tmpl("%s %s", "[DAY_OF_WEEK_S]", "[DAY]", upper=True), "      ", spacing=0.19)}
    </Group>

    <!-- ===== Hands ===== -->
    <AnalogClock x="0" y="0" width="466" height="466" alpha="255">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{hand_el("HourHand", "hand_hour", THEME, "      ")}
{hand_el("MinuteHand", "hand_minute", THEME, "      ")}
    </AnalogClock>
    <BooleanConfiguration id="seconds">
      <BooleanOption id="TRUE">
        <AnalogClock x="0" y="0" width="466" height="466" alpha="255">
          <Variant mode="AMBIENT" target="alpha" value="0"/>
{hand_el("SecondHand", "hand_second", THEME, "          ", inner='<Tick strength="0" duration="0.1"/>')}
        </AnalogClock>
      </BooleanOption>
    </BooleanConfiguration>
    <AnalogClock x="0" y="0" width="466" height="466" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{hand_el("HourHand", "hand_hour_aod", THEME, "      ", alpha=204)}
{hand_el("MinuteHand", "hand_minute_aod", THEME, "      ", alpha=204)}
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

with open(OUT, "w") as f:
    f.write(xml)
print("wrote", OUT, len(xml.splitlines()), "lines")
