# Stage 4: CODESYS setup, step by step

The project is finished and compiles with 0 errors and 0 warnings in **CODESYS V3.5 SP22 Patch 6**.
Start with section 1. Sections 2 to 4 are for building it again by hand, which is the best way to learn it.

## 1. Open and run the finished project

**Quick way (Windows):** close CODESYS, then double-click `open_pump.cmd` in the project folder. It opens the project, logs in to the
simulation and starts the program. Wait about 40 seconds until READY shows. If no screen is open, double-click **VIS_Main**.

By hand:

0. Keep the project in a folder with a **short path**, for example `Documents\StarDeltaPump`. The reason is below.
1. Open CODESYS. *File > Open Project* > `codesys/StarDeltaPump.project`.
2. Check that *Online > Simulation* is ticked.
3. *Online > Login* (Alt+F8). Answer **Yes** if it asks to download. Then *Debug > Start* (F5).
4. In the device tree, scroll down and double-click **VIS_Main**. The state box shows READY.
5. Click **START**. You should see STAR for 8 s, then DELTA, 1475 rpm and about 63 A.
6. Click **FAULT INJECTION**. Turn on *Low suction*. After 3 s the pump trips with F10.
7. Turn *Low suction* off, go **BACK TO MAIN** and click **RESET**.

To stop: *Online > Logout*. Simulation mode needs no hardware.

**Guided demo (about 100 seconds):** open VIS_Main, then *Tools > Scripting > Execute Script File* >
[play_demo.py](../codesys/play_demo.py). It presses the buttons for you: a normal start, a low suction trip, a welded KM3 and an E-stop.

**If the screen shows `%s`, `%.1f A` and black frames:** CODESYS is logged out and shows the drawing view. Do not drag anything there.
Do steps 3 and 4 again, or close CODESYS and use `open_pump.cmd`. If CODESYS asks about symbol libraries (*Project Environment*), choose **Cancel**. The project does not need them.
If the device tree is missing, click the **Devices** tab at the bottom left. If panels are missing, use *Window > Reset Window Layout*.

**If the buttons on the screen do not react to the mouse:** the folder path is too long. CODESYS adds files next to the project
whose names are about 85 characters longer than the project's own. With a total of 294 characters the screen still showed live values but
ignored every click. The same file in a short folder worked at once.

**To create the project file again from the sources:** move or rename `StarDeltaPump.project`, then run
[build_project.py](../codesys/build_project.py) in CODESYS (*Tools > Scripting > Execute Script File*).
It adds the code, the ladder, the task and both screens, compiles, and writes `build_log.txt`.

### Build it by hand instead

1. *File > New Project > Standard project*. Device: **CODESYS Control Win V3 x64**. PLC_PRG in: **Structured Text (ST)**.
2. In the device tree, open *Task Configuration > MainTask* and delete the call to `PLC_PRG`. Then delete the POU `PLC_PRG`.
3. *Library Manager*: check that **Standard** is listed. It supplies TON, TOF, R_TRIG and CONCAT. Without it you get over 150 errors.
4. Continue with sections 2, 3 and 4. Draw the screens from [stage4_screens.md](stage4_screens.md).

## 2. Where each object goes

All objects sit under **Application**. Create them in this order, because later objects use earlier ones.

| Order | Folder on disk | In CODESYS: right-click Application > *Add Object* | Objects |
|---|---|---|---|
| 1 | `codesys/DUTs` | **DUT** (Enumeration) | E_State, E_Fault |
| 2 | `codesys/DUTs` | **DUT** (Structure) | ST_Permissives, ST_FaultRecord, ST_FaultLatch, ST_KPI, ST_Event, ST_SimInject, ST_Point |
| 3 | `codesys/GVLs` | **Global Variable List** | GVL_IO, GVL_Param, GVL_Status, GVL_HMI, GVL_Sim, GVL_Retain |
| 4 | `codesys/POUs` | **POU > Function**, ST, with the return type in brackets | FC_Interpolate (`LREAL`), FC_StateText (`STRING(20)`), FC_FaultText (`STRING(50)`), FC_FaultCause (`STRING(100)`), FC_FaultCheck (`STRING(100)`) |
| 5 | `codesys/POUs` | **POU > Function Block**, ST | FB_ContactorSim, FB_MotorSim, FB_ThermalOverload, FB_StarDelta, FB_FaultManager, FB_KPI, FB_EventLog, FB_StartRecorder |
| 6 | `codesys/POUs` | **POU > Program**, **Ladder Logic Diagram (LD)** | PRG_Permissives, PRG_Outputs |
| 7 | `codesys/POUs` | **POU > Program**, ST | PRG_OverloadTest, PRG_Trend, PRG_HMI, PRG_Main |

You may group them in folders (*Add Object > Folder*). Folders do not change the program.

## 3. Copy the code

**DUTs and GVLs:** open the `.st` file, copy everything, and replace all text in the CODESYS editor.

**Functions, function blocks and ST programs:** the CODESYS editor has two panes.
1. Copy from `DECLARATION (top pane)` down to the last `END_VAR` into the **top** pane. Replace what is there.
2. Copy everything below `IMPLEMENTATION (bottom pane)` into the **bottom** pane.

**Ladder:** draw the rungs from [PRG_Permissives_LD.md](../codesys/POUs/PRG_Permissives_LD.md) (13 rungs) and
[PRG_Outputs_LD.md](../codesys/POUs/PRG_Outputs_LD.md) (9 rungs).
Or import `codesys/ladder.xml` with *Project > Import PLCopenXML*.
- Insert a contact: right-click the rung, then *Insert Contact*. Negate it: select it, then *Negation*.
- Parallel branch: select the contact, then *Insert Contact Parallel (below)*.
- Comparison: *Insert Box with EN/ENO*, type `GE` or `LT`.
- Type full names, for example `GVL_IO.DI_KM1_Fb`. Then compare each rung with its "Equivalent logic" line.

## 4. Task

1. *Task Configuration > MainTask*: type **Cyclic**, interval **T#10ms**, priority 1.
2. *Add Call*: `PRG_Main`. Nothing else is called from the task. PRG_Main calls the other programs in the right order.

## 5. Compile and run

1. *Build > Generate Code* (F11). Aim for 0 errors. Save a screenshot of the error and warning count.
2. Tick *Online > Simulation*.
3. *Online > Login* (Alt+F8), then *Debug > Start* (F5).
4. Open `GVL_Status`. `eState` should change from NOT_READY to READY within a second.
5. Write `GVL_HMI.xStartPB := TRUE` (*Debug > Write Values*, Ctrl+F7), then FALSE. `eState` should go to STAR.
6. Check `GVL_Status.udiSlowScans`. It must stay 0 while you measure. If it rises, close other programs.

### If it does not compile

| Message about | Likely reason | Fix |
|---|---|---|
| Identifier not defined | Object missing or misspelt | Compare the name with section 2 |
| Unknown type | A DUT is missing | Create the DUT, then compile again |
| `PRG_Permissives` or `PRG_Outputs` in PRG_Main | Ladder program not created yet | Create both ladder programs |
| Unexpected token at the top of a POU | The wrong half was pasted | Declaration in the top pane, implementation in the bottom pane |
| Implicit conversion | Usually a warning, not an error | Note the exact text |

The sources as delivered compile without errors, so a message means that something was copied differently.

## 6. If simulation mode is not enough

You do not need this for the project. Use the free soft PLC if you want the screens in a web browser:
1. Untick *Online > Simulation*.
2. Start **CODESYS Control Win V3 x64** from the Windows system tray (*Start PLC*).
3. Double-click *Device*, choose *Scan Network*, select your PC, then log in.
4. Without a licence it runs in demo mode for a limited time, then needs a restart. **Verify** the limit for your version.

`RETAIN` works in simulation mode: thermal % and a latched fault survive *Online > Reset warm* (test T34).

## 7. Force or write?

- **Write** (Ctrl+F7) sets a value once. Use it for settings and buttons.
- **Force** (F7) sets the value at the start and at the end of every cycle. In between, the program can still overwrite it.
- So forcing `xReqKM2` or `DQ_KM2_Delta` does not test the interlock properly. Use the buttons **Test request KM2**
  and **Test request KM3**. They act just ahead of the interlock rungs (test T30).

## 8. Keep evidence

Save these: the compile message, the trend of a normal start, the trend with a 4 s star timer,
one fault screen, the KPI strip, and the filled-in [test plan](stage5_test_plan.md).
*File > Project Archive > Save/Send Archive* keeps the whole project in one file.
