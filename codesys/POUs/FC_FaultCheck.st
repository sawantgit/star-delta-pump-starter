// ===== DECLARATION (top pane) =====
// First check for the operator or electrician.
FUNCTION FC_FaultCheck : STRING(100)
VAR_INPUT
    iCode : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
CASE iCode OF
    1:  FC_FaultCheck := 'Find out why it was pressed. Release it only when the area is safe';
    2:  FC_FaultCheck := 'Wait for thermal below 75.6 %. Compare current with 64.4 A';
    3:  FC_FaultCheck := 'Check the phase relay LED, then all three line voltages';
    4:  FC_FaultCheck := 'Check Q1 and the busbar voltage';
    5:  FC_FaultCheck := 'Check that the discharge valve is fully closed';
    6:  FC_FaultCheck := 'Isolate and lock out, then turn the shaft by hand';
    7:  FC_FaultCheck := 'Check the control fuse, then coil voltage at A1-A2';
    8:  FC_FaultCheck := 'Isolate Q1, lock out, prove dead, then inspect contacts';
    9:  FC_FaultCheck := 'Do not reclose Q1. Isolate, prove dead, inspect KM2 and KM3';
    10: FC_FaultCheck := 'Check the strainer differential and the suction valve';
    11: FC_FaultCheck := 'Check temperature by hand-held meter, then grease and alignment';
    12: FC_FaultCheck := 'Check the star timer setting (8 s)';
ELSE
    FC_FaultCheck := '';
END_CASE