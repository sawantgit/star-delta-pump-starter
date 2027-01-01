// ===== DECLARATION (top pane) =====
// Times, ranks, latches and records faults F01 to F12, and raises W01 and W02.
FUNCTION_BLOCK FB_FaultManager
VAR_INPUT
    eState            : E_State;   // State at the end of the previous scan
    xResetPB          : BOOL;      // Rising edge resets
    xEStopOK          : BOOL;
    xPhaseOK          : BOOL;
    rVolt_pct         : REAL;
    rSuction_bar      : REAL;
    rBearing_C        : REAL;
    rSpeed_rpm        : REAL;
    rLineCurrent_A    : REAL;
    xThermalTrip      : BOOL;
    xThermalStartOK   : BOOL;
    xReqKM1           : BOOL;      // Requests from the previous scan
    xReqKM2           : BOOL;
    xReqKM3           : BOOL;
    xKM1_Fb           : BOOL;
    xKM2_Fb           : BOOL;
    xKM3_Fb           : BOOL;
    xStarTimeDone     : BOOL;
    xReqValve         : BOOL;
    xValveOpen        : BOOL;
    xDisableF05       : BOOL;      // Simulation tests only
    xDisableF06       : BOOL;      // Simulation tests only
    dtNow             : DT;
    tContactorCheck   : TIME;
    tMaxStart         : TIME;
    rVoltTrip_pct     : REAL;
    rVoltStart_pct    : REAL;
    rSuctionTrip_bar  : REAL;
    rSuctionStart_bar : REAL;
    rBearingWarn_C    : REAL;
    rBearingTrip_C    : REAL;
    rSpeedF05_rpm     : REAL;
    rSpeedF06_rpm     : REAL;
END_VAR
VAR_IN_OUT
    stLatch           : ST_FaultLatch;   // Retained by the caller
END_VAR
VAR_OUTPUT
    xFaultActive      : BOOL;
    xNewTrip          : BOOL;      // TRUE for one scan when the first fault latches
    xResetDone        : BOOL;      // TRUE for one scan after a successful reset
    iResetBlockedBy   : INT;       // Fault code that still prevents a reset, or 0
    xShuntTrip        : BOOL;
    xW01_BearingWarm  : BOOL;
    xW02_ValveSlow    : BOOL;
END_VAR
VAR
    axCond            : ARRAY[1..12] OF BOOL;   // Fault condition true, delay expired
    axClear           : ARRAY[1..12] OF BOOL;   // Cause has gone, reset allowed
    fbResetEdge       : R_TRIG;
    tonPhase          : TON;
    tonVolt           : TON;
    tonStall          : TON;
    tonCloseKM1       : TON;
    tonCloseKM2       : TON;
    tonCloseKM3       : TON;
    tonOpenKM1        : TON;
    tonOpenKM2        : TON;
    tonOpenKM3        : TON;
    tonSuction        : TON;
    tonBearing        : TON;
    tonLongStart      : TON;
    tonValveSlow      : TON;
    tofShunt          : TOF;
    xRunState         : BOOL;
    xStarting         : BOOL;
    xLowVolt          : BOOL;
    xConfKM1          : BOOL;      // Contactor was confirmed closed for this request
    xConfKM2          : BOOL;
    xConfKM3          : BOOL;
    xLostKM1          : BOOL;      // Confirmed contactor has dropped out
    xLostKM2          : BOOL;
    xLostKM3          : BOOL;
    xLost             : BOOL;
    xAllOpen          : BOOL;
    i                 : INT;
    iCode             : INT;
END_VAR
VAR CONSTANT
    // Rank when two faults appear in the same scan
    c_aiPriority      : ARRAY[1..12] OF INT := [1, 9, 8, 4, 3, 7, 6, 5, 2, 10, 11, 12];
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
xRunState := (eState = E_State.STAR) OR (eState = E_State.IN_TRANSITION) OR (eState = E_State.DELTA);
xStarting := (eState = E_State.STAR) OR (eState = E_State.IN_TRANSITION)
             OR ((eState = E_State.DELTA) AND NOT xKM2_Fb);
xLowVolt := rVolt_pct < rVoltTrip_pct;
xAllOpen := NOT xKM1_Fb AND NOT xKM2_Fb AND NOT xKM3_Fb;

// --- 1. A confirmed contactor that drops out must not reclose by itself ---
xLostKM1 := xConfKM1 AND xReqKM1 AND NOT xKM1_Fb;
xLostKM2 := xConfKM2 AND xReqKM2 AND NOT xKM2_Fb;
xLostKM3 := xConfKM3 AND xReqKM3 AND NOT xKM3_Fb;
xLost := xLostKM1 OR xLostKM2 OR xLostKM3;
xConfKM1 := xReqKM1 AND (xConfKM1 OR xKM1_Fb);
xConfKM2 := xReqKM2 AND (xConfKM2 OR xKM2_Fb);
xConfKM3 := xReqKM3 AND (xConfKM3 OR xKM3_Fb);

// --- 2. Timers ---
tonPhase(IN := xRunState AND NOT xPhaseOK, PT := T#500MS);
tonVolt(IN := xRunState AND xLowVolt, PT := T#1S);
tonStall(IN := xRunState AND xKM1_Fb, PT := T#3S);
tonCloseKM1(IN := xReqKM1 AND NOT xKM1_Fb, PT := tContactorCheck);
tonCloseKM2(IN := xReqKM2 AND NOT xKM2_Fb, PT := tContactorCheck);
tonCloseKM3(IN := xReqKM3 AND NOT xKM3_Fb, PT := tContactorCheck);
tonOpenKM1(IN := xKM1_Fb AND NOT xReqKM1, PT := tContactorCheck);
tonOpenKM2(IN := xKM2_Fb AND NOT xReqKM2, PT := tContactorCheck);
tonOpenKM3(IN := xKM3_Fb AND NOT xReqKM3, PT := tContactorCheck);
tonSuction(IN := xRunState AND (rSuction_bar < rSuctionTrip_bar), PT := T#3S);
tonBearing(IN := xRunState AND (rBearing_C >= rBearingTrip_C), PT := T#2S);
tonLongStart(IN := xStarting, PT := tMaxStart);
tonValveSlow(IN := xReqValve AND NOT xValveOpen, PT := T#10S);

// --- 3. Fault conditions. F01, F08 and F09 are active in every state ---
axCond[E_Fault.F01_ESTOP]          := NOT xEStopOK;
axCond[E_Fault.F02_OVERLOAD]       := xRunState AND xThermalTrip;
axCond[E_Fault.F03_PHASE]          := tonPhase.Q;
axCond[E_Fault.F04_UNDERVOLTAGE]   := tonVolt.Q OR (xLost AND xLowVolt);
axCond[E_Fault.F05_LOW_SPEED]      := (eState = E_State.STAR) AND xStarTimeDone
                                      AND (rSpeed_rpm < rSpeedF05_rpm) AND NOT xDisableF05;
axCond[E_Fault.F06_STALLED]        := tonStall.Q AND (rSpeed_rpm < rSpeedF06_rpm) AND NOT xDisableF06;
axCond[E_Fault.F07_FAIL_TO_CLOSE]  := tonCloseKM1.Q OR tonCloseKM2.Q OR tonCloseKM3.Q
                                      OR (xLost AND NOT xLowVolt);
axCond[E_Fault.F08_FAIL_TO_OPEN]   := tonOpenKM1.Q OR tonOpenKM2.Q OR tonOpenKM3.Q;
axCond[E_Fault.F09_STAR_AND_DELTA] := xKM2_Fb AND xKM3_Fb;
axCond[E_Fault.F10_LOW_SUCTION]    := tonSuction.Q;
axCond[E_Fault.F11_HOT_BEARING]    := tonBearing.Q;
axCond[E_Fault.F12_LONG_START]     := tonLongStart.Q;

// --- 4. First-out: record only the first fault ---
xNewTrip := FALSE;
IF stLatch.iFirstOut = 0 THEN
    FOR i := 1 TO 12 DO
        iCode := c_aiPriority[i];
        IF axCond[iCode] THEN
            stLatch.iFirstOut := iCode;
            stLatch.stRecord.iCode := iCode;
            stLatch.stRecord.dtStamp := dtNow;
            stLatch.stRecord.eState := eState;
            stLatch.stRecord.rCurrent_A := rLineCurrent_A;
            stLatch.stRecord.rSpeed_rpm := rSpeed_rpm;
            stLatch.stRecord.iContactor := 0;
            IF (iCode = E_Fault.F07_FAIL_TO_CLOSE) OR (iCode = E_Fault.F08_FAIL_TO_OPEN) THEN
                IF tonCloseKM1.Q OR tonOpenKM1.Q OR xLostKM1 THEN
                    stLatch.stRecord.iContactor := 1;
                ELSIF tonCloseKM2.Q OR tonOpenKM2.Q OR xLostKM2 THEN
                    stLatch.stRecord.iContactor := 2;
                ELSE
                    stLatch.stRecord.iContactor := 3;
                END_IF
            END_IF
            xNewTrip := TRUE;
            EXIT;
        END_IF
    END_FOR
END_IF

// --- 5. Latch every fault, first or not ---
FOR i := 1 TO 12 DO
    IF axCond[i] THEN
        stLatch.axLatched[i] := TRUE;
    END_IF
END_FOR

// --- 6. Shunt trip follows the welded condition, not the first-out code ---
tofShunt(IN := axCond[E_Fault.F08_FAIL_TO_OPEN] OR axCond[E_Fault.F09_STAR_AND_DELTA], PT := T#1S);
xShuntTrip := tofShunt.Q;

// --- 7. Which causes have cleared? ---
axClear[E_Fault.F01_ESTOP]          := xEStopOK;
axClear[E_Fault.F02_OVERLOAD]       := xThermalStartOK;
axClear[E_Fault.F03_PHASE]          := xPhaseOK;
axClear[E_Fault.F04_UNDERVOLTAGE]   := rVolt_pct >= rVoltStart_pct;
axClear[E_Fault.F05_LOW_SPEED]      := xAllOpen;
axClear[E_Fault.F06_STALLED]        := xAllOpen;
axClear[E_Fault.F07_FAIL_TO_CLOSE]  := xAllOpen;
axClear[E_Fault.F08_FAIL_TO_OPEN]   := xAllOpen AND NOT xShuntTrip AND (rVolt_pct >= rVoltStart_pct);
axClear[E_Fault.F09_STAR_AND_DELTA] := xAllOpen AND NOT xShuntTrip AND (rVolt_pct >= rVoltStart_pct);
axClear[E_Fault.F10_LOW_SUCTION]    := rSuction_bar >= rSuctionStart_bar;
axClear[E_Fault.F11_HOT_BEARING]    := rBearing_C < rBearingWarn_C;
axClear[E_Fault.F12_LONG_START]     := xAllOpen;

iResetBlockedBy := 0;
FOR i := 1 TO 12 DO
    IF stLatch.axLatched[i] AND NOT (axClear[i] AND xAllOpen) THEN
        iResetBlockedBy := i;
        EXIT;
    END_IF
END_FOR

// --- 8. Reset: rising edge, cause cleared, all contactors open ---
fbResetEdge(CLK := xResetPB);
xResetDone := FALSE;
IF fbResetEdge.Q AND (stLatch.iFirstOut <> 0) AND (iResetBlockedBy = 0) THEN
    FOR i := 1 TO 12 DO
        stLatch.axLatched[i] := FALSE;
    END_FOR
    stLatch.iFirstOut := 0;          // stRecord is kept for the maintenance engineer
    xResetDone := TRUE;
END_IF

xFaultActive := stLatch.iFirstOut <> 0;

// --- 9. Warnings ---
xW01_BearingWarm := rBearing_C >= rBearingWarn_C;
xW02_ValveSlow := tonValveSlow.Q;