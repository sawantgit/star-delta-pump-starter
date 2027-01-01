{attribute 'qualified_only'}
// SIMULATION ONLY. Delete this list and FB_MotorSim in a real system.
VAR_GLOBAL
    stInj             : ST_SimInject;
    xDisableF05       : BOOL;
    xDisableF06       : BOOL;
    xTestReqKM2       : BOOL;             // Extra KM2 request, added before the interlock rungs
    xTestReqKM3       : BOOL;             // Extra KM3 request, added before the interlock rungs
    xBreakerReclose   : BOOL;             // Rising edge recloses Q1 by hand
    rUndervoltage_pct : REAL := 70.0;
    rPowerDip_s       : REAL := 0.5;
    xRunOverloadTest  : BOOL;             // Starts PRG_OverloadTest

    // Plant values that the PLC cannot see
    xBreakerClosed    : BOOL := TRUE;
    xShortCircuit     : BOOL;             // KM2 and KM3 contacts were closed together
END_VAR