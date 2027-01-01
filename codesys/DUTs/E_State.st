{attribute 'qualified_only'}
{attribute 'strict'}
// Starter states. Gaps in the numbers leave room for extra states.
// TRANSITION alone is an IEC 61131-3 keyword, hence IN_TRANSITION.
TYPE E_State :
(
    NOT_READY     := 0,
    READY         := 10,
    STAR          := 20,
    IN_TRANSITION := 30,
    DELTA         := 40,
    STOPPING      := 50,
    FAULT         := 90
) INT;
END_TYPE