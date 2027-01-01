# Python pre-check of the Structured Text

> **These are not CODESYS results.** `python/st_runner.py` reads the `.st` files and the ladder definitions, translates them to Python and runs them on a simulated 10 ms clock. Do not copy anything from here into the *Actual* column of the test plan.

**Result:** 43 of 43 cases agree with the expected result, over 259,014 scans. KM2 and KM3 outputs were checked on every scan and were never on together.

| ID | Case | Agrees | Measured in Python |
|---|---|---|---|
| T01 | Normal start | yes | star A 139.60; t95 s 6.29; changeover % 96.79; peak A 128.75; valve delay s 2.00 |
| T02 | Normal stop from DELTA | yes | READY after s 5.00 |
| T03 | Stop in STAR | yes |  |
| T04 | Stop in TRANSITION | yes |  |
| T05 | Stop beats start | yes |  |
| T06 | Each missing permissive blocks the start and is named | yes |  |
| T07 | E-stop in NOT READY | yes |  |
| T08 | E-stop in READY | yes |  |
| T09 | E-stop in STAR | yes |  |
| T10 | E-stop in TRANSITION | yes |  |
| T11 | E-stop in DELTA | yes | outputs off, contacts open after s 0.04 |
| T12 | E-stop in STOPPING | yes |  |
| T13 | E-stop while already in FAULT | yes |  |
| T14 | F02: 160% load at 20 s | yes | trip s 129.90; cooling s 260.13 |
| T15 | F02: stalled rotor with F05 and F06 disabled | yes | trip s 15.42 |
| T16 | F03: phase loss while running | yes | delay s 0.51 |
| T17 | F04: undervoltage while running | yes | delay s 1.01 |
| T18 | F05: too slow at the end of the star timer | yes | trip s 4.07 |
| T19 | F06: stalled at start | yes | trip s 3.06 |
| T20 | F06: pump jams while running | yes | trip after 1.02 s |
| T21 | F07: each contactor fails to close | yes | KM3 trip 0.21 s; KM1 trip 0.24 s; KM2 trip 8.40 s |
| T22 | F07: KM1 drops out while running | yes | trip after 30 ms |
| T23 | F08: welded KM1 at stop | yes | trip s 0.21 |
| T24 | F08: welded KM3 at changeover | yes | trip 8.27 s |
| T25 | F08: Q1 reclosed while a contactor is still welded | yes |  |
| T26 | F09: star and delta closed together | yes | trip after 10 ms |
| T27 | F10: low suction, and a short dip that must not trip | yes | delay s 3.01 |
| T28 | F11: bearing warning, then trip | yes | delay s 2.00 |
| T29 | F12: start sequence too long | yes | trip s 12.01 |
| T30 | Both contactor requests forced on | yes |  |
| T31 | START held during reset | yes |  |
| T32 | Power dip of 0.5 s | yes | trip s 0.03 |
| T33 | Power dip of 20 ms | yes |  |
| T34 | PLC power cycle while running and in FAULT | yes |  |
| T35 | First-out record survives a second fault | yes | current A 63.20; speed rpm 1475.25 |
| T36 | KPI arithmetic | yes | MTTR s 30.12; availability % 72.50 |
| T37 | Low suction while stopped is not a failure | yes |  |
| T38 | Valve stuck and slow start warnings | yes | W02 delay s 10.01; changeover % 88.17 |
| T39 | Event buffer and lamp test | yes | 133 events, newest 'DT#2027-01-01-08:00:37  NOT READY -> READY' |
| T40 | Changeover too early, and direct-on-line | yes | star 4 s peak A 354.24; star 2 s peak A 395.57; star 0 s peak A 418.69 |
| T41 | Overload block alone | yes | 7.2x 8.02; 1.5x 92.51; 1.2x 409.30 |
| T42 | Hot restart at theta = 1.0 | yes | thermal peak % 89.46 |
| T43 | Slower task cycle gives the same result | yes | 20 ms scan: changeover % 96.79; peak A 131.30; 16 ms scan: changeover % 96.79; peak A 132.33 |

## Do the tests notice broken code?

Each line is a deliberate error put into a copy of the code. The error must make at least one case fail.

| Deliberate error | Noticed by |
|---|---|
| KM2 requested during STAR | T01 |
| Dead time removed | T01 |
| Start by level, not edge | T05 |
| Stop ignored in READY | T05 |
| Reset without checking the cause | T07 |
| Dropped contactor may reclose | T32 |
| Second fault overwrites the first | T07 |
| No shunt trip on F08 | T23 |
| E-stop counted as a failure | T07 |
| Star heating without the 1.732 | T01 |
| Fixed 10 ms model step | T43 |
| KM2 rung without interlock | T30 |

## What this does not prove

- That CODESYS compiles the code. Its compiler has rules that this checker does not know.
- Real task timing, screen behaviour, or whether RETAIN works in simulation mode.
- That you drew the ladder correctly. The harness runs the rung definitions, not your drawing.
