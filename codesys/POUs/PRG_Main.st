// ===== DECLARATION (top pane) =====
// The only program called by MainTask (cyclic, 10 ms).
PROGRAM PRG_Main
VAR
    fbOverload   : FB_ThermalOverload;
    fbFaults     : FB_FaultManager;
    fbStarDelta  : FB_StarDelta;
    fbKPI        : FB_KPI;
    fbLog        : FB_EventLog;
    fbPlant      : FB_MotorSim;
    fbRecorder   : FB_StartRecorder;
    tNow         : TIME;
    tLast        : TIME;
    xInitDone    : BOOL;
    lrDt         : LREAL;             // Real time since the last scan, s
    lrClock_s    : LREAL;
    eLastState   : E_State := E_State.NOT_READY;
END_VAR

// ===== IMPLEMENTATION (bottom pane) =====
// --- 1. Measure the real scan time, so the model and the timers share one clock ---
tNow := TIME();
IF NOT xInitDone THEN
    tLast := tNow;
    xInitDone := TRUE;
END_IF
lrDt := TIME_TO_LREAL(tNow - tLast) / 1000.0;
tLast := tNow;
IF lrDt > 0.050 THEN
    lrDt := 0.050;
    GVL_Status.udiSlowScans := GVL_Status.udiSlowScans + 1;
END_IF
lrClock_s := lrClock_s + lrDt;
GVL_Status.dtNow := UDINT_TO_DT(DT_TO_UDINT(GVL_Param.dtClockPreset) + LREAL_TO_UDINT(lrClock_s));

// --- 2. Read inputs. Real I/O would replace this block ---
GVL_IO.DI_StartPB := GVL_HMI.xStartPB;
GVL_IO.DI_StopPB_OK := NOT GVL_HMI.xStopPressed;
GVL_IO.DI_ResetPB := GVL_HMI.xResetPB;
GVL_IO.DI_EStop_OK := NOT GVL_HMI.xEStopPressed;
GVL_IO.DI_KM1_Fb := fbPlant.xKM1_Closed;
GVL_IO.DI_KM2_Fb := fbPlant.xKM2_Closed;
GVL_IO.DI_KM3_Fb := fbPlant.xKM3_Closed;
GVL_IO.DI_Phase_OK := fbPlant.xPhaseOK;
GVL_IO.DI_Valve_Open := fbPlant.xValveOpen;
GVL_IO.DI_Valve_Closed := fbPlant.xValveClosed;
GVL_IO.AI_SupplyVolt_pct := fbPlant.rVolt_pct;
GVL_IO.AI_SuctionPress_bar := fbPlant.rSuction_bar;
GVL_IO.AI_BearingTemp_C := fbPlant.rBearing_C;
GVL_IO.AI_Speed_rpm := fbPlant.rSpeed_rpm;
GVL_IO.AI_WindingCurrent_A := fbPlant.rWinding_A;

// Line current = winding current in star, 1.732 x winding current in delta
IF GVL_IO.DI_KM2_Fb THEN
    GVL_Status.rLineCurrent_A := GVL_IO.AI_WindingCurrent_A * 1.7320508;
ELSE
    GVL_Status.rLineCurrent_A := GVL_IO.AI_WindingCurrent_A;
END_IF

// --- 3. Thermal overload ---
fbOverload(rCurrent_A := GVL_IO.AI_WindingCurrent_A, rSet_A := GVL_Param.rOverloadSet_A,
           xRunning := GVL_IO.DI_KM1_Fb, lrDt := lrDt, lrTheta := GVL_Retain.lrTheta);
GVL_Status.rThermal_pct := fbOverload.rThermal_pct;
GVL_Status.xThermalStartOK := fbOverload.xStartOK;

// --- 4. Start permissives (ladder) ---
PRG_Permissives();

// --- 5. Faults. Before the sequence, so a trip acts in the same scan ---
fbFaults(
    eState := fbStarDelta.eState, xResetPB := GVL_IO.DI_ResetPB,
    xEStopOK := GVL_IO.DI_EStop_OK, xPhaseOK := GVL_IO.DI_Phase_OK,
    rVolt_pct := GVL_IO.AI_SupplyVolt_pct, rSuction_bar := GVL_IO.AI_SuctionPress_bar,
    rBearing_C := GVL_IO.AI_BearingTemp_C, rSpeed_rpm := GVL_IO.AI_Speed_rpm,
    rLineCurrent_A := GVL_Status.rLineCurrent_A,
    xThermalTrip := fbOverload.xTrip, xThermalStartOK := fbOverload.xStartOK,
    xReqKM1 := fbStarDelta.xReqKM1, xReqKM2 := fbStarDelta.xReqKM2, xReqKM3 := fbStarDelta.xReqKM3,
    xKM1_Fb := GVL_IO.DI_KM1_Fb, xKM2_Fb := GVL_IO.DI_KM2_Fb, xKM3_Fb := GVL_IO.DI_KM3_Fb,
    xStarTimeDone := fbStarDelta.xStarTimeDone,
    xReqValve := fbStarDelta.xReqValve, xValveOpen := GVL_IO.DI_Valve_Open,
    xDisableF05 := GVL_Sim.xDisableF05, xDisableF06 := GVL_Sim.xDisableF06,
    dtNow := GVL_Status.dtNow,
    tContactorCheck := GVL_Param.tContactorCheck, tMaxStart := GVL_Param.tMaxStart,
    rVoltTrip_pct := GVL_Param.rVoltTrip_pct, rVoltStart_pct := GVL_Param.rVoltStart_pct,
    rSuctionTrip_bar := GVL_Param.rSuctionTrip_bar, rSuctionStart_bar := GVL_Param.rSuctionStart_bar,
    rBearingWarn_C := GVL_Param.rBearingWarn_C, rBearingTrip_C := GVL_Param.rBearingTrip_C,
    rSpeedF05_rpm := GVL_Param.rSpeedF05_rpm, rSpeedF06_rpm := GVL_Param.rSpeedF06_rpm,
    stLatch := GVL_Retain.stLatch);
GVL_Status.xFaultActive := fbFaults.xFaultActive;
GVL_Status.iResetBlockedBy := fbFaults.iResetBlockedBy;
GVL_Status.xShuntTripReq := fbFaults.xShuntTrip;
GVL_Status.xW01_BearingWarm := fbFaults.xW01_BearingWarm;
GVL_Status.xW02_ValveSlow := fbFaults.xW02_ValveSlow;

// --- 6. Star-delta sequence ---
fbStarDelta(
    xStartPB := GVL_IO.DI_StartPB, xStopOK := GVL_IO.DI_StopPB_OK,
    xPermissivesOK := GVL_Status.stPerm.xAllOK, xFaultActive := fbFaults.xFaultActive,
    xKM1_Fb := GVL_IO.DI_KM1_Fb, xKM2_Fb := GVL_IO.DI_KM2_Fb, xKM3_Fb := GVL_IO.DI_KM3_Fb,
    rSpeed_rpm := GVL_IO.AI_Speed_rpm, rSpeedMin_rpm := GVL_Param.rSpeedF05_rpm,
    rSpeedWarn_rpm := GVL_Param.rSpeedW03_rpm, xDisableF05 := GVL_Sim.xDisableF05,
    tStarTime := GVL_Param.tStarTime, tDeadTime := GVL_Param.tDeadTime,
    tValveDelay := GVL_Param.tValveDelay);
GVL_Status.eState := fbStarDelta.eState;
GVL_Status.xReqKM1 := fbStarDelta.xReqKM1;
GVL_Status.xReqKM2 := fbStarDelta.xReqKM2;
GVL_Status.xReqKM3 := fbStarDelta.xReqKM3;
GVL_Status.xReqValve := fbStarDelta.xReqValve;
GVL_Status.xRunning := fbStarDelta.xRunning;
GVL_Status.xW03_SlowStart := fbStarDelta.xSlowStart;

// --- 7. Final interlocks and outputs (ladder) ---
PRG_Outputs();

// --- 8. KPIs and event buffer ---
fbKPI(lrDt := lrDt, xKM1_Fb := GVL_IO.DI_KM1_Fb, xStarted := fbStarDelta.xStarted,
      xNewTrip := fbFaults.xNewTrip, iTripCode := GVL_Retain.stLatch.iFirstOut,
      xResetDone := fbFaults.xResetDone, xClear := GVL_HMI.xClearKPI, stKPI := GVL_Retain.stKPI);
GVL_HMI.rHours := fbKPI.rHours;
GVL_HMI.rMTBF_h := fbKPI.rMTBF_h;
GVL_HMI.rMTTR_h := fbKPI.rMTTR_h;
GVL_HMI.rAvailability_pct := fbKPI.rAvailability_pct;

IF fbFaults.xNewTrip THEN
    fbLog(xAdd := TRUE, dtStamp := GVL_Status.dtNow,
          sText := CONCAT('TRIP ', FC_FaultText(iCode := GVL_Retain.stLatch.iFirstOut)));
END_IF
IF fbFaults.xResetDone THEN
    fbLog(xAdd := TRUE, dtStamp := GVL_Status.dtNow, sText := 'Fault reset');
END_IF
IF fbStarDelta.eState <> eLastState THEN
    fbLog(xAdd := TRUE, dtStamp := GVL_Status.dtNow,
          sText := CONCAT(FC_StateText(eState := eLastState),
                          CONCAT(' -> ', FC_StateText(eState := fbStarDelta.eState))));
    eLastState := fbStarDelta.eState;
END_IF
GVL_HMI.asEvents := fbLog.asNewest;

// --- 9. Simulated plant. Delete in a real system ---
fbPlant(
    lrDt := lrDt,
    xCmdKM1 := GVL_IO.DQ_KM1_Main, xCmdKM2 := GVL_IO.DQ_KM2_Delta, xCmdKM3 := GVL_IO.DQ_KM3_Star,
    xCmdValve := GVL_IO.DQ_Valve_Open, xShuntTrip := GVL_IO.DQ_Q1_ShuntTrip,
    xSafetyRelayOK := NOT GVL_HMI.xEStopPressed, xReclose := GVL_Sim.xBreakerReclose,
    stInj := GVL_Sim.stInj, rUndervolt_pct := GVL_Sim.rUndervoltage_pct, rDip_s := GVL_Sim.rPowerDip_s);
GVL_Sim.xBreakerClosed := fbPlant.xBreakerClosed;
GVL_Sim.xShortCircuit := fbPlant.xShortCircuit;

// --- 10. Test aids and screen texts ---
fbRecorder(lrDt := lrDt, xStarted := fbStarDelta.xStarted, xNewTrip := fbFaults.xNewTrip,
           eState := fbStarDelta.eState, rSpeed_rpm := GVL_IO.AI_Speed_rpm,
           rLineCurrent_A := GVL_Status.rLineCurrent_A, xKM2_Fb := GVL_IO.DI_KM2_Fb,
           xOutKM2 := GVL_IO.DQ_KM2_Delta, xOutKM3 := GVL_IO.DQ_KM3_Star, stInj := GVL_Sim.stInj,
           xStop := GVL_HMI.xStopPressed, xEStop := GVL_HMI.xEStopPressed,
           xTestKM2 := GVL_Sim.xTestReqKM2, xTestKM3 := GVL_Sim.xTestReqKM3);
PRG_OverloadTest(lrDt := lrDt);
PRG_Trend(lrDt := lrDt);
PRG_HMI();