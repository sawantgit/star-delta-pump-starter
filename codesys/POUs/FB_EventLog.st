// ===== DECLARATION (top pane) =====
// 100-entry ring buffer in memory. The oldest entry is overwritten.
FUNCTION_BLOCK FB_EventLog
VAR_INPUT
    xAdd      : BOOL;             // TRUE adds one entry per call
    dtStamp   : DT;
    sText     : STRING(56);
END_VAR
VAR_OUTPUT
    astEvents : ARRAY[0..99] OF ST_Event;
    iNext     : INT;              // Next entry to write
    udiTotal  : UDINT;            // Events since start-up
    asNewest  : ARRAY[1..10] OF STRING(80);
END_VAR
VAR
    i         : INT;
    iRead     : INT;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
IF xAdd THEN
    astEvents[iNext].dtStamp := dtStamp;
    astEvents[iNext].sText := sText;
    iNext := (iNext + 1) MOD 100;
    udiTotal := udiTotal + 1;

    FOR i := 1 TO 10 DO
        IF INT_TO_UDINT(i) <= udiTotal THEN
            iRead := (iNext - i + 100) MOD 100;
            asNewest[i] := CONCAT(CONCAT(DT_TO_STRING(astEvents[iRead].dtStamp), '  '),
                                  astEvents[iRead].sText);
        END_IF
    END_FOR
END_IF