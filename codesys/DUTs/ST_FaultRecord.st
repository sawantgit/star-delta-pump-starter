// Snapshot taken when the first fault latches.
TYPE ST_FaultRecord :
STRUCT
    iCode      : INT;       // 0 = none, 1 to 12 = F01 to F12
    iContactor : INT;       // F07 and F08 only: 1 = KM1, 2 = KM2, 3 = KM3
    dtStamp    : DT;        // Simulated plant clock
    eState     : E_State;   // State when the fault occurred
    rCurrent_A : REAL;      // Line current at the trip
    rSpeed_rpm : REAL;      // Speed at the trip
END_STRUCT
END_TYPE