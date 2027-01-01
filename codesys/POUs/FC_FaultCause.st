// ===== DECLARATION (top pane) =====
// Most likely cause, for the operator screen.
FUNCTION FC_FaultCause : STRING(100)
VAR_INPUT
    iCode : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
CASE iCode OF
    1:  FC_FaultCause := 'E-stop button pressed or its circuit is open';
    2:  FC_FaultCause := 'Pump overloaded, or too many starts in a short time';
    3:  FC_FaultCause := 'Blown fuse, loose terminal or phases swapped after maintenance';
    4:  FC_FaultCause := 'Supply dip, or breaker Q1 open';
    5:  FC_FaultCause := 'Load too high in star, low voltage or valve leaking';
    6:  FC_FaultCause := 'Pump jammed, seized bearing or no torque';
    7:  FC_FaultCause := 'Coil, coil supply or auxiliary contact failed';
    8:  FC_FaultCause := 'Contacts welded or mechanism stuck. MOTOR MAY BE LIVE';
    9:  FC_FaultCause := 'Interlock failed or a contactor is welded. SHORT CIRCUIT RISK';
    10: FC_FaultCause := 'Suction strainer blocked, sump level low or valve shut';
    11: FC_FaultCause := 'Lack of grease, misalignment or bearing wear';
    12: FC_FaultCause := 'Star timer set too long or sequence stuck';
ELSE
    FC_FaultCause := '';
END_CASE