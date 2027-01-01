"""Single source for the two operator screens.

Writes codesys/screens.json (build_project.py creates the real screens from it), docs/stage4_screens.md
and the preview pictures docs/images/vis_main.svg and vis_faultinject.svg. demo.py draws the same elements.
Run:  python python/build_screens.py
"""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BG, PANEL, LINE, DARK = "#D4D4D4", "#E6E6E6", "#606060", "#303030"
IO, ST, SIM, HMI, KPI = "GVL_IO.", "GVL_Status.", "GVL_Sim.", "GVL_HMI.", "GVL_Retain.stKPI."
REC = "PRG_Main.fbRecorder."


class Screen:
    def __init__(self, name, w, h, title):
        self.name, self.w, self.h, self.title = name, w, h, title
        self.groups, self.svg, self.items = [], [], []

    def group(self, title):
        self.groups.append((title, []))

    def add(self, typ, x, y, w, h, text="", var="", prop="", show=None, size=14, bold=False,
            fill=PANEL, frame=LINE, align="middle", color=DARK):
        """Record one element for the table and draw it in the preview."""
        self.groups[-1][1].append((typ, f"{x}, {y}, {w}, {h}", text, var, prop))
        self.items.append(dict(typ=typ, x=x, y=y, w=w, h=h, text=text, var=var, prop=prop, size=size, bold=bold,
                               fill=fill, frame=frame, align=align, color=color))
        s = self.svg
        if typ == "Line":
            s.append(f'<line x1="{x}" y1="{y}" x2="{x + w}" y2="{y + h}" stroke="{LINE}" stroke-width="3"/>')
            return
        if typ != "Label":
            rx = 4 if typ == "Button" else 0
            f = "#F4F4F4" if typ == "Button" else fill
            s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{frame}"/>')
        shown = text if show is None else show
        if shown:
            tx = x + 8 if align == "start" else x + w / 2
            s.append(f'<text x="{tx}" y="{y + h / 2 + size * 0.35:.1f}" font-size="{size}" text-anchor="{align}" '
                     f'fill="{color}" font-weight="{"bold" if bold else "normal"}">{escape(shown)}</text>')

    def value(self, x, y, name, fmt, var, show, w1=170, w2=130, prop="", h=28):
        self.add("Label", x, y, w1, h, name, align="start")
        self.add("Rectangle", x + w1, y, w2, h, fmt, var, prop, show=show, bold=True)

    def write_svg(self):
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'font-family="Segoe UI, Arial, sans-serif">'
               f'<rect width="{self.w}" height="{self.h}" fill="{BG}"/>' + "".join(self.svg) + "</svg>")
        f = DOCS / "images" / f"{self.name.lower()}.svg"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(out, encoding="utf-8", newline="\n")

    def table(self):
        L = []
        for title, els in self.groups:
            L += [f"#### {title}", "", "| Element | X, Y, width, height | Text | Text variable | Other settings |",
                  "|---|---|---|---|---|"]
            for typ, pos, text, var, prop in els:
                c = [typ, pos, f"`{text}`" if text else "", f"`{var}`" if var else "", prop]
                L.append("| " + " | ".join(c) + " |")
            L.append("")
        return L


def alarm(var, colour="red"):
    return f"Toggle color: `{var}`. Alarm fill: {colour}"


def main_screen():
    s = Screen("VIS_Main", 1280, 800, "Main operator screen")
    s.group("Header")
    s.add("Rectangle", 0, 0, 1280, 44, "COOLING WATER PUMP 37 kW   STAR-DELTA STARTER   (SIMULATION)", size=18, bold=True)
    s.add("Rectangle", 20, 52, 240, 40, "%s", HMI + "sState", show="DELTA", size=20, bold=True, fill="#FFFFFF")
    s.add("Rectangle", 270, 52, 990, 40, "%s", HMI + "sMessage", show="Running", size=18, fill="#FFFFFF", align="start")

    s.group("Single-line diagram")
    s.add("Rectangle", 20, 102, 400, 368)
    s.add("Label", 30, 106, 380, 22, "415 V, 50 Hz")
    s.add("Line", 60, 132, 320, 0)
    s.add("Line", 220, 132, 0, 18)
    s.add("Rectangle", 150, 150, 140, 34, "Q1 %s", HMI + "sQ1", alarm("NOT GVL_Sim.xBreakerClosed"), show="Q1 CLOSED")
    s.add("Line", 220, 184, 0, 20)
    s.add("Line", 110, 204, 220, 0)
    s.add("Line", 110, 204, 0, 20)
    s.add("Line", 330, 204, 0, 20)
    s.add("Rectangle", 40, 224, 140, 40, "KM1 %s", HMI + "sKM1", alarm(HMI + "xKM1_Alarm"), show="KM1 CLOSED")
    s.add("Rectangle", 260, 224, 140, 40, "KM2 %s", HMI + "sKM2", alarm(HMI + "xKM2_Alarm"), show="KM2 CLOSED")
    s.add("Line", 110, 264, 0, 16)
    s.add("Rectangle", 40, 280, 140, 34, "F1 %.0f %%", ST + "rThermal_pct", alarm("GVL_Status.rThermal_pct >= 100.0"), show="F1 73 %")
    s.add("Line", 110, 314, 0, 36)
    s.add("Line", 330, 264, 0, 146)
    s.add("Rectangle", 40, 350, 220, 48, "MOTOR %.0f rpm", IO + "AI_Speed_rpm", show="MOTOR 1475 rpm", bold=True)
    s.add("Line", 260, 374, 70, 0)
    s.add("Rectangle", 260, 410, 140, 40, "KM3 %s", HMI + "sKM3", alarm(HMI + "xKM3_Alarm"), show="KM3 OPEN")
    s.add("Rectangle", 40, 410, 180, 40, "Valve %s", HMI + "sValve", show="Valve OPEN")

    s.group("Live values")
    s.add("Rectangle", 440, 102, 320, 236)
    rows = [("Line current", "%.1f A", ST + "rLineCurrent_A", "63.2 A", ""),
            ("Speed", "%.0f rpm", IO + "AI_Speed_rpm", "1475 rpm", ""),
            ("Thermal (100 % trips)", "%.0f %%", ST + "rThermal_pct", "73 %", alarm("GVL_Status.rThermal_pct > 90.0", "amber")),
            ("Supply voltage", "%.0f %%", IO + "AI_SupplyVolt_pct", "100 %", alarm("GVL_IO.AI_SupplyVolt_pct < 80.0")),
            ("Suction pressure", "%.2f bar", IO + "AI_SuctionPress_bar", "1.50 bar", alarm("GVL_IO.AI_SuctionPress_bar < 0.5")),
            ("Bearing", "%.0f °C", IO + "AI_BearingTemp_C", "55 °C", alarm("GVL_Status.xW01_BearingWarm", "amber"))]
    for i, (n, f, v, d, p) in enumerate(rows):
        s.value(450, 112 + i * 37, n, f, v, d, prop=p)

    s.group("Missing permissives")
    s.add("Rectangle", 780, 102, 480, 236)
    s.add("Label", 790, 106, 460, 20, "MISSING PERMISSIVES (empty when all are OK)", align="start", bold=True)
    for i in range(11):
        s.add("Label", 790, 128 + i * 19, 460, 18, "%s", f"{HMI}asMissing[{i + 1}]", "Text colour dark red", show="", align="start")

    s.group("Active fault")
    s.add("Rectangle", 440, 348, 820, 122, "", "", alarm(ST + "xFaultActive"))
    fr = [("%s", "sFault", "No fault"), ("Cause: %s", "sFaultCause", "Cause:"),
          ("First check: %s", "sFaultCheck", "First check:"), ("Recorded: %s", "sFaultDetail", "Recorded:")]
    for i, (t, v, d) in enumerate(fr):
        s.add("Label", 450, 352 + i * 23, 800, 22, t, HMI + v, show=d, align="start", bold=i == 0)
    s.add("Label", 450, 445, 800, 22, "Warning: %s", HMI + "sWarning",
          "Toggle color: `GVL_HMI.sWarning <> ''`. Alarm fill: amber", show="Warning:", align="start")

    s.group("Operator buttons")
    s.add("Rectangle", 20, 480, 400, 210)
    s.add("Button", 35, 492, 115, 56, "START", "", "Inputs > Tap: `GVL_HMI.xStartPB`", size=18, bold=True)
    s.add("Button", 160, 492, 115, 56, "STOP", "", "Inputs > Tap: `GVL_HMI.xStopPressed`", size=18, bold=True)
    s.add("Button", 285, 492, 120, 56, "RESET", "", "Inputs > Tap: `GVL_HMI.xResetPB`", size=18, bold=True)
    s.add("Button", 35, 560, 240, 56, "E-STOP (toggle)", "",
          "Inputs > Toggle: `GVL_HMI.xEStopPressed`. " + alarm(HMI + "xEStopPressed"), size=18, bold=True)
    s.add("Button", 285, 560, 120, 56, "LAMP TEST", "", "Inputs > Tap: `GVL_HMI.xLampTest`")
    s.add("Rectangle", 35, 630, 115, 44, "RUN", "", "Toggle color: `GVL_IO.DQ_RunLamp`. Alarm fill: mid grey")
    s.add("Rectangle", 160, 630, 115, 44, "FAULT", "", alarm(IO + "DQ_FaultLamp"))
    s.add("Button", 285, 630, 120, 44, "FAULT INJECTION", "",
          "OnMouseClick > Change shown visualization: `VIS_FaultInject`", size=12)

    s.group("Trend")
    s.add("Trend", 440, 480, 820, 210, "", "",
          "Variables: `GVL_Status.rLineCurrent_A` (0 to 450) and `GVL_IO.AI_Speed_rpm` (0 to 1600). Span 60 s. A Rectangle with two Polylines, see section 6",
          fill="#FFFFFF")
    s.svg.append('<path d="M460 672 L520 672 L521 628 L640 640 L660 664 L664 664 L665 622 L670 652 L1240 652" fill="none" '
                 'stroke="#404040" stroke-width="2"/><path d="M460 672 L520 672 C560 640 600 540 660 512 L1240 509" '
                 'fill="none" stroke="#909090" stroke-width="2" stroke-dasharray="7 4"/>'
                 '<text x="1150" y="645" font-size="13" fill="#404040">Current</text>'
                 '<text x="1150" y="502" font-size="13" fill="#707070">Speed</text>')

    s.group("Maintenance KPIs")
    s.add("Rectangle", 20, 700, 1240, 90)
    ks = [("Operating h", "%.3f", HMI + "rHours", "0.512"), ("Starts", "%u", KPI + "udiStarts", "6"),
          ("Failures", "%u", KPI + "udiFailures", "2"), ("MTBF h", "%.3f", HMI + "rMTBF_h", "0.256"),
          ("MTTR h", "%.3f", HMI + "rMTTR_h", "0.009"), ("Availability", "%.1f %%", HMI + "rAvailability_pct", "96.6 %")]
    for i, (n, f, v, d) in enumerate(ks):
        s.add("Label", 30 + i * 175, 706, 165, 24, n)
        s.add("Rectangle", 30 + i * 175, 734, 165, 40, f, v, show=d, size=18, bold=True)
    s.add("Button", 1090, 734, 160, 40, "CLEAR KPI", "", "Inputs > Tap: `GVL_HMI.xClearKPI`")
    return s


def inject_screen():
    s = Screen("VIS_FaultInject", 1280, 800, "Fault injection and test page")
    s.group("Header")
    s.add("Rectangle", 0, 0, 1280, 44, "FAULT INJECTION   (SIMULATION ONLY)", size=18, bold=True)
    s.add("Rectangle", 20, 52, 240, 40, "%s", HMI + "sState", show="STAR", size=20, bold=True, fill="#FFFFFF")
    s.add("Rectangle", 270, 52, 800, 40, "%s", HMI + "sFault", alarm(ST + "xFaultActive"), show="No fault", size=18, fill="#FFFFFF", align="start")
    s.add("Button", 1080, 52, 180, 40, "BACK TO MAIN", "", "OnMouseClick > Change shown visualization: `VIS_Main`")

    s.group("Injections")
    s.add("Rectangle", 20, 102, 620, 330)
    inj = [("KM1 welded", "xKM1_Welded"), ("KM2 welded", "xKM2_Welded"), ("KM3 welded", "xKM3_Welded"),
           ("KM1 failed", "xKM1_Failed"), ("KM2 failed", "xKM2_Failed"), ("KM3 failed", "xKM3_Failed"),
           ("Stalled rotor", "xStalled"), ("160% load", "xOverload160"), ("Phase loss", "xPhaseLoss"),
           ("Undervoltage", "xUndervoltage"), ("Low suction", "xLowSuction"), ("Hot bearing", "xHotBearing"),
           ("Valve stuck", "xValveStuck")]
    for i, (n, v) in enumerate(inj):
        full = f"{SIM}stInj.{v}"
        s.add("Button", 32 + (i % 3) * 202, 112 + (i // 3) * 63, 192, 52, n, "",
              f"Inputs > Toggle: `{full}`. " + alarm(full, "amber"))
    i = 13
    s.add("Button", 32 + (i % 3) * 202, 112 + (i // 3) * 63, 192, 52, "Power dip", "", "Inputs > Tap: `GVL_Sim.stInj.xPowerDip`")
    s.add("Button", 32 + 2 * 202, 112 + 4 * 63, 192, 52, "Reclose Q1", "", "Inputs > Tap: `GVL_Sim.xBreakerReclose`")

    s.group("Test switches")
    s.add("Rectangle", 660, 102, 600, 142)
    for i, (n, v) in enumerate([("Disable F05", "xDisableF05"), ("Disable F06", "xDisableF06"), ("Run overload test", "xRunOverloadTest"),
                                ("Test request KM2", "xTestReqKM2"), ("Test request KM3", "xTestReqKM3")]):
        s.add("Button", 672 + (i % 3) * 196, 112 + (i // 3) * 63, 186, 52, n, "",
              f"Inputs > Toggle: `{SIM}{v}`. " + alarm(SIM + v, "amber"))

    s.group("Recorder and plant")
    s.add("Rectangle", 660, 254, 600, 178)
    rec = [("Time since start", "%.1f s", REC + "rTime_s", "8.4 s", ""), ("Star current", "%.0f A", REC + "rPeakStar_A", "140 A", ""),
           ("Time to 95% speed", "%.2f s", REC + "rTime95_s", "6.29 s", ""), ("Changeover speed", "%.1f %%", REC + "rChangeover_pct", "96.8 %", ""),
           ("Peak after changeover", "%.0f A", REC + "rPeakDelta_A", "129 A", ""), ("Start to trip", "%.2f s", REC + "rTrip_s", "0.00 s", ""),
           ("Switch to trip", "%.2f s", REC + "rReaction_s", "0.00 s", ""),
           ("KM2+KM3 overlap", "%u", REC + "udiOverlap", "0", alarm("PRG_Main.fbRecorder.udiOverlap > 0")),
           ("Slow scans", "%u", ST + "udiSlowScans", "0", alarm("GVL_Status.udiSlowScans > 0", "amber")),
           ("Breaker Q1", "%s", HMI + "sQ1", "CLOSED", alarm("NOT GVL_Sim.xBreakerClosed")),
           ("Short circuit", "%s", SIM + "xShortCircuit", "FALSE", alarm("GVL_Sim.xShortCircuit"))]
    for i, (n, f, v, d, p) in enumerate(rec):
        s.value(670 + (i // 6) * 296, 260 + (i % 6) * 28, n, f, v, d, w1=165, w2=115, prop=p, h=25)

    s.group("Trips by code")
    s.add("Rectangle", 20, 442, 1240, 84)
    for i in range(12):
        s.add("Label", 28 + i * 102, 448, 96, 22, f"F{i + 1:02d}")
        s.add("Rectangle", 28 + i * 102, 474, 96, 40, "%u", f"{KPI}audiTrips[{i + 1}]", show="0", size=18, bold=True)

    s.group("Newest events")
    s.add("Rectangle", 20, 536, 1240, 254)
    demo = ["DT#2027-01-01-08:04:18  STAR -> TRANSITION", "DT#2027-01-01-08:04:10  READY -> STAR",
            "DT#2027-01-01-08:04:02  NOT READY -> READY", "DT#2027-01-01-08:04:02  FAULT -> NOT READY",
            "DT#2027-01-01-08:04:02  Fault reset", "DT#2027-01-01-08:03:31  DELTA -> FAULT",
            "DT#2027-01-01-08:03:31  TRIP F10 Low suction pressure"]
    for i in range(10):
        s.add("Label", 30, 542 + i * 24, 1220, 23, "%s", f"{HMI}asEvents[{i + 1}]", show=demo[i] if i < len(demo) else "", align="start")
    return s


ALARM = {"red": "#F07369", "amber": "#F0AA28", "mid grey": "#A0A0A0"}


def colour(rgb):
    """#E6E6E6 -> 16#FFE6E6E6, the form that CODESYS colour variables use."""
    return "16#FF" + rgb[1:].upper()


def codesys_element(i):
    """One recorded element as property names and values of the CODESYS screen editor."""
    typ, prop = i["typ"], i["prop"]
    find = lambda pattern: (re.search(pattern, prop) or [None, None])[1]  # noqa: E731
    toggle, alarm_fill = find(r"Toggle color: `([^`]+)`"), ALARM.get(find(r"Alarm fill: (\w+(?: grey)?)"))
    if typ == "Line":
        return dict(type="Line", set={
            "Position.Points.[0].X": i["x"], "Position.Points.[0].Y": i["y"], "Position.Points.[1].X": i["x"] + i["w"],
            "Position.Points.[1].Y": i["y"] + i["h"], "Appearance.Line width": 3, "Color variables.Color": colour(LINE)})
    p = {"Position.X": i["x"], "Position.Y": i["y"], "Position.Width": i["w"], "Position.Height": i["h"],
         "Texts.Text": i["text"], "Text variables.Text variable": i["var"],
         "Font variables.Size": str(i["size"]), "Font variables.Color": colour("#A01414" if "dark red" in prop else i["color"])}
    if i["bold"]:
        p["Font variables.Flags"] = "2"
    if i["align"] == "start":
        p["Text properties.Horizontal alignment"] = "LEFT"
    if toggle:
        p["Color variables.Toggle color"] = toggle
    fill = "#F4F4F4" if typ == "Button" else i["fill"]
    p["Color variables.Normal state.Fill color"] = colour(fill)
    p["Color variables.Normal state.Frame color"] = p["Color variables.Alarm state.Frame color"] = colour(i["frame"])
    p["Color variables.Alarm state.Fill color"] = colour(alarm_fill or "#C0C0C0")
    if typ == "Button":                       # a button without an alarm colour turns darker while it is pressed
        for action in ("Tap", "Toggle"):
            if find(rf"Inputs > {action}: `([^`]+)`"):
                p[f"Input configuration.{action}.Variable"] = find(rf"Inputs > {action}: `([^`]+)`")
        return dict(type="RoundedRectangle", set=p, page=find(r"Change shown visualization: `([^`]+)`"))
    if typ == "Label":
        p["Appearance variables.Line style"] = "5"                                       # 5 = no line
        p["Appearance variables.Fill attributes"] = f"SEL({toggle}, 1, 0)" if toggle else "1"  # 1 = no fill
    elif i["align"] == "start":
        p["Texts.Text"] = "  " + i["text"]
    return dict(type="Rectangle", set=p)


def trend_elements(x, y, w, h):
    """Axes and curves. The points come from PRG_Trend, which uses the same plot area."""
    els, x0, y0, width, height = [], 490, 665, 720, 165
    label = dict(typ="Label", h=16, var="", prop="", size=11, bold=False, fill=PANEL, frame=LINE, align="middle")
    for k in range(4):                                            # grid: 0, 150, 300, 450 A
        yy = y0 - height * k // 3
        els.append(dict(type="Line", set={
            "Position.Points.[0].X": x0, "Position.Points.[0].Y": yy, "Position.Points.[1].X": x0 + width, "Position.Points.[1].Y": yy,
            "Appearance.Line width": 1, "Color variables.Color": colour("#C8C8C8")}))
        els.append(codesys_element(dict(label, x=x + 4, y=yy - 8, w=44, text=f"{150 * k} A", color=DARK)))
        els.append(codesys_element(dict(label, x=x0 + width + 2, y=yy - 8, w=46, text=f"{1600 * k / 3:.0f}", color="#707070")))
    for t in range(0, 61, 15):
        els.append(codesys_element(dict(label, x=x0 + width - 12 * t - 24, y=y0 + 6, w=48, text=f"-{t} s" if t else "now", color=DARK)))
    els.append(codesys_element(dict(label, x=x0 + 4, y=y + 2, w=300, text="Line current, A (dark, left axis)", color=DARK, align="start")))
    els.append(codesys_element(dict(label, x=x0 + 416, y=y + 2, w=300, text="Speed, rpm (grey, right axis)", color="#707070", align="start")))
    for var, rgb, line in (("astSpeed", "#909090", 2), ("astCurrent", "#202020", 2)):
        els.append(dict(type="Polyline", set={
            "Dynamic points.Array of points": f"ADR(PRG_Trend.{var})", "Dynamic points.Number of points": "241",
            "Appearance.Line width": line, "Color variables.Normal state.Frame color": colour(rgb)}))
    return els


def write_json(screens):
    out = {}
    for s in screens:
        out[s.name] = [dict(type="Rectangle", set={
            "Position.X": 0, "Position.Y": 0, "Position.Width": s.w, "Position.Height": s.h,
            "Color variables.Normal state.Fill color": colour(BG), "Color variables.Normal state.Frame color": colour(BG)})]
        for i in s.items:
            out[s.name].append(codesys_element(dict(i, typ="Rectangle") if i["typ"] == "Trend" else i))
            if i["typ"] == "Trend":
                out[s.name] += trend_elements(i["x"], i["y"], i["w"], i["h"])
    (ROOT / "codesys" / "screens.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    return sum(len(v) for v in out.values())


INTRO = """# Stage 4: Operator screens

Two screens, both 1280 x 800. **They are already in `StarDeltaPump.project`.** `build_project.py` creates them from
`codesys/screens.json`. The tables give every element, in case you want to draw or change one by hand.

Running in CODESYS simulation mode:

![Normal running in CODESYS](images/codesys_running.jpg)
![Welded contactor, F08, in CODESYS](images/codesys_f08.jpg)
![Fault injection page in CODESYS](images/codesys_faultinject.jpg)

*Real screenshots. The right edge and the bottom are cut off because the editor window was smaller than the screen.*

**Colour rule:** grey for normal, red for a fault, amber for a warning. A closed contactor is normal, so it is *not* green.
This lets an operator find the one abnormal item at a glance.

## 1. Create the screens by hand

1. Right-click **Application** > *Add Object* > **Visualization**. Name it `VIS_Main`. Accept the symbol library question.
2. Repeat for `VIS_FaultInject`.
3. In **Visualization Manager** > TargetVisu or WebVisu, set the start visualization to `VIS_Main`. Only needed for a real
   controller. In simulation you view the screen in the editor window itself.
4. For each screen: right-click the empty background > *Background* > colour RGB 212, 212, 212.

## 2. How to enter the settings

| In the tables | In the CODESYS *Properties* window |
|---|---|
| Rectangle | Toolbox > Basic > Rectangle. Fill RGB 230, 230, 230. Frame RGB 96, 96, 96 |
| Label | Toolbox > Common Controls > Label if the text is fixed. If it has a text variable, use a Rectangle without fill or frame |
| Line | Toolbox > Basic > Line. Width 3, RGB 96, 96, 96. Give the start point, then add width and height for the end point |
| Button | Toolbox > Basic > Rounded Rectangle. Fill RGB 244, 244, 244. The standard Button element ignores the alarm colour |
| Text | *Texts > Text*. `%s` shows a STRING or BOOL, `%.1f` a REAL, `%u` a UDINT, `%%` a percent sign |
| Text variable | *Text variables > Text variable*. Press F2 to browse |
| Toggle color | *Color variables > Toggle color* (an expression is allowed). Set the alarm colour under *Colors > Alarm state* |
| Inputs > Tap | TRUE only while the mouse is held |
| Inputs > Toggle | Changes state with each click |

Property names can differ slightly between service packs.
**Red** = RGB 240, 115, 105. **Amber** = RGB 240, 170, 40. **Mid grey** = RGB 160, 160, 160. **Dark red** text = RGB 160, 20, 20.
The fills are light enough to keep the dark text readable.
"""

OUTRO = """## 6. Trend

The trend is drawn by the program, so it works in simulation mode and needs no trend recording.

1. `PRG_Trend` keeps 241 points for each curve: 60 s, one point every 0.25 s. It moves them one step left each time.
2. Each curve is a *Polyline* with *Dynamic points > Array of points* = `ADR(PRG_Trend.astCurrent)` or `ADR(PRG_Trend.astSpeed)`,
   and *Number of points* = `241`.
3. Each current point is the highest value since the last point, so the short changeover peak is not lost.

For a finer recording, add a **Trace** (*Add Object > Trace*, task `MainTask`) with `GVL_Status.rLineCurrent_A`,
`GVL_IO.AI_Speed_rpm` and `GVL_IO.DI_KM2_Fb`. Then right-click > *Download trace*.
"""


def main():
    a, b = main_screen(), inject_screen()
    a.write_svg()
    b.write_svg()
    count = write_json((a, b))
    L = [INTRO]
    for n, s in ((3, a), (4, b)):
        L += [f"## {n}. {s.name}: {s.title}", "", f"![{s.name}](images/{s.name.lower()}.svg)", "", *s.table()]
    L += ["## 5. Check the screen before testing", "",
          "- Press START in READY. The state changes to STAR and the KM3 and KM1 texts change to CLOSED.",
          "- Turn on *Low suction* while stopped. The permissive list shows one line, with no fault.",
          "- Turn on *Disable F05*. The warning line shows TEST MODE.", "", OUTRO]
    (DOCS / "stage4_screens.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("screens written:", sum(len(e) for s in (a, b) for _, e in s.groups), "elements in the tables,", count, "in screens.json")
    return a, b


if __name__ == "__main__":
    main()
