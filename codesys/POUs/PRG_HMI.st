// ===== DECLARATION (top pane) =====
// Builds the texts for the operator screen. No control logic here.
PROGRAM PRG_HMI
VAR
    axOK    : ARRAY[1..11] OF BOOL;
    asName  : ARRAY[1..11] OF STRING(40) := [
        'E-stop pressed',
        'Fault not reset',
        'KM1 main not confirmed open',
        'KM2 delta not confirmed open',
        'KM3 star not confirmed open',
        'Phase missing or reversed',
        'Supply voltage below 90 %',
        'Suction pressure below 0.7 bar',
        'Bearing at or above 80 degC',
        'Discharge valve not closed',
        'Motor too hot to start'];
    i       : INT;
    n       : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
GVL_HMI.sState := FC_StateText(eState := GVL_Status.eState);

// --- 1. Missing permissives, shown only when the motor is stopped ---
axOK[1]  := GVL_Status.stPerm.xEStopOK;
axOK[2]  := GVL_Status.stPerm.xNoFault;
axOK[3]  := GVL_Status.stPerm.xKM1Open;
axOK[4]  := GVL_Status.stPerm.xKM2Open;
axOK[5]  := GVL_Status.stPerm.xKM3Open;
axOK[6]  := GVL_Status.stPerm.xPhaseOK;
axOK[7]  := GVL_Status.stPerm.xVoltageOK;
axOK[8]  := GVL_Status.stPerm.xSuctionOK;
axOK[9]  := GVL_Status.stPerm.xBearingOK;
axOK[10] := GVL_Status.stPerm.xValveClosed;
axOK[11] := GVL_Status.stPerm.xThermalOK;

n := 0;
IF (GVL_Status.eState = E_State.NOT_READY) OR (GVL_Status.eState = E_State.READY)
   OR (GVL_Status.eState = E_State.FAULT) THEN
    FOR i := 1 TO 11 DO
        IF NOT axOK[i] THEN
            n := n + 1;
            GVL_HMI.asMissing[n] := asName[i];
        END_IF
    END_FOR
END_IF
GVL_HMI.iMissing := n;
FOR i := n + 1 TO 11 DO
    GVL_HMI.asMissing[i] := '';
END_FOR

// --- 2. One line that tells the operator what to do next ---
CASE GVL_Status.eState OF
    E_State.NOT_READY:
        GVL_HMI.sMessage := 'Start blocked. See the missing permissives';
    E_State.READY:
        IF GVL_IO.DI_StopPB_OK THEN
            GVL_HMI.sMessage := 'Ready. Press START';
        ELSE
            GVL_HMI.sMessage := 'Stop button pressed or its circuit is open';
        END_IF
    E_State.STAR:
        GVL_HMI.sMessage := 'Starting in star. Discharge valve closed';
    E_State.IN_TRANSITION:
        GVL_HMI.sMessage := 'Changing from star to delta';
    E_State.DELTA:
        IF GVL_Status.xRunning THEN
            GVL_HMI.sMessage := 'Running';
        ELSE
            GVL_HMI.sMessage := 'In delta. Valve opens shortly';
        END_IF
    E_State.STOPPING:
        GVL_HMI.sMessage := 'Stopping';
    E_State.FAULT:
        IF GVL_Status.iResetBlockedBy = 0 THEN
            GVL_HMI.sMessage := 'Cause cleared. Inspect, then press RESET';
        ELSE
            GVL_HMI.sMessage := CONCAT('Reset blocked by ', FC_FaultText(iCode := GVL_Status.iResetBlockedBy));
        END_IF
END_CASE

// --- 3. Active fault, first-out ---
IF GVL_Status.xFaultActive THEN
    GVL_HMI.sFault := FC_FaultText(iCode := GVL_Retain.stLatch.iFirstOut);
    IF GVL_Retain.stLatch.stRecord.iContactor > 0 THEN
        GVL_HMI.sFault := CONCAT(GVL_HMI.sFault,
            CONCAT(' KM', INT_TO_STRING(GVL_Retain.stLatch.stRecord.iContactor)));
    END_IF
    GVL_HMI.sFaultCause := FC_FaultCause(iCode := GVL_Retain.stLatch.iFirstOut);
    GVL_HMI.sFaultCheck := FC_FaultCheck(iCode := GVL_Retain.stLatch.iFirstOut);
    GVL_HMI.sFaultDetail := CONCAT(DT_TO_STRING(GVL_Retain.stLatch.stRecord.dtStamp),
        CONCAT(' in ', CONCAT(FC_StateText(eState := GVL_Retain.stLatch.stRecord.eState),
        CONCAT(', ', CONCAT(INT_TO_STRING(REAL_TO_INT(GVL_Retain.stLatch.stRecord.rCurrent_A)),
        CONCAT(' A, ', CONCAT(INT_TO_STRING(REAL_TO_INT(GVL_Retain.stLatch.stRecord.rSpeed_rpm)), ' rpm')))))));
ELSE
    GVL_HMI.sFault := 'No fault';
    GVL_HMI.sFaultCause := '';
    GVL_HMI.sFaultCheck := '';
    GVL_HMI.sFaultDetail := '';
END_IF

// --- 4. Warnings, most important first ---
IF GVL_Sim.xDisableF05 OR GVL_Sim.xDisableF06 OR GVL_Sim.xTestReqKM2 OR GVL_Sim.xTestReqKM3 THEN
    GVL_HMI.sWarning := 'TEST MODE: protection changed on the fault injection page';
ELSIF GVL_Status.xW01_BearingWarm THEN
    GVL_HMI.sWarning := 'W01 Bearing at or above 80 degC';
ELSIF GVL_Status.xW02_ValveSlow THEN
    GVL_HMI.sWarning := 'W02 Discharge valve has not opened';
ELSIF GVL_Status.xW03_SlowStart THEN
    GVL_HMI.sWarning := 'W03 Slow start: below 90 % speed at changeover';
ELSE
    GVL_HMI.sWarning := '';
END_IF
// --- 5. Single-line diagram ---
GVL_HMI.sQ1 := 'OPEN';
GVL_HMI.sKM1 := 'OPEN';
GVL_HMI.sKM2 := 'OPEN';
GVL_HMI.sKM3 := 'OPEN';
GVL_HMI.sValve := 'MOVING';
IF GVL_Sim.xBreakerClosed THEN
    GVL_HMI.sQ1 := 'CLOSED';
END_IF
IF GVL_IO.DI_KM1_Fb THEN
    GVL_HMI.sKM1 := 'CLOSED';
END_IF
IF GVL_IO.DI_KM2_Fb THEN
    GVL_HMI.sKM2 := 'CLOSED';
END_IF
IF GVL_IO.DI_KM3_Fb THEN
    GVL_HMI.sKM3 := 'CLOSED';
END_IF
IF GVL_IO.DI_Valve_Open THEN
    GVL_HMI.sValve := 'OPEN';
ELSIF GVL_IO.DI_Valve_Closed THEN
    GVL_HMI.sValve := 'CLOSED';
END_IF

// Red when this contactor caused the fault, or is closed without a command
GVL_HMI.xKM1_Alarm := GVL_Status.xFaultActive AND ((GVL_Retain.stLatch.stRecord.iContactor = 1)
                      OR (GVL_IO.DI_KM1_Fb AND NOT GVL_IO.DQ_KM1_Main));
GVL_HMI.xKM2_Alarm := GVL_Status.xFaultActive AND ((GVL_Retain.stLatch.stRecord.iContactor = 2)
                      OR (GVL_IO.DI_KM2_Fb AND NOT GVL_IO.DQ_KM2_Delta));
GVL_HMI.xKM3_Alarm := GVL_Status.xFaultActive AND ((GVL_Retain.stLatch.stRecord.iContactor = 3)
                      OR (GVL_IO.DI_KM3_Fb AND NOT GVL_IO.DQ_KM3_Star));
