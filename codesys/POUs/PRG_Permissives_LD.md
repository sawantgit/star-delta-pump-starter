# PRG_Permissives (Ladder Diagram)

Turns raw inputs into the eleven start permissives, then into one bit.

**Where:** Application > POUs. *Add Object > POU*, type **Program**, language **Ladder Logic Diagram (LD)**, name exactly as above. No local variables are needed.

**How to read the drawings:** `| |` is a normally open contact, `|/|` is a negated contact, `( )` is a coil. Contacts follow each other in series from left to right. Draw the networks in this order.

## Rung 1: E-stop healthy

```text
|   DI_EStop_OK   xEStopOK
|-------| |---------( )-----|
```

1. Normally open contact: `GVL_IO.DI_EStop_OK`
2. Coil: `GVL_Status.stPerm.xEStopOK`

**Why:** The input is TRUE when healthy, so a broken wire opens this rung.

Equivalent logic:

```iecst
GVL_Status.stPerm.xEStopOK := GVL_IO.DI_EStop_OK;
```

## Rung 2: No latched fault

```text
|   xFaultActive   xNoFault
|-------|/|----------( )-----|
```

1. **Negated** contact: `GVL_Status.xFaultActive`
2. Coil: `GVL_Status.stPerm.xNoFault`

**Why:** A fault must be reset on purpose before a start is possible.

Equivalent logic:

```iecst
GVL_Status.stPerm.xNoFault := NOT GVL_Status.xFaultActive;
```

## Rung 3: KM1 confirmed open

```text
|   DI_KM1_Fb   xKM1Open
|------|/|--------( )-----|
```

1. **Negated** contact: `GVL_IO.DI_KM1_Fb`
2. Coil: `GVL_Status.stPerm.xKM1Open`

**Why:** A welded KM1 would energise the motor terminals.

Equivalent logic:

```iecst
GVL_Status.stPerm.xKM1Open := NOT GVL_IO.DI_KM1_Fb;
```

## Rung 4: KM2 confirmed open

```text
|   DI_KM2_Fb   xKM2Open
|------|/|--------( )-----|
```

1. **Negated** contact: `GVL_IO.DI_KM2_Fb`
2. Coil: `GVL_Status.stPerm.xKM2Open`

**Why:** If KM2 is welded, closing KM3 is a dead short.

Equivalent logic:

```iecst
GVL_Status.stPerm.xKM2Open := NOT GVL_IO.DI_KM2_Fb;
```

## Rung 5: KM3 confirmed open

```text
|   DI_KM3_Fb   xKM3Open
|------|/|--------( )-----|
```

1. **Negated** contact: `GVL_IO.DI_KM3_Fb`
2. Coil: `GVL_Status.stPerm.xKM3Open`

**Why:** If KM3 is welded, closing KM2 is a dead short.

Equivalent logic:

```iecst
GVL_Status.stPerm.xKM3Open := NOT GVL_IO.DI_KM3_Fb;
```

## Rung 6: Phases healthy

```text
|   DI_Phase_OK   xPhaseOK
|-------| |---------( )-----|
```

1. Normally open contact: `GVL_IO.DI_Phase_OK`
2. Coil: `GVL_Status.stPerm.xPhaseOK`

**Why:** Wrong phase sequence would run the pump backwards.

Equivalent logic:

```iecst
GVL_Status.stPerm.xPhaseOK := GVL_IO.DI_Phase_OK;
```

## Rung 7: Voltage high enough to start

```text
|                     +-------------+
|---------------------| EN  GE  ENO |--
|  AI_SupplyVolt_pct -| In1     Out |- xVoltageOK
|     rVoltStart_pct -| In2         |
|                     +-------------+
```

1. Insert **Box with EN/ENO**, type `GE`. Leave EN on the left power rail.
2. First input: `GVL_IO.AI_SupplyVolt_pct`
3. Second input: `GVL_Param.rVoltStart_pct`
4. Output pin (not ENO): `GVL_Status.stPerm.xVoltageOK`

**Why:** Torque falls with voltage squared. 90 % voltage leaves 81 % torque.

Equivalent logic:

```iecst
GVL_Status.stPerm.xVoltageOK := GVL_IO.AI_SupplyVolt_pct >= GVL_Param.rVoltStart_pct;
```

## Rung 8: Suction pressure high enough to start

```text
|                       +-------------+
|-----------------------| EN  GE  ENO |--
|  AI_SuctionPress_bar -| In1     Out |- xSuctionOK
|    rSuctionStart_bar -| In2         |
|                       +-------------+
```

1. Insert **Box with EN/ENO**, type `GE`. Leave EN on the left power rail.
2. First input: `GVL_IO.AI_SuctionPress_bar`
3. Second input: `GVL_Param.rSuctionStart_bar`
4. Output pin (not ENO): `GVL_Status.stPerm.xSuctionOK`

**Why:** Starting at 0.7 and tripping at 0.5 bar g prevents repeated start and trip.

Equivalent logic:

```iecst
GVL_Status.stPerm.xSuctionOK := GVL_IO.AI_SuctionPress_bar >= GVL_Param.rSuctionStart_bar;
```

## Rung 9: Bearing below the warning limit

```text
|                    +-------------+
|--------------------| EN  LT  ENO |--
|  AI_BearingTemp_C -| In1     Out |- xBearingOK
|    rBearingWarn_C -| In2         |
|                    +-------------+
```

1. Insert **Box with EN/ENO**, type `LT`. Leave EN on the left power rail.
2. First input: `GVL_IO.AI_BearingTemp_C`
3. Second input: `GVL_Param.rBearingWarn_C`
4. Output pin (not ENO): `GVL_Status.stPerm.xBearingOK`

**Why:** A bearing that is already warm should not be started.

Equivalent logic:

```iecst
GVL_Status.stPerm.xBearingOK := GVL_IO.AI_BearingTemp_C < GVL_Param.rBearingWarn_C;
```

## Rung 10: Discharge valve closed

```text
|   DI_Valve_Closed   xValveClosed
|---------| |-------------( )-------|
```

1. Normally open contact: `GVL_IO.DI_Valve_Closed`
2. Coil: `GVL_Status.stPerm.xValveClosed`

**Why:** A closed valve keeps the load low while star gives one third of the torque.

Equivalent logic:

```iecst
GVL_Status.stPerm.xValveClosed := GVL_IO.DI_Valve_Closed;
```

## Rung 11: Motor cool enough

```text
|   xThermalStartOK   xThermalOK
|---------| |------------( )------|
```

1. Normally open contact: `GVL_Status.xThermalStartOK`
2. Coil: `GVL_Status.stPerm.xThermalOK`

**Why:** theta must be 1.0 or less, so a full start cannot reach the trip level.

Equivalent logic:

```iecst
GVL_Status.stPerm.xThermalOK := GVL_Status.xThermalStartOK;
```

## Rung 12: Electrical permissives together

```text
|   xEStopOK  xNoFault  xKM1Open  xKM2Open  xKM3Open  xPhaseOK  xVoltageOK   xElectricalOK
|-----| |-------| |-------| |-------| |-------| |-------| |--------| |------------( )-------|
```

1. Normally open contact: `GVL_Status.stPerm.xEStopOK`
2. Normally open contact: `GVL_Status.stPerm.xNoFault`
3. Normally open contact: `GVL_Status.stPerm.xKM1Open`
4. Normally open contact: `GVL_Status.stPerm.xKM2Open`
5. Normally open contact: `GVL_Status.stPerm.xKM3Open`
6. Normally open contact: `GVL_Status.stPerm.xPhaseOK`
7. Normally open contact: `GVL_Status.stPerm.xVoltageOK`
8. Coil: `GVL_Status.stPerm.xElectricalOK`

**Why:** Two shorter rungs are easier to read online than one with eleven contacts.

Equivalent logic:

```iecst
GVL_Status.stPerm.xElectricalOK := GVL_Status.stPerm.xEStopOK AND GVL_Status.stPerm.xNoFault AND GVL_Status.stPerm.xKM1Open AND GVL_Status.stPerm.xKM2Open AND GVL_Status.stPerm.xKM3Open AND GVL_Status.stPerm.xPhaseOK AND GVL_Status.stPerm.xVoltageOK;
```

## Rung 13: All permissives together

```text
|   xElectricalOK  xSuctionOK  xBearingOK  xValveClosed  xThermalOK   xAllOK
|--------| |----------| |---------| |----------| |----------| |--------( )----|
```

1. Normally open contact: `GVL_Status.stPerm.xElectricalOK`
2. Normally open contact: `GVL_Status.stPerm.xSuctionOK`
3. Normally open contact: `GVL_Status.stPerm.xBearingOK`
4. Normally open contact: `GVL_Status.stPerm.xValveClosed`
5. Normally open contact: `GVL_Status.stPerm.xThermalOK`
6. Coil: `GVL_Status.stPerm.xAllOK`

**Why:** The only permissive bit that the state machine reads.

Equivalent logic:

```iecst
GVL_Status.stPerm.xAllOK := GVL_Status.stPerm.xElectricalOK AND GVL_Status.stPerm.xSuctionOK AND GVL_Status.stPerm.xBearingOK AND GVL_Status.stPerm.xValveClosed AND GVL_Status.stPerm.xThermalOK;
```
