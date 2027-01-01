{attribute 'qualified_only'}
// Settings. Not CONSTANT, so tests can change them online.
VAR_GLOBAL
    // Sequence
    tStarTime         : TIME := T#8S;      // Star running time after KM1 closes
    tDeadTime         : TIME := T#100MS;   // After KM3 is confirmed open
    tValveDelay       : TIME := T#2S;      // After KM2 is confirmed closed
    tContactorCheck   : TIME := T#200MS;   // F07 and F08
    tMaxStart         : TIME := T#12S;     // F12

    // Overload
    rOverloadSet_A    : REAL := 37.2;      // Winding current = 0.58 x line current

    // Speed limits, rpm (synchronous speed is 1500)
    rSpeedF05_rpm     : REAL := 1200.0;    // 80 %
    rSpeedF06_rpm     : REAL := 150.0;     // 10 %
    rSpeedW03_rpm     : REAL := 1350.0;    // 90 %

    // Process limits. Start limits are stricter than trip limits (hysteresis)
    rVoltTrip_pct     : REAL := 80.0;
    rVoltStart_pct    : REAL := 90.0;
    rSuctionTrip_bar  : REAL := 0.5;
    rSuctionStart_bar : REAL := 0.7;
    rBearingWarn_C    : REAL := 80.0;
    rBearingTrip_C    : REAL := 90.0;

    // Start value of the simulated plant clock
    dtClockPreset     : DT := DT#2027-01-01-08:00:00;
END_VAR