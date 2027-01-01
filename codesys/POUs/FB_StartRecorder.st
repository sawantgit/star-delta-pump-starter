// ===== DECLARATION (top pane) =====
// Test aid. Captures the numbers to compare with the reference values.
FUNCTION_BLOCK FB_StartRecorder
VAR_INPUT
    lrDt             : LREAL;
    xStarted         : BOOL;     // One-scan pulse
    xNewTrip         : BOOL;     // One-scan pulse
    eState           : E_State;
    rSpeed_rpm       : REAL;
    rLineCurrent_A   : REAL;
    xKM2_Fb          : BOOL;
    xOutKM2          : BOOL;     // Output, not feedback
    xOutKM3          : BOOL;     // Output, not feedback
    stInj            : ST_SimInject;
    xStop            : BOOL;     // STOP pressed
    xEStop           : BOOL;     // E-STOP pressed
    xTestKM2         : BOOL;     // Test request switches
    xTestKM3         : BOOL;
END_VAR
VAR_OUTPUT
    rTime_s          : REAL;     // Time since the start pulse
    rPeakStar_A      : REAL;
    rTime95_s        : REAL;     // Time to 95 % speed
    rChangeover_pct  : REAL;     // Speed when star ends
    rPeakDelta_A     : REAL;     // Peak line current after changeover
    rTrip_s          : REAL;     // Time from the start pulse to the trip
    rReaction_s      : REAL;     // Time from the last switch or stop button to the trip
    udiOverlap       : UDINT;    // Scans with KM2 and KM3 outputs both on. MUST STAY 0
END_VAR
VAR
    lrTime_s         : LREAL;
    lrSince_s        : LREAL;    // Time since a switch was last turned on
    iOn              : INT;      // Switches turned on now
    iOnLast          : INT;
    xActive          : BOOL;
    eLast            : E_State;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
IF xStarted THEN
    xActive := TRUE;
    lrTime_s := 0.0;
    rPeakStar_A := 0.0;
    rTime95_s := 0.0;
    rChangeover_pct := 0.0;
    rPeakDelta_A := 0.0;
    rTrip_s := 0.0;
ELSIF xActive THEN
    lrTime_s := lrTime_s + lrDt;
END_IF
rTime_s := LREAL_TO_REAL(lrTime_s);

IF xActive THEN
    IF eState = E_State.STAR THEN
        rPeakStar_A := MAX(rPeakStar_A, rLineCurrent_A);
    END_IF
    IF (eState = E_State.IN_TRANSITION) AND (eLast = E_State.STAR) THEN
        rChangeover_pct := rSpeed_rpm / 15.0;
    END_IF
    IF (rTime95_s = 0.0) AND (rSpeed_rpm >= 1425.0) THEN
        rTime95_s := rTime_s;
    END_IF
    IF xKM2_Fb THEN
        rPeakDelta_A := MAX(rPeakDelta_A, rLineCurrent_A);
    END_IF
    IF xNewTrip THEN
        rTrip_s := rTime_s;
        xActive := FALSE;
    ELSIF eState = E_State.STOPPING THEN
        xActive := FALSE;
    END_IF
END_IF

// Reaction time: restart the clock whenever one more switch is on than in the last scan
iOn := 0;
IF stInj.xKM1_Welded THEN iOn := iOn + 1; END_IF
IF stInj.xKM2_Welded THEN iOn := iOn + 1; END_IF
IF stInj.xKM3_Welded THEN iOn := iOn + 1; END_IF
IF stInj.xKM1_Failed THEN iOn := iOn + 1; END_IF
IF stInj.xKM2_Failed THEN iOn := iOn + 1; END_IF
IF stInj.xKM3_Failed THEN iOn := iOn + 1; END_IF
IF stInj.xStalled THEN iOn := iOn + 1; END_IF
IF stInj.xOverload160 THEN iOn := iOn + 1; END_IF
IF stInj.xPhaseLoss THEN iOn := iOn + 1; END_IF
IF stInj.xUndervoltage THEN iOn := iOn + 1; END_IF
IF stInj.xPowerDip THEN iOn := iOn + 1; END_IF
IF stInj.xLowSuction THEN iOn := iOn + 1; END_IF
IF stInj.xHotBearing THEN iOn := iOn + 1; END_IF
IF stInj.xValveStuck THEN iOn := iOn + 1; END_IF
IF xStop THEN iOn := iOn + 1; END_IF
IF xEStop THEN iOn := iOn + 1; END_IF
IF xTestKM2 THEN iOn := iOn + 1; END_IF
IF xTestKM3 THEN iOn := iOn + 1; END_IF
IF iOn > iOnLast THEN
    lrSince_s := 0.0;
ELSE
    lrSince_s := lrSince_s + lrDt;
END_IF
iOnLast := iOn;
IF xNewTrip THEN
    rReaction_s := LREAL_TO_REAL(lrSince_s);
END_IF

IF xOutKM2 AND xOutKM3 THEN
    udiOverlap := udiOverlap + 1;
END_IF
eLast := eState;