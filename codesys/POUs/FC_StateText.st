// ===== DECLARATION (top pane) =====
FUNCTION FC_StateText : STRING(20)
VAR_INPUT
    eState : E_State;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
CASE eState OF
    E_State.NOT_READY:     FC_StateText := 'NOT READY';
    E_State.READY:         FC_StateText := 'READY';
    E_State.STAR:          FC_StateText := 'STAR';
    E_State.IN_TRANSITION: FC_StateText := 'TRANSITION';
    E_State.DELTA:         FC_StateText := 'DELTA';
    E_State.STOPPING:      FC_StateText := 'STOPPING';
    E_State.FAULT:         FC_StateText := 'FAULT';
ELSE
    FC_StateText := '?';
END_CASE