# CODESYS results

Program: CODESYS 3.5.22.60, simulation mode, device CODESYS Control Win V3 x64. Run on 2027-01-01 14:36, 16 minutes.

These results come from **CODESYS itself**, in real time. A script pressed the buttons and read the values. The steps and limits are those of the [test plan](stage5_test_plan.md).

- Times marked as trip or delay are measured by the PLC (*Start to trip*, *Switch to trip*).
- Other times are read from outside every 0.2 s, so they can be off by about 0.25 s.
- The KM2 and KM3 overlap counter runs inside the PLC and checks every cycle.
- The screens were not used in this run.

**43 of 43 cases gave the expected result.** Cycles with KM2 and KM3 outputs both on: **0**.

## Normal operation

| ID | Test | Result | Measured |
|---|---|---|---|
| T01 | Normal start | As expected | star A 139.60; t95 s 6.29; changeover % 96.79; peak A 128.99; valve delay s 1.84 |
| T02 | Normal stop from DELTA | As expected | READY after s 4.73 |
| T03 | Stop in STAR | As expected | States and messages as expected |
| T04 | Stop in TRANSITION | As expected | States and messages as expected |
| T05 | Stop beats start | As expected | States and messages as expected |
| T06 | Each missing permissive blocks the start and is named | As expected | States and messages as expected |

## F01 E-stop in every state

| ID | Test | Result | Measured |
|---|---|---|---|
| T07 | E-stop in NOT READY | As expected | States and messages as expected |
| T08 | E-stop in READY | As expected | States and messages as expected |
| T09 | E-stop in STAR | As expected | States and messages as expected |
| T10 | E-stop in TRANSITION | As expected | States and messages as expected |
| T11 | E-stop in DELTA | As expected | outputs off, contacts open after s 0.22 |
| T12 | E-stop in STOPPING | As expected | States and messages as expected |
| T13 | E-stop while already in FAULT | As expected | States and messages as expected |

## F02 to F12

| ID | Test | Result | Measured |
|---|---|---|---|
| T14 | F02: 160% load at 20 s | As expected | trip s 130.03; cooling s 259.56 |
| T15 | F02: stalled rotor with F05 and F06 disabled | As expected | trip s 15.43 |
| T16 | F03: phase loss while running | As expected | delay s 0.52 |
| T17 | F04: undervoltage while running | As expected | delay s 1.01 |
| T18 | F05: too slow at the end of the star timer | As expected | trip s 4.07 |
| T19 | F06: stalled at start | As expected | trip s 3.07 |
| T20 | F06: pump jams while running | As expected | trip after 1.01 s |
| T21 | F07: each contactor fails to close | As expected | KM3 trip 0.22 s; KM1 trip 0.25 s; KM2 trip 8.42 s |
| T22 | F07: KM1 drops out while running | As expected | trip after 32 ms |
| T23 | F08: welded KM1 at stop | As expected | trip s 0.22 |
| T24 | F08: welded KM3 at changeover | As expected | trip 8.28 s |
| T25 | F08: Q1 reclosed while a contactor is still welded | As expected | States and messages as expected |
| T26 | F09: star and delta closed together | As expected | trip after 10 ms |
| T27 | F10: low suction, and a short dip that must not trip | As expected | delay s 3.02 |
| T28 | F11: bearing warning, then trip | As expected | delay s 2.04 |
| T29 | F12: start sequence too long | As expected | trip s 12.02 |

## Interlocks and restart

| ID | Test | Result | Measured |
|---|---|---|---|
| T30 | Both contactor requests forced on | As expected | States and messages as expected |
| T31 | START held during reset | As expected | States and messages as expected |
| T32 | Power dip of 0.5 s | As expected | trip s 0.03 |
| T33 | Power dip of 20 ms | As expected | States and messages as expected |
| T34 | PLC power cycle while running and in FAULT | As expected | States and messages as expected |
| T35 | First-out record survives a second fault | As expected | current A 63.20; speed rpm 1475.25 |

## KPIs, warnings and screen

| ID | Test | Result | Measured |
|---|---|---|---|
| T36 | KPI arithmetic | As expected | MTTR s 30.38; availability % 72.51 |
| T37 | Low suction while stopped is not a failure | As expected | States and messages as expected |
| T38 | Valve stuck and slow start warnings | As expected | W02 delay s 10.08; changeover % 88.32 |
| T39 | Event buffer and lamp test | As expected | 133 events, newest 'DT#2027-01-01-08:00:58  NOT READY -> READY' |

## Reference values

| ID | Test | Result | Measured |
|---|---|---|---|
| T40 | Changeover too early, and direct-on-line | As expected | star 4 s peak A 354.07; star 2 s peak A 395.53; star 0 s peak A 418.70 |
| T41 | Overload block alone | As expected | 7.2x 8.02; 1.5x 92.51; 1.2x 409.30 |
| T42 | Hot restart at theta = 1.0 | As expected | thermal peak % 89.46 |
| T43 | Slower task cycle gives the same result | As expected | 20 ms scan: changeover % 96.79; peak A 132.30; 16 ms scan: changeover % 96.79; peak A 133.34 |
