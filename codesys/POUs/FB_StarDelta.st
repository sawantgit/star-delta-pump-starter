// ===== DECLARATION (top pane) =====
// Star-delta state machine. Produces requests only. PRG_Outputs has the last word.
FUNCTION_BLOCK FB_StarDelta
VAR_INPUT
    xStartPB       : BOOL;    // Rising edge starts
    xStopOK        : BOOL;    // FALSE = stop pressed or wire broken
    xPermissivesOK : BOOL;
    xFaultActive   : BOOL;
    xKM1_Fb        : BOOL;
    xKM2_Fb        : BOOL;
    xKM3_Fb        : BOOL;
    rSpeed_rpm     : REAL;
    rSpeedMin_rpm  : REAL;    // F05 limit
    rSpeedWarn_rpm : REAL;    // W03 limit
    xDisableF05    : BOOL;    // Simulation tests only
    tStarTime      : TIME;
    tDeadTime      : TIME;
    tValveDelay    : TIME;
END_VAR
VAR_OUTPUT
    eState         : E_State := E_State.NOT_READY;
    xReqKM1        : BOOL;
    xReqKM2        : BOOL;
    xReqKM3        : BOOL;
    xReqValve      : BOOL;
    xRunning       : BOOL;
    xStarted       : BOOL;    // TRUE for one scan when a start is accepted
    xStarTimeDone  : BOOL;
    xSlowStart     : BOOL;    // W03, held until the next start
END_VAR
VAR
    fbStartEdge    : R_TRIG;
    tonStar        : TON;
    tonDead        : TON;
    tonValve       : TON;
    xRunState      : BOOL;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
// --- 1. Timers follow the state. Leaving a state resets its timer ---
tonStar(IN := (eState = E_State.STAR) AND xKM1_Fb, PT := tStarTime);
tonDead(IN := (eState = E_State.IN_TRANSITION) AND NOT xKM3_Fb, PT := tDeadTime);
tonValve(IN := (eState = E_State.DELTA) AND xKM2_Fb, PT := tValveDelay);
xStarTimeDone := tonStar.Q;

fbStartEdge(CLK := xStartPB);
xStarted := FALSE;
xRunState := (eState = E_State.STAR) OR (eState = E_State.IN_TRANSITION) OR (eState = E_State.DELTA);

// --- 2. Priority: fault, then stop, then the sequence, then start ---
IF xFaultActive THEN
    eState := E_State.FAULT;
ELSIF xRunState AND NOT xStopOK THEN
    eState := E_State.STOPPING;
ELSE
    CASE eState OF
        E_State.NOT_READY:
            IF xPermissivesOK THEN
                eState := E_State.READY;
            END_IF

        E_State.READY:
            IF NOT xPermissivesOK THEN
                eState := E_State.NOT_READY;
            ELSIF fbStartEdge.Q AND xStopOK THEN
                eState := E_State.STAR;
                xStarted := TRUE;
                xSlowStart := FALSE;
            END_IF

        E_State.STAR:
            // Too slow: stay here. FB_FaultManager raises F05 in the next scan
            IF tonStar.Q AND ((rSpeed_rpm >= rSpeedMin_rpm) OR xDisableF05) THEN
                xSlowStart := rSpeed_rpm < rSpeedWarn_rpm;
                eState := E_State.IN_TRANSITION;
            END_IF

        E_State.IN_TRANSITION:
            IF tonDead.Q THEN
                eState := E_State.DELTA;
            END_IF

        E_State.DELTA:
            ;   // Runs until a stop or a fault

        E_State.STOPPING:
            IF NOT xKM1_Fb AND NOT xKM2_Fb AND NOT xKM3_Fb THEN
                eState := E_State.NOT_READY;
            END_IF

        E_State.FAULT:
            // Reached only after a successful reset. Never straight to READY
            eState := E_State.NOT_READY;
    END_CASE
END_IF

// --- 3. Requests depend only on the state and feedback ---
xReqKM3 := (eState = E_State.STAR);
xReqKM1 := ((eState = E_State.STAR) AND (xKM3_Fb OR xReqKM1))
           OR (eState = E_State.IN_TRANSITION)
           OR (eState = E_State.DELTA);
xReqKM2 := (eState = E_State.DELTA);
xReqValve := (eState = E_State.DELTA) AND tonValve.Q;
xRunning := xReqValve;