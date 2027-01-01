"""Random operation: press buttons and inject faults at random, check the safety rules every scan.

The rules must hold in any situation, not only in the planned test cases.
Run:  python python/random_test.py [number of runs]
"""

import os
import random
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from test_cases import Rig

INJECT = ["xKM1_Welded", "xKM2_Welded", "xKM3_Welded", "xKM1_Failed", "xKM2_Failed", "xKM3_Failed",
          "xStalled", "xOverload160", "xPhaseLoss", "xUndervoltage", "xPowerDip", "xLowSuction",
          "xHotBearing", "xValveStuck"]


def one_run(seed, minutes=6):
    rnd = random.Random(seed)
    r = Rig()
    seen, problems = Counter(), []
    km3_open_since = r.t
    prev = dict(state=r.state, start=False, fault=False)
    for k in range(int(minutes * 6000)):
        if k % 10 == 0:                                   # an operator acts at most every 0.1 s
            p = rnd.random()
            if p < 0.030:
                r.hmi.xStartPB = not r.hmi.xStartPB
            elif p < 0.036:
                r.hmi.xStopPressed = not r.hmi.xStopPressed
            elif p < 0.060:
                r.hmi.xResetPB = not r.hmi.xResetPB
            elif p < 0.063:
                r.hmi.xEStopPressed = not r.hmi.xEStopPressed
            elif p < 0.068:
                r.sim.xBreakerReclose = not r.sim.xBreakerReclose
            elif p < 0.073:
                name = rnd.choice(INJECT)
                setattr(r.inj, name, not getattr(r.inj, name))
            elif p < 0.085:                               # maintenance clears everything
                for name in INJECT:
                    setattr(r.inj, name, False)
                r.hmi.xEStopPressed = r.hmi.xStopPressed = False
                r.sim.xBreakerReclose = True
                if rnd.random() < 0.3:
                    r.ret.lrTheta = min(r.ret.lrTheta, 0.5)
            if seed % 2:                                  # half of the runs also imitate a coding error
                if rnd.random() < 0.002:
                    r.sim.xTestReqKM2 = not r.sim.xTestReqKM2
                if rnd.random() < 0.002:
                    r.sim.xTestReqKM3 = not r.sim.xTestReqKM3
        r.scan()                                          # also checks: outputs off when stopped or E-stop pressed
        io, now = r.io, r.state
        test_bits = r.sim.xTestReqKM2 or r.sim.xTestReqKM3
        if io.DI_KM3_Fb:
            km3_open_since = None
        elif km3_open_since is None:
            km3_open_since = r.t
        rules = {
            "KM2 and KM3 outputs on together": io.DQ_KM2_Delta and io.DQ_KM3_Star,
            "contactor output on during a fault": r.st.xFaultActive and (io.DQ_KM1_Main or io.DQ_KM2_Delta or io.DQ_KM3_Star),
            "started without a new START press": now == "STAR" != prev["state"] and not (io.DI_StartPB and not prev["start"]),
            "started from a state other than READY": now == "STAR" != prev["state"] and prev["state"] != "READY",
            "started with STOP pressed": now == "STAR" != prev["state"] and not io.DI_StopPB_OK,
            "KM2 commanded while KM3 is closed": io.DQ_KM2_Delta and io.DI_KM3_Fb,
            "delta without dead time": not test_bits and now == "DELTA" != prev["state"]
            and (km3_open_since is None or r.t - km3_open_since < 0.099),
            "left FAULT without RESET": prev["state"] == "FAULT" != now and not io.DI_ResetPB,
            "short circuit without a weld": r.contact_overlap and not test_bits
            and not any(getattr(r.inj, f"xKM{i}_Welded") for i in (1, 2, 3)) and r.sim.xBreakerClosed and io.DI_KM2_Fb and io.DI_KM3_Fb,
        }
        problems += [f"seed {seed} t={r.t:.2f}: {name}" for name, broken in rules.items() if broken]
        if len(problems) > 3:
            break
        if r.st.xFaultActive and not prev["fault"]:
            seen[f"F{r.fault:02d}"] += 1
        if now == "STAR" != prev["state"]:
            seen["starts"] += 1
        if now == "DELTA" != prev["state"]:
            seen["reached delta"] += 1
        prev = dict(state=now, start=io.DI_StartPB, fault=r.st.xFaultActive)
    return r.scans, seen, problems


if __name__ == "__main__":
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    t0, scans, seen, problems = time.time(), 0, Counter(), []
    with ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) // 2))) as pool:
        for n, c, p in pool.map(one_run, range(runs)):
            scans, seen, problems = scans + n, seen + c, problems + p
    print(f"{runs} random runs, {scans:,} scans ({scans / 360000:.1f} h simulated), {time.time() - t0:.0f} s")
    print("covered:", ", ".join(f"{k} {v}" for k, v in sorted(seen.items())))
    print("rule violations:", len(problems))
    print("\n".join(problems[:10]))
    sys.exit(1 if problems else 0)
