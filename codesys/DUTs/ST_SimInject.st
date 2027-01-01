// Fault injection switches. SIMULATION ONLY. TRUE = fault present.
TYPE ST_SimInject :
STRUCT
    xKM1_Welded   : BOOL;   // Contacts held closed while TRUE
    xKM2_Welded   : BOOL;
    xKM3_Welded   : BOOL;
    xKM1_Failed   : BOOL;   // Contacts held open while TRUE
    xKM2_Failed   : BOOL;
    xKM3_Failed   : BOOL;
    xStalled      : BOOL;   // Jammed pump
    xOverload160  : BOOL;   // Constant load of 1.6 x rated torque
    xPhaseLoss    : BOOL;
    xUndervoltage : BOOL;   // Supply drops to GVL_Sim.rUndervoltage_pct
    xPowerDip     : BOOL;   // Rising edge: supply lost for GVL_Sim.rPowerDip_s
    xLowSuction   : BOOL;
    xHotBearing   : BOOL;
    xValveStuck   : BOOL;   // Valve stops moving
END_STRUCT
END_TYPE