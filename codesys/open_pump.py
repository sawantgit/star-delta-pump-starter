# Opens StarDeltaPump.project, logs in to the simulation and starts the program.
# Started by open_pump.cmd in the project folder. Without the login, CODESYS only shows the drawing view of the screens.
from __future__ import print_function
import os

project = projects.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "StarDeltaPump.project"))
app = project.find("Application", True)[0]
project.active_application = app
if not project.find("Device", True)[0].get_simulation_mode():
    raise Exception("Tick Online > Simulation first. This script is only for simulation.")

plc = online.create_online_application(app)
plc.login(OnlineChangeOption.Never, True)
if plc.application_state != ApplicationState.run:
    plc.start()
print("The pump program is running. If the screen is not visible, double-click VIS_Main in the device tree.")
