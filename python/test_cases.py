"""Test cases: one definition for the CODESYS test plan and the Python pre-check.

Each case has the steps a person follows in CODESYS and a function that performs
the same steps on the Structured Text through st_runner.py.
"""

from st_runner import PLC

STATE = {0: "NOT_READY", 10: "READY", 20: "STAR", 30: "TRANSITION", 40: "DELTA",
         50: "STOPPING", 90: "FAULT"}
CASES = []


class Fail(Exception):
    pass


class Rig:
    """Drives the simulated PLC and watches the safety rules on every scan."""

    cache = {}
    slack = 0.0       # extra tolerance for times that are not measured by the PLC itself

    def __init__(self, patch=None):
        key = repr(patch)
        if key not in Rig.cache:
            Rig.cache = {key: PLC(patch)}      # keep only the latest version
        self.plc = Rig.cache[key]
        self.plc._start(retained=None)
        self.plc.scan_ms = 10
        self.t = 0.0
        self.log = []          # (time, state)
        self.notes = []
        self.overlap = 0       # scans with KM2 and KM3 outputs both on
        self.contact_overlap = 0
        self.scans = 0
        self.run(0.1)

    # shortcuts
    @property
    def io(self): return self.plc.GVL_IO
    @property
    def hmi(self): return self.plc.GVL_HMI
    @property
    def sim(self): return self.plc.GVL_Sim
    @property
    def inj(self): return self.plc.GVL_Sim.stInj
    @property
    def par(self): return self.plc.GVL_Param
    @property
    def st(self): return self.plc.GVL_Status
    @property
    def ret(self): return self.plc.GVL_Retain
    @property
    def rec(self): return self.plc.PRG_Main.fbRecorder
    @property
    def state(self): return STATE[self.st.eState]
    @property
    def fault(self): return self.ret.stLatch.iFirstOut

    def scan(self):
        self.plc.scan()
        self.t += self.plc.scan_ms / 1000
        self.scans += 1
        io = self.io
        if io.DQ_KM2_Delta and io.DQ_KM3_Star:
            self.overlap += 1
        if io.DI_KM2_Fb and io.DI_KM3_Fb:
            self.contact_overlap += 1
        if not self.log or self.log[-1][1] != self.state:
            self.log.append((self.t, self.state))
        if self.state in ("FAULT", "STOPPING", "NOT_READY", "READY"):
            on = [n for n in ("DQ_KM1_Main", "DQ_KM2_Delta", "DQ_KM3_Star", "DQ_Valve_Open") if getattr(io, n)]
            if on and not (self.sim.xTestReqKM2 or self.sim.xTestReqKM3):
                raise Fail(f"{on} on in state {self.state}")
        if self.hmi.xEStopPressed and (io.DQ_KM1_Main or io.DQ_KM2_Delta or io.DQ_KM3_Star):
            raise Fail("output on with E-stop pressed")

    def run(self, seconds):
        for _ in range(int(round(seconds * 1000 / self.plc.scan_ms))):
            self.scan()

    def until(self, cond, limit, what):
        t0 = self.t
        while not cond():
            if self.t - t0 > limit:
                raise Fail(f"{what}: not reached in {limit} s (state {self.state}, fault {self.fault})")
            self.scan()
        return self.t - t0

    def to(self, state, limit=30):
        return self.until(lambda: self.state == state, limit, f"state {state}")

    def trip(self, code, limit=30):
        dt = self.until(lambda: self.fault != 0, limit, f"fault F{code:02d}")
        if self.fault != code:
            raise Fail(f"expected F{code:02d}, got F{self.fault:02d}")
        return dt

    def press(self, button, seconds=0.2):
        setattr(self.hmi, button, True)
        self.run(seconds)
        setattr(self.hmi, button, False)
        self.run(0.02)

    def start(self):
        self.to("READY")
        self.press("xStartPB")

    def running(self):
        self.start()
        self.until(lambda: self.st.xRunning, 15, "running")
        self.run(6)

    def reset(self):
        self.press("xResetPB")

    def ok(self, cond, what):
        if not cond:
            raise Fail(what)

    def near(self, what, got, ref, tol):
        if abs(got - ref) > tol:
            raise Fail(f"{what}: {got:.2f}, expected {ref} +/- {tol}")
        self.notes.append(f"{what} {got:.2f}")

    def note(self, text):
        self.notes.append(text)

    def recover(self, code):
        """Reset, prove no restart, prove a new start is needed."""
        self.ok(self.state == "FAULT", "should be in FAULT")
        self.run(0.5)          # nobody presses RESET within milliseconds of a trip
        self.reset()
        self.ok(self.fault == 0, f"reset refused, blocked by F{self.st.iResetBlockedBy:02d}")
        self.run(20)
        self.ok(self.state == "READY", f"expected READY after reset, is {self.state}")


def case(group, title, steps, expected):
    def deco(fn):
        CASES.append({"id": f"T{len(CASES) + 1:02d}", "group": group, "title": title,
                      "steps": steps, "expected": expected, "fn": fn})
        return fn
    return deco


RESET = "Clear the injection. Press RESET."

# =============================================================== normal operation


@case("Normal operation", "Normal start",
      ["Wait for READY. Press START.", "Watch the states and the recorder values on the fault injection page."],
      "STAR, TRANSITION, DELTA. KM3 closes before KM1. 95% speed at about 6.2 s, changeover at about 96%, "
      "star current about 139 A, peak after changeover 110 to 150 A. Valve command 2 s after KM2. No fault.")
def _(r):
    r.to("READY")
    r.hmi.xStartPB = True
    order = []
    t0 = r.t
    k2 = valve = None
    while r.t - t0 < 20:
        r.scan()
        for n in ("KM3", "KM1", "KM2"):
            if getattr(r.io, f"DI_{n}_Fb") and n not in order:
                order.append(n)
                k2 = r.t if n == "KM2" else k2
        if valve is None and r.io.DQ_Valve_Open:
            valve = r.t
    r.hmi.xStartPB = False
    r.ok(order == ["KM3", "KM1", "KM2"], f"closing order {order}")
    events = [r.hmi.asEvents[i].split("  ")[-1] for i in (2, 1, 0)]        # recorded by the PLC in every cycle
    r.ok(events == ["READY -> STAR", "STAR -> TRANSITION", "TRANSITION -> DELTA"], f"states {events}")
    r.near("star A", r.rec.rPeakStar_A, 139, 3)
    r.near("t95 s", r.rec.rTime95_s, 6.2, 0.3)
    r.near("changeover %", r.rec.rChangeover_pct, 96, 1.5)
    r.near("peak A", r.rec.rPeakDelta_A, 130, 20)
    r.near("valve delay s", valve - k2, 2.0, 0.05 + r.slack)
    r.ok(r.fault == 0 and r.st.xRunning, "should be running without a fault")


@case("Normal operation", "Normal stop from DELTA",
      ["Start the pump and wait for Running.", "Press STOP."],
      "All contactor outputs off at once. STOPPING, then NOT READY while the valve closes, then READY. "
      "No fault, and no failure counted.")
def _(r):
    r.running()
    r.hmi.xStopPressed = True
    r.scan()
    r.ok(not (r.io.DQ_KM1_Main or r.io.DQ_KM2_Delta or r.io.DQ_KM3_Star or r.io.DQ_Valve_Open), "outputs still on")
    r.run(0.2)
    r.hmi.xStopPressed = False
    r.ok(r.state == "NOT_READY" and r.hmi.asMissing[0] == "Discharge valve not closed", "should wait for the valve")
    r.near("READY after s", r.to("READY") + 0.2, 5.0, 0.3 + r.slack)
    r.ok(r.fault == 0 and r.ret.stKPI.udiFailures == 0, "stop counted as failure")


@case("Normal operation", "Stop in STAR",
      ["Press START. Press STOP about 3 s later."],
      "STOPPING, all contactors open, then READY. No fault. KM2 never closes.")
def _(r):
    r.start()
    r.run(3)
    r.press("xStopPressed")
    r.ok(r.state in ("NOT_READY", "READY") and not r.io.DI_KM2_Fb, f"state {r.state}")
    r.to("READY")
    r.ok(r.fault == 0, "fault on stop")


@case("Normal operation", "Stop in TRANSITION",
      ["Set GVL_Param.tDeadTime to T#5S so that you have time to act.", "Press START. When TRANSITION shows, press STOP.",
       "Set tDeadTime back to T#100MS."],
      "STOPPING, all contactors open. KM2 never closes. No fault.")
def _(r):
    r.par.tDeadTime = 5000
    r.start()
    r.to("TRANSITION")
    r.run(1)
    r.press("xStopPressed")
    r.ok(r.state in ("NOT_READY", "READY") and r.fault == 0, f"state {r.state} fault {r.fault}")
    r.ok("DELTA" not in [s for _, s in r.log], "reached DELTA")


@case("Normal operation", "Stop beats start",
      ["In READY, hold STOP and press START. With one mouse, write GVL_HMI.xStopPressed and xStartPB instead.",
       "Release STOP while START is still held.", "Release both."],
      "The motor never starts. Message: stop button pressed or its circuit is open.")
def _(r):
    r.to("READY")
    r.hmi.xStopPressed = True
    r.run(0.2)
    r.hmi.xStartPB = True
    r.run(0.5)
    r.ok(r.state == "READY" and r.hmi.sMessage.startswith("Stop button"), r.hmi.sMessage)
    r.hmi.xStopPressed = False
    r.run(2)
    r.ok(r.state == "READY", "started from a held button")
    r.ok("STAR" not in [s for _, s in r.log] and r.ret.stKPI.udiStarts == 0, "KM3 was pulsed for a moment")


@case("Normal operation", "Each missing permissive blocks the start and is named",
      ["In READY, set one at a time: E-stop, phase loss, undervoltage, low suction, hot bearing (wait 10 s), KM1 welded.",
       "Also write GVL_Retain.lrTheta := 1.2.", "Press START each time, then clear the injection."],
      "NOT READY (FAULT for E-stop and the welded contactor). The screen names the missing permissive. START does nothing.")
def _(r):
    names = {"xPhaseLoss": "Phase missing or reversed", "xUndervoltage": "Supply voltage below 90 %",
             "xLowSuction": "Suction pressure below 0.7 bar", "xHotBearing": "Bearing at or above 80 degC"}
    for inj, text in names.items():
        r.to("READY", 60)
        setattr(r.inj, inj, True)
        r.run(20)
        r.press("xStartPB")
        r.ok(r.state == "NOT_READY" and text in r.hmi.asMissing and r.fault == 0, f"{inj}: {r.state} {r.hmi.asMissing}")
        setattr(r.inj, inj, False)
        r.run(20)
    r.ret.lrTheta = 1.2
    r.run(0.1)
    r.press("xStartPB")
    r.ok(r.state == "NOT_READY" and "Motor too hot to start" in r.hmi.asMissing, "theta permissive")
    r.ret.lrTheta = 0.0
    r.to("READY")
    r.inj.xKM1_Welded = True
    r.run(0.05)
    r.ok("KM1 main not confirmed open" in r.hmi.asMissing, "KM1 permissive")


# =============================================================== F01 in every state
F01_EXP = "F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs."


def estop(r):
    r.hmi.xEStopPressed = True
    r.scan()
    r.ok(r.state == "FAULT" and r.fault == 1, f"state {r.state} fault {r.fault}")
    r.run(1)
    r.reset()
    r.ok(r.fault == 1, "reset accepted while pressed")
    r.hmi.xEStopPressed = False
    r.run(2)
    r.ok(r.state == "FAULT", "left FAULT without a reset")
    r.recover(1)
    r.ok(r.ret.stKPI.udiFailures == 0 and r.ret.stKPI.audiTrips[0] == 1, "KPI")


@case("F01 E-stop in every state", "E-stop in NOT READY",
      ["Turn on low suction to get NOT READY. Press E-STOP.", "Try RESET, release E-STOP, clear suction, RESET."], F01_EXP)
def _(r):
    r.inj.xLowSuction = True
    r.run(0.5)
    r.ok(r.state == "NOT_READY", r.state)
    r.inj.xLowSuction = False
    r.hmi.xEStopPressed = True
    estop(r)


@case("F01 E-stop in every state", "E-stop in READY", ["In READY press E-STOP.", "Try RESET, release E-STOP, RESET."], F01_EXP)
def _(r):
    r.to("READY")
    estop(r)


@case("F01 E-stop in every state", "E-stop in STAR", ["Press START. Press E-STOP about 3 s later.", "Release, RESET."], F01_EXP)
def _(r):
    r.start()
    r.run(3)
    estop(r)


@case("F01 E-stop in every state", "E-stop in TRANSITION",
      ["Set tDeadTime to T#5S. Press START.", "Press E-STOP when TRANSITION shows. Release, RESET.", "Set tDeadTime back."], F01_EXP)
def _(r):
    r.par.tDeadTime = 5000
    r.start()
    r.to("TRANSITION")
    r.run(1)
    estop(r)


@case("F01 E-stop in every state", "E-stop in DELTA", ["Start and wait for Running. Press E-STOP.", "Release, RESET."], F01_EXP)
def _(r):
    r.running()
    r.hmi.xEStopPressed = True
    r.scan()
    r.near("outputs off, contacts open after s",
           r.until(lambda: not (r.io.DI_KM1_Fb or r.io.DI_KM2_Fb), 1, "contactors open") + 0.01, 0.04, 0.02 + r.slack)
    r.hmi.xEStopPressed = True
    estop(r)


@case("F01 E-stop in every state", "E-stop in STOPPING",
      ["Set GVL_Param.tContactorCheck to T#10S. Start the pump.", "Turn on KM1 welded, press STOP. The state stays in STOPPING.",
       "Press E-STOP. Clear the weld, release, RESET.", "Set tContactorCheck back to T#200MS."],
      "F01 at once and FAULT. " + "After the weld is cleared: release, RESET, READY.")
def _(r):
    r.par.tContactorCheck = 10000
    r.running()
    r.inj.xKM1_Welded = True
    r.press("xStopPressed")
    r.run(1)
    r.ok(r.state == "STOPPING", r.state)
    r.hmi.xEStopPressed = True
    r.scan()
    r.ok(r.fault == 1 and r.state == "FAULT", f"{r.state} {r.fault}")
    r.inj.xKM1_Welded = False
    r.hmi.xEStopPressed = False
    r.run(1)
    r.recover(1)


@case("F01 E-stop in every state", "E-stop while already in FAULT",
      ["While running, turn on low suction and wait for F10.", "Press E-STOP. Clear suction. Press RESET.", "Release E-STOP. Press RESET."],
      "F10 stays as the recorded first fault. The first RESET is refused because F01 is still present. The second works.")
def _(r):
    r.running()
    r.inj.xLowSuction = True
    r.trip(10)
    r.hmi.xEStopPressed = True
    r.run(0.5)
    r.inj.xLowSuction = False
    r.run(0.1)
    r.reset()
    r.ok(r.fault == 10 and r.st.iResetBlockedBy == 1, f"fault {r.fault} blocked by {r.st.iResetBlockedBy}")
    r.hmi.xEStopPressed = False
    r.run(0.1)
    r.recover(10)


# =============================================================== F02 to F12


@case("F02 to F12", "F02: 160% load at 20 s",
      ["Write GVL_Retain.lrTheta := 0. Press START.", "When the recorder time reaches 20 s, turn on 160% load.", "Wait for the trip. " + RESET],
      "F02 at about 130 s after START. RESET is refused until thermal falls below 75.6%, about 260 s later.")
def _(r):
    r.start()
    r.until(lambda: r.rec.rTime_s >= 20, 30, "20 s")
    r.inj.xOverload160 = True
    r.trip(2, 300)
    r.near("trip s", r.rec.rTrip_s, 130, 13)
    r.inj.xOverload160 = False
    r.run(1)
    r.reset()
    r.ok(r.fault == 2, "reset accepted while hot")
    r.near("cooling s", r.until(lambda: r.st.iResetBlockedBy == 0, 400, "cool") + 1.2, 260, 5)
    r.recover(2)


@case("F02 to F12", "F02: stalled rotor with F05 and F06 disabled",
      ["Write lrTheta := 0. Turn on Disable F05, Disable F06 and Stalled rotor.", "Press START.", "Turn all three off. " + RESET],
      "TEST MODE warning on screen. F02 at about 15 s.")
def _(r):
    r.sim.xDisableF05 = r.sim.xDisableF06 = r.inj.xStalled = True
    r.start()
    r.ok(r.hmi.sWarning.startswith("TEST MODE"), "no TEST MODE warning")
    r.trip(2, 60)
    r.near("trip s", r.rec.rTrip_s, 15, 1.5)


@case("F02 to F12", "F03: phase loss while running", ["While running, turn on Phase loss.", RESET], "F03 after 0.5 s.")
def _(r):
    r.running()
    r.inj.xPhaseLoss = True
    r.trip(3)
    r.near("delay s", r.rec.rReaction_s, 0.5, 0.05)
    r.inj.xPhaseLoss = False
    r.run(0.1)
    r.recover(3)


@case("F02 to F12", "F04: undervoltage while running", ["While running, turn on Undervoltage (70%).", "Try RESET while it is still on. " + RESET],
      "F04 after 1 s. RESET is refused until the voltage is back.")
def _(r):
    r.running()
    r.inj.xUndervoltage = True
    r.trip(4)
    r.near("delay s", r.rec.rReaction_s, 1.0, 0.05)
    r.reset()
    r.ok(r.fault == 4, "reset accepted at 70% voltage")
    r.inj.xUndervoltage = False
    r.run(0.1)
    r.recover(4)


@case("F02 to F12", "F05: too slow at the end of the star timer", ["Set tStarTime to T#4S. Press START.", "Set it back to T#8S. RESET."],
      "F05 when the star timer ends. KM2 never closes.")
def _(r):
    r.par.tStarTime = 4000
    r.start()
    r.trip(5)
    r.near("trip s", r.rec.rTrip_s, 4.1, 0.1)
    r.ok("TRANSITION" not in [s for _, s in r.log], "left STAR")
    r.par.tStarTime = 8000
    r.recover(5)


@case("F02 to F12", "F06: stalled at start", ["Turn on Stalled rotor. Press START.", RESET], "F06 3 s after KM1 closes.")
def _(r):
    r.inj.xStalled = True
    r.start()
    r.trip(6)
    r.near("trip s", r.rec.rTrip_s, 3.08, 0.05)
    r.inj.xStalled = False
    r.recover(6)


@case("F02 to F12", "F06: pump jams while running", ["While running, turn on Stalled rotor.", RESET],
      "Speed collapses and F06 trips as it passes 10%, within about 2 s.")
def _(r):
    r.running()
    r.inj.xStalled = True
    r.trip(6)
    dt = r.rec.rReaction_s
    r.ok(dt < 2, f"took {dt:.2f} s")
    r.note(f"trip after {dt:.2f} s")
    r.inj.xStalled = False
    r.recover(6)


@case("F02 to F12", "F07: each contactor fails to close",
      ["Turn on KM3 failed, press START. " + RESET, "Repeat with KM1 failed, then KM2 failed."],
      "F07 200 ms after the missing contactor is commanded, and the screen names it. For KM2 this is after changeover.")
def _(r):
    for km in ("xKM3_Failed", "xKM1_Failed", "xKM2_Failed"):
        r.to("READY")
        setattr(r.inj, km, True)
        r.start()
        r.trip(7)
        r.scan()
        r.ok(r.hmi.sFault.endswith(km[1:4]) and getattr(r.hmi, km[:4] + "_Alarm"), f"screen shows {r.hmi.sFault}")
        r.note(f"{km[1:4]} trip {r.rec.rTrip_s:.2f} s")
        setattr(r.inj, km, False)
        r.run(0.1)
        r.recover(7)


@case("F02 to F12", "F07: KM1 drops out while running", ["While running, turn on KM1 failed, then turn it off again.", "RESET."],
      "F07 at once. KM1 does not reclose when the injection is cleared.")
def _(r):
    r.running()
    r.inj.xKM1_Failed = True
    r.trip(7)
    dt = r.rec.rReaction_s
    r.ok(dt <= 0.06, f"took {dt:.2f} s")
    r.note(f"trip after {dt * 1000:.0f} ms")
    r.inj.xKM1_Failed = False
    r.run(2)
    r.ok(not r.io.DI_KM1_Fb, "KM1 reclosed")
    r.recover(7)


@case("F02 to F12", "F08: welded KM1 at stop",
      ["While running, turn on KM1 welded. Press STOP.", "Clear the weld. Press RESET.", "Press Reclose Q1. Press RESET."],
      "F08 after 200 ms. Shunt trip on, Q1 opens. RESET is refused until the weld is cleared and Q1 is reclosed.")
def _(r):
    r.running()
    r.inj.xKM1_Welded = True
    r.hmi.xStopPressed = True
    r.trip(8)
    r.near("trip s", r.rec.rReaction_s, 0.2, 0.05)
    r.scan()
    r.ok(r.hmi.sFault.endswith("KM1") and r.hmi.xKM1_Alarm, r.hmi.sFault)
    r.hmi.xStopPressed = False
    r.ok(r.io.DQ_Q1_ShuntTrip, "no shunt trip")
    r.run(0.1)
    r.ok(not r.sim.xBreakerClosed, "Q1 still closed")
    r.run(5)
    r.inj.xKM1_Welded = False
    r.run(2)
    r.reset()
    r.ok(r.fault == 8, "reset accepted with Q1 open")
    r.sim.xBreakerReclose = True
    r.run(0.2)
    r.sim.xBreakerReclose = False
    r.recover(8)


@case("F02 to F12", "F08: welded KM3 at changeover",
      ["Press START. During STAR turn on KM3 welded.", "Watch the changeover. Clear, Reclose Q1, RESET."],
      "KM3 does not open. F08 after 200 ms with Q1 tripped. KM2 is never commanded, so there is no short circuit.")
def _(r):
    r.start()
    r.run(3)
    r.inj.xKM3_Welded = True
    seen, t0 = [], r.t
    while r.fault == 0 and r.t - t0 < 20:
        r.scan()
        seen.append(r.io.DQ_KM2_Delta)
    r.ok(r.fault == 8 and not any(seen), f"fault {r.fault}, KM2 commanded {any(seen)}")
    r.run(0.1)
    r.ok(not r.sim.xBreakerClosed and not r.sim.xShortCircuit, "breaker or short circuit")
    r.note(f"trip {r.rec.rTrip_s:.2f} s")


@case("F02 to F12", "F08: Q1 reclosed while a contactor is still welded",
      ["Repeat the KM1 weld at stop. With F08 active and the weld still on, press Reclose Q1."],
      "The shunt trip stays on and Q1 does not stay closed. The motor does not turn.")
def _(r):
    r.running()
    r.inj.xKM1_Welded = r.inj.xKM2_Welded = True
    r.press("xStopPressed")
    r.until(lambda: r.fault == 8, 2, "F08")
    r.run(30)
    r.sim.xBreakerReclose = True
    r.run(1)
    r.ok(not r.sim.xBreakerClosed and r.io.AI_Speed_rpm == 0, "motor energised by a reclose")


@case("F02 to F12", "F09: star and delta closed together",
      ["Press START. During STAR turn on KM2 welded.", "Clear, Reclose Q1, RESET."],
      "F09 at once, shunt trip on, Q1 open. The simulated plant shows a short circuit. "
      "Outputs KM2 and KM3 are still never on together.")
def _(r):
    r.start()
    r.run(3)
    r.inj.xKM2_Welded = True
    r.trip(9)
    dt = r.rec.rReaction_s
    r.ok(dt <= 0.03 and r.io.DQ_Q1_ShuntTrip and r.sim.xShortCircuit, "F09 response")
    r.note(f"trip after {dt * 1000:.0f} ms")
    r.run(1)
    r.inj.xKM2_Welded = False
    r.run(1.5)
    r.sim.xBreakerReclose = True
    r.run(0.2)
    r.recover(9)


@case("F02 to F12", "F10: low suction, and a short dip that must not trip",
      ["While running, turn on Low suction for 2 s, then off.", "Turn it on again and leave it on.", RESET],
      "The 2 s dip does not trip. The second one trips F10 after 3 s.")
def _(r):
    r.running()
    r.inj.xLowSuction = True
    r.run(2)
    r.inj.xLowSuction = False
    r.run(2)
    r.ok(r.fault == 0, "tripped on a 2 s dip")
    r.inj.xLowSuction = True
    r.trip(10)
    r.near("delay s", r.rec.rReaction_s, 3.0, 0.05)
    r.inj.xLowSuction = False
    r.run(0.1)
    r.recover(10)


@case("F02 to F12", "F11: bearing warning, then trip",
      ["While running, turn on Hot bearing and watch the temperature.", "Clear it. Try RESET at once, then again below 80 °C."],
      "W01 warning at 80 °C with the motor still running. F11 2 s after reaching 90 °C. RESET is refused until below 80 °C.")
def _(r):
    r.running()
    r.inj.xHotBearing = True
    r.until(lambda: r.st.xW01_BearingWarm, 60, "W01")
    r.ok(r.fault == 0 and r.io.AI_BearingTemp_C >= 80 and r.state == "DELTA", "W01")
    r.until(lambda: r.io.AI_BearingTemp_C >= 90, 60, "90 C")
    r.near("delay s", r.trip(11), 2.0, 0.05 + r.slack)
    r.inj.xHotBearing = False
    r.run(0.1)
    r.reset()
    r.ok(r.fault == 11, "reset accepted while hot")
    r.until(lambda: r.io.AI_BearingTemp_C < 79, 60, "cool")
    r.recover(11)


@case("F02 to F12", "F12: start sequence too long", ["Set tStarTime to T#13S. Press START.", "Set it back to T#8S. RESET."],
      "F12 12 s after START, still in STAR.")
def _(r):
    r.par.tStarTime = 13000
    r.start()
    r.trip(12)
    r.near("trip s", r.rec.rTrip_s, 12, 0.1)
    r.par.tStarTime = 8000
    r.recover(12)


# =============================================================== interlocks and restart


@case("Interlocks and restart", "Both contactor requests forced on",
      ["In READY write GVL_Sim.xTestReqKM2 and xTestReqKM3 := TRUE in one go: prepare both, then Write values. "
       "One mouse cannot press both buttons at once, and the first request alone trips F08.", "Turn both off in one go.",
       "Press START. During STAR turn on Test request KM2.", "RESET. Start again and during DELTA turn on Test request KM3."],
      "KM2 and KM3 outputs are never on together. In READY neither closes. In STAR and DELTA the running contactor "
      "drops out and F07 trips. The overlap counter stays 0.")
def _(r):
    r.to("READY")
    r.sim.xTestReqKM2 = r.sim.xTestReqKM3 = True
    r.run(1)
    r.ok(not (r.io.DQ_KM2_Delta or r.io.DQ_KM3_Star), "an output came on")
    r.sim.xTestReqKM2 = r.sim.xTestReqKM3 = False
    r.start()
    r.run(3)
    r.sim.xTestReqKM2 = True
    r.trip(7)
    r.sim.xTestReqKM2 = False
    r.run(0.5)
    r.recover(7)
    r.running()
    r.sim.xTestReqKM3 = True
    r.trip(7)
    r.sim.xTestReqKM3 = False
    r.run(6)
    r.ok(r.overlap == 0 and r.contact_overlap == 0 and r.rec.udiOverlap == 0, "overlap")


@case("Interlocks and restart", "START held during reset",
      ["Cause F10, then clear it. Hold START (with one mouse, write GVL_HMI.xStartPB := TRUE), press RESET, "
       "keep holding START for 10 s.", "Release START and press it again."],
      "No start while START is held. The new press starts the motor.")
def _(r):
    r.running()
    r.inj.xLowSuction = True
    r.trip(10)
    r.inj.xLowSuction = False
    r.run(8)
    r.hmi.xStartPB = True
    r.run(0.5)
    r.reset()
    r.run(10)
    r.ok(r.state == "READY", f"{r.state} with START held")
    r.hmi.xStartPB = False
    r.run(0.2)
    r.press("xStartPB")
    r.ok(r.state == "STAR", r.state)


@case("Interlocks and restart", "Power dip of 0.5 s", ["While running, press Power dip.", "Watch for 20 s without touching anything. RESET."],
      "The contactors drop out and F04 latches at once. When power returns the motor does not restart.")
def _(r):
    r.running()
    r.inj.xPowerDip = True
    r.trip(4)
    r.near("trip s", r.rec.rReaction_s, 0.05, 0.03)
    r.run(20)
    r.inj.xPowerDip = False
    r.ok(r.state == "FAULT" and r.io.AI_SupplyVolt_pct == 100 and not r.io.DI_KM1_Fb, "restarted")
    r.recover(4)


@case("Interlocks and restart", "Power dip of 20 ms", ["Set GVL_Sim.rPowerDip_s to 0.02. While running, press Power dip.", "Set it back to 0.5."],
      "The motor keeps running. The dip is shorter than the contactor release time.")
def _(r):
    r.sim.rPowerDip_s = 0.02
    r.running()
    r.inj.xPowerDip = True
    r.run(5)
    r.ok(r.state == "DELTA" and r.fault == 0, f"{r.state} F{r.fault:02d}")


@case("Interlocks and restart", "PLC power cycle while running and in FAULT",
      ["While running, use Online > Reset warm, then Start. CODESYS closes the VIS_FaultInject tab: open it again.",
       "Cause F10. Use Reset warm and Start again.", "RESET."],
      "After the first cycle the motor stays stopped and thermal % is kept. After the second, F10 is still latched.")
def _(r):
    r.running()
    r.run(60)
    theta = r.ret.lrTheta
    r.plc.warm_reset()
    r.run(5.5)
    r.ok(r.state == "READY" and abs(r.ret.lrTheta - theta) < 0.02 and theta > 0.2, f"{r.state} theta {r.ret.lrTheta}")
    r.running()
    r.inj.xLowSuction = True
    r.trip(10)
    r.plc.warm_reset()
    r.run(1)
    r.ok(r.state == "FAULT" and r.fault == 10, "fault lost in the power cycle")
    r.recover(10)


@case("Interlocks and restart", "First-out record survives a second fault",
      ["Turn on KM1 welded while running, then Low suction.", "Wait. Look at the fault and the shunt trip."],
      "F10 is recorded with time, DELTA, about 63 A and 1475 rpm. 200 ms later the shunt trip still operates because of the weld.")
def _(r):
    r.running()
    r.run(5)
    r.inj.xKM1_Welded = True
    r.inj.xLowSuction = True
    r.trip(10)
    rec = r.ret.stLatch.stRecord
    r.ok(rec.iCode == 10 and STATE[rec.eState] == "DELTA", "record")
    r.near("current A", rec.rCurrent_A, 63, 2)
    r.near("speed rpm", rec.rSpeed_rpm, 1475, 5)
    r.run(0.5)
    r.ok(r.fault == 10 and r.ret.stLatch.axLatched[7] and not r.sim.xBreakerClosed, "F08 action lost")


# =============================================================== KPIs, warnings, screen


@case("KPIs, warnings and screen", "KPI arithmetic",
      ["Press Clear KPI. Start, run 60 s, stop.", "Start, cause F10, wait 30 s, clear, RESET.", "Press E-STOP, release, RESET.",
       "Compare the screen with a hand calculation."],
      "2 starts, 1 failure, F01 counted as a trip but not as a failure. MTBF = hours / 1. "
      "MTTR = trip to reset. Availability = MTBF / (MTBF + MTTR).")
def _(r):
    r.press("xClearKPI")
    r.start()
    r.run(60)
    r.press("xStopPressed")
    r.running()
    r.inj.xLowSuction = True
    r.trip(10)
    t0 = r.t
    r.run(30)
    r.inj.xLowSuction = False
    r.run(0.1)
    r.hmi.xResetPB = True
    r.until(lambda: r.fault == 0, 1, "reset")
    repair = r.t - t0
    r.hmi.xResetPB = False
    r.run(1)
    r.hmi.xEStopPressed = True
    r.run(1)
    r.hmi.xEStopPressed = False
    r.run(0.1)
    r.reset()
    k = r.ret.stKPI
    r.ok((k.udiStarts, k.udiFailures, k.udiRepairs, k.audiTrips[0], k.audiTrips[9]) == (2, 1, 1, 1, 1), "counters")
    r.near("MTTR s", r.hmi.rMTTR_h * 3600, repair, 0.05 + r.slack)
    mtbf, mttr = k.lrOperating_s, repair
    r.near("availability %", r.hmi.rAvailability_pct, 100 * mtbf / (mtbf + mttr), 0.1 + r.slack)


@case("KPIs, warnings and screen", "Low suction while stopped is not a failure",
      ["In READY turn on Low suction for 10 s, then off."], "NOT READY, then READY. No fault and no failure counted.")
def _(r):
    r.to("READY")
    r.inj.xLowSuction = True
    r.run(10)
    r.ok(r.state == "NOT_READY" and r.fault == 0 and r.ret.stKPI.udiFailures == 0, "counted")
    r.inj.xLowSuction = False
    r.to("READY")


@case("KPIs, warnings and screen", "Valve stuck and slow start warnings",
      ["Turn on Valve stuck. Start the pump and wait 25 s. Clear it.", "Stop. Set tStarTime to T#5S500MS. Start. Set it back."],
      "W02 10 s after the valve command, without a trip. W03 at changeover (80 to 90% speed), without a trip.")
def _(r):
    r.inj.xValveStuck = True
    r.start()
    r.until(lambda: r.io.DQ_Valve_Open, 15, "valve command")
    r.near("W02 delay s", r.until(lambda: r.st.xW02_ValveSlow, 15, "W02"), 10, 0.1 + r.slack)
    r.ok(r.fault == 0 and r.state == "DELTA", "tripped")
    r.inj.xValveStuck = False
    r.press("xStopPressed")
    r.run(25)
    r.par.tStarTime = 5500
    r.start()
    r.to("DELTA")
    r.ok(r.st.xW03_SlowStart and r.fault == 0, "W03")
    r.near("changeover %", r.rec.rChangeover_pct, 85, 5)


@case("KPIs, warnings and screen", "Event buffer and lamp test",
      ["Start and stop the pump a few times. Look at the newest events. The index is PRG_Main.fbLog.iNext.",
       "Press Lamp test."],
      "Newest event on top. The buffer index wraps after 100 entries. Both lamps light only while Lamp test is held.")
def _(r):
    log = r.plc.PRG_Main.fbLog
    while log.udiTotal < 130:
        r.start()
        r.run(0.5)
        r.press("xStopPressed")
        r.run(0.2)
    r.ok(len(log.astEvents) == 100 and log.iNext == log.udiTotal % 100, "wrap")
    r.ok(log.asNewest[0].endswith(log.astEvents[(log.iNext - 1) % 100].sText), "newest first")
    r.note(f"{log.udiTotal} events, newest '{log.asNewest[0]}'")
    r.to("READY")
    r.hmi.xLampTest = True
    r.run(0.1)
    r.ok(r.io.DQ_RunLamp and r.io.DQ_FaultLamp, "lamps")
    r.hmi.xLampTest = False
    r.run(0.1)
    r.ok(not (r.io.DQ_RunLamp or r.io.DQ_FaultLamp), "lamps stay on")


# =============================================================== reference values


@case("Reference values", "Changeover too early, and direct-on-line",
      ["Turn on Disable F05. Set tStarTime to T#4S, start, note the peak, stop.", "Repeat with T#2S.",
       "Repeat with T#0S. This is almost a direct-on-line start.", "Restore T#8S and turn off Disable F05."],
      "Peaks of about 354 A, 395 A and 418 A.")
def _(r):
    r.sim.xDisableF05 = True
    for ms, ref in ((4000, 354), (2000, 395), (0, 418)):
        r.par.tStarTime = ms
        r.running()
        r.near(f"star {ms / 1000:.0f} s peak A", r.rec.rPeakDelta_A, ref, ref * 0.02)
        r.press("xStopPressed")
        r.run(40)


@case("Reference values", "Overload block alone",
      ["Turn on Run overload test. Wait 7 minutes.", "Read PRG_OverloadTest.arTrip_s."],
      "7.2 x cold about 8.0 s, 1.5 x hot about 92 s, 1.2 x hot about 409 s, 1.05 x still 0 (no trip). "
      "Class 10: first value 4 to 10 s, second under 240 s.")
def _(r):
    r.sim.xRunOverloadTest = True
    r.run(460)
    t = r.plc.PRG_OverloadTest.arTrip_s
    for i, (ref, tol) in enumerate(((8.0, 0.3), (92, 2), (409, 5))):
        r.near(("7.2x", "1.5x", "1.2x")[i], t[i], ref, tol)
    r.ok(t[3] == 0, "1.05x tripped")


@case("Reference values", "Hot restart at theta = 1.0",
      ["In READY write GVL_Retain.lrTheta := 1.0. Press START at once.", "Watch thermal %."],
      "The start is allowed and does not trip. Thermal peaks at about 89% (theta 1.18).")
def _(r):
    r.to("READY")
    r.ret.lrTheta = 1.0
    r.press("xStartPB")
    peak, t0 = 0, r.t
    while r.t - t0 < 20:
        r.scan()
        peak = max(peak, r.st.rThermal_pct)
    r.ok(r.fault == 0 and r.state == "DELTA", "tripped or refused")
    r.near("thermal peak %", peak, 89.4, 1)


@case("Reference values", "Slower task cycle gives the same result",
      ["Set the MainTask interval to 20 ms. Download and repeat the normal start.", "Set it back to 10 ms."],
      "Changeover speed and peak current within 10% of T01, because the model measures real elapsed time.")
def _(r):
    for ms in (20, 16):
        r.plc._start(retained=None)
        r.plc.scan_ms = ms
        r.run(0.2)
        r.start()
        r.until(lambda: r.st.xRunning, 15, "running")
        r.near(f"{ms} ms scan: changeover %", r.rec.rChangeover_pct, 96, 1.5)
        r.near("peak A", r.rec.rPeakDelta_A, 130, 20)
