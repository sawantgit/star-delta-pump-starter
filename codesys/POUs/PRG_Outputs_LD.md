# PRG_Outputs (Ladder Diagram)

Last software layer before the contactors. It can block a request but never create one.

**Where:** Application > POUs. *Add Object > POU*, type **Program**, language **Ladder Logic Diagram (LD)**, name exactly as above. No local variables are needed.

**How to read the drawings:** `| |` is a normally open contact, `|/|` is a negated contact, `( )` is a coil. Contacts follow each other in series from left to right. Draw the networks in this order.

## Rung 1: KM2 request, with test bit

```text
|      xReqKM2      xReqKM2_Eff
|--+-----| |-----+------( )------|
|  | xTestReqKM2 |
|  +-----| |-----+
```

1. Normally open contact: `GVL_Status.xReqKM2`
2. In parallel with it, normally open contact: `GVL_Sim.xTestReqKM2`
3. Coil: `GVL_Status.xReqKM2_Eff`

**Why:** The test bit imitates a coding error, so the interlock can be tested.

Equivalent logic:

```iecst
GVL_Status.xReqKM2_Eff := (GVL_Status.xReqKM2 OR GVL_Sim.xTestReqKM2);
```

## Rung 2: KM3 request, with test bit

```text
|      xReqKM3      xReqKM3_Eff
|--+-----| |-----+------( )------|
|  | xTestReqKM3 |
|  +-----| |-----+
```

1. Normally open contact: `GVL_Status.xReqKM3`
2. In parallel with it, normally open contact: `GVL_Sim.xTestReqKM3`
3. Coil: `GVL_Status.xReqKM3_Eff`

**Why:** Same for KM3. Remove both test bits in a real system.

Equivalent logic:

```iecst
GVL_Status.xReqKM3_Eff := (GVL_Status.xReqKM3 OR GVL_Sim.xTestReqKM3);
```

## Rung 3: KM1 main contactor

```text
|   xReqKM1  DI_EStop_OK  xFaultActive   DQ_KM1_Main
|-----| |--------| |----------|/|------------( )------|
```

1. Normally open contact: `GVL_Status.xReqKM1`
2. Normally open contact: `GVL_IO.DI_EStop_OK`
3. **Negated** contact: `GVL_Status.xFaultActive`
4. Coil: `GVL_IO.DQ_KM1_Main`

**Why:** E-stop and fault contacts act here even if the state machine is wrong.

Equivalent logic:

```iecst
GVL_IO.DQ_KM1_Main := GVL_Status.xReqKM1 AND GVL_IO.DI_EStop_OK AND NOT GVL_Status.xFaultActive;
```

## Rung 4: KM2 delta contactor

```text
|   xReqKM2_Eff  xReqKM3_Eff  DI_KM3_Fb  DI_EStop_OK  xFaultActive   DQ_KM2_Delta
|-------| |----------|/|---------|/|---------| |----------|/|------------( )-------|
```

1. Normally open contact: `GVL_Status.xReqKM2_Eff`
2. **Negated** contact: `GVL_Status.xReqKM3_Eff`
3. **Negated** contact: `GVL_IO.DI_KM3_Fb`
4. Normally open contact: `GVL_IO.DI_EStop_OK`
5. **Negated** contact: `GVL_Status.xFaultActive`
6. Coil: `GVL_IO.DQ_KM2_Delta`

**Why:** Interlock: needs KM3 not requested AND KM3 confirmed open.

Equivalent logic:

```iecst
GVL_IO.DQ_KM2_Delta := GVL_Status.xReqKM2_Eff AND NOT GVL_Status.xReqKM3_Eff AND NOT GVL_IO.DI_KM3_Fb AND GVL_IO.DI_EStop_OK AND NOT GVL_Status.xFaultActive;
```

## Rung 5: KM3 star contactor

```text
|   xReqKM3_Eff  xReqKM2_Eff  DI_KM2_Fb  DI_EStop_OK  xFaultActive   DQ_KM3_Star
|-------| |----------|/|---------|/|---------| |----------|/|------------( )------|
```

1. Normally open contact: `GVL_Status.xReqKM3_Eff`
2. **Negated** contact: `GVL_Status.xReqKM2_Eff`
3. **Negated** contact: `GVL_IO.DI_KM2_Fb`
4. Normally open contact: `GVL_IO.DI_EStop_OK`
5. **Negated** contact: `GVL_Status.xFaultActive`
6. Coil: `GVL_IO.DQ_KM3_Star`

**Why:** Mirror image of rung 4. Two requests together block both contactors.

Equivalent logic:

```iecst
GVL_IO.DQ_KM3_Star := GVL_Status.xReqKM3_Eff AND NOT GVL_Status.xReqKM2_Eff AND NOT GVL_IO.DI_KM2_Fb AND GVL_IO.DI_EStop_OK AND NOT GVL_Status.xFaultActive;
```

## Rung 6: Discharge valve

```text
|   xReqValve  DI_EStop_OK  xFaultActive   DQ_Valve_Open
|------| |---------| |----------|/|-------------( )-------|
```

1. Normally open contact: `GVL_Status.xReqValve`
2. Normally open contact: `GVL_IO.DI_EStop_OK`
3. **Negated** contact: `GVL_Status.xFaultActive`
4. Coil: `GVL_IO.DQ_Valve_Open`

**Why:** De-energised means closed, so any trip closes the valve.

Equivalent logic:

```iecst
GVL_IO.DQ_Valve_Open := GVL_Status.xReqValve AND GVL_IO.DI_EStop_OK AND NOT GVL_Status.xFaultActive;
```

## Rung 7: Run lamp

```text
|     xRunning    DQ_RunLamp
|--+----| |----+-----( )------|
|  | xLampTest |
|  +----| |----+
```

1. Normally open contact: `GVL_Status.xRunning`
2. In parallel with it, normally open contact: `GVL_HMI.xLampTest`
3. Coil: `GVL_IO.DQ_RunLamp`

**Why:** The lamp test finds a dead lamp.

Equivalent logic:

```iecst
GVL_IO.DQ_RunLamp := (GVL_Status.xRunning OR GVL_HMI.xLampTest);
```

## Rung 8: Fault lamp

```text
|    xFaultActive    DQ_FaultLamp
|--+-----| |------+------( )-------|
|  |  xLampTest   |
|  +-----| |------+
```

1. Normally open contact: `GVL_Status.xFaultActive`
2. In parallel with it, normally open contact: `GVL_HMI.xLampTest`
3. Coil: `GVL_IO.DQ_FaultLamp`

**Why:** A failed fault lamp looks healthy, so it must be tested.

Equivalent logic:

```iecst
GVL_IO.DQ_FaultLamp := (GVL_Status.xFaultActive OR GVL_HMI.xLampTest);
```

## Rung 9: Shunt trip of breaker Q1

```text
|   xShuntTripReq   DQ_Q1_ShuntTrip
|--------| |--------------( )--------|
```

1. Normally open contact: `GVL_Status.xShuntTripReq`
2. Coil: `GVL_IO.DQ_Q1_ShuntTrip`

**Why:** No E-stop or fault contact here: this output must work during a fault.

Equivalent logic:

```iecst
GVL_IO.DQ_Q1_ShuntTrip := GVL_Status.xShuntTripReq;
```
