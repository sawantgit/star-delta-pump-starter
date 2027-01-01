// Retained, so a PLC power cycle cannot clear a trip.
TYPE ST_FaultLatch :
STRUCT
    axLatched : ARRAY[1..12] OF BOOL;   // Every fault seen since the last reset
    iFirstOut : INT;                    // First fault only. 0 = no fault
    stRecord  : ST_FaultRecord;         // Details of the most recent first-out fault
END_STRUCT
END_TYPE