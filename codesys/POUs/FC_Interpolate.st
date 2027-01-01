// ===== DECLARATION (top pane) =====
// Straight-line interpolation through six points. Clamped at both ends.
FUNCTION FC_Interpolate : LREAL
VAR_INPUT
    lrX  : LREAL;
    alrX : ARRAY[1..6] OF LREAL;   // Must rise from left to right
    alrY : ARRAY[1..6] OF LREAL;
END_VAR
VAR
    i : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
IF lrX <= alrX[1] THEN
    FC_Interpolate := alrY[1];
ELSIF lrX >= alrX[6] THEN
    FC_Interpolate := alrY[6];
ELSE
    FOR i := 2 TO 6 DO
        IF lrX <= alrX[i] THEN
            FC_Interpolate := alrY[i - 1]
                + (lrX - alrX[i - 1]) / (alrX[i] - alrX[i - 1]) * (alrY[i] - alrY[i - 1]);
            EXIT;
        END_IF
    END_FOR
END_IF