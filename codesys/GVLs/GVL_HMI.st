{attribute 'qualified_only'}
// Variables used only by the operator screen.
VAR_GLOBAL
    // Buttons (Tap = TRUE while the mouse is held)
    xStartPB        : BOOL;
    xStopPressed    : BOOL;
    xResetPB        : BOOL;
    xEStopPressed   : BOOL;                       // Toggle: a real E-stop latches in
    xLampTest       : BOOL;
    xClearKPI       : BOOL;

    // Texts
    sState          : STRING(20);
    sMessage        : STRING(80);
    asMissing       : ARRAY[1..11] OF STRING(40); // Missing permissives, packed to the top
    iMissing        : INT;
    sFault          : STRING(60);
    sFaultCause     : STRING(100);
    sFaultCheck     : STRING(100);
    sFaultDetail    : STRING(100);
    sWarning        : STRING(100);

    // Single-line diagram
    sQ1             : STRING(10);
    sKM1            : STRING(10);
    sKM2            : STRING(10);
    sKM3            : STRING(10);
    sValve          : STRING(10);
    xKM1_Alarm      : BOOL;                       // TRUE = draw in red
    xKM2_Alarm      : BOOL;
    xKM3_Alarm      : BOOL;

    // KPI values
    rHours          : REAL;
    rMTBF_h         : REAL;
    rMTTR_h         : REAL;
    rAvailability_pct : REAL;

    // Newest event first
    asEvents        : ARRAY[1..10] OF STRING(80);
END_VAR