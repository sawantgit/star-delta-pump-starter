{attribute 'qualified_only'}
// Survives a warm reset and a power cycle.
VAR_GLOBAL RETAIN
    lrTheta : LREAL;                      // Motor heat. Losing it would allow a hot restart
    stLatch : ST_FaultLatch;              // A power cycle must not clear a trip
    stKPI   : ST_KPI;
END_VAR