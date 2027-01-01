{attribute 'qualified_only'}
// I/O image. In a real system these link to I/O modules.
// Here FB_MotorSim writes the inputs.
VAR_GLOBAL
    // Digital inputs. NC contacts: TRUE = healthy
    DI_StartPB          : BOOL;           // I01 NO
    DI_StopPB_OK        : BOOL;           // I02 NC
    DI_ResetPB          : BOOL;           // I03 NO
    DI_EStop_OK         : BOOL;           // I04 NC, status from the safety relay
    DI_KM1_Fb           : BOOL;           // I05 TRUE = closed
    DI_KM2_Fb           : BOOL;           // I06 TRUE = closed
    DI_KM3_Fb           : BOOL;           // I07 TRUE = closed
    DI_Phase_OK         : BOOL;           // I08 TRUE = healthy
    DI_Valve_Open       : BOOL;           // I13
    DI_Valve_Closed     : BOOL;           // I14

    // Analog inputs, already scaled
    AI_SupplyVolt_pct   : REAL;           // I09 % of 415 V, measured after Q1
    AI_SuctionPress_bar : REAL;           // I10 bar g
    AI_BearingTemp_C    : REAL;           // I11 degC
    AI_Speed_rpm        : REAL;           // I12 rpm
    AI_WindingCurrent_A : REAL;           // I15 A, CT in the winding leads

    // Digital outputs
    DQ_KM1_Main         : BOOL;           // Q01
    DQ_KM2_Delta        : BOOL;           // Q02
    DQ_KM3_Star         : BOOL;           // Q03
    DQ_Valve_Open       : BOOL;           // Q04 spring closes the valve
    DQ_RunLamp          : BOOL;           // Q05
    DQ_FaultLamp        : BOOL;           // Q06
    DQ_Q1_ShuntTrip     : BOOL;           // Q07 energise to trip
END_VAR