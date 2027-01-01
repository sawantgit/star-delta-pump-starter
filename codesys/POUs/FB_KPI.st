// ===== DECLARATION (top pane) =====
// Maintenance counters. Operator stops and all E-stops (F01) are not failures.
FUNCTION_BLOCK FB_KPI
VAR_INPUT
    lrDt              : LREAL;
    xKM1_Fb           : BOOL;
    xStarted          : BOOL;     // One-scan pulse
    xNewTrip          : BOOL;     // One-scan pulse
    iTripCode         : INT;
    xResetDone        : BOOL;     // One-scan pulse
    xClear            : BOOL;     // Rising edge clears all counters
END_VAR
VAR_IN_OUT
    stKPI             : ST_KPI;   // Retained by the caller
END_VAR
VAR_OUTPUT
    rHours            : REAL;
    rMTBF_h           : REAL;     // 0 until the first failure
    rMTTR_h           : REAL;     // 0 until the first repair
    rAvailability_pct : REAL := 100.0;
END_VAR
VAR
    fbClearEdge       : R_TRIG;
    lrMTBF_h          : LREAL;
    lrMTTR_h          : LREAL;
    i                 : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
fbClearEdge(CLK := xClear);
IF fbClearEdge.Q THEN
    stKPI.lrOperating_s := 0.0;
    stKPI.lrRepair_s := 0.0;
    stKPI.lrThisRepair_s := 0.0;
    stKPI.udiStarts := 0;
    stKPI.udiFailures := 0;
    stKPI.udiRepairs := 0;
    stKPI.xRepairRunning := FALSE;
    FOR i := 1 TO 12 DO
        stKPI.audiTrips[i] := 0;
    END_FOR
END_IF

// --- 1. Counters ---
IF xKM1_Fb THEN
    stKPI.lrOperating_s := stKPI.lrOperating_s + lrDt;
END_IF
IF xStarted THEN
    stKPI.udiStarts := stKPI.udiStarts + 1;
END_IF
IF xNewTrip AND (iTripCode >= 1) AND (iTripCode <= 12) THEN
    stKPI.audiTrips[iTripCode] := stKPI.audiTrips[iTripCode] + 1;
    IF iTripCode <> E_Fault.F01_ESTOP THEN
        stKPI.udiFailures := stKPI.udiFailures + 1;
        stKPI.lrThisRepair_s := 0.0;
        stKPI.xRepairRunning := TRUE;
    END_IF
END_IF

// --- 2. Repair time: trip to successful reset ---
IF stKPI.xRepairRunning THEN
    stKPI.lrThisRepair_s := stKPI.lrThisRepair_s + lrDt;
    IF xResetDone THEN
        stKPI.lrRepair_s := stKPI.lrRepair_s + stKPI.lrThisRepair_s;
        stKPI.udiRepairs := stKPI.udiRepairs + 1;
        stKPI.xRepairRunning := FALSE;
    END_IF
END_IF

// --- 3. Results. Guard every division ---
rHours := LREAL_TO_REAL(stKPI.lrOperating_s / 3600.0);
lrMTBF_h := 0.0;
lrMTTR_h := 0.0;
IF stKPI.udiFailures > 0 THEN
    lrMTBF_h := stKPI.lrOperating_s / 3600.0 / UDINT_TO_LREAL(stKPI.udiFailures);
END_IF
IF stKPI.udiRepairs > 0 THEN
    lrMTTR_h := stKPI.lrRepair_s / 3600.0 / UDINT_TO_LREAL(stKPI.udiRepairs);
END_IF
rMTBF_h := LREAL_TO_REAL(lrMTBF_h);
rMTTR_h := LREAL_TO_REAL(lrMTTR_h);
IF (stKPI.udiFailures > 0) AND (lrMTBF_h + lrMTTR_h > 0.0) THEN
    rAvailability_pct := LREAL_TO_REAL(lrMTBF_h / (lrMTBF_h + lrMTTR_h) * 100.0);
ELSE
    rAvailability_pct := 100.0;
END_IF