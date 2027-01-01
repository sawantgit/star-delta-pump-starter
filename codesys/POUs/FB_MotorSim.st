// ===== DECLARATION (top pane) =====
// SIMULATION ONLY. Plays the plant: breaker, supply, contactors, motor, pump,
// valve and sensors. Replaced by real I/O in a real system.
FUNCTION_BLOCK FB_MotorSim
VAR_INPUT
    lrDt            : LREAL;          // Real time since the last scan, s
    xCmdKM1         : BOOL;
    xCmdKM2         : BOOL;
    xCmdKM3         : BOOL;
    xCmdValve       : BOOL;
    xShuntTrip      : BOOL;
    xSafetyRelayOK  : BOOL;           // FALSE = hardwired E-stop circuit has cut coil power
    xReclose        : BOOL;           // Rising edge recloses Q1
    stInj           : ST_SimInject;
    rUndervolt_pct  : REAL;
    rDip_s          : REAL;
END_VAR
VAR_OUTPUT
    xKM1_Closed     : BOOL;
    xKM2_Closed     : BOOL;
    xKM3_Closed     : BOOL;
    xBreakerClosed  : BOOL := TRUE;
    xShortCircuit   : BOOL;           // Latched until Q1 is reclosed
    xPhaseOK        : BOOL;
    rVolt_pct       : REAL;
    rSpeed_rpm      : REAL;
    rWinding_A      : REAL;
    xValveOpen      : BOOL;
    xValveClosed    : BOOL;
    rSuction_bar    : REAL;
    rBearing_C      : REAL;
END_VAR
VAR
    fbKM1           : FB_ContactorSim;
    fbKM2           : FB_ContactorSim;
    fbKM3           : FB_ContactorSim;
    fbRecloseEdge   : R_TRIG;
    fbDipEdge       : R_TRIG;
    lrDipLeft_s     : LREAL;
    lrBus_pct       : LREAL;          // Voltage after Q1
    lrVolt_pu       : LREAL;
    lrN             : LREAL;          // Speed, per unit of 1500 rpm
    lrCurve         : LREAL;
    lrTm            : LREAL;          // Motor torque, per unit
    lrTl            : LREAL;          // Load torque, per unit
    lrIw            : LREAL;          // Winding current, per unit of 37.2 A
    lrValve         : LREAL;          // 0 = closed, 1 = open
    lrTemp_C        : LREAL := 35.0;
    lrTempTarget_C  : LREAL;
    xCoilSupplyOK   : BOOL;
END_VAR
VAR CONSTANT
    c_alrSpeed   : ARRAY[1..6] OF LREAL := [0.0, 0.50, 0.75, 0.90, 0.983, 1.00];
    c_alrTorque  : ARRAY[1..6] OF LREAL := [2.2, 2.0, 2.3, 2.6, 1.0, 0.0];
    c_alrCurrent : ARRAY[1..6] OF LREAL := [6.5, 6.0, 5.2, 3.6, 1.0, 0.35];
    c_lrSqrt3    : LREAL := 1.7320508;
    c_lrIw_A     : LREAL := 37.2;        // Rated winding current
    c_lrT_Nm     : LREAL := 239.5;       // Rated torque
    c_lrJ        : LREAL := 5.0;         // Inertia, kg.m2
    c_lrW_rad    : LREAL := 157.0796;    // 1500 rpm in rad/s
    c_lrValve_s  : LREAL := 5.0;         // Valve travel time
    c_lrDrop_pct : LREAL := 60.0;        // Contactors release below this voltage
    c_lrTempTau  : LREAL := 10.0;        // Shortened so that tests are quick
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
// --- 1. Breaker Q1 ---
fbRecloseEdge(CLK := xReclose);
IF xShuntTrip OR xShortCircuit THEN
    xBreakerClosed := FALSE;
END_IF
IF fbRecloseEdge.Q AND NOT xShuntTrip THEN
    xBreakerClosed := TRUE;
    xShortCircuit := FALSE;
END_IF

// --- 2. Supply voltage after Q1 ---
fbDipEdge(CLK := stInj.xPowerDip);
IF fbDipEdge.Q THEN
    lrDipLeft_s := REAL_TO_LREAL(rDip_s);
END_IF
IF lrDipLeft_s > 0.0 THEN
    lrDipLeft_s := lrDipLeft_s - lrDt;
    lrBus_pct := 0.0;
ELSIF stInj.xUndervoltage THEN
    lrBus_pct := REAL_TO_LREAL(rUndervolt_pct);
ELSE
    lrBus_pct := 100.0;
END_IF
IF NOT xBreakerClosed THEN
    lrBus_pct := 0.0;
END_IF
lrVolt_pu := lrBus_pct / 100.0;
xPhaseOK := NOT stInj.xPhaseLoss AND lrBus_pct > 50.0;

// --- 3. Contactors. The safety relay cuts coil power without the PLC ---
xCoilSupplyOK := xSafetyRelayOK AND lrBus_pct >= c_lrDrop_pct;
fbKM1(xCmd := xCmdKM1, xCoilSupplyOK := xCoilSupplyOK,
      xWelded := stInj.xKM1_Welded, xFailed := stInj.xKM1_Failed, lrDt := lrDt);
fbKM2(xCmd := xCmdKM2, xCoilSupplyOK := xCoilSupplyOK,
      xWelded := stInj.xKM2_Welded, xFailed := stInj.xKM2_Failed, lrDt := lrDt);
fbKM3(xCmd := xCmdKM3, xCoilSupplyOK := xCoilSupplyOK,
      xWelded := stInj.xKM3_Welded, xFailed := stInj.xKM3_Failed, lrDt := lrDt);
xKM1_Closed := fbKM1.xClosed;
xKM2_Closed := fbKM2.xClosed;
xKM3_Closed := fbKM3.xClosed;

// KM2 is fed straight from Q1, so KM2 + KM3 is a three-phase short circuit
IF xKM2_Closed AND xKM3_Closed AND xBreakerClosed THEN
    xShortCircuit := TRUE;
END_IF

// --- 4. Motor torque and winding current ---
lrCurve := FC_Interpolate(lrX := lrN, alrX := c_alrSpeed, alrY := c_alrCurrent);
lrTm := 0.0;
lrIw := 0.0;
IF xKM1_Closed AND xKM3_Closed AND NOT xKM2_Closed THEN
    // Star: torque / 3, winding current / 1.732
    lrTm := FC_Interpolate(lrX := lrN, alrX := c_alrSpeed, alrY := c_alrTorque) / 3.0;
    lrIw := lrCurve / c_lrSqrt3;
ELSIF xKM1_Closed AND xKM2_Closed AND NOT xKM3_Closed THEN
    // Delta: table values
    lrTm := FC_Interpolate(lrX := lrN, alrX := c_alrSpeed, alrY := c_alrTorque);
    lrIw := lrCurve;
END_IF
lrTm := lrTm * lrVolt_pu * lrVolt_pu;
lrIw := lrIw * lrVolt_pu;
IF stInj.xPhaseLoss THEN
    lrTm := lrTm * 0.5;
    lrIw := lrIw * c_lrSqrt3;
END_IF

// --- 5. Load torque ---
IF stInj.xStalled THEN
    lrTl := 5.0;                                         // Above any motor torque
ELSIF stInj.xOverload160 THEN
    lrTl := 1.6;                                         // Constant 1.6 x rated torque
ELSE
    lrTl := 0.10 + (0.35 + 0.55 * lrValve) * lrN * lrN;  // Closed 0.35, open 0.90
END_IF

// --- 6. Speed. J x dw/dt = Tm - Tl ---
lrN := lrN + (lrTm - lrTl) * c_lrT_Nm / (c_lrJ * c_lrW_rad) * lrDt;
IF lrN < 0.0 THEN
    lrN := 0.0;                                          // A non-return valve is assumed
END_IF

// --- 7. Discharge valve ---
IF NOT stInj.xValveStuck THEN
    IF xCmdValve THEN
        lrValve := MIN(1.0, lrValve + lrDt / c_lrValve_s);
    ELSE
        lrValve := MAX(0.0, lrValve - lrDt / c_lrValve_s);
    END_IF
END_IF
xValveOpen := lrValve >= 0.999;
xValveClosed := lrValve <= 0.001;

// --- 8. Sensors ---
IF stInj.xLowSuction THEN
    rSuction_bar := 0.2;
ELSE
    rSuction_bar := 1.5;
END_IF
IF stInj.xHotBearing THEN
    lrTempTarget_C := 95.0;
ELSIF lrN > 0.5 THEN
    lrTempTarget_C := 55.0;
ELSE
    lrTempTarget_C := 35.0;
END_IF
lrTemp_C := lrTemp_C + (lrTempTarget_C - lrTemp_C) / c_lrTempTau * lrDt;

rBearing_C := LREAL_TO_REAL(lrTemp_C);
rVolt_pct := LREAL_TO_REAL(lrBus_pct);
rSpeed_rpm := LREAL_TO_REAL(lrN * 1500.0);
rWinding_A := LREAL_TO_REAL(lrIw * c_lrIw_A);