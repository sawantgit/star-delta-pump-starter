# Stages 2 and 3: Code guide

What each object does, and the design choices you should be able to defend. The code is in `codesys/`.

## 1. One scan, in order

`PRG_Main` runs every 10 ms:

| Step | What happens | Why here |
|---|---|---|
| 1 | Measure the real time since the last scan | The model and the timers must share one clock |
| 2 | Read inputs | Same picture for all logic in this scan |
| 3 | `FB_ThermalOverload` | Uses the current just read |
| 4 | `PRG_Permissives` (ladder) | Needed by the state machine |
| 5 | `FB_FaultManager` | Before the sequence, so a trip acts in the same scan |
| 6 | `FB_StarDelta` | Produces requests |
| 7 | `PRG_Outputs` (ladder) | Last word: turns requests into outputs |
| 8 | `FB_KPI`, `FB_EventLog` | Counts what just happened |
| 9 | `FB_MotorSim` | The plant reacts. Inputs are ready for the next scan |
| 10 | Recorder and screen texts | No control logic |

## 2. FB_MotorSim: the plant

- Speed: `dn/dt = (motor torque - load torque) x 239.5 / (5 x 157.08)`, with speed and torque in per unit.
- Star gives one third of the torque and line current. Winding current is the table value / 1.732.
- KM2 is fed straight from Q1. So KM2 and KM3 closed together is a short circuit, and the model opens Q1.

| Design choice | Why |
|---|---|
| Uses the measured scan time | With a fixed 10 ms step, a stretched scan would make the motor look slow (T43). |
| Contactors release below 60% voltage | Real coils drop out in a dip. The limits in IEC 60947-4-1 are 20 to 75%. |
| The safety relay cuts coil power inside the plant model | It shows the E-stop working without the PLC, as in a real panel. |
| "Welded" holds the contact closed while TRUE | One switch tests a weld at stop, at changeover and during star. |

## 3. FB_ThermalOverload: motor heat

- `theta` moves towards current squared. At rated current it settles at 1.0. The trip level is 1.3225, which is 1.15 squared.
- Example, 7.2 x current from cold: `t = 310 x ln(51.84 / (51.84 - 1.3225)) = 8.0 s`, so Class 10.

| Design choice | Why |
|---|---|
| Measures winding current, set to 37.2 A | One setting is right in both star and delta. |
| Slower cooling when stopped (930 s) | The fan is on the shaft. No rotation means little cooling. |
| `theta` is LREAL and RETAIN | Tiny steps each scan need precision. A power cycle must not erase heat. |
| A zero setting gives a trip | Bad data must fail safe. |

## 4. FB_StarDelta: the sequence

- Seven states in a `CASE`. Fault and stop are checked first, outside the `CASE`, so they work in every running state.
- The state is named `IN_TRANSITION` in code, because `TRANSITION` is an IEC 61131-3 keyword. The screen shows TRANSITION.

| Design choice | Why |
|---|---|
| Requests are worked out from the state, in one place | Nothing is set in one state and forgotten in another. |
| `R_TRIG` on start | A held button gives one start only. |
| Each timer runs only in its own state | Leaving the state resets it. |
| KM1 waits for KM3 feedback, then seals in | KM3 closes without current. KM1 makes the starting current. |
| Too slow at 8 s: stay in STAR | F05 trips one scan later. The motor never enters delta at low speed. |

## 5. FB_FaultManager: protection and diagnosis

It builds 12 conditions, records the first one, latches all of them, then checks whether a reset is allowed.

| Design choice | Why |
|---|---|
| Arrays indexed by fault code | Latch, reset and KPI use one loop each, not 12 copies. |
| First-out is separate from the latches | The record shows the cause. Later faults still act. |
| Shunt trip follows the weld, not the first-out | A weld found after another trip must still open Q1 (T35). |
| A dropped contactor is a fault at once | Waiting would let it reclose when the voltage returns (T32). |
| F04 instead of F07 when the voltage is low | It names the cause, not the symptom. |
| The latch is RETAIN | Switching the PLC off and on is not a reset (T34). |
| F07 and F08 record which contactor | The electrician's first question is "which one?" |

## 6. FB_KPI and FB_EventLog

- MTBF = operating hours / failures. MTTR = finished repair time / repairs. Availability = MTBF / (MTBF + MTTR).
- Before the first failure, MTBF shows 0 and availability shows 100%.
- The event buffer has 100 entries. `MOD 100` wraps the index, so the oldest entry is overwritten.

| Design choice | Why |
|---|---|
| F01 is counted as a trip, not a failure | The PLC cannot tell an E-stop test from a real one. |
| A running repair is not in MTTR yet | An unfinished repair would distort the average. |

## 7. Test aids

- `FB_StartRecorder` captures time to 95%, changeover speed, peaks and trip time. It also counts scans with both outputs on.
  *Switch to trip* is the time from the last injection switch or stop button to the trip, measured in the PLC.
- `PRG_OverloadTest` runs the overload block alone at four fixed currents.
- `PRG_Trend` is not a test aid. It prepares the two curves for the operator screen.

A real project would delete the first two, together with `FB_MotorSim`, `GVL_Sim` and the test bits in `PRG_Outputs`.
