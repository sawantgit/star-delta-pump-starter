"""Python port of the star-delta motor and thermal overload models.

This checks the arithmetic of the model outside CODESYS. It is NOT the PLC
program, and a result here is not a CODESYS test result.

Classes mirror the planned function blocks:
    Contactor        -> contactor part of FB_MotorSim
    MotorSim         -> motor part of FB_MotorSim
    ThermalOverload  -> FB_ThermalOverload
    run_sequence()   -> reduced FB_StarDelta, enough to time the sequence
"""

import math

# ---- Motor data -----------------------------------------------------------
P_RATED_W = 37000.0
V_LINE = 415.0
PF = 0.86
EFF = 0.93
I_LINE = 64.4          # A, rated line current
I_PHASE = 37.2         # A, rated winding current
T_RATED = 239.5        # Nm
J_TOTAL = 5.0          # kg.m2
N_SYNC = 1500.0        # rpm
W_SYNC = N_SYNC * 2.0 * math.pi / 60.0

# ---- Curves, per unit, delta connection ------------------------------------
SPEED = [0.0, 0.50, 0.75, 0.90, 0.983, 1.00]
TORQUE = [2.2, 2.0, 2.3, 2.6, 1.0, 0.0]
CURRENT = [6.5, 6.0, 5.2, 3.6, 1.0, 0.35]

DT = 0.010             # s, PLC task cycle
CONTACTOR_DELAY = 0.030


def interp(x, xs, ys):
    """Linear interpolation, clamped at both ends."""
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            f = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + f * (ys[i] - ys[i - 1])
    return ys[-1]


def load_torque(n, valve_open, factor=1.0):
    k = 0.90 if valve_open else 0.35
    return factor * (0.10 + k * n * n)


class Contactor:
    """Main contacts and auxiliary feedback follow the command after 30 ms."""

    def __init__(self):
        self.closed = False
        self._t = 0.0

    def step(self, cmd, dt=DT):
        if cmd != self.closed:
            self._t += dt
            if self._t >= CONTACTOR_DELAY - 1e-9:
                self.closed = cmd
                self._t = 0.0
        else:
            self._t = 0.0
        return self.closed


class MotorSim:
    def __init__(self, speed=0.0):
        self.n = speed          # per unit of 1500 rpm
        self.i_line = 0.0       # A
        self.i_wind_pu = 0.0    # per unit of 37.2 A
        self.t_motor = 0.0      # per unit

    def step(self, star, delta, valve_open, load_factor=1.0,
             stalled=False, dt=DT, volt=1.0, load_const=None):
        """volt is per unit: torque scales with volt^2, current with volt.
        load_const replaces the pump curve with a constant load torque."""
        if star and not delta:
            self.t_motor = interp(self.n, SPEED, TORQUE) / 3.0
            c = interp(self.n, SPEED, CURRENT)
            self.i_line = c / 3.0 * I_LINE
            self.i_wind_pu = c / math.sqrt(3.0)
        elif delta and not star:
            self.t_motor = interp(self.n, SPEED, TORQUE)
            c = interp(self.n, SPEED, CURRENT)
            self.i_line = c * I_LINE
            self.i_wind_pu = c
        else:
            self.t_motor = 0.0
            self.i_line = 0.0
            self.i_wind_pu = 0.0
        self.t_motor *= volt * volt
        self.i_line *= volt
        self.i_wind_pu *= volt
        if load_const is None:
            t_load = load_torque(self.n, valve_open, load_factor)
        else:
            t_load = load_const
        self.n += (self.t_motor - t_load) * T_RATED / (J_TOTAL * W_SYNC) * dt
        if stalled or self.n < 0.0:
            self.n = 0.0


class ThermalOverload:
    TAU_RUN = 310.0
    TAU_STOP = 930.0
    TRIP = 1.3225
    RESTART = 1.0

    def __init__(self, theta=0.0):
        self.theta = theta

    def step(self, i_pu, running, dt=DT):
        tau = self.TAU_RUN if running else self.TAU_STOP
        self.theta += (i_pu * i_pu - self.theta) / tau * dt
        return self.theta >= self.TRIP


def run_sequence(star_time=8.0, t_end=30.0, theta0=0.0, n0=0.0,
                 stalled=False, overload_at=None, overload_factor=1.6,
                 dead_time=0.100, valve_delay=2.0, valve_open_at_start=False,
                 valve_travel=0.0, start_factor=1.0, model_dt=DT,
                 star_timer_from_entry=False, volt=1.0, overload_const=None):
    """One start with F05 and F06 disabled. Returns a dict of measurements.

    model_dt lets the motor integrate with a step different from the real
    scan time, to show the effect of task jitter on a fixed-step model.
    """
    km1, km2, km3 = Contactor(), Contactor(), Contactor()
    motor = MotorSim(n0)
    ol = ThermalOverload(theta0)
    state = "STAR"
    t = t_state = t_star = t_dead = t_delta = 0.0
    c1 = c2 = c3 = False
    valve_pos = 1.0 if valve_open_at_start else 0.0
    valve_cmd = valve_open_at_start
    r = {"t95": None, "t80": None, "t10": None, "n_changeover": None,
         "n_reclose": None, "peak_star": 0.0, "peak_delta": 0.0,
         "trip": None, "t_delta": None, "theta_at_delta": None,
         "km23_overlap": False, "t_km1": None, "trace": []}

    for _ in range(int(round(t_end / DT))):
        # --- sequence, one PLC scan ---
        if state == "STAR":
            c3 = True
            if km3.closed:
                c1 = True
            if km1.closed or star_timer_from_entry:
                t_star += DT
            if t_star >= star_time - 1e-9:
                r["n_changeover"] = motor.n
                state, c3 = "TRANSITION", False
        elif state == "TRANSITION":
            if not km3.closed:
                t_dead += DT
                if t_dead >= dead_time - 1e-9:
                    state, c2 = "DELTA", True
        elif state == "DELTA":
            if km2.closed:
                if r["t_delta"] is None:
                    r["t_delta"] = t
                    r["n_reclose"] = motor.n
                    r["theta_at_delta"] = ol.theta
                t_delta += DT
                if t_delta >= valve_delay:
                    valve_cmd = True
        # --- plant ---
        k1, k2, k3 = km1.step(c1), km2.step(c2), km3.step(c3)
        r["km23_overlap"] |= k2 and k3
        if k1 and r["t_km1"] is None:
            r["t_km1"] = t
        if valve_travel > 0:
            d = DT / valve_travel
            valve_pos = min(1.0, valve_pos + d) if valve_cmd else max(0.0, valve_pos - d)
        else:
            valve_pos = 1.0 if valve_cmd else 0.0
        f, const = start_factor, None
        if overload_at is not None and t >= overload_at:
            f, const = overload_factor, overload_const
        motor.step(k1 and k3, k1 and k2, valve_pos >= 1.0, f, stalled,
                   model_dt, volt, const)
        tripped = ol.step(motor.i_wind_pu, k1, model_dt)
        t += DT

        if state == "DELTA" and k2:
            r["peak_delta"] = max(r["peak_delta"], motor.i_line)
        else:
            r["peak_star"] = max(r["peak_star"], motor.i_line)
        for key, lim in (("t10", 0.10), ("t80", 0.80), ("t95", 0.95)):
            if r[key] is None and motor.n >= lim:
                r[key] = t
        if int(round(t / DT)) % 10 == 0:
            r["trace"].append((t, motor.n, motor.i_line, ol.theta, state))
        if tripped:
            r["trip"] = t
            break
    r.update(n_end=motor.n, i_end=motor.i_line, i_pu_end=motor.i_wind_pu,
             theta_end=ol.theta, t_end=t, state=state)
    return r


def overload_fixed(i_pu, theta0, t_max=7200.0):
    """Trip time of the overload block alone at a constant current."""
    ol = ThermalOverload(theta0)
    t = 0.0
    while t < t_max:
        t += DT
        if ol.step(i_pu, True):
            return t
    return None
