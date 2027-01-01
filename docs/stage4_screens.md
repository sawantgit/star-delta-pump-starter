# Stage 4: Operator screens

Two screens, both 1280 x 800. **They are already in `StarDeltaPump.project`.** `build_project.py` creates them from
`codesys/screens.json`. The tables give every element, in case you want to draw or change one by hand.

Running in CODESYS simulation mode:

![Normal running in CODESYS](images/codesys_running.jpg)
![Welded contactor, F08, in CODESYS](images/codesys_f08.jpg)
![Fault injection page in CODESYS](images/codesys_faultinject.jpg)

*Real screenshots. The right edge and the bottom are cut off because the editor window was smaller than the screen.*

**Colour rule:** grey for normal, red for a fault, amber for a warning. A closed contactor is normal, so it is *not* green.
This lets an operator find the one abnormal item at a glance.

## 1. Create the screens by hand

1. Right-click **Application** > *Add Object* > **Visualization**. Name it `VIS_Main`. Accept the symbol library question.
2. Repeat for `VIS_FaultInject`.
3. In **Visualization Manager** > TargetVisu or WebVisu, set the start visualization to `VIS_Main`. Only needed for a real
   controller. In simulation you view the screen in the editor window itself.
4. For each screen: right-click the empty background > *Background* > colour RGB 212, 212, 212.

## 2. How to enter the settings

| In the tables | In the CODESYS *Properties* window |
|---|---|
| Rectangle | Toolbox > Basic > Rectangle. Fill RGB 230, 230, 230. Frame RGB 96, 96, 96 |
| Label | Toolbox > Common Controls > Label if the text is fixed. If it has a text variable, use a Rectangle without fill or frame |
| Line | Toolbox > Basic > Line. Width 3, RGB 96, 96, 96. Give the start point, then add width and height for the end point |
| Button | Toolbox > Basic > Rounded Rectangle. Fill RGB 244, 244, 244. The standard Button element ignores the alarm colour |
| Text | *Texts > Text*. `%s` shows a STRING or BOOL, `%.1f` a REAL, `%u` a UDINT, `%%` a percent sign |
| Text variable | *Text variables > Text variable*. Press F2 to browse |
| Toggle color | *Color variables > Toggle color* (an expression is allowed). Set the alarm colour under *Colors > Alarm state* |
| Inputs > Tap | TRUE only while the mouse is held |
| Inputs > Toggle | Changes state with each click |

Property names can differ slightly between service packs.
**Red** = RGB 240, 115, 105. **Amber** = RGB 240, 170, 40. **Mid grey** = RGB 160, 160, 160. **Dark red** text = RGB 160, 20, 20.
The fills are light enough to keep the dark text readable.

## 3. VIS_Main: Main operator screen

![VIS_Main](images/vis_main.svg)

#### Header

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 0, 0, 1280, 44 | `COOLING WATER PUMP 37 kW   STAR-DELTA STARTER   (SIMULATION)` |  |  |
| Rectangle | 20, 52, 240, 40 | `%s` | `GVL_HMI.sState` |  |
| Rectangle | 270, 52, 990, 40 | `%s` | `GVL_HMI.sMessage` |  |

#### Single-line diagram

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 102, 400, 368 |  |  |  |
| Label | 30, 106, 380, 22 | `415 V, 50 Hz` |  |  |
| Line | 60, 132, 320, 0 |  |  |  |
| Line | 220, 132, 0, 18 |  |  |  |
| Rectangle | 150, 150, 140, 34 | `Q1 %s` | `GVL_HMI.sQ1` | Toggle color: `NOT GVL_Sim.xBreakerClosed`. Alarm fill: red |
| Line | 220, 184, 0, 20 |  |  |  |
| Line | 110, 204, 220, 0 |  |  |  |
| Line | 110, 204, 0, 20 |  |  |  |
| Line | 330, 204, 0, 20 |  |  |  |
| Rectangle | 40, 224, 140, 40 | `KM1 %s` | `GVL_HMI.sKM1` | Toggle color: `GVL_HMI.xKM1_Alarm`. Alarm fill: red |
| Rectangle | 260, 224, 140, 40 | `KM2 %s` | `GVL_HMI.sKM2` | Toggle color: `GVL_HMI.xKM2_Alarm`. Alarm fill: red |
| Line | 110, 264, 0, 16 |  |  |  |
| Rectangle | 40, 280, 140, 34 | `F1 %.0f %%` | `GVL_Status.rThermal_pct` | Toggle color: `GVL_Status.rThermal_pct >= 100.0`. Alarm fill: red |
| Line | 110, 314, 0, 36 |  |  |  |
| Line | 330, 264, 0, 146 |  |  |  |
| Rectangle | 40, 350, 220, 48 | `MOTOR %.0f rpm` | `GVL_IO.AI_Speed_rpm` |  |
| Line | 260, 374, 70, 0 |  |  |  |
| Rectangle | 260, 410, 140, 40 | `KM3 %s` | `GVL_HMI.sKM3` | Toggle color: `GVL_HMI.xKM3_Alarm`. Alarm fill: red |
| Rectangle | 40, 410, 180, 40 | `Valve %s` | `GVL_HMI.sValve` |  |

#### Live values

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 440, 102, 320, 236 |  |  |  |
| Label | 450, 112, 170, 28 | `Line current` |  |  |
| Rectangle | 620, 112, 130, 28 | `%.1f A` | `GVL_Status.rLineCurrent_A` |  |
| Label | 450, 149, 170, 28 | `Speed` |  |  |
| Rectangle | 620, 149, 130, 28 | `%.0f rpm` | `GVL_IO.AI_Speed_rpm` |  |
| Label | 450, 186, 170, 28 | `Thermal (100 % trips)` |  |  |
| Rectangle | 620, 186, 130, 28 | `%.0f %%` | `GVL_Status.rThermal_pct` | Toggle color: `GVL_Status.rThermal_pct > 90.0`. Alarm fill: amber |
| Label | 450, 223, 170, 28 | `Supply voltage` |  |  |
| Rectangle | 620, 223, 130, 28 | `%.0f %%` | `GVL_IO.AI_SupplyVolt_pct` | Toggle color: `GVL_IO.AI_SupplyVolt_pct < 80.0`. Alarm fill: red |
| Label | 450, 260, 170, 28 | `Suction pressure` |  |  |
| Rectangle | 620, 260, 130, 28 | `%.2f bar` | `GVL_IO.AI_SuctionPress_bar` | Toggle color: `GVL_IO.AI_SuctionPress_bar < 0.5`. Alarm fill: red |
| Label | 450, 297, 170, 28 | `Bearing` |  |  |
| Rectangle | 620, 297, 130, 28 | `%.0f °C` | `GVL_IO.AI_BearingTemp_C` | Toggle color: `GVL_Status.xW01_BearingWarm`. Alarm fill: amber |

#### Missing permissives

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 780, 102, 480, 236 |  |  |  |
| Label | 790, 106, 460, 20 | `MISSING PERMISSIVES (empty when all are OK)` |  |  |
| Label | 790, 128, 460, 18 | `%s` | `GVL_HMI.asMissing[1]` | Text colour dark red |
| Label | 790, 147, 460, 18 | `%s` | `GVL_HMI.asMissing[2]` | Text colour dark red |
| Label | 790, 166, 460, 18 | `%s` | `GVL_HMI.asMissing[3]` | Text colour dark red |
| Label | 790, 185, 460, 18 | `%s` | `GVL_HMI.asMissing[4]` | Text colour dark red |
| Label | 790, 204, 460, 18 | `%s` | `GVL_HMI.asMissing[5]` | Text colour dark red |
| Label | 790, 223, 460, 18 | `%s` | `GVL_HMI.asMissing[6]` | Text colour dark red |
| Label | 790, 242, 460, 18 | `%s` | `GVL_HMI.asMissing[7]` | Text colour dark red |
| Label | 790, 261, 460, 18 | `%s` | `GVL_HMI.asMissing[8]` | Text colour dark red |
| Label | 790, 280, 460, 18 | `%s` | `GVL_HMI.asMissing[9]` | Text colour dark red |
| Label | 790, 299, 460, 18 | `%s` | `GVL_HMI.asMissing[10]` | Text colour dark red |
| Label | 790, 318, 460, 18 | `%s` | `GVL_HMI.asMissing[11]` | Text colour dark red |

#### Active fault

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 440, 348, 820, 122 |  |  | Toggle color: `GVL_Status.xFaultActive`. Alarm fill: red |
| Label | 450, 352, 800, 22 | `%s` | `GVL_HMI.sFault` |  |
| Label | 450, 375, 800, 22 | `Cause: %s` | `GVL_HMI.sFaultCause` |  |
| Label | 450, 398, 800, 22 | `First check: %s` | `GVL_HMI.sFaultCheck` |  |
| Label | 450, 421, 800, 22 | `Recorded: %s` | `GVL_HMI.sFaultDetail` |  |
| Label | 450, 445, 800, 22 | `Warning: %s` | `GVL_HMI.sWarning` | Toggle color: `GVL_HMI.sWarning <> ''`. Alarm fill: amber |

#### Operator buttons

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 480, 400, 210 |  |  |  |
| Button | 35, 492, 115, 56 | `START` |  | Inputs > Tap: `GVL_HMI.xStartPB` |
| Button | 160, 492, 115, 56 | `STOP` |  | Inputs > Tap: `GVL_HMI.xStopPressed` |
| Button | 285, 492, 120, 56 | `RESET` |  | Inputs > Tap: `GVL_HMI.xResetPB` |
| Button | 35, 560, 240, 56 | `E-STOP (toggle)` |  | Inputs > Toggle: `GVL_HMI.xEStopPressed`. Toggle color: `GVL_HMI.xEStopPressed`. Alarm fill: red |
| Button | 285, 560, 120, 56 | `LAMP TEST` |  | Inputs > Tap: `GVL_HMI.xLampTest` |
| Rectangle | 35, 630, 115, 44 | `RUN` |  | Toggle color: `GVL_IO.DQ_RunLamp`. Alarm fill: mid grey |
| Rectangle | 160, 630, 115, 44 | `FAULT` |  | Toggle color: `GVL_IO.DQ_FaultLamp`. Alarm fill: red |
| Button | 285, 630, 120, 44 | `FAULT INJECTION` |  | OnMouseClick > Change shown visualization: `VIS_FaultInject` |

#### Trend

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Trend | 440, 480, 820, 210 |  |  | Variables: `GVL_Status.rLineCurrent_A` (0 to 450) and `GVL_IO.AI_Speed_rpm` (0 to 1600). Span 60 s. A Rectangle with two Polylines, see section 6 |

#### Maintenance KPIs

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 700, 1240, 90 |  |  |  |
| Label | 30, 706, 165, 24 | `Operating h` |  |  |
| Rectangle | 30, 734, 165, 40 | `%.3f` | `GVL_HMI.rHours` |  |
| Label | 205, 706, 165, 24 | `Starts` |  |  |
| Rectangle | 205, 734, 165, 40 | `%u` | `GVL_Retain.stKPI.udiStarts` |  |
| Label | 380, 706, 165, 24 | `Failures` |  |  |
| Rectangle | 380, 734, 165, 40 | `%u` | `GVL_Retain.stKPI.udiFailures` |  |
| Label | 555, 706, 165, 24 | `MTBF h` |  |  |
| Rectangle | 555, 734, 165, 40 | `%.3f` | `GVL_HMI.rMTBF_h` |  |
| Label | 730, 706, 165, 24 | `MTTR h` |  |  |
| Rectangle | 730, 734, 165, 40 | `%.3f` | `GVL_HMI.rMTTR_h` |  |
| Label | 905, 706, 165, 24 | `Availability` |  |  |
| Rectangle | 905, 734, 165, 40 | `%.1f %%` | `GVL_HMI.rAvailability_pct` |  |
| Button | 1090, 734, 160, 40 | `CLEAR KPI` |  | Inputs > Tap: `GVL_HMI.xClearKPI` |

## 4. VIS_FaultInject: Fault injection and test page

![VIS_FaultInject](images/vis_faultinject.svg)

#### Header

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 0, 0, 1280, 44 | `FAULT INJECTION   (SIMULATION ONLY)` |  |  |
| Rectangle | 20, 52, 240, 40 | `%s` | `GVL_HMI.sState` |  |
| Rectangle | 270, 52, 800, 40 | `%s` | `GVL_HMI.sFault` | Toggle color: `GVL_Status.xFaultActive`. Alarm fill: red |
| Button | 1080, 52, 180, 40 | `BACK TO MAIN` |  | OnMouseClick > Change shown visualization: `VIS_Main` |

#### Injections

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 102, 620, 330 |  |  |  |
| Button | 32, 112, 192, 52 | `KM1 welded` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM1_Welded`. Toggle color: `GVL_Sim.stInj.xKM1_Welded`. Alarm fill: amber |
| Button | 234, 112, 192, 52 | `KM2 welded` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM2_Welded`. Toggle color: `GVL_Sim.stInj.xKM2_Welded`. Alarm fill: amber |
| Button | 436, 112, 192, 52 | `KM3 welded` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM3_Welded`. Toggle color: `GVL_Sim.stInj.xKM3_Welded`. Alarm fill: amber |
| Button | 32, 175, 192, 52 | `KM1 failed` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM1_Failed`. Toggle color: `GVL_Sim.stInj.xKM1_Failed`. Alarm fill: amber |
| Button | 234, 175, 192, 52 | `KM2 failed` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM2_Failed`. Toggle color: `GVL_Sim.stInj.xKM2_Failed`. Alarm fill: amber |
| Button | 436, 175, 192, 52 | `KM3 failed` |  | Inputs > Toggle: `GVL_Sim.stInj.xKM3_Failed`. Toggle color: `GVL_Sim.stInj.xKM3_Failed`. Alarm fill: amber |
| Button | 32, 238, 192, 52 | `Stalled rotor` |  | Inputs > Toggle: `GVL_Sim.stInj.xStalled`. Toggle color: `GVL_Sim.stInj.xStalled`. Alarm fill: amber |
| Button | 234, 238, 192, 52 | `160% load` |  | Inputs > Toggle: `GVL_Sim.stInj.xOverload160`. Toggle color: `GVL_Sim.stInj.xOverload160`. Alarm fill: amber |
| Button | 436, 238, 192, 52 | `Phase loss` |  | Inputs > Toggle: `GVL_Sim.stInj.xPhaseLoss`. Toggle color: `GVL_Sim.stInj.xPhaseLoss`. Alarm fill: amber |
| Button | 32, 301, 192, 52 | `Undervoltage` |  | Inputs > Toggle: `GVL_Sim.stInj.xUndervoltage`. Toggle color: `GVL_Sim.stInj.xUndervoltage`. Alarm fill: amber |
| Button | 234, 301, 192, 52 | `Low suction` |  | Inputs > Toggle: `GVL_Sim.stInj.xLowSuction`. Toggle color: `GVL_Sim.stInj.xLowSuction`. Alarm fill: amber |
| Button | 436, 301, 192, 52 | `Hot bearing` |  | Inputs > Toggle: `GVL_Sim.stInj.xHotBearing`. Toggle color: `GVL_Sim.stInj.xHotBearing`. Alarm fill: amber |
| Button | 32, 364, 192, 52 | `Valve stuck` |  | Inputs > Toggle: `GVL_Sim.stInj.xValveStuck`. Toggle color: `GVL_Sim.stInj.xValveStuck`. Alarm fill: amber |
| Button | 234, 364, 192, 52 | `Power dip` |  | Inputs > Tap: `GVL_Sim.stInj.xPowerDip` |
| Button | 436, 364, 192, 52 | `Reclose Q1` |  | Inputs > Tap: `GVL_Sim.xBreakerReclose` |

#### Test switches

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 660, 102, 600, 142 |  |  |  |
| Button | 672, 112, 186, 52 | `Disable F05` |  | Inputs > Toggle: `GVL_Sim.xDisableF05`. Toggle color: `GVL_Sim.xDisableF05`. Alarm fill: amber |
| Button | 868, 112, 186, 52 | `Disable F06` |  | Inputs > Toggle: `GVL_Sim.xDisableF06`. Toggle color: `GVL_Sim.xDisableF06`. Alarm fill: amber |
| Button | 1064, 112, 186, 52 | `Run overload test` |  | Inputs > Toggle: `GVL_Sim.xRunOverloadTest`. Toggle color: `GVL_Sim.xRunOverloadTest`. Alarm fill: amber |
| Button | 672, 175, 186, 52 | `Test request KM2` |  | Inputs > Toggle: `GVL_Sim.xTestReqKM2`. Toggle color: `GVL_Sim.xTestReqKM2`. Alarm fill: amber |
| Button | 868, 175, 186, 52 | `Test request KM3` |  | Inputs > Toggle: `GVL_Sim.xTestReqKM3`. Toggle color: `GVL_Sim.xTestReqKM3`. Alarm fill: amber |

#### Recorder and plant

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 660, 254, 600, 178 |  |  |  |
| Label | 670, 260, 165, 25 | `Time since start` |  |  |
| Rectangle | 835, 260, 115, 25 | `%.1f s` | `PRG_Main.fbRecorder.rTime_s` |  |
| Label | 670, 288, 165, 25 | `Star current` |  |  |
| Rectangle | 835, 288, 115, 25 | `%.0f A` | `PRG_Main.fbRecorder.rPeakStar_A` |  |
| Label | 670, 316, 165, 25 | `Time to 95% speed` |  |  |
| Rectangle | 835, 316, 115, 25 | `%.2f s` | `PRG_Main.fbRecorder.rTime95_s` |  |
| Label | 670, 344, 165, 25 | `Changeover speed` |  |  |
| Rectangle | 835, 344, 115, 25 | `%.1f %%` | `PRG_Main.fbRecorder.rChangeover_pct` |  |
| Label | 670, 372, 165, 25 | `Peak after changeover` |  |  |
| Rectangle | 835, 372, 115, 25 | `%.0f A` | `PRG_Main.fbRecorder.rPeakDelta_A` |  |
| Label | 670, 400, 165, 25 | `Start to trip` |  |  |
| Rectangle | 835, 400, 115, 25 | `%.2f s` | `PRG_Main.fbRecorder.rTrip_s` |  |
| Label | 966, 260, 165, 25 | `Switch to trip` |  |  |
| Rectangle | 1131, 260, 115, 25 | `%.2f s` | `PRG_Main.fbRecorder.rReaction_s` |  |
| Label | 966, 288, 165, 25 | `KM2+KM3 overlap` |  |  |
| Rectangle | 1131, 288, 115, 25 | `%u` | `PRG_Main.fbRecorder.udiOverlap` | Toggle color: `PRG_Main.fbRecorder.udiOverlap > 0`. Alarm fill: red |
| Label | 966, 316, 165, 25 | `Slow scans` |  |  |
| Rectangle | 1131, 316, 115, 25 | `%u` | `GVL_Status.udiSlowScans` | Toggle color: `GVL_Status.udiSlowScans > 0`. Alarm fill: amber |
| Label | 966, 344, 165, 25 | `Breaker Q1` |  |  |
| Rectangle | 1131, 344, 115, 25 | `%s` | `GVL_HMI.sQ1` | Toggle color: `NOT GVL_Sim.xBreakerClosed`. Alarm fill: red |
| Label | 966, 372, 165, 25 | `Short circuit` |  |  |
| Rectangle | 1131, 372, 115, 25 | `%s` | `GVL_Sim.xShortCircuit` | Toggle color: `GVL_Sim.xShortCircuit`. Alarm fill: red |

#### Trips by code

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 442, 1240, 84 |  |  |  |
| Label | 28, 448, 96, 22 | `F01` |  |  |
| Rectangle | 28, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[1]` |  |
| Label | 130, 448, 96, 22 | `F02` |  |  |
| Rectangle | 130, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[2]` |  |
| Label | 232, 448, 96, 22 | `F03` |  |  |
| Rectangle | 232, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[3]` |  |
| Label | 334, 448, 96, 22 | `F04` |  |  |
| Rectangle | 334, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[4]` |  |
| Label | 436, 448, 96, 22 | `F05` |  |  |
| Rectangle | 436, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[5]` |  |
| Label | 538, 448, 96, 22 | `F06` |  |  |
| Rectangle | 538, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[6]` |  |
| Label | 640, 448, 96, 22 | `F07` |  |  |
| Rectangle | 640, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[7]` |  |
| Label | 742, 448, 96, 22 | `F08` |  |  |
| Rectangle | 742, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[8]` |  |
| Label | 844, 448, 96, 22 | `F09` |  |  |
| Rectangle | 844, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[9]` |  |
| Label | 946, 448, 96, 22 | `F10` |  |  |
| Rectangle | 946, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[10]` |  |
| Label | 1048, 448, 96, 22 | `F11` |  |  |
| Rectangle | 1048, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[11]` |  |
| Label | 1150, 448, 96, 22 | `F12` |  |  |
| Rectangle | 1150, 474, 96, 40 | `%u` | `GVL_Retain.stKPI.audiTrips[12]` |  |

#### Newest events

| Element | X, Y, width, height | Text | Text variable | Other settings |
|---|---|---|---|---|
| Rectangle | 20, 536, 1240, 254 |  |  |  |
| Label | 30, 542, 1220, 23 | `%s` | `GVL_HMI.asEvents[1]` |  |
| Label | 30, 566, 1220, 23 | `%s` | `GVL_HMI.asEvents[2]` |  |
| Label | 30, 590, 1220, 23 | `%s` | `GVL_HMI.asEvents[3]` |  |
| Label | 30, 614, 1220, 23 | `%s` | `GVL_HMI.asEvents[4]` |  |
| Label | 30, 638, 1220, 23 | `%s` | `GVL_HMI.asEvents[5]` |  |
| Label | 30, 662, 1220, 23 | `%s` | `GVL_HMI.asEvents[6]` |  |
| Label | 30, 686, 1220, 23 | `%s` | `GVL_HMI.asEvents[7]` |  |
| Label | 30, 710, 1220, 23 | `%s` | `GVL_HMI.asEvents[8]` |  |
| Label | 30, 734, 1220, 23 | `%s` | `GVL_HMI.asEvents[9]` |  |
| Label | 30, 758, 1220, 23 | `%s` | `GVL_HMI.asEvents[10]` |  |

## 5. Check the screen before testing

- Press START in READY. The state changes to STAR and the KM3 and KM1 texts change to CLOSED.
- Turn on *Low suction* while stopped. The permissive list shows one line, with no fault.
- Turn on *Disable F05*. The warning line shows TEST MODE.

## 6. Trend

The trend is drawn by the program, so it works in simulation mode and needs no trend recording.

1. `PRG_Trend` keeps 241 points for each curve: 60 s, one point every 0.25 s. It moves them one step left each time.
2. Each curve is a *Polyline* with *Dynamic points > Array of points* = `ADR(PRG_Trend.astCurrent)` or `ADR(PRG_Trend.astSpeed)`,
   and *Number of points* = `241`.
3. Each current point is the highest value since the last point, so the short changeover peak is not lost.

For a finer recording, add a **Trace** (*Add Object > Trace*, task `MainTask`) with `GVL_Status.rLineCurrent_A`,
`GVL_IO.AI_Speed_rpm` and `GVL_IO.DI_KM2_Fb`. Then right-click > *Download trace*.
