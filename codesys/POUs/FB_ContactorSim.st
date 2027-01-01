// ===== DECLARATION (top pane) =====
// SIMULATION ONLY. Main contacts and feedback follow the coil after 30 ms.
FUNCTION_BLOCK FB_ContactorSim
VAR_INPUT
    xCmd          : BOOL;    // Coil command
    xCoilSupplyOK : BOOL;    // FALSE = no coil power, the contactor drops out
    xWelded       : BOOL;    // Contacts held closed
    xFailed       : BOOL;    // Contacts held open
    lrDt          : LREAL;   // Scan time, s
END_VAR
VAR_OUTPUT
    xClosed       : BOOL;
END_VAR
VAR
    xTarget       : BOOL;
    lrElapsed_s   : LREAL;
END_VAR
VAR CONSTANT
    c_lrTravel_s  : LREAL := 0.0295;   // 30 ms less half a millisecond of rounding
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
xTarget := xCmd AND xCoilSupplyOK AND NOT xFailed;

IF xWelded THEN
    xClosed := TRUE;
    lrElapsed_s := 0.0;
ELSIF xTarget <> xClosed THEN
    lrElapsed_s := lrElapsed_s + lrDt;
    IF lrElapsed_s >= c_lrTravel_s THEN
        xClosed := xTarget;
        lrElapsed_s := 0.0;
    END_IF
ELSE
    lrElapsed_s := 0.0;
END_IF