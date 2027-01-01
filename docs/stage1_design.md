# Stage 1: Design

**Project:** Simulated PLC star-delta starter for a 37 kW cooling water pump in a rolling mill (hypothetical plant)
**Platform:** CODESYS V3.5, simulation mode, one cyclic task at 10 ms

Numbers marked *(Python)* come from `python/check_reference.py`. They check the model's arithmetic. They are not CODESYS test results.

---

## 1. Assumptions challenged

All defaults were accepted and are built into the code. Motor data, thermal settings, fault limits and state names are unchanged.
Items marked **(revised)** changed while building.

### 1.1 Changes how the project behaves or is tested

| # | Your spec | Problem | Default |
|---|---|---|---|
| A1 | "160% load torque" trips F02 at about 130 s | Two readings are possible. Constant 1.6 x rated torque (383 Nm) trips at 129.5 s after start. 1.6 x the pump curve trips at 163 s *(Python)*. | Constant 1.6 pu. It matches your reference. |
| A2 | Integrate speed every 10 ms | If Windows stretches the scan while the model assumes 10 ms, the motor runs slower than the 8 s timer. A 15.6 ms scan would give 83% speed and 287 A at changeover instead of 97% and 126 A *(Python)*. | Measure the real elapsed time each scan and integrate with that, limited to 50 ms. A counter reports longer scans. |
| A3 | Inject every fault, including F12 | F12 cannot occur with default settings. F07 and F08 cut the sequence off by 8.9 s at the latest, and the limit is 12 s. | Keep F12 as a watchdog. Test it with the star timer set to 13 s. |
| A4 | Test "both commands forced on" | CODESYS applies a forced value only at the start and end of a cycle. Forced outputs bypass the ladder, and forced requests are overwritten before the ladder reads them. | **(revised)** Two test bits add an extra KM2 or KM3 request just ahead of the interlock rungs. |
| A5 | F04 after 1 s, and never restart after a dip | A deep dip releases contactors in milliseconds. If the voltage returns within 1 s and the commands are still on, KM1 and KM2 reclose straight into delta. That is an automatic restart. | Model contactors release below 60% voltage. Losing a confirmed contactor removes all commands at once. Code it F04 if voltage is below 80%, otherwise F07. |
| A6 | I/O list has no motor current | FB_ThermalOverload and the screen both need it. | Add `AI_WindingCurrent_A`. Line current equals it in star and is 1.732 x it in delta. |
| A7 | E-stop, phase, voltage, suction and bearing are both permissives and faults | With the pump stopped, one low-suction event would log a "failure" and corrupt MTBF. | F01, F08 and F09 latch in every state. The others latch only in STAR, TRANSITION and DELTA. When stopped, they only block the start. |

### 1.2 Correct, but the reasoning needs care

| # | Your spec | What to know | Default |
|---|---|---|---|
| A8 | Shunt trip is needed because a welded contactor "does not disconnect the motor" | True for two welded contactors (KM1+KM3 or KM1+KM2). With one welded, winding current stops because the others open, but terminals can stay live and the next closure can be a dead short. See section 6.3. | Keep the action. Use the fuller reason. |
| A9 | Shunt trip as a protective output | It is energise-to-trip, so a broken wire means no trip. | Keep it. It stays on while a weld is present, plus 1 s, so Q1 cannot be reclosed onto a weld. A real panel also needs trip-circuit supervision or an undervoltage release. |
| A10 | F05 at 80% speed | It does not guarantee a soft changeover. Starting with the valve open reaches 81%, passes F05, and peaks at 309 A *(Python)*. | Keep F05. Add warning W03 if speed is below 90% at changeover. |
| A11 | F04 below 80% voltage | From 81 to 90% voltage F04 stays quiet, but the weak motor fails F05 or slowly trips F02 *(Python)*. | Keep F04. Set the start permissive and F04 reset at 90% or above. |
| A12 | theta <= 1.0 to start | Checked, and it is sound. A start from theta = 1.0 peaks at 1.18, below the 1.3225 trip *(Python)*. | Keep. **(revised)** Store theta, the fault latch and the KPIs as RETAIN, so a power cycle cannot erase heat or clear a trip. |
| A13 | MTTR = trip to successful reset | This includes waiting and cooling time, so it is really mean *down* time. F02 alone needs about 260 s to cool. | Keep your formula. State this in the documents. |
| A14 | Open contactors, then close the valve | Water can flow back through the pump while the valve closes. The model hides this because speed cannot go negative. | Keep. State that a non-return valve is assumed. |
| A15 | No fault for a valve that fails to open | The pump would churn against a closed valve and heat the water. | Add warning W02 only: not open 10 s after the command. No new trip code. |

### 1.3 Values missing from your spec

| Item | Value I will use | Reason |
|---|---|---|
| Suction pressure: low / healthy / normal | 0.5 / 0.7 / 1.5 bar g | Assumed. The gap between low and healthy stops chatter. |
| Voltage effect in the model | Torque x V², current x V | Standard induction motor approximation at a given speed. |
| Phase loss in the model | Motor torque halved, current x 1.73 | Simplification. F03 trips in 0.5 s, so it hardly affects results. |
| Valve travel time | 5 s, load curve blended by position | Assumed. Lets "neither open nor closed" appear on screen. |
| Star timer start | When KM1 is confirmed closed | Times the motor, not the contactors. |
| F06 after the start | Stays armed until KM1 opens | Also catches a pump that jams while running. |

### 1.4 Platform risk

Posts on the CODESYS Forge forum say simulation mode has no web server and that the visualization *Trend* element lacks its database there ([thread 1](https://forge.codesys.com/forge/talk/Engineering/thread/3c6dc2abb5/), [thread 2](https://forge.codesys.com/forge/talk/Runtime/thread/093c3aea05/)). They are forum answers, some of them years old, so this project does not depend on the *Trend* element. `PRG_Trend` draws the curves with two Polylines, which works in simulation mode (checked in V3.5 SP22 Patch 6).

---

## 2. Scope

| In scope | Out of scope |
|---|---|
| Start, stop, star-delta sequence, valve command | Real I/O, wiring, panel build |
| Permissives, interlocks, 12 faults, first-out record | Safety-rated logic. The PLC only monitors the E-stop |
| Motor, contactor, valve and overload simulation | Electrical changeover transients, harmonics, cable volt drop |
| Operator screen, trend, fault injection page | Standby pump changeover, SCADA, networks |
| KPIs and 100-entry event buffer | Writing files to disk |

### Architecture

Everything runs in one 10 ms task, in this order. Protection runs before the sequence so that a trip acts in the same scan.

| Order | Object | Language | Job |
|---|---|---|---|
| 1 | `FB_ThermalOverload` | ST | Update theta from winding current |
| 2 | `PRG_Permissives` | Ladder | Build each permissive and the combined "ready" bit |
| 3 | `FB_FaultManager` | ST | Time, latch and record faults |
| 4 | `FB_StarDelta` | ST | State machine. Produces contactor *requests* |
| 5 | `PRG_Outputs` | Ladder | Final interlock. Turns requests into outputs |
| 6 | `FB_KPI` | ST | Hours, starts, trips, MTBF, MTTR, event buffer |
| 7 | `FB_MotorSim` | ST | Plays the plant. Replaced by real I/O in a real system |

### CODESYS project tree

```
Application
├── DUTs                 E_State, E_Fault, ST_Permissives, ST_FaultRecord, ST_FaultLatch,
│                        ST_KPI, ST_Event, ST_SimInject, ST_Point
├── GVLs                 GVL_IO, GVL_Param, GVL_Status, GVL_HMI, GVL_Sim, GVL_Retain
├── POUs
│   ├── Programs         PRG_Main, PRG_HMI, PRG_Trend, PRG_OverloadTest (ST), PRG_Permissives, PRG_Outputs (LD)
│   ├── Function blocks  FB_StarDelta, FB_FaultManager, FB_ThermalOverload, FB_KPI, FB_EventLog,
│   │                    FB_MotorSim, FB_ContactorSim, FB_StartRecorder
│   └── Functions        FC_Interpolate, FC_StateText, FC_FaultText, FC_FaultCause, FC_FaultCheck
├── Visualization Manager
│   └── Screens          VIS_Main, VIS_FaultInject
└── Task Configuration
    └── MainTask         cyclic, 10 ms, calls PRG_Main only
```

---

## 3. I/O list

**Convention:** safety and trip inputs are normally closed. TRUE = healthy, so a broken wire trips the motor.

### 3.1 Inputs

| No. | Tag | Type | Contact or range | Fail-safe state and effect | Description |
|---|---|---|---|---|---|
| I01 | `DI_StartPB` | BOOL | NO | FALSE: cannot start | Start pushbutton, rising edge only |
| I02 | `DI_StopPB_OK` | BOOL | NC | FALSE: motor stops | Stop pushbutton. TRUE = not pressed |
| I03 | `DI_ResetPB` | BOOL | NO | FALSE: cannot reset | Fault reset, rising edge only |
| I04 | `DI_EStop_OK` | BOOL | NC | FALSE: F01 | Status contact from the safety relay. Monitoring only |
| I05 | `DI_KM1_Fb` | BOOL | NO aux | See note 1 | Main contactor closed |
| I06 | `DI_KM2_Fb` | BOOL | NO aux | See note 1 | Delta contactor closed |
| I07 | `DI_KM3_Fb` | BOOL | NO aux | See note 1 | Star contactor closed |
| I08 | `DI_Phase_OK` | BOOL | Relay energised when healthy | FALSE: F03 | Phase loss and sequence relay |
| I09 | `AI_SupplyVolt_pct` | REAL | 0 to 120 % | Reads low: F04 | Supply voltage, measured after breaker Q1 |
| I10 | `AI_SuctionPress_bar` | REAL | 0 to 4 bar g | Reads low: F10 | Pump suction pressure |
| I11 | `AI_BearingTemp_C` | REAL | 0 to 150 °C | Must read *high*: F11. See note 2 | Drive-end bearing temperature |
| I12 | `AI_Speed_rpm` | REAL | 0 to 1800 rpm | Reads zero: F05 or F06 | Motor speed |
| I13 | `DI_Valve_Open` | BOOL | Limit switch | FALSE: W02 | Discharge valve fully open |
| I14 | `DI_Valve_Closed` | BOOL | Limit switch | FALSE: start blocked | Discharge valve fully closed |
| I15 | `AI_WindingCurrent_A` | REAL | 0 to 300 A | Reads zero: **not fail-safe**. See note 3 | Current in the winding leads. Added, see A6 |

1. **Contactor feedback is not fail-safe.** A broken wire reads "open". Each start tests it, because a contactor that never confirms closed gives F07. A real panel should use NC mirror contacts to detect welding (IEC 60947-4-1 Annex F, **verify**).
2. **Bearing temperature.** A plain 4-20 mA wire break reads low, which looks cool. A real loop must be set to drive high on failure.
3. **Winding current.** A lost signal hides an overload. A real panel keeps a physical overload relay in the hardwired circuit.

### 3.2 Outputs

| No. | Tag | Type | Fail-safe state | Description |
|---|---|---|---|---|
| Q01 | `DQ_KM1_Main` | BOOL | FALSE: open | Main contactor |
| Q02 | `DQ_KM2_Delta` | BOOL | FALSE: open | Delta contactor |
| Q03 | `DQ_KM3_Star` | BOOL | FALSE: open | Star contactor |
| Q04 | `DQ_Valve_Open` | BOOL | FALSE: spring closes valve | Discharge valve |
| Q05 | `DQ_RunLamp` | BOOL | FALSE: off | Running, valve command issued |
| Q06 | `DQ_FaultLamp` | BOOL | FALSE: off. A failed lamp looks healthy, so a lamp test is needed | A fault is latched |
| Q07 | `DQ_Q1_ShuntTrip` | BOOL | FALSE: **no trip, not fail-safe**. See A9 | Opens upstream breaker Q1 |

---

## 4. State machine

```mermaid
stateDiagram-v2
    direction TB
    [*] --> NOT_READY : power up
    NOT_READY --> READY : all permissives true
    READY --> NOT_READY : any permissive lost
    READY --> STAR : start pulse and stop not pressed

    state STAR {
        [*] --> CloseKM3
        CloseKM3 --> CloseKM1 : KM3 confirmed closed
        CloseKM1 --> StarTiming : KM1 confirmed closed
    }
    STAR --> TRANSITION : 8 s done and speed 80 percent or more

    state TRANSITION {
        [*] --> OpenKM3
        OpenKM3 --> DeadTime : KM3 confirmed open
    }
    TRANSITION --> DELTA : 100 ms dead time done

    state DELTA {
        [*] --> CloseKM2
        CloseKM2 --> ValveDelay : KM2 confirmed closed
        ValveDelay --> Running : 2 s done, valve opens
    }

    STAR --> STOPPING : stop
    TRANSITION --> STOPPING : stop
    DELTA --> STOPPING : stop
    STOPPING --> NOT_READY : all contactors confirmed open

    NOT_READY --> FAULT : F01 F08 F09
    READY --> FAULT : F01 F08 F09
    STAR --> FAULT : any fault
    TRANSITION --> FAULT : any fault
    DELTA --> FAULT : any fault
    STOPPING --> FAULT : F01 F08 F09
    FAULT --> NOT_READY : reset pulse and cause cleared
```

### 4.1 Requests in each state

| State | KM1 main | KM2 delta | KM3 star | Valve | Run lamp | Fault lamp |
|---|---|---|---|---|---|---|
| NOT_READY | off | off | off | closed | off | off |
| READY | off | off | off | closed | off | off |
| STAR | on after KM3 confirmed | off | **on** | closed | off | off |
| TRANSITION | on | off | off | closed | off | off |
| DELTA | on | **on** | off | opens 2 s after KM2 confirmed | on with valve | off |
| STOPPING | off | off | off | closed | off | off |
| FAULT | off | off | off | closed | off | on |

No row has KM2 and KM3 on together. That is the first of the two software interlocks.

### 4.2 Expected timing of a normal start *(ST code run in Python)*

| Event | Time from start pulse |
|---|---|
| KM1 confirmed closed | 0.06 s |
| 80% speed | 5.0 s |
| 95% speed | 6.3 s |
| Star timer ends, at 96.8% speed | 8.06 s |
| KM2 confirmed closed, at 95.5% speed | 8.22 s |
| Valve command | 10.2 s |

In the code this state is named `IN_TRANSITION`, because `TRANSITION` is an IEC 61131-3 keyword.

### 4.3 Design choices

| Choice | Why |
|---|---|
| Priority: fault, then stop, then sequence, then start | Two events in one scan always resolve the safe way. |
| Start is an edge, not a level | A held or stuck button cannot restart the pump after a reset. |
| The state is not retained; theta and the fault latch are | After power loss the PLC wakes in NOT_READY, or in FAULT if a trip was not reset. |
| Confirm KM3 *open*, then wait 100 ms | Feedback proves the contacts moved. The wait lets the arc and residual voltage decay. |
| KM3 closes before KM1 | KM3 closes with no current. KM1 makes the starting current. |
| Valve closed during the start | Star gives one third of the torque. A closed valve cuts load at full speed from 1.00 to 0.45 pu. |
| FAULT exits to NOT_READY, never to READY | Every permissive is checked again before a start is possible. |

---

## 5. Cause-and-effect matrix

**X** = action taken. All trips latch.
"Run states" = STAR, TRANSITION and DELTA.

### 5.1 Trips

| Code | Cause | Delay | Active in | KM1, KM2, KM3 off | Valve closes | Shunt trip Q1 | Fault lamp | Counts as failure |
|---|---|---|---|---|---|---|---|---|
| F01 | E-stop pressed | Immediate | All states | X | X | | X | No |
| F02 | theta >= 1.3225 | None (theta limit) | Run states | X | X | | X | Yes |
| F03 | Phase loss or reversal | 0.5 s | Run states | X | X | | X | Yes |
| F04 | Voltage below 80% | 1 s, or at once if a contactor drops out | Run states | X | X | | X | Yes |
| F05 | Speed below 80% (1200 rpm) | At end of star timer | STAR | X | X | | X | Yes |
| F06 | Speed below 10% (150 rpm) | Armed 3 s after KM1 closes | Run states | X | X | | X | Yes |
| F07 | Commanded, not confirmed closed | 200 ms, or at once if it was confirmed and then lost | Run states | X | X | | X | Yes |
| F08 | Not commanded, still confirmed closed | 200 ms | All states | X | X | **X** | X | Yes |
| F09 | KM2 and KM3 feedback both on | Immediate | All states | X | X | **X** | X | Yes |
| F10 | Suction pressure below 0.5 bar g | 3 s | Run states | X | X | | X | Yes |
| F11 | Bearing at or above 90 °C | 2 s | Run states | X | X | | X | Yes |
| F12 | Start sequence longer than 12 s | Immediate | STAR, TRANSITION, DELTA until KM2 confirmed | X | X | | X | Yes |

### 5.2 Other causes

| Cause | Contactors off | Valve closes | Blocks start | Fault lamp | Message on screen |
|---|---|---|---|---|---|
| Stop pressed | X | X | X | | Stopping |
| Any permissive missing, motor stopped | already off | already closed | X | | Names the missing permissive |
| W01 Bearing at or above 80 °C | | | X | | Warning |
| W02 Valve not open 10 s after command | | | | | Warning |
| W03 Speed below 90% at changeover | | | | | Warning |

### 5.3 First-out rules

- The first latched fault is recorded with timestamp, state, current and speed. F07 and F08 also record which contactor. Later faults do not overwrite it.
- **Actions do not depend on first-out.** If F02 trips and KM1 is then found welded, F02 stays as the recorded cause and F08 still fires the shunt trip.
- Two faults in the same scan are ranked: F01, F09, F08, F04, F03, F07, F06, F05, F02, F10, F11, F12.

### 5.4 Reset conditions

Reset needs a rising edge, the cause cleared and all contactors confirmed open. A new start pulse is then required.

| Code | Cause is cleared when |
|---|---|
| F01 | E-stop released and safety relay reset |
| F02 | theta <= 1.0, about 260 s after a trip *(Python)* |
| F03 | Phase relay healthy |
| F04 | Voltage 90% or above |
| F05, F06, F07, F12 | All contactors open. The PLC cannot see the repair, so a person must inspect first |
| F08, F09 | All contactors open, Q1 reclosed by hand and voltage healthy |
| F10 | Suction 0.7 bar g or above |
| F11 | Bearing below 80 °C |

### 5.5 Start permissives

All eleven must be true. The screen lists each one that is missing.

1. E-stop healthy
2. No latched fault
3. KM1 confirmed open
4. KM2 confirmed open
5. KM3 confirmed open
6. Phases healthy
7. Voltage 90% or above
8. Suction 0.7 bar g or above
9. Bearing below 80 °C
10. Valve confirmed closed
11. theta <= 1.0

---

## 6. Power circuit

### 6.1 Layout

```
        L1  L2  L3     415 V, 50 Hz
             |
        Q1  MCCB: isolation, short-circuit protection, shunt trip
             |
      +------+-----------------+
      |                        |
     KM1 main                 KM2 delta
      |                        |
     F1 overload, 37.2 A       |
      |                        |
   U1  V1  W1  -- MOTOR --  U2  V2  W2
                               |
                              KM3 star: joins U2, V2, W2
```

- **Star:** KM1 and KM3 closed. Each winding sees 415 / 1.732 = 240 V.
- **Delta:** KM1 and KM2 closed. Each winding sees 415 V.
- KM2 is fed from Q1, *not* from KM1. That is why KM1 carries only winding current.
- F1 sits in the winding leads, so it is set to 37.2 A. Set to 64.4 A, it would allow 1.73 times rated winding current.
- The star point is never connected to neutral or earth.
- The motor needs six terminals and windings rated for 415 V in delta.

**Delta connection:** L1 to U1 and V2, L2 to V1 and W2, L3 to W1 and U2. This keeps the changeover phase jump smaller than L1 to U1 and W2, for the same rotation. **Verify** against the motor terminal diagram.

### 6.2 Ratings

| Device | Factor | Current | Typical choice (verify with the maker's coordination table) |
|---|---|---|---|
| KM1 main | 0.58 | 37.2 A | 40 A AC-3 |
| KM2 delta | 0.58 | 37.2 A | 40 A AC-3 |
| KM3 star | 0.33 | 21.5 A | 25 A AC-3 |
| F1 overload | 0.58 | 37.2 A | Class 10, range covering 37.2 A |
| Q1 MCCB | 1.0 | 64.4 A | 80 to 100 A, instantaneous trip above the changeover peak |

### 6.3 What a welded contactor leaves behind

| Welded | After all coils are off | Danger |
|---|---|---|
| KM1 only | No winding current, motor coasts | U1, V1, W1 still live |
| KM2 only | No winding current, motor coasts | U2, V2, W2 still live. Next KM3 closure is a dead short |
| KM3 only | Everything dead | Next KM2 closure is a dead short |
| KM1 and KM3 | **Motor keeps running in star** | Stop button does not work |
| KM1 and KM2 | **Motor keeps running in delta** | Stop button does not work |
| KM2 and KM3 | **Three-phase short circuit** | Arc flash risk. Only Q1 can clear it |

This is the full reason F08 and F09 operate the shunt trip.

---

## 7. Control circuit

### 7.1 Coil circuit of a real panel

```
Control supply (230 V AC, from control transformer)
   |
  Fuse
   |
  Safety relay contacts, two in series   <- E-stop, no PLC involved
   |
  F1 overload contact 95-96              <- works even if the PLC fails
   |
   +-- PLC relay KA1 ----------------------- KM1 coil --+
   |                                                    |
   +-- PLC relay KA2 -- KM3 NC aux (21-22) -- KM2 coil -+-- N
   |                                                    |
   +-- PLC relay KA3 -- KM2 NC aux (21-22) -- KM3 coil -+
```

A real panel also needs an F1 status input. Without it, an F1 trip reaches the PLC as an unexplained F07.

### 7.2 Four layers that keep KM2 and KM3 apart

| Layer | Where | What it stops | In this project |
|---|---|---|---|
| 1. State logic | `FB_StarDelta` | Sequence errors | Built |
| 2. Final output rungs | `PRG_Outputs` | A coding error or two forced requests | Built |
| 3. Electrical: NC auxiliary contacts in the opposite coil circuit | Panel wiring | A PLC output stuck on | Documented |
| 4. Mechanical: interlock between the two contactors | Contactor hardware | Wiring faults, someone pressing a contactor by hand | Documented |

Each output rung needs the *other request off* and the *other feedback open*. If both requests are on, neither contactor closes.

Software cannot stop a stuck PLC output. That is why layers 3 and 4 are compulsory in a real panel.

---

## 8. Safety position

> **In a real plant the E-stop is hardwired through a safety relay that removes contactor coil power without relying on this standard PLC. The PLC only monitors the E-stop status. This project is not a safety system.**

- The E-stop here is stop category 0: power is removed immediately.
- Releasing the E-stop must not restart the pump. Three separate actions are needed: release, reset, start.
- The safety relay should check through mirror contacts that the contactors dropped out before it allows a reset.
- An E-stop is not isolation. Maintenance needs lockout/tagout at Q1 (Stage 6).

| Standard | Used for | Clause |
|---|---|---|
| ISO 13850 | E-stop function: overrides other functions, and releasing it does not restart | **verify** |
| IEC 60204-1:2016 | Stop categories 0, 1 and 2 | 9.2.2 |
| IEC 60204-1:2016 | Emergency stop, category 0 or 1 only | 9.2.3.4.2, **verify** |
| IEC 60204-1:2016 | Supply interruption and subsequent restoration, no unexpected restart | 7.5 (heading confirmed, **verify** the wording) |
| IEC 60947-4-1 | Class 10: 4 to 10 s at 7.2 x setting, cold | Trip class table, **verify** clause |
| IEC 60947-4-1 | Contactors release between 20 and 75% of coil voltage (AC) | Confirmed from a test instruction for edition 3.1. **Verify** in edition 5 |
| ISO 13849-1 or IEC 62061 | Required safety performance, from a risk assessment | Not done here |

---

## 9. KPI definitions

| KPI | Definition |
|---|---|
| Operating hours | Time with KM1 confirmed closed |
| Starts | READY to STAR transitions |
| Failures | Latched trips F02 to F12. Operator stops and all F01 events are excluded, because a PLC cannot tell a test from a real E-stop |
| MTBF | Operating time / failures. Shows "no failures yet" at zero |
| MTTR | Total time from trip to successful reset / number of repairs |
| Availability | MTBF / (MTBF + MTTR) |

F03, F04 and F10 are supply or process causes, not motor failures. Trips are counted by code so you can separate them.

---

## 10. Python check against the reference values

These come from the first, simpler port in `check_reference.py`. The same quantities measured on the ST code are in [python_precheck.md](python_precheck.md). The ST peak after changeover is about 129 A, because the PLC reacts one scan after each feedback.

| Quantity | Reference | Python | Difference |
|---|---|---|---|
| Direct-on-line starting current | 418 A | 418.6 A | +0.1% |
| Star starting current | 139 A | 139.5 A | +0.4% |
| Time to 95% speed in star | about 6.2 s | 6.29 s | +1.5% |
| Speed at changeover | about 96% | 96.8% | +0.8% |
| Peak after changeover | 110 to 150 A | 126 A | In range |
| Peak, star timer 4 s | about 354 A | 354.2 A | +0.1% |
| Peak, star timer 2 s | about 395 A | 395.4 A | +0.1% |
| Stalled, cold: F02 | about 15 s | 15.4 s | +2.7% |
| 160% load, constant 1.6 pu: F02 | about 130 s | 129.5 s | -0.4% |
| 160% load, 1.6 x pump curve: F02 | about 130 s | 163.4 s | **+25.7%, see A1** |
| Overload 7.2 x cold | about 8.0 s | 8.02 s | +0.2% |
| Overload 1.5 x hot | about 92 s | 92.5 s | +0.6% |
| Overload 1.2 x hot | about 409 s | 409.3 s | +0.1% |
| Overload 1.05 x | Never | None in 2 h | Match |

Class 10 check: 8.02 s is within 4 to 10 s, and 92.5 s is under 240 s.

---

## 11. Limitations

- Simulation only. Nothing here has run on hardware.
- The model ignores changeover transients from residual voltage, so real current peaks can be higher.
- Motor curves are typical, not from a datasheet.
- Voltage, phase-loss and valve behaviour are simplifications (section 1.3).
- Agreement with the references shows consistent arithmetic. It does not prove the model matches a real motor.
