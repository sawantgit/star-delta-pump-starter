"""Runs the test cases in CODESYS simulation mode, in real time.

Three CODESYS processes work side by side, each with its own copy of the project (about 1.2 GB of RAM each).
A full run takes about 15 minutes and writes docs/codesys_results.md.
Run:  python python/run_in_codesys.py [T01 T24 ...]
"""

import queue
import sys
import tempfile
import threading
import time
from datetime import datetime

sys.dont_write_bytecode = True
from codesys_link import COMMON, ROOT, Codesys, CodesysRig  # noqa: E402
from test_cases import CASES, Fail  # noqa: E402

WORKERS, ATTEMPTS = 3, 3
STARTING = threading.Lock()         # logins at the same moment fail, so start one process after another
LONGEST_FIRST = ["T41", "T14", "T43", "T40", "T06", "T36", "T34", "T21", "T39", "T38"]


def run_case(codesys, case):
    """Repeat a case when the PC was too slow, as the test plan demands."""
    t0 = time.time()
    for attempt in range(1, ATTEMPTS + 1):
        rig, problem = None, ""
        try:
            rig = CodesysRig(codesys)
            case["fn"](rig)
        except Fail as e:
            problem = str(e)
        except RuntimeError as e:                 # an error message from CODESYS, not a test result
            problem = "script error: " + str(e).strip().splitlines()[-1]
        if case["id"] == "T43":
            codesys.ask(do="restart", interval="t#10ms")
        if rig is None or not rig.slow:
            break
    if rig is None:
        raise RuntimeError(problem)
    return dict(id=case["id"], title=case["title"], group=case["group"], ok=not problem and not rig.slow, problem=problem,
                notes="; ".join(rig.notes), slow=rig.slow, overlap=rig.overlap, looks=rig.scans, attempts=attempt, seconds=time.time() - t0)


def worker(number, todo, results, folder):
    codesys = None
    try:
        with STARTING:
            codesys = Codesys(ROOT / "codesys" / "StarDeltaPump.project", folder, number)
        while True:
            try:
                case = todo.get_nowait()
            except queue.Empty:
                return
            r = run_case(codesys, case)
            results[case["id"]] = r
            print(f"{r['id']} {'ok  ' if r['ok'] else 'FAIL'} {r['seconds']:4.0f} s  {r['title']}  [{r['notes']}] {r['problem']}"
                  + (f"  slow scans {r['slow']}" if r["slow"] else "") + (f"  attempt {r['attempts']}" if r["attempts"] > 1 else ""), flush=True)
    finally:
        if codesys:
            codesys.close()


def report(results, minutes):
    done = [results[c["id"]] for c in CASES if c["id"] in results]
    good = sum(r["ok"] for r in done)
    version = COMMON.parent.parent.name
    L = ["# CODESYS results", "",
         f"Program: {version}, simulation mode, device CODESYS Control Win V3 x64. Run on {datetime.now():%Y-%m-%d %H:%M}, {minutes:.0f} minutes.", "",
         "These results come from **CODESYS itself**, in real time. A script pressed the buttons and read the values. "
         "The steps and limits are those of the [test plan](stage5_test_plan.md).", "",
         "- Times marked as trip or delay are measured by the PLC (*Start to trip*, *Switch to trip*).",
         "- Other times are read from outside every 0.2 s, so they can be off by about 0.25 s.",
         "- The KM2 and KM3 overlap counter runs inside the PLC and checks every cycle.",
         "- The screens were not used in this run.", "",
         f"**{good} of {len(done)} cases gave the expected result.** "
         f"Cycles with KM2 and KM3 outputs both on: **{sum(r['overlap'] for r in done)}**.", ""]
    for group in dict.fromkeys(c["group"] for c in CASES):
        L += [f"## {group}", "", "| ID | Test | Result | Measured |", "|---|---|---|---|"]
        for r in done:
            if r["group"] == group:
                text = r["notes"] or "States and messages as expected"
                extra = f" ({r['attempts']} attempts, PC was too slow before)" if r["attempts"] > 1 else ""
                L.append(f"| {r['id']} | {r['title']} | {'As expected' if r['ok'] else '**Different**: ' + (r['problem'] or 'slow scans')}{extra} | {text} |")
        L.append("")
    (ROOT / "docs" / "codesys_results.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def main():
    wanted = [a for a in sys.argv[1:] if a.startswith("T")]
    cases = [c for c in CASES if not wanted or c["id"] in wanted]
    cases.sort(key=lambda c: LONGEST_FIRST.index(c["id"]) if c["id"] in LONGEST_FIRST else 99)
    todo, results, t0 = queue.Queue(), {}, time.time()
    for c in cases:
        todo.put(c)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        threads = [threading.Thread(target=worker, args=(n, todo, results, folder)) for n in range(min(WORKERS, len(cases)))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    good = sum(r["ok"] for r in results.values())
    minutes = (time.time() - t0) / 60
    print(f"{good} of {len(cases)} cases gave the expected result in CODESYS, {minutes:.1f} minutes")
    if not wanted and len(results) == len(CASES):
        report(results, minutes)
        print("written docs/codesys_results.md")
    sys.exit(0 if good == len(cases) else 1)


if __name__ == "__main__":
    main()
