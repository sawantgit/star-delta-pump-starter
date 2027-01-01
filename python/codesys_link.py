"""Connects the test cases to a program running in CODESYS simulation mode.

CodesysRig has the same interface as Rig in test_cases.py. There, one scan is one
step of a simulated clock. Here, time is real and a "scan" is one look at the PLC.
"""

import json
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

from test_cases import STATE, Fail, Rig

ROOT = Path(__file__).resolve().parent.parent
COMMON = next(iter(sorted(Path("C:/Program Files").glob("CODESYS 3.5*/CODESYS/Common"), reverse=True)), None)
STRUCTS = {"stInj", "stLatch", "stRecord", "stKPI", "stPerm", "fbRecorder", "fbLog"}
ARRAYS = {"asMissing": (1, 11), "asEvents": (1, 10), "audiTrips": (1, 12), "axLatched": (1, 12),
          "asNewest": (1, 10), "astEvents": (0, 100), "arTrip_s": (1, 4)}
STATES = {"NOT_READY": 0, "READY": 10, "STAR": 20, "IN_TRANSITION": 30, "DELTA": 40, "STOPPING": 50, "FAULT": 90}
TIMES = {"tDeadTime", "tStarTime", "tContactorCheck"}


def to_python(text):
    """CODESYS shows values as TRUE, REAL#1.5, 'text', E_State.READY and so on."""
    if text in ("TRUE", "FALSE"):
        return text == "TRUE"
    if text.startswith("'"):
        return text[1:-1].replace("$'", "'").replace("$$", "$")
    if text.startswith("E_State."):
        return STATES[text[8:]]
    if text.startswith("DT#") or text.startswith("DATE_AND_TIME#"):
        return text
    number = text.split("#")[-1]
    return float(number) if re.search(r"[.eE]", number) or text.startswith(("REAL", "LREAL")) else int(number)


def to_codesys(name, v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return f"T#{v}MS" if name.split(".")[-1] in TIMES else repr(v)


class Node:
    """A structure or block in the PLC. Reading an attribute reads the variable."""

    def __init__(self, rig, path):
        self.__dict__.update(_rig=rig, _path=path)

    def __getattr__(self, name):
        path = f"{self._path}.{name}"
        if name in STRUCTS:
            return Node(self._rig, path)
        return Array(self._rig, path, *ARRAYS[name]) if name in ARRAYS else self._rig.read(path)

    def __setattr__(self, name, value):
        path = f"{self._path}.{name}"
        self._rig.writes[path] = to_codesys(path, value)
        self._rig.values.pop(path, None)


class Array:
    def __init__(self, rig, path, low, size):
        self.rig, self.path, self.low, self.size = rig, path, low, size

    def __len__(self):
        return self.size

    def __getitem__(self, i):
        if i >= self.size:
            raise IndexError
        path = f"{self.path}[{i + self.low}]"
        return Node(self.rig, path) if self.path.endswith("astEvents") else self.rig.read(path)


class Codesys:
    """One CODESYS process with its own copy of the project."""

    def __init__(self, project, folder, number):
        self.copy = Path(folder) / f"test{number}.project"
        shutil.copy2(project, self.copy)
        server = socket.create_server(("127.0.0.1", 0))
        server.settimeout(120)
        profile = next((COMMON.parent / "Profiles").glob("*.profile.xml")).name.replace(".profile.xml", "")
        env = dict(os.environ, PUMP_PROJECT=str(self.copy), PUMP_PORT=str(server.getsockname()[1]))
        self.out = open(Path(folder) / f"codesys{number}.txt", "w")
        self.process = subprocess.Popen(
            f'"{COMMON / "CODESYS.exe"}" --profile="{profile}" --noUI --runscript="{ROOT / "codesys" / "test_server.py"}"',
            env=env, stdout=self.out, stderr=self.out, creationflags=subprocess.CREATE_NO_WINDOW)
        self.link, _ = server.accept()
        self.link.settimeout(120)
        self.stream = self.link.makefile("rw")
        assert self.stream.readline() == "{}\n", "the program did not start in CODESYS"

    def ask(self, **command):
        self.stream.write(json.dumps(command) + "\n")
        self.stream.flush()
        line = self.stream.readline()
        if not line:
            raise RuntimeError("CODESYS closed the connection")
        answer = json.loads(line)
        if "error" in answer:
            raise RuntimeError(answer["error"])
        return answer

    def close(self):
        try:
            self.stream.write('{"do": "quit"}\n')
            self.stream.flush()
            self.process.wait(60)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()
        self.out.close()


class CodesysRig(Rig):
    slack = 0.25          # s, uncertainty of times measured from outside the PLC

    def __init__(self, codesys):
        self.codesys, self.plc = codesys, self
        self.values, self.writes, self.watch = {}, {}, {}
        self.log, self.notes, self.overlap, self.contact_overlap, self.scans = [], [], 0, 0, 0
        self.slow = 0
        self._start()
        self.run(0.5)

    # the parts of the PLC that the test cases use
    def __getattr__(self, name):
        if name.startswith(("GVL_", "PRG_")):
            return Node(self, name)
        raise AttributeError(name)

    def _start(self, retained=None, interval=None):
        self.codesys.ask(do="restart", interval=interval)
        self.values.clear()

    def warm_reset(self):
        self.codesys.ask(do="warm")
        self.values.clear()

    @property
    def t(self):
        return time.perf_counter()

    @property
    def scan_ms(self):
        return 10

    @scan_ms.setter
    def scan_ms(self, ms):
        self._start(interval=f"t#{ms}ms")

    def read(self, path):
        if path not in self.values:
            self.watch[path] = True
            self.exchange([path])
        return self.values[path]

    def exchange(self, names):
        writes, self.writes = self.writes, {}
        if writes:
            self.codesys.ask(do="scan", write=writes, read=[])
            time.sleep(0.03)                      # at least two PLC cycles see the new inputs
        raw = self.codesys.ask(do="scan", write={}, read=list(names))["values"]
        self.values.update((n, to_python(v)) for n, v in zip(names, raw))

    def scan(self):
        self.values.clear()
        for n in ("DQ_KM1_Main", "DQ_KM2_Delta", "DQ_KM3_Star", "DQ_Valve_Open", "DI_KM2_Fb", "DI_KM3_Fb"):
            self.watch[f"GVL_IO.{n}"] = True
        for n in ("GVL_Status.eState", "GVL_Status.udiSlowScans", "GVL_HMI.xEStopPressed", "GVL_Sim.xTestReqKM2",
                  "GVL_Sim.xTestReqKM3", "PRG_Main.fbRecorder.udiOverlap"):
            self.watch[n] = True
        self.exchange(self.watch)
        self.scans += 1
        v = self.values
        on = [n for n in ("DQ_KM1_Main", "DQ_KM2_Delta", "DQ_KM3_Star", "DQ_Valve_Open") if v["GVL_IO." + n]]
        self.overlap = max(self.overlap, v["PRG_Main.fbRecorder.udiOverlap"])      # counted by the PLC in every cycle
        self.contact_overlap += v["GVL_IO.DI_KM2_Fb"] and v["GVL_IO.DI_KM3_Fb"]
        self.slow = max(self.slow, v["GVL_Status.udiSlowScans"])
        state = STATE[v["GVL_Status.eState"]]
        if not self.log or self.log[-1][1] != state:
            self.log.append((self.t, state))
        test_bits = v["GVL_Sim.xTestReqKM2"] or v["GVL_Sim.xTestReqKM3"]
        if on and state in ("FAULT", "STOPPING", "NOT_READY", "READY") and not test_bits:
            raise Fail(f"{on} on in state {state}")
        if v["GVL_HMI.xEStopPressed"] and set(on) - {"DQ_Valve_Open"}:
            raise Fail("output on with E-stop pressed")

    def run(self, seconds):
        end = self.t + seconds
        self.scan()
        while self.t < end:
            time.sleep(min(0.02, max(0.0, end - self.t)))
            self.scan()
