// One bit per start permissive. TRUE = OK.
TYPE ST_Permissives :
STRUCT
    xEStopOK     : BOOL;   // 1  E-stop healthy
    xNoFault     : BOOL;   // 2  No latched fault
    xKM1Open     : BOOL;   // 3  Main contactor confirmed open
    xKM2Open     : BOOL;   // 4  Delta contactor confirmed open
    xKM3Open     : BOOL;   // 5  Star contactor confirmed open
    xPhaseOK     : BOOL;   // 6  Phases present, correct sequence
    xVoltageOK   : BOOL;   // 7  Supply voltage high enough to start
    xSuctionOK   : BOOL;   // 8  Suction pressure high enough to start
    xBearingOK   : BOOL;   // 9  Bearing below the warning limit
    xValveClosed : BOOL;   // 10 Discharge valve confirmed closed
    xThermalOK   : BOOL;   // 11 theta <= 1.0
    xElectricalOK : BOOL;  // Helper: permissives 1 to 7
    xAllOK        : BOOL;  // All eleven permissives
END_STRUCT
END_TYPE