// ===== DECLARATION (top pane) =====
// Test aid. Runs FB_ThermalOverload alone at four fixed currents.
// Set GVL_Sim.xRunOverloadTest to TRUE and read arTrip_s after about 7 minutes.
PROGRAM PRG_OverloadTest
VAR_INPUT
    lrDt        : LREAL;
END_VAR
VAR
    afbOL       : ARRAY[1..4] OF FB_ThermalOverload;
    alrTheta    : ARRAY[1..4] OF LREAL;
    arMultiple  : ARRAY[1..4] OF REAL := [7.2, 1.5, 1.2, 1.05];
    alrStart    : ARRAY[1..4] OF LREAL := [0.0, 1.0, 1.0, 1.0];   // Cold, hot, hot, hot
    arTrip_s    : ARRAY[1..4] OF REAL;    // 0 = has not tripped
    lrTime_s    : LREAL;
    fbRunEdge   : R_TRIG;
    i           : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
fbRunEdge(CLK := GVL_Sim.xRunOverloadTest);
IF fbRunEdge.Q THEN
    lrTime_s := 0.0;
    FOR i := 1 TO 4 DO
        alrTheta[i] := alrStart[i];
        arTrip_s[i] := 0.0;
    END_FOR
END_IF

IF GVL_Sim.xRunOverloadTest THEN
    lrTime_s := lrTime_s + lrDt;
    FOR i := 1 TO 4 DO
        IF arTrip_s[i] = 0.0 THEN
            afbOL[i](rCurrent_A := arMultiple[i] * 37.2, rSet_A := 37.2, xRunning := TRUE,
                     lrDt := lrDt, lrTheta := alrTheta[i]);
            IF afbOL[i].xTrip THEN
                arTrip_s[i] := LREAL_TO_REAL(lrTime_s);
            END_IF
        END_IF
    END_FOR
END_IF