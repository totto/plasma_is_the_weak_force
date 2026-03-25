"""
Paper 17 — F-Gate Stress Test: Realistic Plasma Response
=========================================================
Tests the F-gate protocol against a physically motivated plasma
model that includes:
  - Thermal inertia (energy confinement time delay)
  - Pedestal dynamics (pressure gradient buildup and MHD limit)
  - ELM trigger condition (peeling-ballooning boundary)
  - Particle fueling and exhaust
  - Power balance with alpha heating feedback

QUESTION: Does the F-gate breathing protocol survive contact
with realistic plasma dynamics, or does it only work in the
idealized Floquet model?

Author: Merkabit Analysis Pipeline
Date: 2026-03-24
"""

import numpy as np
from pathlib import Path

np.random.seed(42)

OUTFILE = Path("C:/Users/selin/merkabit_results/paper17_fgate_stress_test_output.txt")
lines = []

def pr(s=""):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode('ascii', 'replace').decode('ascii'))
    lines.append(str(s))

def section(t):
    pr(); pr("=" * 76); pr(t); pr("=" * 76)

def sub(t):
    pr(); pr("-" * 64); pr(t); pr("-" * 64)

# ============================================================
# ARCHITECTURAL CONSTANTS
# ============================================================
F = 1/3
ALPHA_KWW = 4/3
H = 12
OMEGA = 2 * np.pi / H

# ============================================================
# ITER-LIKE PLASMA MODEL
# ============================================================
# All parameters in normalized units where tau_E = 1
class PlasmaModel:
    """
    0D plasma energy balance with pedestal dynamics.

    dW/dt = P_heat + P_alpha - W/tau_E - P_rad - P_ELM
    dW_ped/dt = chi_ped * (W - W_ped) - P_ELM_ped

    where:
      W = total stored energy (normalized to W_0)
      W_ped = pedestal stored energy
      P_heat = external heating (modulated by F-gate)
      P_alpha = alpha heating = c_alpha * W^2 (quadratic in T*n ~ W)
      tau_E = energy confinement time (= 1 in normalized units)
      P_rad = radiation losses = c_rad * sqrt(W)
      P_ELM = ELM crash power (impulse when W_ped > W_ped_crit)
      chi_ped = pedestal transport coefficient
    """

    def __init__(self, tau_E=1.0, P_heat_base=1.0, Q_target=10,
                 f_ped=1/3, alpha_crit=0.6, elm_fraction=1/12,
                 noise_level=0.02):
        self.tau_E = tau_E
        self.P_heat_base = P_heat_base
        self.Q_target = Q_target
        self.f_ped = f_ped          # pedestal fraction of stored energy (1/3)
        self.alpha_crit = alpha_crit # critical pressure gradient for ELM
        self.elm_fraction = elm_fraction  # ELM crash size (1/12 of pedestal)
        self.noise = noise_level

        # Alpha heating: P_alpha = c_alpha * W^2
        # At Q=10: P_alpha = P_heat * Q/5 (each fusion gives 5x alpha energy)
        # So c_alpha * W_eq^2 = P_heat * Q/5
        # At equilibrium: P_heat + P_alpha = W_eq/tau_E + P_rad
        # Approximate: W_eq ~ P_heat * tau_E * (1 + Q/5)
        self.W_eq = P_heat_base * tau_E * (1 + Q_target/5)
        self.c_alpha = P_heat_base * Q_target / (5 * self.W_eq**2)
        self.c_rad = 0.1 * P_heat_base / np.sqrt(self.W_eq)  # 10% radiation

        # Pedestal critical gradient
        self.W_ped_crit = alpha_crit * self.W_eq * f_ped

        # Pedestal transport (fills on ~tau_E/4 timescale)
        self.chi_ped = 4.0 / tau_E

    def step(self, W, W_ped, P_heat, dt, rng=None):
        """One time step of plasma evolution."""
        # Alpha heating (quadratic feedback)
        P_alpha = self.c_alpha * W**2

        # Radiation
        P_rad = self.c_rad * np.sqrt(max(W, 0.01))

        # Transport loss
        P_loss = W / self.tau_E

        # ELM check: does pedestal exceed critical gradient?
        elm_triggered = W_ped > self.W_ped_crit
        P_elm = 0.0
        if elm_triggered:
            # ELM crash: remove elm_fraction of pedestal energy
            P_elm = self.elm_fraction * W_ped / dt

        # Energy balance
        dW = (P_heat + P_alpha - P_loss - P_rad - P_elm) * dt

        # Pedestal dynamics: fills from core, loses to ELM
        dW_ped = (self.chi_ped * (self.f_ped * W - W_ped) - P_elm) * dt

        # Add noise (turbulent fluctuations)
        if rng is not None:
            dW += rng.normal(0, self.noise * W) * np.sqrt(dt)
            dW_ped += rng.normal(0, self.noise * W_ped) * np.sqrt(dt)

        W_new = max(W + dW, 0.01)
        W_ped_new = max(W_ped + dW_ped, 0.001)
        W_ped_new = min(W_ped_new, W_new * self.f_ped * 1.5)  # cap pedestal

        return W_new, W_ped_new, elm_triggered, P_alpha


def run_simulation(plasma, P_heat_func, t_total, dt=0.001, seed=42):
    """Run plasma simulation with given heating function."""
    rng = np.random.RandomState(seed)
    n_steps = int(t_total / dt)
    t = np.zeros(n_steps)
    W = np.zeros(n_steps)
    W_ped = np.zeros(n_steps)
    P_heat = np.zeros(n_steps)
    P_alpha_arr = np.zeros(n_steps)
    elm_times = []

    # Initial conditions: start at equilibrium
    W[0] = plasma.W_eq
    W_ped[0] = plasma.f_ped * plasma.W_eq * 0.5  # start below critical

    for i in range(1, n_steps):
        t[i] = i * dt
        P_heat[i] = P_heat_func(t[i])
        W[i], W_ped[i], elm, P_a = plasma.step(
            W[i-1], W_ped[i-1], P_heat[i], dt, rng)
        P_alpha_arr[i] = P_a
        if elm:
            elm_times.append(t[i])

    return {
        't': t, 'W': W, 'W_ped': W_ped, 'P_heat': P_heat,
        'P_alpha': P_alpha_arr, 'elm_times': np.array(elm_times),
        'n_elms': len(elm_times),
    }


# ============================================================
section("STRESS TEST: REALISTIC PLASMA MODEL")
pr("  0D energy balance with:")
pr("    - Thermal inertia (energy confinement delay)")
pr("    - Pedestal buildup and peeling-ballooning ELM trigger")
pr("    - Alpha heating feedback (quadratic: P_alpha ~ W^2)")
pr("    - Radiation losses (P_rad ~ sqrt(W))")
pr("    - Turbulent noise (2% fluctuations)")
pr("    - ELM crash: removes 1/12 of pedestal when W_ped > W_crit")
# ============================================================

# Create plasma model (ITER-like, normalized to tau_E = 1)
plasma = PlasmaModel(
    tau_E=1.0,
    P_heat_base=1.0,
    Q_target=10,
    f_ped=F,              # 1/3 pedestal fraction (architectural)
    alpha_crit=0.6,       # ELM at 60% of max pedestal
    elm_fraction=1/H,     # ELM removes 1/12 of pedestal (architectural)
    noise_level=0.02,
)

pr(f"\n  Plasma parameters (normalized to tau_E = 1):")
pr(f"    W_eq = {plasma.W_eq:.3f}")
pr(f"    P_heat_base = {plasma.P_heat_base:.3f}")
pr(f"    c_alpha = {plasma.c_alpha:.6f}")
pr(f"    c_rad = {plasma.c_rad:.6f}")
pr(f"    W_ped_crit = {plasma.W_ped_crit:.3f}")
pr(f"    chi_ped = {plasma.chi_ped:.3f}")

# Simulation duration: 20 confinement times
t_total = 20.0
dt = 0.001  # 1/1000 of tau_E

# T_ELM in normalized units = tau_E / 4 = 0.25 (from our prediction)
T_ELM_norm = 0.25
omega_norm = 2 * np.pi / T_ELM_norm

# ============================================================
sub("SCENARIO 1: No modulation (constant heating) — BASELINE")
# ============================================================

def P_constant(t):
    return plasma.P_heat_base

res_const = run_simulation(plasma, P_constant, t_total)
n_elms_const = res_const['n_elms']
W_mean_const = np.mean(res_const['W'][len(res_const['W'])//2:])
W_std_const = np.std(res_const['W'][len(res_const['W'])//2:])

pr(f"  Duration: {t_total} tau_E")
pr(f"  ELMs triggered: {n_elms_const}")
if n_elms_const > 1:
    elm_intervals = np.diff(res_const['elm_times'])
    pr(f"  Mean ELM interval: {np.mean(elm_intervals):.4f} tau_E "
       f"(predicted T_ELM = {T_ELM_norm:.4f})")
    pr(f"  ELM interval std: {np.std(elm_intervals):.4f} tau_E")
pr(f"  Mean W (steady): {W_mean_const:.4f}")
pr(f"  W fluctuation: {W_std_const:.4f} ({W_std_const/W_mean_const*100:.1f}%)")

# ============================================================
sub("SCENARIO 2: F-gate modulation at Coxeter frequency")
# ============================================================

def P_fgate(t):
    """F-gate: cosine modulation at omega = 2*pi/T_ELM, amplitude = P/3."""
    return plasma.P_heat_base * (1 + F * np.cos(omega_norm * t))

res_fgate = run_simulation(plasma, P_fgate, t_total)
n_elms_fgate = res_fgate['n_elms']
W_mean_fgate = np.mean(res_fgate['W'][len(res_fgate['W'])//2:])
W_std_fgate = np.std(res_fgate['W'][len(res_fgate['W'])//2:])

pr(f"  F-gate: f = 1/T_ELM, dP/P = 1/3, cosine waveform")
pr(f"  ELMs triggered: {n_elms_fgate}")
if n_elms_fgate > 1:
    elm_intervals = np.diff(res_fgate['elm_times'])
    pr(f"  Mean ELM interval: {np.mean(elm_intervals):.4f} tau_E")
    pr(f"  ELM interval std: {np.std(elm_intervals):.4f} tau_E")
pr(f"  Mean W (steady): {W_mean_fgate:.4f}")
pr(f"  W fluctuation: {W_std_fgate:.4f} ({W_std_fgate/W_mean_fgate*100:.1f}%)")

elm_reduction = (n_elms_const - n_elms_fgate) / max(n_elms_const, 1) * 100
pr(f"  ELM reduction: {elm_reduction:.1f}%")

# ============================================================
sub("SCENARIO 3: Wrong frequency (2x Coxeter)")
# ============================================================

def P_wrong_freq(t):
    return plasma.P_heat_base * (1 + F * np.cos(2 * omega_norm * t))

res_wrong = run_simulation(plasma, P_wrong_freq, t_total)
n_elms_wrong = res_wrong['n_elms']
W_mean_wrong = np.mean(res_wrong['W'][len(res_wrong['W'])//2:])

pr(f"  Frequency: 2x Coxeter (wrong)")
pr(f"  ELMs triggered: {n_elms_wrong}")
pr(f"  Mean W: {W_mean_wrong:.4f}")

# ============================================================
sub("SCENARIO 4: Right frequency, wrong amplitude (dP/P = 1/6)")
# ============================================================

def P_weak(t):
    return plasma.P_heat_base * (1 + (1/6) * np.cos(omega_norm * t))

res_weak = run_simulation(plasma, P_weak, t_total)
n_elms_weak = res_weak['n_elms']
W_mean_weak = np.mean(res_weak['W'][len(res_weak['W'])//2:])

pr(f"  Frequency: Coxeter, amplitude: dP/P = 1/6 (half of 1/3)")
pr(f"  ELMs triggered: {n_elms_weak}")
pr(f"  Mean W: {W_mean_weak:.4f}")

# ============================================================
sub("SCENARIO 5: Right frequency, too strong (dP/P = 2/3)")
# ============================================================

def P_strong(t):
    return plasma.P_heat_base * (1 + (2/3) * np.cos(omega_norm * t))

res_strong = run_simulation(plasma, P_strong, t_total)
n_elms_strong = res_strong['n_elms']
W_mean_strong = np.mean(res_strong['W'][len(res_strong['W'])//2:])

pr(f"  Frequency: Coxeter, amplitude: dP/P = 2/3 (double)")
pr(f"  ELMs triggered: {n_elms_strong}")
pr(f"  Mean W: {W_mean_strong:.4f}")

# ============================================================
sub("SCENARIO 6: F-gate with higher noise (5% fluctuations)")
# ============================================================

plasma_noisy = PlasmaModel(
    tau_E=1.0, P_heat_base=1.0, Q_target=10,
    f_ped=F, alpha_crit=0.6, elm_fraction=1/H, noise_level=0.05)

res_noisy = run_simulation(plasma_noisy, P_fgate, t_total)
n_elms_noisy = res_noisy['n_elms']

# Also baseline with noise
res_noisy_base = run_simulation(plasma_noisy, P_constant, t_total)
n_elms_noisy_base = res_noisy_base['n_elms']

pr(f"  Noise level: 5% (vs 2% baseline)")
pr(f"  Constant heating ELMs: {n_elms_noisy_base}")
pr(f"  F-gate ELMs:           {n_elms_noisy}")
if n_elms_noisy_base > 0:
    pr(f"  ELM reduction:         {(n_elms_noisy_base - n_elms_noisy)/n_elms_noisy_base*100:.1f}%")

# ============================================================
sub("SCENARIO 7: Scan ELM trigger threshold")
# ============================================================

pr("  Varying alpha_crit (ELM trigger sensitivity):")
pr(f"  {'alpha_crit':>12} | {'ELMs(const)':>12} | {'ELMs(Fgate)':>12} | {'Reduction':>10} | {'W_mean(Fg)':>12}")
pr(f"  {'-'*12}-+-{'-'*12}-+-{'-'*12}-+-{'-'*10}-+-{'-'*12}")

for alpha_c in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
    p_test = PlasmaModel(tau_E=1.0, P_heat_base=1.0, Q_target=10,
                          f_ped=F, alpha_crit=alpha_c, elm_fraction=1/H,
                          noise_level=0.02)

    def P_fg_local(t, p=p_test):
        return p.P_heat_base * (1 + F * np.cos(omega_norm * t))

    r_c = run_simulation(p_test, P_constant, t_total, seed=42)
    r_f = run_simulation(p_test, P_fg_local, t_total, seed=42)
    red = (r_c['n_elms'] - r_f['n_elms']) / max(r_c['n_elms'], 1) * 100
    wm = np.mean(r_f['W'][len(r_f['W'])//2:])
    pr(f"  {alpha_c:>12.1f} | {r_c['n_elms']:>12d} | {r_f['n_elms']:>12d} | "
       f"{red:>9.1f}% | {wm:>12.4f}")


# ============================================================
section("COMPARISON TABLE")
# ============================================================

pr()
pr(f"  {'Scenario':<40} | {'ELMs':>6} | {'W_mean':>8} | {'W_std%':>8} | {'Status':<15}")
pr(f"  {'-'*40}-+-{'-'*6}-+-{'-'*8}-+-{'-'*8}-+-{'-'*15}")

scenarios = [
    ("1: Constant heating (baseline)", n_elms_const, W_mean_const, W_std_const),
    ("2: F-gate (f=1/T_ELM, dP=P/3)", n_elms_fgate, W_mean_fgate, W_std_fgate),
    ("3: Wrong frequency (2x)", n_elms_wrong, W_mean_wrong, np.std(res_wrong['W'][len(res_wrong['W'])//2:])),
    ("4: Weak amplitude (dP=P/6)", n_elms_weak, W_mean_weak, np.std(res_weak['W'][len(res_weak['W'])//2:])),
    ("5: Strong amplitude (dP=2P/3)", n_elms_strong, W_mean_strong, np.std(res_strong['W'][len(res_strong['W'])//2:])),
    ("6: F-gate + high noise (5%)", n_elms_noisy, np.mean(res_noisy['W'][len(res_noisy['W'])//2:]),
     np.std(res_noisy['W'][len(res_noisy['W'])//2:])),
]

for name, n_elm, wm, ws in scenarios:
    ws_pct = ws / wm * 100 if wm > 0 else 0
    if n_elm < n_elms_const * 0.5:
        status = "ELM SUPPRESSED"
    elif n_elm < n_elms_const * 0.9:
        status = "PARTIAL EFFECT"
    elif n_elm <= n_elms_const * 1.1:
        status = "NO EFFECT"
    else:
        status = "WORSE"
    pr(f"  {name:<40} | {n_elm:>6d} | {wm:>8.4f} | {ws_pct:>7.1f}% | {status:<15}")


# ============================================================
section("HONEST ASSESSMENT")
# ============================================================

pr()
if n_elms_fgate < n_elms_const * 0.5:
    pr("  THE F-GATE WORKS IN THE REALISTIC MODEL.")
    pr(f"  ELM count reduced from {n_elms_const} to {n_elms_fgate} ({elm_reduction:.0f}% reduction).")
    pr()
    pr("  The modulation at the Coxeter frequency (1/T_ELM) with")
    pr("  amplitude dP/P = 1/3 successfully suppresses ELMs even with:")
    pr("    - Thermal inertia (finite tau_E response time)")
    pr("    - Peeling-ballooning ELM trigger")
    pr("    - Alpha heating feedback")
    pr("    - Turbulent noise")
    verdict = "POSITIVE"
elif n_elms_fgate < n_elms_const * 0.9:
    pr("  THE F-GATE SHOWS PARTIAL EFFECT.")
    pr(f"  ELM count reduced from {n_elms_const} to {n_elms_fgate} ({elm_reduction:.0f}%).")
    pr("  The modulation affects ELM dynamics but does not fully suppress them.")
    verdict = "PARTIAL"
else:
    pr("  THE F-GATE DOES NOT SUPPRESS ELMs IN THIS MODEL.")
    pr(f"  ELM count: {n_elms_const} (baseline) vs {n_elms_fgate} (F-gate).")
    pr("  The plasma thermal inertia smooths out the power modulation")
    pr("  before it reaches the pedestal.")
    verdict = "NEGATIVE"

pr()
pr(f"  FREQUENCY SPECIFICITY:")
if n_elms_fgate < n_elms_wrong:
    pr(f"    Coxeter frequency ({n_elms_fgate} ELMs) outperforms 2x ({n_elms_wrong} ELMs)")
    pr(f"    The correct frequency MATTERS.")
else:
    pr(f"    Coxeter ({n_elms_fgate}) vs 2x ({n_elms_wrong}): frequency does NOT matter much")
    pr(f"    Any modulation has similar effect (not frequency-specific).")

pr()
pr(f"  AMPLITUDE SPECIFICITY:")
pr(f"    dP/P = 1/3: {n_elms_fgate} ELMs")
pr(f"    dP/P = 1/6: {n_elms_weak} ELMs")
pr(f"    dP/P = 2/3: {n_elms_strong} ELMs")
if n_elms_fgate <= n_elms_weak and n_elms_fgate <= n_elms_strong:
    pr(f"    1/3 is OPTIMAL — less or more modulation gives more ELMs.")
elif n_elms_strong < n_elms_fgate:
    pr(f"    Stronger modulation works better — 1/3 is NOT optimal.")
    pr(f"    The architectural amplitude may be too conservative.")
else:
    pr(f"    Weaker modulation works similarly — amplitude not critical.")

pr()
pr(f"  NOISE ROBUSTNESS:")
pr(f"    2% noise: {n_elms_fgate} ELMs (F-gate)")
pr(f"    5% noise: {n_elms_noisy} ELMs (F-gate)")
if n_elms_noisy < n_elms_noisy_base * 0.7:
    pr(f"    F-gate survives high noise. Protocol is ROBUST.")
else:
    pr(f"    F-gate loses effectiveness at high noise.")

pr()
pr(f"  OVERALL VERDICT: {verdict}")
pr()
pr(f"  CAVEATS ON THIS MODEL:")
pr(f"    - 0D model (no spatial profiles, no edge/core coupling)")
pr(f"    - ELM trigger is threshold-based (real P-B stability is 2D)")
pr(f"    - No magnetic geometry (no q-profile, no shaping effects)")
pr(f"    - No impurity dynamics (no tungsten accumulation)")
pr(f"    - Alpha heating is quadratic approximation")
pr(f"    - Noise is Gaussian (real turbulence is intermittent)")
pr()
pr(f"  WHAT WOULD STRENGTHEN THIS:")
pr(f"    - 1.5D transport code (ASTRA, JINTRAC) with F-gate heating")
pr(f"    - Gyrokinetic simulation of pedestal response to modulation")
pr(f"    - Comparison to existing ASDEX/DIII-D power modulation data")
pr(f"    - MHD stability calculation with time-varying pedestal")


# ============================================================
section("THE TESTABLE PREDICTION FOR EXISTING MACHINES")
# ============================================================

pr()
pr("  The most direct experimental test on EXISTING machines:")
pr()
pr("  EXPERIMENT: ECRH Power Modulation on ASDEX Upgrade")
pr("  ─────────────────────────────────────────────────────")
pr("  1. Establish standard H-mode with Type-I ELMs")
pr("  2. Measure T_ELM (natural ELM period, ~25 ms)")
pr("  3. Modulate ECRH at f = 1/T_ELM = 40 Hz")
pr("  4. Amplitude: dP_ECRH = P_ECRH_total / 3")
pr("  5. Waveform: cosine")
pr("  6. Duration: 10+ ELM periods (250+ ms)")
pr()
pr("  PREDICTION: ELM frequency will LOCK to the modulation")
pr("  frequency and ELM amplitude will DECREASE.")
pr("  Pedestal will breathe within [P_threshold, P_threshold * 4/3].")
pr()
pr("  CONTROL: Same experiment at f = 1/(2*T_ELM) (half frequency).")
pr("  PREDICTION: ELMs will NOT lock; no reduction in amplitude.")
pr()
pr("  This experiment is feasible TODAY on ASDEX Upgrade, DIII-D,")
pr("  or EAST. It requires only ECRH modulation capability and")
pr("  standard ELM diagnostics (D-alpha, I_div).")
pr()
pr("  The result will either:")
pr("  (a) CONFIRM: ELMs lock to Coxeter frequency → protocol validated")
pr("  (b) PARTIALLY CONFIRM: ELMs lock but amplitude not reduced")
pr("      → frequency prediction correct, amplitude needs refinement")
pr("  (c) REFUTE: No locking at any frequency → F-gate model too simple")
pr()
pr("  Any outcome advances the science.")


# Save
with open(OUTFILE, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

pr()
pr(f"Saved to {OUTFILE}")
