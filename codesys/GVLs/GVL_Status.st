{attribute 'qualified_only'}
// Internal signals shared between the ladder programs, PRG_Main and the screen.
VAR_GLOBAL
    stPerm          : ST_Permissives;
    eState          : E_State := E_State.NOT_READY;

    // Requests from FB_StarDelta. The ladder turns them into outputs
    xReqKM1         : BOOL;
    xReqKM2         : BOOL;
    xReqKM3         : BOOL;
    xReqValve       : BOOL;
    xRunning        : BOOL;

    // Requests after the simulation test bits are added
    xReqKM2_Eff     : BOOL;
    xReqKM3_Eff     : BOOL;

    xFaultActive    : BOOL;
    iResetBlockedBy : INT;                // Fault code that still prevents a reset, or 0
    xShuntTripReq   : BOOL;
    xThermalStartOK : BOOL := TRUE;

    // Warnings, no trip
    xW01_BearingWarm : BOOL;
    xW02_ValveSlow   : BOOL;
    xW03_SlowStart   : BOOL;

    rLineCurrent_A  : REAL;
    rThermal_pct    : REAL;               // 100 % = trip level
    dtNow           : DT;                 // Simulated plant clock
    udiSlowScans    : UDINT;              // Scans longer than 50 ms. Must stay 0 in a valid test
END_VAR