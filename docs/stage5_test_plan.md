# Stage 5: CODESYS test plan

43 cases. **Actual** and **Pass/Fail** are for the manual run on the CODESYS screens. A blank cell means that the case has not been done by hand yet.

A script has already run all cases in CODESYS: [codesys_results.md](codesys_results.md). Use it to compare, not to copy.

Injection switches and recorder values are on the screen `VIS_FaultInject`. Settings such as `GVL_Param.tStarTime` are changed online: type the new value in *Prepared value*, then *Debug > Write values*.

**Before each case**
1. Clear all injections and test switches.
2. Restore the settings: `tStarTime` 8 s, `tDeadTime` 100 ms, `tContactorCheck` 200 ms.
3. Reset any fault and wait for READY.
4. For timing cases, write `GVL_Retain.lrTheta := 0`.

**After every case**
- `udiOverlap` (KM2 and KM3 outputs both on) must be 0. If it is not, the case fails.
- `GVL_Status.udiSlowScans` must be 0. If it rises, the PC was too slow and the timing is not valid. Repeat the case.
- Record the CODESYS version and the date at the top of your results.

## Normal operation

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T01 | **Normal start**<br>1. Wait for READY. Press START.<br>2. Watch the states and the recorder values on the fault injection page. | STAR, TRANSITION, DELTA. KM3 closes before KM1. 95% speed at about 6.2 s, changeover at about 96%, star current about 139 A, peak after changeover 110 to 150 A. Valve command 2 s after KM2. No fault. | | |
| T02 | **Normal stop from DELTA**<br>1. Start the pump and wait for Running.<br>2. Press STOP. | All contactor outputs off at once. STOPPING, then NOT READY while the valve closes, then READY. No fault, and no failure counted. | | |
| T03 | **Stop in STAR**<br>1. Press START. Press STOP about 3 s later. | STOPPING, all contactors open, then READY. No fault. KM2 never closes. | | |
| T04 | **Stop in TRANSITION**<br>1. Set GVL_Param.tDeadTime to T#5S so that you have time to act.<br>2. Press START. When TRANSITION shows, press STOP.<br>3. Set tDeadTime back to T#100MS. | STOPPING, all contactors open. KM2 never closes. No fault. | | |
| T05 | **Stop beats start**<br>1. In READY, hold STOP and press START.<br>2. Release STOP while START is still held.<br>3. Release both. | The motor never starts. Message: stop button pressed or its circuit is open. | | |
| T06 | **Each missing permissive blocks the start and is named**<br>1. In READY, set one at a time: E-stop, phase loss, undervoltage, low suction, hot bearing (wait 10 s), KM1 welded.<br>2. Also write GVL_Retain.lrTheta := 1.2.<br>3. Press START each time, then clear the injection. | NOT READY (FAULT for E-stop and the welded contactor). The screen names the missing permissive. START does nothing. | | |

## F01 E-stop in every state

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T07 | **E-stop in NOT READY**<br>1. Turn on low suction to get NOT READY. Press E-STOP.<br>2. Try RESET, release E-STOP, clear suction, RESET. | F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs. | | |
| T08 | **E-stop in READY**<br>1. In READY press E-STOP.<br>2. Try RESET, release E-STOP, RESET. | F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs. | | |
| T09 | **E-stop in STAR**<br>1. Press START. Press E-STOP about 3 s later.<br>2. Release, RESET. | F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs. | | |
| T10 | **E-stop in TRANSITION**<br>1. Set tDeadTime to T#5S. Press START.<br>2. Press E-STOP when TRANSITION shows. Release, RESET.<br>3. Set tDeadTime back. | F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs. | | |
| T11 | **E-stop in DELTA**<br>1. Start and wait for Running. Press E-STOP.<br>2. Release, RESET. | F01 at once, FAULT, all outputs off. Releasing the E-stop does not restart. RESET, then READY. Not a failure in the KPIs. | | |
| T12 | **E-stop in STOPPING**<br>1. Set GVL_Param.tContactorCheck to T#10S. Start the pump.<br>2. Turn on KM1 welded, press STOP. The state stays in STOPPING.<br>3. Press E-STOP. Clear the weld, release, RESET.<br>4. Set tContactorCheck back to T#200MS. | F01 at once and FAULT. After the weld is cleared: release, RESET, READY. | | |
| T13 | **E-stop while already in FAULT**<br>1. While running, turn on low suction and wait for F10.<br>2. Press E-STOP. Clear suction. Press RESET.<br>3. Release E-STOP. Press RESET. | F10 stays as the recorded first fault. The first RESET is refused because F01 is still present. The second works. | | |

## F02 to F12

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T14 | **F02: 160% load at 20 s**<br>1. Write GVL_Retain.lrTheta := 0. Press START.<br>2. When the recorder time reaches 20 s, turn on 160% load.<br>3. Wait for the trip. Clear the injection. Press RESET. | F02 at about 130 s after START. RESET is refused until thermal falls below 75.6%, about 260 s later. | | |
| T15 | **F02: stalled rotor with F05 and F06 disabled**<br>1. Write lrTheta := 0. Turn on Disable F05, Disable F06 and Stalled rotor.<br>2. Press START.<br>3. Turn all three off. Clear the injection. Press RESET. | TEST MODE warning on screen. F02 at about 15 s. | | |
| T16 | **F03: phase loss while running**<br>1. While running, turn on Phase loss.<br>2. Clear the injection. Press RESET. | F03 after 0.5 s. | | |
| T17 | **F04: undervoltage while running**<br>1. While running, turn on Undervoltage (70%).<br>2. Try RESET while it is still on. Clear the injection. Press RESET. | F04 after 1 s. RESET is refused until the voltage is back. | | |
| T18 | **F05: too slow at the end of the star timer**<br>1. Set tStarTime to T#4S. Press START.<br>2. Set it back to T#8S. RESET. | F05 when the star timer ends. KM2 never closes. | | |
| T19 | **F06: stalled at start**<br>1. Turn on Stalled rotor. Press START.<br>2. Clear the injection. Press RESET. | F06 3 s after KM1 closes. | | |
| T20 | **F06: pump jams while running**<br>1. While running, turn on Stalled rotor.<br>2. Clear the injection. Press RESET. | Speed collapses and F06 trips as it passes 10%, within about 2 s. | | |
| T21 | **F07: each contactor fails to close**<br>1. Turn on KM3 failed, press START. Clear the injection. Press RESET.<br>2. Repeat with KM1 failed, then KM2 failed. | F07 200 ms after the missing contactor is commanded, and the screen names it. For KM2 this is after changeover. | | |
| T22 | **F07: KM1 drops out while running**<br>1. While running, turn on KM1 failed, then turn it off again.<br>2. RESET. | F07 at once. KM1 does not reclose when the injection is cleared. | | |
| T23 | **F08: welded KM1 at stop**<br>1. While running, turn on KM1 welded. Press STOP.<br>2. Clear the weld. Press RESET.<br>3. Press Reclose Q1. Press RESET. | F08 after 200 ms. Shunt trip on, Q1 opens. RESET is refused until the weld is cleared and Q1 is reclosed. | | |
| T24 | **F08: welded KM3 at changeover**<br>1. Press START. During STAR turn on KM3 welded.<br>2. Watch the changeover. Clear, Reclose Q1, RESET. | KM3 does not open. F08 after 200 ms with Q1 tripped. KM2 is never commanded, so there is no short circuit. | | |
| T25 | **F08: Q1 reclosed while a contactor is still welded**<br>1. Repeat the KM1 weld at stop. With F08 active and the weld still on, press Reclose Q1. | The shunt trip stays on and Q1 does not stay closed. The motor does not turn. | | |
| T26 | **F09: star and delta closed together**<br>1. Press START. During STAR turn on KM2 welded.<br>2. Clear, Reclose Q1, RESET. | F09 at once, shunt trip on, Q1 open. The simulated plant shows a short circuit. Outputs KM2 and KM3 are still never on together. | | |
| T27 | **F10: low suction, and a short dip that must not trip**<br>1. While running, turn on Low suction for 2 s, then off.<br>2. Turn it on again and leave it on.<br>3. Clear the injection. Press RESET. | The 2 s dip does not trip. The second one trips F10 after 3 s. | | |
| T28 | **F11: bearing warning, then trip**<br>1. While running, turn on Hot bearing and watch the temperature.<br>2. Clear it. Try RESET at once, then again below 80 °C. | W01 warning at 80 °C with the motor still running. F11 2 s after reaching 90 °C. RESET is refused until below 80 °C. | | |
| T29 | **F12: start sequence too long**<br>1. Set tStarTime to T#13S. Press START.<br>2. Set it back to T#8S. RESET. | F12 12 s after START, still in STAR. | | |

## Interlocks and restart

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T30 | **Both contactor requests forced on**<br>1. In READY turn on Test request KM2 and Test request KM3 together.<br>2. Turn both off.<br>3. Press START. During STAR turn on Test request KM2.<br>4. RESET. Start again and during DELTA turn on Test request KM3. | KM2 and KM3 outputs are never on together. In READY neither closes. In STAR and DELTA the running contactor drops out and F07 trips. The overlap counter stays 0. | | |
| T31 | **START held during reset**<br>1. Cause F10, then clear it. Hold START, press RESET, keep holding START for 10 s.<br>2. Release START and press it again. | No start while START is held. The new press starts the motor. | | |
| T32 | **Power dip of 0.5 s**<br>1. While running, press Power dip.<br>2. Watch for 20 s without touching anything. RESET. | The contactors drop out and F04 latches at once. When power returns the motor does not restart. | | |
| T33 | **Power dip of 20 ms**<br>1. Set GVL_Sim.rPowerDip_s to 0.02. While running, press Power dip.<br>2. Set it back to 0.5. | The motor keeps running. The dip is shorter than the contactor release time. | | |
| T34 | **PLC power cycle while running and in FAULT**<br>1. While running, use Online > Reset warm, then Start.<br>2. Cause F10. Use Reset warm and Start again.<br>3. RESET. | After the first cycle the motor stays stopped and thermal % is kept. After the second, F10 is still latched. | | |
| T35 | **First-out record survives a second fault**<br>1. Turn on KM1 welded while running, then Low suction.<br>2. Wait. Look at the fault and the shunt trip. | F10 is recorded with time, DELTA, about 63 A and 1475 rpm. 200 ms later the shunt trip still operates because of the weld. | | |

## KPIs, warnings and screen

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T36 | **KPI arithmetic**<br>1. Press Clear KPI. Start, run 60 s, stop.<br>2. Start, cause F10, wait 30 s, clear, RESET.<br>3. Press E-STOP, release, RESET.<br>4. Compare the screen with a hand calculation. | 2 starts, 1 failure, F01 counted as a trip but not as a failure. MTBF = hours / 1. MTTR = trip to reset. Availability = MTBF / (MTBF + MTTR). | | |
| T37 | **Low suction while stopped is not a failure**<br>1. In READY turn on Low suction for 10 s, then off. | NOT READY, then READY. No fault and no failure counted. | | |
| T38 | **Valve stuck and slow start warnings**<br>1. Turn on Valve stuck. Start the pump and wait 25 s. Clear it.<br>2. Stop. Set tStarTime to T#5S500MS. Start. Set it back. | W02 10 s after the valve command, without a trip. W03 at changeover (80 to 90% speed), without a trip. | | |
| T39 | **Event buffer and lamp test**<br>1. Start and stop the pump a few times. Look at the newest events.<br>2. Press Lamp test. | Newest event on top. The buffer index wraps after 100 entries. Both lamps light only while Lamp test is held. | | |

## Reference values

| ID | Steps | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T40 | **Changeover too early, and direct-on-line**<br>1. Turn on Disable F05. Set tStarTime to T#4S, start, note the peak, stop.<br>2. Repeat with T#2S.<br>3. Repeat with T#0S. This is almost a direct-on-line start.<br>4. Restore T#8S and turn off Disable F05. | Peaks of about 354 A, 395 A and 418 A. | | |
| T41 | **Overload block alone**<br>1. Turn on Run overload test. Wait 7 minutes.<br>2. Read PRG_OverloadTest.arTrip_s. | 7.2 x cold about 8.0 s, 1.5 x hot about 92 s, 1.2 x hot about 409 s, 1.05 x still 0 (no trip). Class 10: first value 4 to 10 s, second under 240 s. | | |
| T42 | **Hot restart at theta = 1.0**<br>1. In READY write GVL_Retain.lrTheta := 1.0. Press START at once.<br>2. Watch thermal %. | The start is allowed and does not trip. Thermal peaks at about 89% (theta 1.18). | | |
| T43 | **Slower task cycle gives the same result**<br>1. Set the MainTask interval to 20 ms. Download and repeat the normal start.<br>2. Set it back to 10 ms. | Changeover speed and peak current within 10% of T01, because the model measures real elapsed time. | | |
