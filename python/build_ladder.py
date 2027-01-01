"""Single source for the two ladder programs.

Each rung is defined once below. From it this file makes:
  * codesys/POUs/PRG_Permissives_LD.md and PRG_Outputs_LD.md, for drawing by hand
  * codesys/ladder.xml, the same rungs as a PLCopenXML file that CODESYS can import
  * the equivalent logic that st_runner.py executes in the tests

So the drawing and the tested logic cannot differ.
Run:  python python/build_ladder.py
"""

import itertools
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
IO, ST, SIM, PAR, HMI = "GVL_IO.", "GVL_Status.", "GVL_Sim.", "GVL_Param.", "GVL_HMI."
P = ST + "stPerm."


def no(v):
    return ("NO", v)


def nc(v):
    return ("NC", v)


def coil(title, series, out, why):
    return {"title": title, "series": series, "out": out, "why": why}


def box(title, op, a, b, out, why):
    return {"title": title, "box": (op, a, b), "out": out, "why": why}


PROGRAMS = {
    "PRG_Permissives": {
        "purpose": "Turns raw inputs into the eleven start permissives, then into one bit.",
        "rungs": [
            coil("E-stop healthy", [no(IO + "DI_EStop_OK")], P + "xEStopOK",
                 "The input is TRUE when healthy, so a broken wire opens this rung."),
            coil("No latched fault", [nc(ST + "xFaultActive")], P + "xNoFault",
                 "A fault must be reset on purpose before a start is possible."),
            coil("KM1 confirmed open", [nc(IO + "DI_KM1_Fb")], P + "xKM1Open",
                 "A welded KM1 would energise the motor terminals."),
            coil("KM2 confirmed open", [nc(IO + "DI_KM2_Fb")], P + "xKM2Open",
                 "If KM2 is welded, closing KM3 is a dead short."),
            coil("KM3 confirmed open", [nc(IO + "DI_KM3_Fb")], P + "xKM3Open",
                 "If KM3 is welded, closing KM2 is a dead short."),
            coil("Phases healthy", [no(IO + "DI_Phase_OK")], P + "xPhaseOK",
                 "Wrong phase sequence would run the pump backwards."),
            box("Voltage high enough to start", "GE", IO + "AI_SupplyVolt_pct", PAR + "rVoltStart_pct",
                P + "xVoltageOK", "Torque falls with voltage squared. 90 % voltage leaves 81 % torque."),
            box("Suction pressure high enough to start", "GE", IO + "AI_SuctionPress_bar",
                PAR + "rSuctionStart_bar", P + "xSuctionOK",
                "Starting at 0.7 and tripping at 0.5 bar g prevents repeated start and trip."),
            box("Bearing below the warning limit", "LT", IO + "AI_BearingTemp_C", PAR + "rBearingWarn_C",
                P + "xBearingOK", "A bearing that is already warm should not be started."),
            coil("Discharge valve closed", [no(IO + "DI_Valve_Closed")], P + "xValveClosed",
                 "A closed valve keeps the load low while star gives one third of the torque."),
            coil("Motor cool enough", [no(ST + "xThermalStartOK")], P + "xThermalOK",
                 "theta must be 1.0 or less, so a full start cannot reach the trip level."),
            coil("Electrical permissives together",
                 [no(P + x) for x in ("xEStopOK", "xNoFault", "xKM1Open", "xKM2Open", "xKM3Open",
                                      "xPhaseOK", "xVoltageOK")], P + "xElectricalOK",
                 "Two shorter rungs are easier to read online than one with eleven contacts."),
            coil("All permissives together",
                 [no(P + x) for x in ("xElectricalOK", "xSuctionOK", "xBearingOK", "xValveClosed",
                                      "xThermalOK")], P + "xAllOK",
                 "The only permissive bit that the state machine reads."),
        ],
    },
    "PRG_Outputs": {
        "purpose": "Last software layer before the contactors. It can block a request but never create one.",
        "rungs": [
            coil("KM2 request, with test bit", [[[no(ST + "xReqKM2")], [no(SIM + "xTestReqKM2")]]],
                 ST + "xReqKM2_Eff", "The test bit imitates a coding error, so the interlock can be tested."),
            coil("KM3 request, with test bit", [[[no(ST + "xReqKM3")], [no(SIM + "xTestReqKM3")]]],
                 ST + "xReqKM3_Eff", "Same for KM3. Remove both test bits in a real system."),
            coil("KM1 main contactor",
                 [no(ST + "xReqKM1"), no(IO + "DI_EStop_OK"), nc(ST + "xFaultActive")], IO + "DQ_KM1_Main",
                 "E-stop and fault contacts act here even if the state machine is wrong."),
            coil("KM2 delta contactor",
                 [no(ST + "xReqKM2_Eff"), nc(ST + "xReqKM3_Eff"), nc(IO + "DI_KM3_Fb"),
                  no(IO + "DI_EStop_OK"), nc(ST + "xFaultActive")], IO + "DQ_KM2_Delta",
                 "Interlock: needs KM3 not requested AND KM3 confirmed open."),
            coil("KM3 star contactor",
                 [no(ST + "xReqKM3_Eff"), nc(ST + "xReqKM2_Eff"), nc(IO + "DI_KM2_Fb"),
                  no(IO + "DI_EStop_OK"), nc(ST + "xFaultActive")], IO + "DQ_KM3_Star",
                 "Mirror image of rung 4. Two requests together block both contactors."),
            coil("Discharge valve", [no(ST + "xReqValve"), no(IO + "DI_EStop_OK"), nc(ST + "xFaultActive")],
                 IO + "DQ_Valve_Open", "De-energised means closed, so any trip closes the valve."),
            coil("Run lamp", [[[no(ST + "xRunning")], [no(HMI + "xLampTest")]]], IO + "DQ_RunLamp",
                 "The lamp test finds a dead lamp."),
            coil("Fault lamp", [[[no(ST + "xFaultActive")], [no(HMI + "xLampTest")]]], IO + "DQ_FaultLamp",
                 "A failed fault lamp looks healthy, so it must be tested."),
            coil("Shunt trip of breaker Q1", [no(ST + "xShuntTripReq")], IO + "DQ_Q1_ShuntTrip",
                 "No E-stop or fault contact here: this output must work during a fault."),
        ],
    },
}


def short(v):
    return v.split(".")[-1]


def equation(r):
    if "box" in r:
        op, a, b = r["box"]
        return f"{r['out']} := {a} {'>=' if op == 'GE' else '<'} {b};"

    def el(e):
        if isinstance(e, list):
            return "(" + " OR ".join(" AND ".join(el(x) for x in br) for br in e) + ")"
        return ("NOT " if e[0] == "NC" else "") + e[1]
    return f"{r['out']} := " + " AND ".join(el(e) for e in r["series"]) + ";"


def draw(r):
    """Return an ASCII drawing of one rung."""
    if "box" in r:
        op, a, b = r["box"]
        w = max(len(short(a)), len(short(b)))
        o = short(r["out"])
        return "\n".join([
            f"|  {' ' * w}  +-------------+",
            f"|--{'-' * w}--| EN  {op}  ENO |--",
            f"|  {short(a).rjust(w)} -| In1     Out |- {o}",
            f"|  {short(b).rjust(w)} -| In2         |",
            f"|  {' ' * w}  +-------------+"])
    top, mid, extra = "|  ", "|--", []
    for e in r["series"]:
        if isinstance(e, list):
            names = [short(br[0][1]) for br in e]
            w = max(map(len, names)) + 2
            start = len(mid)
            top += " " + names[0].center(w) + " "
            mid += "+" + "| |".center(w, "-") + "+"
            for br, n in list(zip(e, names))[1:]:
                pad = "|" + " " * (start - 1)
                extra += [pad + "|" + n.center(w) + "|", pad + "+" + "| |".center(w, "-") + "+"]
        else:
            n = short(e[1])
            w = len(n) + 2
            top += n.center(w)
            mid += ("| |" if e[0] == "NO" else "|/|").center(w, "-")
    n = short(r["out"])
    top += "  " + n
    mid += "--" + "( )".center(len(n), "-") + "--|"
    return "\n".join([top.rstrip(), mid] + extra)


def steps(r):
    if "box" in r:
        op, a, b = r["box"]
        return [f"Insert **Box with EN/ENO**, type `{op}`. Leave EN on the left power rail.",
                f"First input: `{a}`", f"Second input: `{b}`", f"Output pin (not ENO): `{r['out']}`"]
    out = []
    kind = {"NO": "Normally open contact", "NC": "**Negated** contact"}
    for e in r["series"]:
        if isinstance(e, list):
            out.append(f"{kind[e[0][0][0]]}: `{e[0][0][1]}`")
            out += [f"In parallel with it, {kind[br[0][0]].lower()}: `{br[0][1]}`" for br in e[1:]]
        else:
            out.append(f"{kind[e[0]]}: `{e[1]}`")
    return out + [f"Coil: `{r['out']}`"]


def ladder_as_st():
    """The rungs as Structured Text programs, for the test harness only."""
    return {f"{name}.st": f"PROGRAM {name}\n" + "\n".join(equation(r) for r in p["rungs"]) + "\n"
            for name, p in PROGRAMS.items()}


def markdown(name, p):
    L = [f"# {name} (Ladder Diagram)", "", p["purpose"], "",
         "**Where:** Application > POUs. *Add Object > POU*, type **Program**, "
         "language **Ladder Logic Diagram (LD)**, name exactly as above. No local variables are needed.", "",
         "**How to read the drawings:** `| |` is a normally open contact, `|/|` is a negated contact, "
         "`( )` is a coil. Contacts follow each other in series from left to right. "
         "Draw the networks in this order.", ""]
    for i, r in enumerate(p["rungs"], 1):
        L += [f"## Rung {i}: {r['title']}", "", "```text", draw(r), "```", ""]
        L += [f"{k}. {s}" for k, s in enumerate(steps(r), 1)]
        L += ["", f"**Why:** {r['why']}", "", "Equivalent logic:", "", "```iecst", equation(r), "```", ""]
    return "\n".join(L)


def ladder_body(rungs):
    """One program as PLCopenXML. Every element points back to the elements that feed it."""
    out, ids = [], itertools.count(1)
    pos = '<position x="0" y="0"/>'

    def feed(refs):
        return "<connectionPointIn>" + "".join(f'<connection refLocalId="{n}"/>' for n in refs) + "</connectionPointIn>"

    def contact(e, refs):
        n = next(ids)
        out.append(f'<contact localId="{n}" negated="{"true" if e[0] == "NC" else "false"}" storage="none" edge="none">{pos}'
                   f'{feed(refs)}<connectionPointOut/><variable>{escape(e[1])}</variable></contact>')
        return [n]

    def series(elements, refs):
        for e in elements:
            refs = sum((series(br, refs) for br in e), []) if isinstance(e, list) else contact(e, refs)
        return refs

    def heading(title, why):
        """Network title and comment, in the form that CODESYS itself exports."""
        xhtml = '<xhtml xmlns="http://www.w3.org/1999/xhtml">'
        out.append(f'<comment localId="{next(ids)}" height="0" width="0">{pos}<content>{xhtml}{escape(why)}</xhtml></content></comment>')
        out.append(f'<vendorElement localId="{next(ids)}">{pos}<alternativeText>{xhtml}{escape(title)}</xhtml></alternativeText><addData>'
                   '<data name="http://www.3s-software.com/plcopenxml/fbdelementtype" handleUnknown="implementation">'
                   '<ElementType xmlns="">networktitle</ElementType></data></addData></vendorElement>')

    for r in rungs:
        heading(r["title"], r["why"])
        if "box" in r:
            op, *inputs = r["box"]
            pins = ""
            for k, v in enumerate(inputs, 1):
                n = next(ids)
                out.append(f'<inVariable localId="{n}">{pos}<connectionPointOut/><expression>{escape(v)}</expression></inVariable>')
                pins += f'<variable formalParameter="In{k}">{feed([n])}</variable>'
            out.append(f'<block localId="{next(ids)}" typeName="{op}">{pos}<inputVariables><variable formalParameter="EN">{feed([0])}'
                       f'</variable>{pins}</inputVariables><inOutVariables/><outputVariables><variable formalParameter="ENO">'
                       f'<connectionPointOut/></variable><variable formalParameter="Out1"><connectionPointOut><expression>'
                       f'{escape(r["out"])}</expression></connectionPointOut></variable></outputVariables></block>')
        else:
            refs = series(r["series"], [0])
            out.append(f'<coil localId="{next(ids)}" negated="false" storage="none">{pos}{feed(refs)}<connectionPointOut/>'
                       f'<variable>{escape(r["out"])}</variable></coil>')
    return (f'<LD><leftPowerRail localId="0">{pos}<connectionPointOut formalParameter="none"/></leftPowerRail>' + "".join(out) +
            f'<rightPowerRail localId="2147483646">{pos}</rightPowerRail></LD>')


def plcopen_xml():
    stamp = "2027-01-01T08:00:00"
    scale = "".join(f'<{k}><scaling x="1" y="1"/></{k}>' for k in ("fbd", "ld", "sfc"))
    pous = "".join(f'<pou name="{n}" pouType="program"><interface/><body>{ladder_body(p["rungs"])}</body></pou>'
                   for n, p in PROGRAMS.items())
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project xmlns="http://www.plcopen.org/xml/tc6_0200">'
            f'<fileHeader companyName="" productName="build_ladder.py" productVersion="1" creationDateTime="{stamp}"/>'
            f'<contentHeader name="StarDeltaPump" modificationDateTime="{stamp}"><coordinateInfo>{scale}</coordinateInfo></contentHeader>'
            f'<types><dataTypes/><pous>{pous}</pous></types><instances><configurations/></instances></project>\n')


def check_xml(text):
    """Read the XML back, follow the wires and compare with the equations for every input combination."""
    ns = "{http://www.plcopen.org/xml/tc6_0200}"
    tested = 0
    for pou in ET.fromstring(text).iter(ns + "pou"):
        body = pou.find(f"{ns}body/{ns}LD")
        nodes = {e.get("localId"): e for e in body}
        rungs = PROGRAMS[pou.get("name")]["rungs"]
        ends = [e for e in body if e.tag in (ns + "coil", ns + "block")]
        assert len(ends) == len(rungs), pou.get("name")

        def power(e, v):
            refs = [c.get("refLocalId") for c in e.findall(f"{ns}connectionPointIn/{ns}connection")]
            return any(value(nodes[n], v) for n in refs)

        def value(e, v):
            if e.tag == ns + "leftPowerRail":
                return True
            if e.tag == ns + "inVariable":
                return v[e.find(ns + "expression").text]
            return power(e, v) and v[e.find(ns + "variable").text] != (e.get("negated") == "true")

        for r, e in zip(rungs, ends):
            out, expr = equation(r).rstrip(";").split(" := ")
            names = sorted(set(re.findall(r"GVL_[\w.]+", expr)))
            code = re.sub(r"GVL_[\w.]+", lambda m: f"v['{m[0]}']", expr)
            code = code.replace("AND", "and").replace("NOT", "not").replace(" OR ", " or ")
            for combo in itertools.product((False, True) if "series" in r else (0.0, 1.0, 2.0), repeat=len(names)):
                v = dict(zip(names, combo))
                if "box" in r:
                    a, b = (v[nodes[p.find(f"{ns}connectionPointIn/{ns}connection").get("refLocalId")].find(ns + "expression").text]
                            for p in e.findall(f"{ns}inputVariables/{ns}variable")[1:])
                    got = a >= b if e.get("typeName") == "GE" else a < b
                    target = e.find(f"{ns}outputVariables/{ns}variable/{ns}connectionPointOut/{ns}expression").text
                else:
                    got, target = power(e, v), e.find(ns + "variable").text
                assert (target, got) == (out, bool(eval(code, {"v": v}))), (r["title"], v)
                tested += 1
    return tested


if __name__ == "__main__":
    xml = plcopen_xml()
    print("ladder.xml: wiring equals the equations in", check_xml(xml), "input combinations")
    (ROOT / "codesys" / "ladder.xml").write_text(xml, encoding="utf-8", newline="\n")
    for name, p in PROGRAMS.items():
        f = ROOT / "codesys" / "POUs" / f"{name}_LD.md"
        f.write_text(markdown(name, p), encoding="utf-8", newline="\n")
        print("written", f.relative_to(ROOT))
