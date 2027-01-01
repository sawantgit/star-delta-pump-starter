"""Run every test case on the Structured Text and write the test documents.

Run:  python python/run_tests.py          all cases
      python python/run_tests.py T05 T20  chosen cases, no files written

Writes:
  docs/stage5_test_plan.md   for you to fill in during CODESYS tests
  docs/python_precheck.md    results of this run. NOT CODESYS results
"""

import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from st_runner import STError
from test_cases import CASES, Fail, Rig

DOCS = Path(__file__).resolve().parent.parent / "docs"

# Deliberate damage to the ST. A useful test suite must notice each one.
MUTANTS = [
    ("KM2 requested during STAR", "FB_StarDelta.st", "xReqKM2 := (eState = E_State.DELTA);",
     "xReqKM2 := (eState = E_State.DELTA) OR (eState = E_State.STAR);"),
    ("Dead time removed", "FB_StarDelta.st", "            IF tonDead.Q THEN", "            IF TRUE THEN"),
    ("Start by level, not edge", "FB_StarDelta.st", "fbStartEdge.Q AND xStopOK", "xStartPB AND xStopOK"),
    ("Stop ignored in READY", "FB_StarDelta.st", "fbStartEdge.Q AND xStopOK", "fbStartEdge.Q"),
    ("Reset without checking the cause", "FB_FaultManager.st", " AND (iResetBlockedBy = 0) THEN", " THEN"),
    ("Dropped contactor may reclose", "FB_FaultManager.st", "tonVolt.Q OR (xLost AND xLowVolt)", "tonVolt.Q"),
    ("Second fault overwrites the first", "FB_FaultManager.st", "IF stLatch.iFirstOut = 0 THEN", "IF TRUE THEN"),
    ("No shunt trip on F08", "FB_FaultManager.st", "tofShunt(IN := axCond[E_Fault.F08_FAIL_TO_OPEN] OR", "tofShunt(IN := FALSE OR"),
    ("E-stop counted as a failure", "FB_KPI.st", "IF iTripCode <> E_Fault.F01_ESTOP THEN", "IF TRUE THEN"),
    ("Star heating without the 1.732", "FB_MotorSim.st", "lrIw := lrCurve / c_lrSqrt3;", "lrIw := lrCurve;"),
    ("Fixed 10 ms model step", "PRG_Main.st", "lrDt := TIME_TO_LREAL(tNow - tLast) / 1000.0;", "lrDt := 0.010;"),
    ("KM2 rung without interlock", "PRG_Outputs.st",
     "GVL_Status.xReqKM2_Eff AND NOT GVL_Status.xReqKM3_Eff AND NOT GVL_IO.DI_KM3_Fb AND", "GVL_Status.xReqKM2_Eff AND"),
]


def execute(c, patch=None):
    try:
        r = Rig(patch)
        c["fn"](r)
        if r.overlap or r.rec.udiOverlap:
            raise Fail(f"KM2 and KM3 outputs both on for {r.overlap} scans")
        return True, "; ".join(r.notes), r.scans
    except (Fail, STError) as e:
        return False, str(e), 0


def job_case(i):
    return execute(CASES[i])


def job_mutant(k):
    """Run cases on one damaged version until a case notices. Slow cases last."""
    _, file, old, new = MUTANTS[k]
    for c in sorted(CASES, key=lambda c: c["title"] in SLOW):
        good, text, _ = execute(c, {file: (old, new)})
        if not good:
            return c["id"], text
    return None


SLOW = {"Overload block alone", "Changeover too early, and direct-on-line", "F02: 160% load at 20 s"}


def main():
    chosen = [c for c in CASES if not sys.argv[1:] or c["id"] in sys.argv[1:]]
    results, scans, t0 = [], 0, time.time()
    pool = ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) // 2)))
    todo = [] if sys.argv[1:] else [pool.submit(job_mutant, k) for k in range(len(MUTANTS))]
    for c, (good, text, n) in zip(chosen, pool.map(job_case, [CASES.index(c) for c in chosen])):
        scans += n
        results.append((c, good, text))
        print(f"{c['id']} {'ok  ' if good else 'FAIL'} {c['title']}  [{text}]")
    bad = [c["id"] for c, good, _ in results if not good]
    print(f"\n{len(results) - len(bad)} of {len(results)} cases agree with the expected result, "
          f"{scans} scans, {time.time() - t0:.0f} s. Not CODESYS results.")
    if sys.argv[1:]:
        return 1 if bad else 0

    print("\nDamaged versions of the code (each must be noticed):")
    mutants = []
    for (title, _, _, _), f in zip(MUTANTS, todo):
        hit = f.result()
        mutants.append((title, hit))
        print(f"  {'noticed by ' + hit[0] if hit else 'NOT NOTICED':<18} {title}")
    print(f"Finished in {time.time() - t0:.0f} s")
    write_plan()
    write_precheck(results, scans, mutants)
    return 1 if bad or any(h is None for _, h in mutants) else 0


def filled_in(path):
    """The run record line and the Actual and Pass/Fail cells that are already in the plan. They must survive a new run."""
    record, cells = "**Run record:** who, date, CODESYS version", {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = re.match(r"\| (T\d\d) \|.*\|([^|]*)\|([^|]*)\|$", line)
            if row:
                cells[row[1]] = "|".join(f" {c.strip()} " if c.strip() else " " for c in row.groups()[1:])
            elif line.startswith("**Run record:**"):
                record = line
    return record, cells


def write_plan():
    plan = DOCS / "stage5_test_plan.md"
    record, cells = filled_in(plan)
    L = ["# Stage 5: CODESYS test plan", "",
         f"{len(CASES)} cases. **Actual** and **Pass/Fail** are for the run on the CODESYS screens. A blank cell means that the case has not been done there yet.", "",
         record, "",
         "A script has already run all cases in CODESYS: [codesys_results.md](codesys_results.md). Use it to compare, not to copy.", "",
         "Injection switches and recorder values are on the screen `VIS_FaultInject`. Settings such as `GVL_Param.tStarTime` "
         "are changed online: type the new value in *Prepared value*, then *Debug > Write values*.", "",
         "**Before each case**",
         "1. Clear all injections and test switches.",
         "2. Restore the settings: `tStarTime` 8 s, `tDeadTime` 100 ms, `tContactorCheck` 200 ms.",
         "3. Reset any fault and wait for READY.",
         "4. For timing cases, write `GVL_Retain.lrTheta := 0`.", "",
         "**After every case**",
         "- `udiOverlap` (KM2 and KM3 outputs both on) must be 0. If it is not, the case fails.",
         "- `GVL_Status.udiSlowScans` must be 0. If it rises, the PC was too slow and the timing is not valid. Repeat the case.",
         "- Record the CODESYS version and the date at the top of your results.", ""]
    group = None
    for c in CASES:
        if c["group"] != group:
            group = c["group"]
            L += [f"## {group}", "", "| ID | Steps | Expected | Actual | Pass/Fail |", "|---|---|---|---|---|"]
        steps = "<br>".join(f"{i}. {s}" for i, s in enumerate(c["steps"], 1))
        L.append(f"| {c['id']} | **{c['title']}**<br>{steps} | {c['expected']} |{cells.get(c['id'], ' | ')}|")
        nxt = CASES.index(c) + 1
        if nxt == len(CASES) or CASES[nxt]["group"] != group:
            L.append("")
    plan.write_text("\n".join(L), encoding="utf-8", newline="\n")


def write_precheck(results, scans, mutants):
    good = sum(g for _, g, _ in results)
    L = ["# Python pre-check of the Structured Text", "",
         "> **These are not CODESYS results.** `python/st_runner.py` reads the `.st` files and the ladder definitions, "
         "translates them to Python and runs them on a simulated 10 ms clock. Do not copy anything from here into the "
         "*Actual* column of the test plan.", "",
         f"**Result:** {good} of {len(results)} cases agree with the expected result, over {scans:,} scans. "
         "KM2 and KM3 outputs were checked on every scan and were never on together.", "",
         "| ID | Case | Agrees | Measured in Python |", "|---|---|---|---|"]
    L += [f"| {c['id']} | {c['title']} | {'yes' if g else '**NO**'} | {t} |" for c, g, t in results]
    L += ["", "## Do the tests notice broken code?", "",
          "Each line is a deliberate error put into a copy of the code. The error must make at least one case fail.", "",
          "| Deliberate error | Noticed by |", "|---|---|"]
    L += [f"| {t} | {h[0] if h else '**not noticed**'} |" for t, h in mutants]
    L += ["", "## What this does not prove", "",
          "- That CODESYS compiles the code. Its compiler has rules that this checker does not know.",
          "- Real task timing, screen behaviour, or whether RETAIN works in simulation mode.",
          "- That you drew the ladder correctly. The harness runs the rung definitions, not your drawing.", ""]
    (DOCS / "python_precheck.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
