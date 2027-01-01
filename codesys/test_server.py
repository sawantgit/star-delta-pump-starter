# Runs inside CODESYS. Starts the program in simulation mode and lets
# python/run_in_codesys.py write inputs and read values over a local connection.
# Started by that program. The settings come from two environment variables.
from __future__ import print_function
import json
import os
import socket
import time
import traceback

PROJECT, PORT = os.environ["PUMP_PROJECT"], int(os.environ["PUMP_PORT"])


def serve(stream, online_app):
    """Answer requests. Returns the new cycle time if one is asked for, or None to quit."""

    def reset(option):
        """CODESYS reports state changes a little late, so wait for each one."""
        def wait(state):
            end = time.time() + 10
            while online_app.application_state != state:
                if time.time() > end:
                    raise Exception("program did not reach the state %s" % state)
                time.sleep(0.02)
        if online_app.application_state == ApplicationState.run:
            online_app.stop()
            wait(ApplicationState.stop)
        online_app.reset(option)
        online_app.start()
        wait(ApplicationState.run)

    for line in iter(stream.readline, ""):
        c, answer = json.loads(line), {}
        try:
            if c["do"] == "quit":
                return None
            if c["do"] == "restart":
                if c.get("interval"):
                    return c["interval"]
                reset(ResetOption.Cold)            # every variable, RETAIN included, gets its initial value
            elif c["do"] == "warm":
                reset(ResetOption.Warm)
            elif c["do"] == "scan":
                if c["write"]:
                    for name, value in c["write"].items():
                        online_app.set_prepared_value(name, value)
                    online_app.write_prepared_values()
                if c["read"]:
                    answer["values"] = ["%s" % v for v in online_app.read_values(tuple(c["read"]))]
        except Exception:
            answer["error"] = traceback.format_exc()
        stream.write(json.dumps(answer) + "\n")
        stream.flush()


link = socket.create_connection(("127.0.0.1", PORT), 30)
link.settimeout(None)
project = projects.open(PROJECT)
app = project.find("Application", True)[0]
project.active_application = app
project.find("Device", True)[0].set_simulation_mode(True)
stream, interval = link.makefile("rw"), "t#10ms"
while interval:
    project.find("MainTask", True)[0].interval = interval
    with online.create_online_application(app) as online_app:      # a new download needs a new connection
        online_app.login(OnlineChangeOption.Never, True)
        online_app.start()
        stream.write("{}\n")
        stream.flush()
        interval = serve(stream, online_app)
        online_app.stop()
        online_app.logout()
project.close()
link.close()
