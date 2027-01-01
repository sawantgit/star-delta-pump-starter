# Star-delta starter for a 37 kW cooling water pump

A simulated PLC project for CODESYS V3.5: sequence, interlocks, 12 faults, operator screen and maintenance KPIs.
The rolling mill plant is hypothetical. No hardware was used.

> **Safety:** in a real plant the E-stop is hardwired through a safety relay that removes contactor power without relying on this
> standard PLC. The PLC only monitors it (ISO 13850, IEC 60204-1). This project is not a safety system.

![Operator screen running in CODESYS](docs/images/codesys_running.jpg)

*Screenshot from CODESYS in simulation mode. The right edge and the bottom are cut off by the window.*

## Status

| Item | Status |
|---|---|
| Design, code, ladder definitions, documents | Complete |
| Checked in Python | 43 of 43 cases agree with the expected result ([details](docs/python_precheck.md)) |
| Random operation in Python | 1.44 million scans with random buttons and faults, no safety rule broken |
| Compiled in CODESYS V3.5 SP22 Patch 6 | 0 errors, 0 warnings |
| Run in CODESYS simulation by a script, 2027-01-01 | 43 of 43 cases gave the expected result ([details](docs/codesys_results.md)) |
| Both screens | Running in CODESYS. Start, stop, reset, E-stop, low suction (F10) and welded contactors (F08) tried with the mouse |
| Full test plan on the CODESYS screens, 2027-01-01 | Done by Claude (AI assistant) with mouse and keyboard: 43 of 43 cases as expected, after one step of T30 was changed ([test plan](docs/stage5_test_plan.md)) |
| My own run of the tests | **Not done yet** |

The Python check reads the real `.st` files and runs them on a simulated clock. It is early evidence, not a CODESYS result.
The script run in CODESYS is real: the program ran in simulation mode while `run_in_codesys.py` pressed the buttons and read the values.

## Open it in CODESYS

Keep the project in a folder with a short path, otherwise the screen buttons ignore the mouse.
Double-click `open_pump.cmd`: it opens the project, logs in to the simulation and starts it.
Or open `codesys/StarDeltaPump.project` by hand, then *Online > Login*, *Debug > Start*, and double-click **VIS_Main**.
The [setup guide](docs/stage4_setup_guide.md) has every click.

For a guided demo of about 100 seconds, run [play_demo.py](codesys/play_demo.py) there with *Tools > Scripting > Execute Script File*.

## Live demo

Python 3 only, no packages:

```powershell
python python\demo.py
```

It opens http://localhost:8770 with both operator screens. **Play guided demo** shows a start, a low suction trip, a welded KM3 and
an E-stop in about 90 seconds, with captions. All buttons also work by hand. Stop the program with Ctrl+C.

The demo runs the project's PLC code in Python. It is not a CODESYS run.

## Where things are

| Path | Content |
|---|---|
| [docs/stage1_design.md](docs/stage1_design.md) | Scope, I/O list, state diagram, cause-and-effect matrix, power and control circuits |
| [docs/stage2_3_code_guide.md](docs/stage2_3_code_guide.md) | What each block does and why |
| [docs/stage4_setup_guide.md](docs/stage4_setup_guide.md) | Opening the finished project, or building it by hand |
| [docs/stage4_screens.md](docs/stage4_screens.md) | Every element of both screens |
| [docs/stage5_test_plan.md](docs/stage5_test_plan.md) | 43 test cases with steps, expected and actual results |
| [docs/codesys_results.md](docs/codesys_results.md) | Results of the script run in CODESYS |
| [docs/stage6_maintenance_pack.md](docs/stage6_maintenance_pack.md) | SOP, lockout/tagout, preventive maintenance, 5-Why, limitations |
| `codesys/StarDeltaPump.project` | **The finished CODESYS project** |
| `codesys/` | Its source: 9 data types, 6 variable lists, 17 ST blocks, 2 ladder programs, 2 screens, and the script that builds the project |
| `python/` | Motor model check, ST runner, test cases, the CODESYS test run, generators for the ladder and the screens |

## How it works

`NOT_READY > READY > STAR (8 s) > TRANSITION (100 ms) > DELTA`, then the valve opens. STOPPING and FAULT are reachable from every
running state.

- KM2 and KM3 are kept apart in the state logic and again in the output rungs.
- The first fault is recorded with time, state, current and speed.
- A welded contactor trips the upstream breaker.
- Nothing restarts by itself after a power dip, reset or E-stop release.

## Results

Measured in CODESYS simulation mode by the script run on 2027-01-01.

| Quantity | Reference | CODESYS | Difference |
|---|---|---|---|
| Star starting current | 139 A | 139.6 A | +0.4% |
| Time to 95% speed in star | about 6.2 s | 6.29 s | +1.5% |
| Speed at changeover | about 96% | 96.8% | +0.8% |
| Peak after changeover | 110 to 150 A | 129 A | within range |
| Peak, star timer 4 s | about 354 A | 354 A | +0.0% |
| Peak, star timer 2 s | about 395 A | 396 A | +0.1% |
| Direct-on-line (star timer 0 s) | 418 A | 419 A | +0.2% |
| Stalled, cold: F02 | about 15 s | 15.4 s | +2.9% |
| 160% load at 20 s: F02 | about 130 s | 130.0 s | +0.0% |
| Overload 7.2 x cold | about 8.0 s | 8.02 s | +0.2% |
| Overload 1.5 x hot | about 92 s | 92.5 s | +0.6% |
| Overload 1.2 x hot | about 409 s | 409.3 s | +0.1% |

## Run the Python checks

Python 3 only, no packages:

```powershell
python python\run_tests.py
```

```powershell
python python\random_test.py
```

To repeat the CODESYS run (about 15 minutes, needs CODESYS and about 4 GB of free RAM):

```powershell
python python\run_in_codesys.py
```

`python\check_reference.py` compares a separate, simpler port of the motor model with the reference values.

## Done when

- [x] It compiles in CODESYS with no errors
- [x] KM2 and KM3 outputs are never on together in any CODESYS test (script run)
- [x] Every fault has been injected and gives the right code (script run)
- [x] Measured values are within 10% of the references (script run)
- [x] The test plan has been run on the CODESYS screens (by Claude, with mouse and keyboard)
- [ ] I have repeated the main tests myself

## How it was made

I set the specification and the limits of the project. An AI assistant (Claude) wrote most of the code and documents from it, ran
the scripted tests, and ran the test plan on the CODESYS screens. My own run of the tests is still to do.

## Limitations

Simulation only. The model ignores changeover transients from residual voltage, so real peaks can be higher. Motor curves are typical, not
from a datasheet. The full list is in the [maintenance pack](docs/stage6_maintenance_pack.md), section 5.
