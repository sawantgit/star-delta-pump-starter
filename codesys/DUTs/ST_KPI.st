// Retained maintenance counters.
TYPE ST_KPI :
STRUCT
    lrOperating_s   : LREAL;                   // Time with KM1 confirmed closed
    lrRepair_s      : LREAL;                   // Total time of finished repairs
    lrThisRepair_s  : LREAL;                   // Repair in progress
    udiStarts       : UDINT;                   // Accepted starts
    udiFailures     : UDINT;                   // Trips F02 to F12
    udiRepairs      : UDINT;                   // Successful resets of F02 to F12
    audiTrips       : ARRAY[1..12] OF UDINT;   // Trips by code, F01 included
    xRepairRunning  : BOOL;                    // A failure is waiting for its reset
END_STRUCT
END_TYPE