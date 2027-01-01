// ===== DECLARATION (top pane) =====
FUNCTION FC_FaultText : STRING(50)
VAR_INPUT
    iCode : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
CASE iCode OF
    0:  FC_FaultText := 'No fault';
    1:  FC_FaultText := 'F01 E-stop pressed';
    2:  FC_FaultText := 'F02 Thermal overload';
    3:  FC_FaultText := 'F03 Phase loss or reversal';
    4:  FC_FaultText := 'F04 Supply voltage low';
    5:  FC_FaultText := 'F05 Too slow at end of star time';
    6:  FC_FaultText := 'F06 Motor stalled';
    7:  FC_FaultText := 'F07 Contactor not closed';
    8:  FC_FaultText := 'F08 Contactor not open (welded?)';
    9:  FC_FaultText := 'F09 Star and delta closed together';
    10: FC_FaultText := 'F10 Low suction pressure';
    11: FC_FaultText := 'F11 Bearing too hot';
    12: FC_FaultText := 'F12 Start took too long';
ELSE
    FC_FaultText := 'Unknown fault code';
END_CASE