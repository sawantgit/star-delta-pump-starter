// ===== DECLARATION (top pane) =====
// Class 10 thermal overload model. theta = 1.0 is the steady heat at rated current.
FUNCTION_BLOCK FB_ThermalOverload
VAR_INPUT
    rCurrent_A   : REAL;     // Winding current
    rSet_A       : REAL;     // Setting, 37.2 A
    xRunning     : BOOL;     // TRUE = KM1 closed, motor fan turning
    lrDt         : LREAL;    // Real time since the last scan, s
END_VAR
VAR_IN_OUT
    lrTheta      : LREAL;    // Retained by the caller
END_VAR
VAR_OUTPUT
    rThermal_pct : REAL;     // 100 % = trip level
    xTrip        : BOOL;
    xStartOK     : BOOL;
END_VAR
VAR
    lrI_pu       : LREAL;
    lrTau_s      : LREAL;
END_VAR
VAR CONSTANT
    c_lrTauRun_s  : LREAL := 310.0;
    c_lrTauStop_s : LREAL := 930.0;    // Slower cooling when the fan stops
    c_lrTrip      : LREAL := 1.3225;   // 1.15 squared
    c_lrRestart   : LREAL := 1.0;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
IF xRunning THEN
    lrTau_s := c_lrTauRun_s;
ELSE
    lrTau_s := c_lrTauStop_s;
END_IF

IF rSet_A > 0.1 THEN
    lrI_pu := REAL_TO_LREAL(rCurrent_A) / REAL_TO_LREAL(rSet_A);
ELSE
    lrI_pu := 10.0;          // A bad setting must trip, not disable the protection
END_IF

lrTheta := lrTheta + (lrI_pu * lrI_pu - lrTheta) / lrTau_s * lrDt;

xTrip := lrTheta >= c_lrTrip;
xStartOK := lrTheta <= c_lrRestart;
rThermal_pct := LREAL_TO_REAL(lrTheta / c_lrTrip * 100.0);