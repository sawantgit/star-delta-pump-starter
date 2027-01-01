"""Compare the Python port with the reference values and probe the spec.

Run:  python python/check_reference.py
"""

import math
from starter_model import *


def line(name, ref, got, unit=""):
    if isinstance(ref, (int, float)):
        diff = f"{(got - ref) / ref * 100:+.1f} %"
        ref_s = f"{ref:g}"
    else:
        diff, ref_s = "", str(ref)
    got_s = "none" if got is None else f"{got:.2f}"
    print(f"{name:<52}{ref_s:>12}{got_s:>10} {unit:<4}{diff:>9}")


print("=== A. Nameplate arithmetic ===")
line("Line current from kW, V, PF, eff", 64.4,
     P_RATED_W / (math.sqrt(3) * V_LINE * PF * EFF), "A")
line("Winding current", 37.2, I_LINE / math.sqrt(3), "A")
line("Torque at 1475 rpm", 239.5, P_RATED_W / (1475 * 2 * math.pi / 60), "Nm")

print("\n=== B. Reference values ===")
base = run_sequence()
line("DOL starting current", 418, CURRENT[0] * I_LINE, "A")
line("Star starting current", 139, base["peak_star"], "A")
line("Time to 95% speed, from start command", 6.2, base["t95"], "s")
line("Speed at changeover", 96, base["n_changeover"] * 100, "%")
line("Peak line current after changeover", "110-150", base["peak_delta"], "A")
line("Peak, star timer 4 s", 354, run_sequence(4.0)["peak_delta"], "A")
line("Peak, star timer 2 s", 395, run_sequence(2.0)["peak_delta"], "A")
line("Stalled, cold, F02 trip", 15, run_sequence(stalled=True, t_end=60)["trip"], "s")
ov = run_sequence(overload_at=20.0, t_end=600)
oc = run_sequence(overload_at=20.0, t_end=600, overload_const=1.6)
line("160% as constant 1.6 pu torque, from start command", 130, oc["trip"], "s")
line("160% as 1.6 x pump curve, from start command", 130, ov["trip"], "s")
line("Overload 7.2x cold", 8.0, overload_fixed(7.2, 0.0), "s")
line("Overload 1.5x hot", 92, overload_fixed(1.5, 1.0), "s")
line("Overload 1.2x hot", 409, overload_fixed(1.2, 1.0), "s")
line("Overload 1.05x hot, 2 h", "none", overload_fixed(1.05, 1.0), "s")

print("\n=== C. Normal start detail ===")
for k in ("t_km1", "t10", "t80", "t95", "n_changeover", "n_reclose",
          "t_delta", "theta_at_delta", "km23_overlap"):
    print(f"  {k:<16}{base[k]}")
line("Star timer counted from state entry: peak", "",
     run_sequence(star_timer_from_entry=True)["peak_delta"], "A")
steady = run_sequence(t_end=3000)
print(f"  steady run: n={steady['n_end']:.4f}  I={steady['i_end']:.1f} A"
      f"  Ipu={steady['i_pu_end']:.3f}  theta={steady['theta_end']:.3f}")
ov2 = run_sequence(overload_at=20.0, t_end=60)
print(f"  1.6 x curve settles at  n={ov2['n_end']:.3f}  Ipu={ov2['i_pu_end']:.2f}")
oc2 = run_sequence(overload_at=20.0, t_end=60, overload_const=1.6)
print(f"  constant 1.6 settles at n={oc2['n_end']:.3f}  Ipu={oc2['i_pu_end']:.2f}")

print("\n=== D. Hot restart: does theta <= 1.0 leave enough margin? ===")
for th in (0.0, 0.90, steady["theta_end"], 1.00, 1.05, 1.10, 1.15):
    h = run_sequence(theta0=th, t_end=12)
    peak = max(x[3] for x in h["trace"])
    print(f"  theta at start {th:.3f} -> peak {peak:.3f}"
          f"  trip {'no' if h['trip'] is None else '%.1f s' % h['trip']}")
print("  Repeated start / 5 s run / 25 s stop:")
th, k = 0.0, 0
while k < 40:
    k += 1
    s = run_sequence(theta0=th, t_end=13.4)
    if s["trip"]:
        print(f"    start {k}: F02 trips during start")
        break
    ol = ThermalOverload(s["theta_end"])
    for _ in range(2500):
        ol.step(0.0, False)
    th = ol.theta
    if th > 1.0:
        print(f"    after start {k}: theta {th:.3f} > 1.0, next start blocked")
        break
print(f"  Cooling from trip 1.3225 to 1.0, stopped: {930 * math.log(1.3225):.0f} s")

print("\n=== E. Abnormal starts ===")
vo = run_sequence(valve_open_at_start=True)
print(f"  valve open in star: n at 8 s = {vo['n_changeover']:.3f},"
      f" peak after changeover = {vo['peak_delta']:.0f} A")
for f in (1.6, 2.0, 2.5):
    x = run_sequence(start_factor=f)
    print(f"  load x{f} valve closed: n at 8 s = {x['n_changeover']:.3f},"
          f" peak {x['peak_delta']:.0f} A")
x = run_sequence(start_factor=1.6, valve_open_at_start=True)
print(f"  load x1.6 valve open:   n at 8 s = {x['n_changeover']:.3f},"
      f" peak {x['peak_delta']:.0f} A")
print("  Sequence time from start command to KM2 confirmed:"
      f" {base['t_delta']:.2f} s (F12 limit 12 s)")

print("\n=== F. Fixed 10 ms model step while the real scan is longer ===")
for scan_ms in (10, 12, 15.6, 20):
    m = run_sequence(model_dt=0.010 * 10 / scan_ms)
    print(f"  real scan {scan_ms:>5} ms: n at changeover {m['n_changeover']:.3f},"
          f" peak {m['peak_delta']:.0f} A")

print("\n=== G. Dead time and coast-down ===")
for d in (0.05, 0.10, 0.20, 0.50):
    m = run_sequence(dead_time=d)
    print(f"  dead time {d*1000:.0f} ms: reclose n {m['n_reclose']:.3f},"
          f" peak {m['peak_delta']:.0f} A")
for name, vopen in (("open", True), ("closed", False)):
    m, t, marks = MotorSim(steady["n_end"]), 0.0, {}
    while m.n > 0 and t < 120:
        m.step(False, False, vopen)
        t += DT
        for lim in (0.5, 0.1):
            if lim not in marks and m.n <= lim:
                marks[lim] = t
    print(f"  coast-down, valve {name}: 50% {marks[0.5]:.1f} s,"
          f" 10% {marks[0.1]:.1f} s, stop {t:.1f} s")

print("\n=== H. Undervoltage above the F04 limit (80%) ===")
for v in (1.0, 0.90, 0.85, 0.81):
    u = run_sequence(volt=v, t_end=3000)
    print(f"  {v*100:.0f}% V: n at 8 s {u['n_changeover']:.3f}, peak {u['peak_delta']:.0f} A,"
          f" run Ipu {u['i_pu_end']:.2f}, F02 trip "
          f"{'none' if u['trip'] is None else '%.0f s' % u['trip']}")

print("\n=== I. Total power dip in DELTA, contactors held in, valve open ===")
for dip in (0.2, 0.5, 0.9):
    m = MotorSim(steady["n_end"])
    for _ in range(int(round(dip / DT))):
        m.step(False, True, True, volt=0.0)
    low, peak, t = m.n, 0.0, 0.0
    while m.n < 0.97 and t < 20:
        m.step(False, True, True)
        peak = max(peak, m.i_line)
        t += DT
    print(f"  {dip:.1f} s dip: speed falls to {low:.3f}, returning current {peak:.0f} A,"
          f" recovers in {t:.1f} s")

print("\n=== J. Can F12 (12 s) ever be reached with the default settings? ===")
worst = 0.2 + 0.2 + 8.0 + 0.2 + 0.1 + 0.2
print(f"  longest sequence that F07/F08 still allow: {worst:.1f} s")
print(f"  star timer 13 s: KM2 confirmed at {run_sequence(13.0)['t_delta']:.2f} s")