// ===== DECLARATION (top pane) =====
// Points of the two trend curves on VIS_Main: the last 60 s, one point every 0.25 s.
// Plot area on the screen: X 490 to 1210, Y 500 (top) to 665 (zero line).
PROGRAM PRG_Trend
VAR_INPUT
    lrDt        : LREAL;
END_VAR
VAR_OUTPUT
    astCurrent  : ARRAY[0..240] OF ST_Point;     // Full height = 450 A
    astSpeed    : ARRAY[0..240] OF ST_Point;     // Full height = 1600 rpm
END_VAR
VAR
    lrTime_s    : LREAL;
    rPeak_A     : REAL;                          // Highest current since the last point, so no peak is lost
    xInitDone   : BOOL;
    i           : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
IF NOT xInitDone THEN
    FOR i := 0 TO 240 DO
        astCurrent[i].iX := 490 + 3 * i;
        astCurrent[i].iY := 665;
        astSpeed[i].iX := 490 + 3 * i;
        astSpeed[i].iY := 665;
    END_FOR
    xInitDone := TRUE;
END_IF

lrTime_s := lrTime_s + lrDt;
rPeak_A := MAX(rPeak_A, GVL_Status.rLineCurrent_A);
IF lrTime_s >= 0.25 THEN
    lrTime_s := lrTime_s - 0.25;
    FOR i := 0 TO 239 DO                         // Move every point one step to the left
        astCurrent[i].iY := astCurrent[i + 1].iY;
        astSpeed[i].iY := astSpeed[i + 1].iY;
    END_FOR
    astCurrent[240].iY := 665 - REAL_TO_INT(MIN(rPeak_A, 450.0) * 165.0 / 450.0);
    astSpeed[240].iY := 665 - REAL_TO_INT(GVL_IO.AI_Speed_rpm * 165.0 / 1600.0);
    rPeak_A := 0.0;
END_IF
