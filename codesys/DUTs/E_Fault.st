{attribute 'qualified_only'}
{attribute 'strict'}
// Fault codes. The value is also the index into the fault arrays.
TYPE E_Fault :
(
    NONE               := 0,
    F01_ESTOP          := 1,
    F02_OVERLOAD       := 2,
    F03_PHASE          := 3,
    F04_UNDERVOLTAGE   := 4,
    F05_LOW_SPEED      := 5,
    F06_STALLED        := 6,
    F07_FAIL_TO_CLOSE  := 7,
    F08_FAIL_TO_OPEN   := 8,
    F09_STAR_AND_DELTA := 9,
    F10_LOW_SUCTION    := 10,
    F11_HOT_BEARING    := 11,
    F12_LONG_START     := 12
) INT;
END_TYPE