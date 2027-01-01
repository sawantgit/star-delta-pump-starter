# Guided demo in CODESYS, about 100 seconds: normal start, low suction trip, welded KM3, E-stop.
#
# 1. Open StarDeltaPump.project and double-click VIS_Main, so that the operator screen is visible.
# 2. Tools > Scripting > Execute Script File > this file.
# It logs in to simulation if needed, then presses the buttons in the PLC. The screen shows what happens.
from __future__ import print_function


class Demo(object):
    def __init__(self):
        project = projects.primary
        if project is None:
            raise Exception("Open StarDeltaPump.project first.")
        device = project.find("Device", True)[0]
        if not device.get_simulation_mode():
            raise Exception("Tick Online > Simulation first. This demo is only for simulation.")
        self.plc = online.create_online_application(project.active_application)
        if not self.plc.is_logged_in:
            self.plc.login(OnlineChangeOption.Never, True)
        if self.plc.application_state != ApplicationState.run:
            self.plc.start()

    def say(self, text):
        print("DEMO: " + text)

    def wait(self, seconds):
        system.delay(int(seconds * 1000))               # the screen keeps working meanwhile

    def write(self, name, value):
        self.plc.set_prepared_value(name, "TRUE" if value else "FALSE")
        self.plc.write_prepared_values()

    def press(self, button):
        self.write("GVL_HMI." + button, True)
        self.wait(0.4)
        self.write("GVL_HMI." + button, False)

    def wait_for(self, state, seconds):
        for _ in range(int(seconds * 4)):
            if self.plc.read_value("GVL_HMI.sState") == "'%s'" % state:
                return
            self.wait(0.25)
        raise Exception("Expected %s, but the state is %s" % (state, self.plc.read_value("GVL_HMI.sState")))

    def clear_all(self):
        for name in ("GVL_HMI.xStartPB", "GVL_HMI.xStopPressed", "GVL_HMI.xResetPB", "GVL_HMI.xEStopPressed",
                     "GVL_Sim.stInj.xLowSuction", "GVL_Sim.stInj.xKM3_Welded", "GVL_Sim.xBreakerReclose"):
            self.write(name, False)

    def run(self):
        self.clear_all()
        self.wait_for("READY", 10)

        self.say("1. Normal start. KM3 and KM1 close: star. Then KM3 opens and KM2 closes: delta.")
        self.press("xStartPB")
        self.wait_for("DELTA", 15)
        self.wait(8)

        self.say("2. Low suction. After 3 s the pump trips with F10. The screen shows cause and first check.")
        self.write("GVL_Sim.stInj.xLowSuction", True)
        self.wait_for("FAULT", 6)
        self.wait(7)
        self.write("GVL_Sim.stInj.xLowSuction", False)
        self.wait(1)
        self.press("xResetPB")
        self.wait_for("READY", 15)
        self.wait(2)

        self.say("3. KM3 welds during star. KM2 is never closed, and the breaker Q1 is tripped: F08.")
        self.press("xStartPB")
        self.wait(3)
        self.write("GVL_Sim.stInj.xKM3_Welded", True)
        self.wait_for("FAULT", 12)
        self.wait(9)
        self.write("GVL_Sim.stInj.xKM3_Welded", False)
        self.wait(2)
        self.write("GVL_Sim.xBreakerReclose", True)
        self.wait(0.5)
        self.write("GVL_Sim.xBreakerReclose", False)
        self.wait(1)
        self.press("xResetPB")
        self.wait_for("READY", 15)
        self.wait(2)

        self.say("4. E-stop while running. Releasing it does not restart the motor. It needs RESET, then START.")
        self.press("xStartPB")
        self.wait_for("DELTA", 15)
        self.wait(5)
        self.write("GVL_HMI.xEStopPressed", True)
        self.wait(5)
        self.write("GVL_HMI.xEStopPressed", False)
        self.wait(4)
        self.press("xResetPB")
        self.wait_for("READY", 15)
        self.say("End. KM2 and KM3 outputs on together: %s cycles." % self.plc.read_value("PRG_Main.fbRecorder.udiOverlap").split("#")[-1])


demo = Demo()
try:
    demo.run()
finally:
    demo.clear_all()
