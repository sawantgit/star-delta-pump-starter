# Stage 6: Operating and maintenance pack

> Written for a hypothetical plant, as a study project. A real plant's own procedures, permit-to-work system and equipment
> manuals always come first. Do not use this document on real equipment.

---

## 1. Start and stop SOP

**Equipment:** 37 kW cooling water pump, star-delta starter. **Who:** trained operators.

### Before starting
1. Check that no permit or lock is active on Q1, the pump or its valves.
2. Check that guards are fitted and nobody is near the coupling.
3. Suction valve fully open. Discharge valve shown as CLOSED.
4. The state shows **READY** and the missing-permissive list is empty.
5. If the state is NOT READY, clear the listed item. Do not bypass it.

### Start
1. Warn people nearby. Press **START** once.
2. Watch the state: STAR for about 8 s, a short TRANSITION, then DELTA.
3. The valve opens 2 s after delta. Check that it reaches OPEN.
4. Normal running: about 63 A, 1475 rpm, thermal rising towards 72%.
5. Listen for unusual noise. Check the seals for leaks.

### Stop
1. Tell the mill that cooling water will stop. Confirm that the standby supply is running if the mill needs it.
2. Press **STOP**. All contactors open and the valve closes in about 5 s.
3. Wait until the shaft is still. It coasts for about 15 to 20 s.

### If it trips
1. Read the fault, cause and first check on the screen. Write them in the log.
2. Fix the cause. **RESET** is refused while the cause is present.
3. Press **RESET**, wait for READY, then press **START**.
4. Two trips with the same code: stop resetting and call maintenance.
5. **F08 or F09: do not reclose Q1.** A contactor may be welded and the motor may be live. Go to section 2.

### Emergency
Press **E-STOP**. After it is released, a RESET and a new START are both needed.

---

## 2. Lockout/tagout for work on the motor or starter

**An E-stop or a PLC stop is not isolation.** Only a locked-open Q1, proved dead at the motor, is.

1. Get the permit to work. Tell the control room and everyone affected.
2. Stop the pump with the SOP. Wait until the shaft is still.
3. Open **Q1**. Check its position indicator.
4. Fit a lock and tag to Q1. **Each person fits their own lock and keeps the key.**
5. Isolate and lock the separate control supply. The coils and the PLC may be fed from elsewhere.
6. Close and lock the suction and discharge valves. Drain the pump casing. Trapped or returning water can turn the shaft.
7. Prove dead with an approved voltage tester:
   - Test the tester on a known live source.
   - Test at the motor terminals **U1, V1, W1** and also **U2, V2, W2**: phase to phase and phase to earth.
   - Test the tester on the live source again.
8. Try to start from the panel. Nothing must happen. Return the controls to off.
9. Apply earths if the site rules require them. Then start work.

**Why both terminal sets?** KM1 feeds U1, V1, W1. KM2 feeds U2, V2, W2. With one welded contactor, one set can be live while the other is dead.

### Returning to service
1. Remove tools and earths. Refit covers and guards. Count people out.
2. Each person removes their own lock. Cancel the permit.
3. Restore the valves and control supply, then close Q1.
4. Check rotation if any cable was disconnected. Then start with the SOP.

**References to verify before quoting:** the Central Electricity Authority (Measures relating to Safety and Electric Supply)
Regulations, 2023, and the plant's own isolation procedure.

---

## 3. Preventive maintenance checklist

Intervals are typical starting points. Adjust them with the manufacturer's manual and the trip history on the KPI screen.
Items marked **L** need the lockout in section 2.

| Interval | Task | Look for | Prevents |
|---|---|---|---|
| Daily | Read current, thermal %, bearing temperature, suction pressure | A change from the usual values | F02, F10, F11 |
| Daily | Listen and look at the pump | Noise, leaks, vibration | F06, F11 |
| Weekly | Review the events and trips by code | The same code twice | Repeat failures |
| Weekly | Lamp test | A dead fault lamp | Missed faults |
| Monthly | Clean the suction strainer | Pressure drop across it | F10 |
| Monthly | Thermal imaging of the panel under load | One phase hotter than the others | F03, F07 |
| Monthly | Test the E-stop and check that no restart happens | Contactors open, F01 shown | Unsafe condition |
| 3 months | Grease the bearings (type and amount from the nameplate) | Over-greasing also overheats | F11 |
| 3 months | Vibration reading (ISO 20816, **verify** the limits) | Rising trend | F06, F11 |
| 6 months **L** | Tighten power terminals to the specified torque | Discolouration | F03 |
| 6 months **L** | Inspect KM1, KM2, KM3 contacts | Pitting, welding beads, stuck mechanism | F07, F08, F09 |
| 6 months **L** | Check the mechanical and electrical interlock of KM2 and KM3 | One must block the other | F09, short circuit |
| Yearly **L** | Insulation resistance at 500 V DC, each winding to earth and between windings | Below 5 MΩ, or a falling trend (**verify** the limit in the current standard) | Earth fault |
| Yearly **L** | Winding resistance balance | Difference between phases above about 2 to 3% (**verify**) | F02, F03 |
| Yearly **L** | Inject current into the overload relay | Trip in 4 to 10 s at 7.2 x setting, cold | Burnt motor |
| Yearly **L** | Shaft alignment and foundation bolts | Outside the coupling limits | F11 |
| Yearly **L** | Check the shunt trip and breaker Q1 operation | Q1 opens every time | Weld not isolated |

---

## 4. 5-Why example: F08 at changeover

**Injected fault:** KM3 welded during STAR, as in test T24, but with *Disable F05* on and a 4 s star timer.
The fault record and the currents come from the code run in Python. The rest is an **invented but realistic story**
to show the method. Repeat the injection in CODESYS and use your own record. In a real case each answer needs evidence.

**Problem:** The pump tripped at changeover with *F08 Contactor not open (welded?) KM3*. Breaker Q1 opened.

| Why? | Answer | Evidence |
|---|---|---|
| 1. Why did the pump trip? | KM3 was still closed 200 ms after its command was removed. | Fault record: F08, KM3, TRANSITION, 116 A, 1042 rpm. A normal changeover is at about 1452 rpm |
| 2. Why was KM3 still closed? | Its contacts had welded. | Inspection after lockout |
| 3. Why did they weld? | KM3 had been opening about 118 A at every start, not 32 A. | Model: 118 A with a 4 s star timer, 32 A with 8 s |
| 4. Why was the current so high? | The star timer had been cut from 8 s to 4 s for a faster start, and F05 was disabled to stop the trips. | Parameter list, TEST MODE warning |
| 5. Why was that possible? | Timer and protection settings could be changed without approval or a record. | No change log |

**Root cause:** no change control for protection settings.

| Action | Type |
|---|---|
| Replace KM3. Inspect KM1 and KM2 | Correction |
| Restore 8 s and enable F05 | Correction |
| Remove the F05 and F06 disable bits from the plant version | Corrective |
| Password and change log for protection settings | Corrective |
| Compare settings with the approved list every month | Preventive |
| Review W03 warnings (slow start) weekly | Preventive |

**What worked:** the PLC never closed KM2 onto the welded KM3, so there was no short circuit. Q1 isolated the motor.

---

## 5. Limitations

- **Simulation only.** No hardware, no real wiring, no real motor.
- **Not a safety system.** A real E-stop is hardwired through a safety relay. This PLC only monitors it.
- The model ignores changeover transients from residual voltage, so real current peaks can be higher.
- Motor curves are typical, not from a datasheet.
- Voltage, phase loss, valve travel and bearing heating are simplified. The bearing heats much faster than a real one.
- Contactor feedback uses one contact each. A real panel should use mirror contacts for weld detection.
- The shunt trip is energise-to-trip. A broken wire is not detected.
- MTTR here is the time from trip to reset, so it includes waiting and cooling.
- KPI values from a short simulation show the calculation works. They say nothing about real reliability.
- The event buffer is lost at power-off, by design.
- Matching the reference values shows consistent arithmetic. It does not validate the model against a real pump.
