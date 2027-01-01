"""Live demo: the operator screens, driven by the real Structured Text in real time.

This is Python running the code from codesys/. It is not CODESYS.
Run:  python python/demo.py        (opens http://localhost:8770, stop with Ctrl+C)
"""

import json
import re
import sys
import threading
import time
import webbrowser
from collections import deque
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.dont_write_bytecode = True
from build_screens import inject_screen, main_screen  # noqa: E402
from test_cases import Rig  # noqa: E402

PORT = 8770
COLOURS = {"red": "#F07369", "amber": "#F0AA28", "mid grey": "#A0A0A0"}
SCREENS = {"VIS_Main": main_screen(), "VIS_FaultInject": inject_screen()}
ALARM = re.compile(r"Toggle color: `([^`]+)`\. Alarm fill: ([a-z ]+)")
INPUT = re.compile(r"Inputs > (Tap|Toggle): `([^`]+)`")
COMPARE = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b, "<>": lambda a, b: a != b}

ITEMS, INPUTS = [], {}
for screen in SCREENS.values():
    for n, item in enumerate(screen.items):
        item["id"] = f"{screen.name}_{n}"
        ITEMS.append(item)
        if m := INPUT.search(item["prop"]):
            INPUTS[m[2]] = m[1]


# ------------------------------------------------------- variables of the running program
def locate(plc, path):
    """Return (container, key) for a path such as GVL_Retain.stKPI.audiTrips[3]."""
    *parents, last = re.findall(r"\w+", path)
    obj = plc
    for p in parents:
        obj = getattr(obj, p)
    return (obj, int(last) - 1) if last.isdigit() else (obj, last)      # all arrays shown start at 1


def read(plc, path):
    obj, key = locate(plc, path)
    return obj[key] if isinstance(key, int) else getattr(obj, key)


def condition(plc, text):
    m = re.fullmatch(r"(NOT )?([\w.\[\]]+)(?: (>=|<>|>|<) (.+))?", text)
    v = read(plc, m[2])
    if m[3]:
        v = COMPARE[m[3]](v, "" if m[4] == "''" else float(m[4]))
    return not v if m[1] else bool(v)


def shown(plc, item):
    if not item["var"]:
        return item["text"]
    v = read(plc, item["var"])
    if isinstance(v, bool):
        v = "TRUE" if v else "FALSE"
    return item["text"] % v


# ------------------------------------------------------------------------ guided demo
def guided(d):
    """Presses the same buttons a person would. Yields once per PLC scan."""
    def say(text):
        d.caption = text

    def hold(seconds):
        for _ in range(int(seconds * 100)):
            yield

    def until(cond, limit=30):
        for _ in range(int(limit * 100)):
            if cond():
                return
            yield
        raise RuntimeError(f"guided demo stuck in {d.rig.state}")

    def tap(name):
        setattr(d.rig.hmi, name, True)
        yield from hold(0.2)
        setattr(d.rig.hmi, name, False)

    r = d.rig
    yield from until(lambda: r.state == "READY")
    say("1. READY. Every start condition is met and the discharge valve is closed.")
    yield from hold(5)
    yield from tap("xStartPB")
    say("2. START pressed. KM3 closes first, then KM1. In star the motor draws about 140 A instead of 418 A, "
        "but it gets only one third of the torque.")
    yield from hold(5.5)
    say("3. Now watch the changeover. KM3 must be confirmed open, then 100 ms of dead time, and only then KM2 closes.")
    yield from until(lambda: r.state == "DELTA")
    yield from hold(1)
    say(f"4. DELTA. The current jumped to {r.rec.rPeakDelta_A:.0f} A for a moment. The valve opens 2 s later and the "
        "current settles near 63 A.")
    yield from until(lambda: r.io.DQ_Valve_Open)
    yield from hold(6)

    r.inj.xLowSuction = True
    say("5. Fault 1: suction pressure is lost. The PLC waits 3 s, so a short dip does not trip the pump.")
    yield from until(lambda: r.st.xFaultActive)
    say("6. F10 tripped. The screen shows the cause, what to check first, and the time, current and speed at the trip.")
    yield from hold(7)
    yield from tap("xResetPB")
    say("7. RESET is refused, because the cause is still there.")
    yield from hold(5)
    r.inj.xLowSuction = False
    yield from hold(1.5)
    yield from tap("xResetPB")
    yield from until(lambda: not r.st.xFaultActive, 2)
    say("8. Cause removed, RESET accepted. The pump does not restart by itself. It waits for a new START.")
    yield from until(lambda: r.state == "READY")
    yield from hold(4)

    yield from tap("xStartPB")
    say("9. Fault 2, the dangerous one. KM3 is welding shut while the motor starts in star.")
    yield from hold(2)
    r.inj.xKM3_Welded = True
    yield from until(lambda: r.st.xFaultActive)
    say("10. F08: KM3 did not open. KM2 was never switched on, so there was no short circuit. Dropping the coils cannot "
        "open a welded contact, so the PLC tripped breaker Q1.")
    yield from hold(10)
    r.inj.xKM3_Welded = False
    yield from hold(1.5)                 # the shunt trip stays on for 1 s after the weld has gone
    r.sim.xBreakerReclose = True
    yield from hold(0.3)
    r.sim.xBreakerReclose = False
    yield from hold(0.5)
    yield from tap("xResetPB")
    yield from until(lambda: not r.st.xFaultActive, 2)
    say("11. Contactor replaced, Q1 closed again, RESET accepted.")
    yield from until(lambda: r.state == "READY")
    yield from hold(3)

    yield from tap("xStartPB")
    say("12. One more start, to show the E-stop.")
    yield from until(lambda: r.st.xRunning)
    yield from hold(3)
    r.hmi.xEStopPressed = True
    say("13. E-STOP. Everything drops out at once. In a real plant a safety relay does this. The PLC only monitors it.")
    yield from hold(7)
    r.hmi.xEStopPressed = False
    say("14. E-stop released, and nothing restarts. It still needs RESET and then START.")
    yield from hold(5)
    yield from tap("xResetPB")
    yield from until(lambda: r.state == "READY")
    say(f"End of the demo. KM2 and KM3 outputs were on together in {r.overlap} of {r.scans:,} scans. Now try the buttons yourself.")


# ------------------------------------------------------------------- real-time simulation
class Demo:
    def __init__(self):
        self.lock = threading.RLock()
        self.restart()

    def restart(self, play=False):
        with self.lock:
            self.rig = Rig()
            self.speed, self.error = 1, ""
            self.trend, self.peak = deque(maxlen=600), 0.0       # 60 s, one point per 0.1 s
            self.caption = "Press START to run the pump, or play the guided demo."
            self.script = guided(self) if play else None

    def step(self):
        if self.script:
            try:
                next(self.script)
            except StopIteration:
                self.script = None
        self.rig.scan()                                          # also checks the safety rules
        self.peak = max(self.peak, self.rig.st.rLineCurrent_A)   # keep short current peaks visible
        if self.rig.scans % 10 == 0:
            self.trend.append((round(self.rig.t, 1), round(self.peak), round(self.rig.io.AI_Speed_rpm)))
            self.peak = 0.0

    def loop(self):
        last, due = time.perf_counter(), 0.0
        while True:
            time.sleep(0.01)
            now = time.perf_counter()
            with self.lock:
                due = min(due + (now - last) * 100 * self.speed, 200)
                while due >= 1 and not self.error:
                    due -= 1
                    try:
                        self.step()
                    except Exception as e:
                        self.error = f"Simulation stopped: {e}"
            last = now

    def snapshot(self):
        with self.lock:
            plc = self.rig.plc
            texts, fills = {}, {}
            for i in ITEMS:
                if i["var"]:
                    texts[i["id"]] = shown(plc, i)
                if m := ALARM.search(i["prop"]):
                    fills[i["id"]] = COLOURS[m[2]] if condition(plc, m[1]) else ""
            return dict(texts=texts, fills=fills, trend=list(self.trend), now=round(self.rig.t, 1), speed=self.speed,
                        playing=bool(self.script), caption=self.error or self.caption)

    def command(self, c):
        with self.lock:
            if c["do"] == "set":
                kind = INPUTS[c["var"]]                          # only the inputs that exist on the screens
                obj, key = locate(self.rig.plc, c["var"])
                setattr(obj, key, not getattr(obj, key) if kind == "Toggle" else bool(c["value"]))
            elif c["do"] == "speed":
                self.speed = 5 if c["value"] == 5 else 1
            elif c["do"] in ("restart", "play"):
                self.restart(play=c["do"] == "play")


# ------------------------------------------------------------------------------ web page
def draw(screen):
    out = []
    for i in screen.items:
        x, y, w, h = i["x"], i["y"], i["w"], i["h"]
        if i["typ"] == "Line":
            out.append(f'<line x1="{x}" y1="{y}" x2="{x + w}" y2="{y + h}" stroke="#606060" stroke-width="3"/>')
            continue
        if i["typ"] == "Trend":
            out.append(trend_axes(x, y, w, h))
            continue
        fill = "none" if i["typ"] == "Label" else "#F4F4F4" if i["typ"] == "Button" else i["fill"]
        frame = "none" if i["typ"] == "Label" else i["frame"]
        colour = "#A01414" if i["prop"] == "Text colour dark red" else i["color"]
        tx = x + 8 if i["align"] == "start" else x + w / 2
        text = "" if i["var"] else i["text"]
        body = (f'<rect id="{i["id"]}_r" x="{x}" y="{y}" width="{w}" height="{h}" rx="{4 if i["typ"] == "Button" else 0}" '
                f'fill="{fill}" data-fill="{fill}" stroke="{frame}"/>'
                f'<text id="{i["id"]}_t" x="{tx}" y="{y + h / 2 + i["size"] * 0.35:.1f}" font-size="{i["size"]}" '
                f'text-anchor="{i["align"]}" fill="{colour}" font-weight="{"600" if i["bold"] else "400"}">{escape(text)}</text>')
        if i["typ"] == "Button":
            m = INPUT.search(i["prop"])
            action = (f'data-kind="{m[1]}" data-var="{m[2]}"' if m else
                      f'data-kind="Nav" data-var="{re.search(r"visualization: `(.+?)`", i["prop"])[1]}"')
            body = f'<g class="btn" role="button" tabindex="0" aria-label="{escape(i["text"])}" {action}>{body}</g>'
        out.append(body)
    return (f'<svg id="{screen.name}" class="screen" viewBox="0 0 {screen.w} {screen.h}" '
            f'aria-label="{screen.title}">{"".join(out)}</svg>')


def trend_axes(x, y, w, h):
    x0, y0, x1, y1 = x + 46, y + 30, x + w - 50, y + h - 24
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="#606060"/>']
    for k in range(4):
        yy = y1 - (y1 - y0) * k / 3
        s.append(f'<line x1="{x0}" y1="{yy}" x2="{x1}" y2="{yy}" stroke="#DDDDDD"/>'
                 f'<text x="{x0 - 6}" y="{yy + 4}" font-size="12" text-anchor="end" fill="#303030">{150 * k}</text>'
                 f'<text x="{x1 + 6}" y="{yy + 4}" font-size="12" fill="#666666">{[0, 533, 1067, 1600][k]}</text>')
    s.append(f'<line x1="{x0}" y1="{y + 15}" x2="{x0 + 26}" y2="{y + 15}" stroke="#303030" stroke-width="2"/>'
             f'<text x="{x0 + 32}" y="{y + 19}" font-size="13" fill="#303030">Line current, A</text>'
             f'<line x1="{x1 - 116}" y1="{y + 15}" x2="{x1 - 90}" y2="{y + 15}" stroke="#808080" stroke-width="2" stroke-dasharray="6 4"/>'
             f'<text x="{x1 - 84}" y="{y + 19}" font-size="13" fill="#666666">Speed, rpm</text>'
             f'<text x="{(x0 + x1) / 2}" y="{y1 + 17}" font-size="12" text-anchor="middle" fill="#666666">last 60 seconds</text>'
             f'<polyline id="speed" fill="none" stroke="#808080" stroke-width="2" stroke-dasharray="6 4"/>'
             f'<polyline id="current" fill="none" stroke="#303030" stroke-width="2"/>')
    s.append(f'<g id="plot" data-box="{x0},{y0},{x1},{y1}"></g>')
    return "".join(s)


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pump starter live demo</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #D4D4D4; color: #222; font: 16px/1.4 "Segoe UI", Arial, sans-serif; }
  header { position: sticky; top: 0; z-index: 1; background: #262626; color: #F4F4F4; padding: 10px 16px; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  header button { font: inherit; min-height: 40px; padding: 0 16px; border: 1px solid #8A8A8A; border-radius: 4px;
                  background: #3A3A3A; color: #F4F4F4; cursor: pointer; }
  header button:hover { background: #4C4C4C; }
  #play { background: #F4F4F4; color: #222; font-weight: 600; }
  #play:hover { background: #FFFFFF; }
  header small { color: #C8C8C8; font-size: 14px; }
  #caption { margin: 10px 0 0; min-height: 2.8em; font-size: 18px; max-width: 110ch; }
  .screen { display: none; width: 100%; max-width: 1500px; margin: 0 auto; font-family: "Segoe UI", Arial, sans-serif; }
  .screen.on { display: block; }
  .btn { cursor: pointer; user-select: none; touch-action: none; }
  .btn:hover rect { stroke: #000; stroke-width: 2; }
  .btn.down rect { fill: #BDBDBD; }
  :focus-visible { outline: 3px solid #1F5FBF; outline-offset: 2px; }
</style></head><body>
<header>
  <div class="row"><button id="play">Play guided demo</button><button id="speed5">Speed: 1x</button>
  <button id="restart">Restart simulation</button><small>Your PLC code running in Python in real time. Not CODESYS.</small></div>
  <p id="caption" role="status"></p>
</header>
<main>__SCREENS__</main>
<script>
const $ = id => document.getElementById(id);
let state = {}, queue = Promise.resolve();
const send = c => queue = queue.then(() => fetch('/command', {method: 'POST', headers: {'Content-Type': 'application/json'},
  body: JSON.stringify(c)})).catch(() => {});
function show(name) { document.querySelectorAll('.screen').forEach(s => s.classList.toggle('on', s.id === name)); }
show('VIS_Main');

$('play').onclick = () => { if (!state.playing) show('VIS_Main'); send({do: state.playing ? 'restart' : 'play'}); };
$('speed5').onclick = () => send({do: 'speed', value: state.speed === 5 ? 1 : 5});
$('restart').onclick = () => send({do: 'restart'});

document.querySelectorAll('.btn').forEach(b => {
  const {kind, var: name} = b.dataset;
  let since = 0;
  const press = () => {
    if (since) return;
    since = Date.now();
    b.classList.add('down');
    if (kind === 'Tap') send({do: 'set', var: name, value: true});
    if (kind === 'Toggle') send({do: 'set', var: name});
    if (kind === 'Nav') show(name);
  };
  const release = () => {
    if (!since) return;
    const wait = Math.max(0, 200 - (Date.now() - since));   // a quick click must last several PLC scans
    since = 0;
    setTimeout(() => { b.classList.remove('down'); if (kind === 'Tap') send({do: 'set', var: name, value: false}); }, wait);
  };
  b.addEventListener('pointerdown', press);
  ['pointerup', 'pointercancel', 'blur'].forEach(e => window.addEventListener(e, release));
  b.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); press(); } });
  b.addEventListener('keyup', release);
});

const [x0, y0, x1, y1] = $('plot').dataset.box.split(',').map(Number);
const line = (k, max) => state.trend.map(p => (x1 - (state.now - p[0]) * (x1 - x0) / 60).toFixed(1) + ',' +
  (y1 - Math.min(p[k], max) * (y1 - y0) / max).toFixed(1)).join(' ');
async function poll() {
  try {
    state = await (await fetch('/state')).json();
    for (const [id, t] of Object.entries(state.texts)) if ($(id + '_t').textContent !== t) $(id + '_t').textContent = t;
    for (const [id, c] of Object.entries(state.fills)) $(id + '_r').setAttribute('fill', c || $(id + '_r').dataset.fill);
    $('current').setAttribute('points', line(1, 450));
    $('speed').setAttribute('points', line(2, 1600));
    if ($('caption').textContent !== state.caption) $('caption').textContent = state.caption;
    $('play').textContent = state.playing ? 'Stop guided demo' : 'Play guided demo';
    $('speed5').textContent = 'Speed: ' + state.speed + 'x';
  } catch (e) { $('caption').textContent = 'The demo program has stopped. Start it again with: python python/demo.py'; }
  setTimeout(poll, 100);
}
poll();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    demo = None

    def reply(self, code, body=b"", kind="text/plain"):
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Answer only pages opened from this PC."""
        return self.headers.get("Host", "").split(":")[0] in ("localhost", "127.0.0.1")

    def do_GET(self):
        if not self.local():
            self.reply(403)
        elif self.path == "/":
            self.reply(200, PAGE.replace("__SCREENS__", "".join(map(draw, SCREENS.values()))).encode(), "text/html")
        elif self.path == "/state":
            self.reply(200, json.dumps(self.demo.snapshot()).encode(), "application/json")
        else:
            self.reply(404)

    def do_POST(self):
        if not self.local() or self.path != "/command" or self.headers.get("Content-Type") != "application/json":
            return self.reply(403)
        try:
            self.demo.command(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        except (KeyError, TypeError, ValueError):
            return self.reply(400)
        self.reply(204)

    def log_message(self, *args):
        pass


def main():
    Handler.demo = Demo()
    Handler.demo.snapshot()                                      # every variable on the screens must exist
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=Handler.demo.loop, daemon=True).start()
    print(f"Live demo: http://localhost:{PORT}   Stop with Ctrl+C.", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
