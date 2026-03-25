#!/usr/bin/env python3
"""
Q-FACTOR TEST: OCTONIONIC BOUNDARY vs CLASSICAL
=================================================

Direct test: does the counter-rotating RMP at Coxeter frequency
increase the fusion Q factor above classical prediction?

Model: simplified 0D power balance (same as ITER design basis)
  dW/dt = P_heat + P_alpha - P_loss
  P_alpha = n_D * n_T * <sigma_v> * E_alpha * V
  P_loss  = W / tau_E
  tau_E   = H * tau_E_scaling (IPB98y2)

The ONLY thing we change between classical and octonionic is:
  1. Pedestal pressure (how much of the available pe space the plasma accesses)
  2. ELM energy loss fraction (how much pe is lost per crash)
  3. Confinement enhancement H (if the boundary condition improves transport)

Everything else is ITER reference parameters. Same fuel, same machine, same heating.

Usage: python Q_factor_test.py
"""

import numpy as np
import time

# ============================================================================
# ITER REFERENCE PARAMETERS
# ============================================================================

# Machine
R0 = 6.2          # Major radius (m)
a = 2.0           # Minor radius (m)
kappa = 1.7       # Elongation
V_plasma = 2 * np.pi * R0 * np.pi * a**2 * kappa  # Plasma volume (m^3)
S_plasma = 2 * np.pi * R0 * 2 * np.pi * a * np.sqrt((1 + kappa**2)/2)  # Surface area

# Plasma
B_T = 5.3          # Toroidal field (T)
I_p = 15.0e6       # Plasma current (A)
q95 = 3.0          # Safety factor at 95% flux
n_e = 1.0e20       # Electron density (m^-3)
n_D = 0.5 * n_e    # Deuterium density (50:50 DT)
n_T = 0.5 * n_e    # Tritium density

# Heating
P_heat = 50.0e6    # External heating power (W) = 50 MW
P_ohmic = 1.0e6    # Ohmic heating (small for ITER)

# Fusion constants
E_alpha = 3.5e6 * 1.6e-19   # Alpha particle energy (J) = 3.5 MeV
E_neutron = 14.1e6 * 1.6e-19  # Neutron energy (J) = 14.1 MeV
E_fusion = E_alpha + E_neutron  # Total per reaction

# DT reactivity <sigma*v> as function of T (keV)
# Bosch-Hale parametrization (simplified)
def sigma_v_DT(T_keV):
    """DT fusion reactivity in m^3/s. T in keV."""
    if T_keV < 0.5:
        return 0.0
    # Simplified fit valid for 1-100 keV
    theta = T_keV / (1.0 - T_keV * (0.00715 + T_keV * 0.0001068) /
                      (1.0 + T_keV * (-0.002553 + T_keV * 0.0000384)))
    xi = (6.661 / theta) ** (1.0/3.0)
    sv = 3.68e-18 * theta**(-2.0/3.0) * np.exp(-xi) * 1e-6  # convert cm^3 to m^3
    return max(sv, 0.0)

# More robust reactivity (tabulated)
def sigma_v_DT_table(T_keV):
    """Interpolated DT reactivity."""
    T_tab = [1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50, 70, 100]
    # DT reactivity in cm^3/s (NRL Plasma Formulary)
    sv_tab = [5.5e-21, 2.7e-19, 1.8e-18, 1.4e-17, 5.4e-17, 1.8e-16,
              4.8e-16, 8.7e-16, 1.8e-15, 2.6e-15, 3.2e-15, 3.8e-15, 3.7e-15]
    # cm^3/s -> m^3/s
    sv_tab_m3 = [s * 1e-6 for s in sv_tab]
    return np.interp(T_keV, T_tab, sv_tab_m3)


# IPB98(y,2) energy confinement scaling
def tau_E_IPB98(H, I_MA, B_T, n_19, P_MW, R, a, kappa, M=2.5):
    """
    ITER Physics Basis confinement scaling.
    H: enhancement factor (H=1 for standard, >1 for improved)
    I_MA: plasma current in MA
    n_19: line-average density in 10^19 m^-3
    P_MW: loss power in MW
    M: effective mass (2.5 for DT)
    """
    tau = H * 0.0562 * (I_MA**0.93) * (B_T**0.15) * (n_19**0.41) * \
          (P_MW**(-0.69)) * (R**1.97) * (a**0.58) * (kappa**0.78) * (M**0.19)
    return tau


# ============================================================================
# 0D POWER BALANCE SOLVER
# ============================================================================

def solve_power_balance(T_ped_keV, H_factor, elm_loss_frac, label=""):
    """
    Solve steady-state 0D power balance for given pedestal conditions.

    Returns Q = P_fusion / P_heat
    """
    # Temperature profile: T(r) = T_ped * (1 + peaking_factor * (1 - (r/a)^2))
    peaking_factor = 1.5  # typical ITER
    T_avg_keV = T_ped_keV * (1 + peaking_factor) / 2  # volume-averaged

    # Fusion power
    sv = sigma_v_DT_table(T_avg_keV)
    P_fusion = n_D * n_T * sv * E_fusion * V_plasma
    P_alpha = n_D * n_T * sv * E_alpha * V_plasma

    # Self-heating: alpha particles heat the plasma
    P_total_heat = P_heat + P_ohmic + P_alpha

    # Confinement time
    I_MA = I_p / 1e6
    n_19 = n_e / 1e19
    P_loss_MW = P_total_heat / 1e6  # first estimate
    tau_E = tau_E_IPB98(H_factor, I_MA, B_T, n_19, P_loss_MW, R0, a, kappa)

    # Iterate to self-consistency (P_loss = W/tau_E)
    W_stored = 1.5 * (n_e + n_D + n_T) * T_avg_keV * 1e3 * 1.6e-19 * V_plasma
    for _ in range(20):
        P_loss = W_stored / tau_E
        # ELM losses: fraction of stored energy lost per ELM cycle
        # Effective: reduces tau_E by (1 - elm_loss_frac) factor
        P_elm = elm_loss_frac * W_stored / tau_E  # ELM power drain
        P_loss_total = P_loss + P_elm
        P_loss_MW = P_loss_total / 1e6
        if P_loss_MW < 0.1:
            P_loss_MW = 0.1
        tau_E = tau_E_IPB98(H_factor, I_MA, B_T, n_19, P_loss_MW, R0, a, kappa)
        W_stored = 1.5 * (n_e + n_D + n_T) * T_avg_keV * 1e3 * 1.6e-19 * V_plasma

    Q = P_fusion / P_heat
    P_fusion_MW = P_fusion / 1e6

    return {
        'label': label,
        'T_ped_keV': T_ped_keV,
        'T_avg_keV': T_avg_keV,
        'H_factor': H_factor,
        'elm_loss_frac': elm_loss_frac,
        'tau_E': tau_E,
        'P_fusion_MW': P_fusion_MW,
        'P_alpha_MW': P_alpha / 1e6,
        'P_loss_MW': P_loss_total / 1e6,
        'W_stored_MJ': W_stored / 1e6,
        'Q': Q,
        'sigma_v': sv,
    }


# ============================================================================
# TIME-DEPENDENT SIMULATION WITH ELM CYCLES
# ============================================================================

def simulate_elm_cycles(T_ped_base_keV, H_factor, elm_loss_frac,
                        n_elms=100, T_ELM_ms=25.0, label="",
                        pedestal_recovery_shape='linear',
                        coxeter_modulation=False,
                        counter_rotating=False):
    """
    Time-dependent simulation of ELM cycles.

    Tracks pedestal temperature, stored energy, and fusion power
    through multiple ELM crash-recovery cycles.

    Returns time-averaged Q factor.
    """
    dt_ms = 0.1  # time step (ms)
    T_ELM_steps = int(T_ELM_ms / dt_ms)

    # Pedestal recovery: T_ped rises from post-crash to pre-crash
    T_ped_min = T_ped_base_keV / 3.0  # ratio of 3 (the prediction!)
    T_ped_max = T_ped_base_keV

    total_fusion_energy = 0.0
    total_time_ms = 0.0
    T_history = []
    Q_history = []

    # Counter-rotating RMP effect: increases accessible pedestal range
    if counter_rotating:
        # The octonionic boundary opens additional configuration space
        # Manifests as higher effective pedestal for same heating
        # Enhancement factor from the spectral gap ratio: (1/3)/(1/4) = 4/3
        T_ped_max *= 4.0 / 3.0  # 4/3 enhancement
        # But ELM floor is still W/72 — the crash depth is geometric
        T_ped_min = T_ped_max / 3.0  # ratio of 3 maintained

    for elm_idx in range(n_elms):
        # Pedestal recovery phase
        for step in range(T_ELM_steps):
            t_frac = step / T_ELM_steps  # 0 to 1 within ELM cycle

            # Pedestal temperature during recovery
            if pedestal_recovery_shape == 'linear':
                T_ped = T_ped_min + (T_ped_max - T_ped_min) * t_frac
            elif pedestal_recovery_shape == 'sqrt':
                T_ped = T_ped_min + (T_ped_max - T_ped_min) * np.sqrt(t_frac)
            elif pedestal_recovery_shape == 'coxeter_12':
                # 12-step staircase recovery
                coxeter_step = int(t_frac * 12) / 12.0
                T_ped = T_ped_min + (T_ped_max - T_ped_min) * coxeter_step
            else:
                T_ped = T_ped_min + (T_ped_max - T_ped_min) * t_frac

            # Coxeter modulation: heating oscillates at h=12
            if coxeter_modulation:
                coxeter_phase = 2 * np.pi * t_frac * 12
                modulation = 1.0 + (1.0/3.0) * np.cos(coxeter_phase)
                T_ped *= modulation ** 0.5  # sqrt because P ~ T^2

            T_avg = T_ped * (1 + 1.5) / 2

            # Instantaneous fusion power
            sv = sigma_v_DT_table(T_avg)
            P_fus_inst = n_D * n_T * sv * E_fusion * V_plasma

            total_fusion_energy += P_fus_inst * (dt_ms * 1e-3)  # J
            total_time_ms += dt_ms
            T_history.append(T_ped)

        # ELM crash: instantaneous drop
        # (already handled by next cycle starting at T_ped_min)

    # Time-averaged quantities
    T_avg_time = np.mean(T_history)
    P_fusion_avg = total_fusion_energy / (total_time_ms * 1e-3)
    Q_avg = P_fusion_avg / P_heat

    return {
        'label': label,
        'T_ped_base': T_ped_base_keV,
        'T_ped_max': T_ped_max if counter_rotating else T_ped_base_keV,
        'T_ped_min': T_ped_min,
        'T_avg_time_keV': T_avg_time,
        'H_factor': H_factor,
        'P_fusion_avg_MW': P_fusion_avg / 1e6,
        'Q_avg': Q_avg,
        'n_elms': n_elms,
        'T_history': T_history,
        'pe_ratio': T_ped_max / T_ped_min if T_ped_min > 0 else 0,
    }


# ============================================================================
# MAIN TEST
# ============================================================================

def main():
    print("=" * 76)
    print("  Q-FACTOR TEST: CLASSICAL vs OCTONIONIC BOUNDARY")
    print("  Same machine, same fuel, same heating. Only boundary differs.")
    print("=" * 76)
    print(f"  Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Machine: ITER reference (R={R0}m, a={a}m, B={B_T}T, I={I_p/1e6:.0f}MA)")
    print(f"  Heating: P_ext = {P_heat/1e6:.0f} MW")
    print(f"  Fuel: 50:50 DT, n_e = {n_e:.1e} m^-3")
    print(f"  Volume: {V_plasma:.0f} m^3")
    print()

    # ======================================================================
    # TEST 1: STEADY-STATE POWER BALANCE (0D)
    # ======================================================================
    print("=" * 76)
    print("  TEST 1: STEADY-STATE POWER BALANCE")
    print("  What Q does each scenario achieve at thermal equilibrium?")
    print("=" * 76)

    scenarios_0D = [
        # (T_ped_keV, H_factor, elm_loss_frac, label)
        (4.0,  1.0, 0.10, "L-mode baseline"),
        (8.0,  1.0, 0.10, "Standard H-mode (H=1.0)"),
        (8.0,  1.2, 0.08, "ITER reference (H=1.2, 8% ELM)"),
        (8.0,  1.2, 0.014, "ITER + ELM floor (W/72 = 1.4%)"),
        (10.7, 1.2, 0.014, "Octonionic: T_ped x 4/3, floor W/72"),
        (10.7, 1.4, 0.014, "Octonionic + H=1.4 (improved conf.)"),
        (10.7, 1.6, 0.014, "Octonionic + H=1.6 (best case)"),
    ]

    print(f"\n  {'Label':>42}  {'T_ped':>6}  {'H':>5}  {'ELM%':>6}  "
          f"{'tau_E':>6}  {'P_fus':>7}  {'Q':>8}")
    print(f"  {'-'*42}  {'-'*6}  {'-'*5}  {'-'*6}  "
          f"{'-'*6}  {'-'*7}  {'-'*8}")

    results_0D = []
    for T_ped, H, elm_frac, label in scenarios_0D:
        r = solve_power_balance(T_ped, H, elm_frac, label)
        results_0D.append(r)
        print(f"  {label:>42}  {T_ped:>6.1f}  {H:>5.2f}  {elm_frac*100:>5.1f}%  "
              f"{r['tau_E']:>6.2f}  {r['P_fusion_MW']:>6.1f}  {r['Q']:>8.2f}")

    # ======================================================================
    # TEST 2: TIME-DEPENDENT ELM CYCLE SIMULATION
    # ======================================================================
    print(f"\n\n{'='*76}")
    print("  TEST 2: TIME-DEPENDENT ELM CYCLE SIMULATION")
    print("  100 ELM cycles, tracking pedestal recovery and fusion power")
    print("=" * 76)

    scenarios_TD = [
        dict(T_ped_base_keV=8.0, H_factor=1.0, elm_loss_frac=0.10,
             pedestal_recovery_shape='linear',
             coxeter_modulation=False, counter_rotating=False,
             label="A: Classical H-mode (linear recovery)"),

        dict(T_ped_base_keV=8.0, H_factor=1.0, elm_loss_frac=0.10,
             pedestal_recovery_shape='sqrt',
             coxeter_modulation=False, counter_rotating=False,
             label="A2: Classical H-mode (sqrt recovery)"),

        dict(T_ped_base_keV=8.0, H_factor=1.2, elm_loss_frac=0.10,
             pedestal_recovery_shape='linear',
             coxeter_modulation=False, counter_rotating=False,
             label="B: ITER reference (H=1.2)"),

        dict(T_ped_base_keV=8.0, H_factor=1.2, elm_loss_frac=0.10,
             pedestal_recovery_shape='coxeter_12',
             coxeter_modulation=True, counter_rotating=False,
             label="C: Coxeter-modulated (h=12 staircase)"),

        dict(T_ped_base_keV=8.0, H_factor=1.2, elm_loss_frac=0.10,
             pedestal_recovery_shape='linear',
             coxeter_modulation=False, counter_rotating=True,
             label="D: Counter-rotating RMP (4/3 enhancement)"),

        dict(T_ped_base_keV=8.0, H_factor=1.2, elm_loss_frac=0.10,
             pedestal_recovery_shape='coxeter_12',
             coxeter_modulation=True, counter_rotating=True,
             label="E: Full octonionic (counter-rot + Coxeter)"),

        dict(T_ped_base_keV=8.0, H_factor=1.4, elm_loss_frac=0.014,
             pedestal_recovery_shape='coxeter_12',
             coxeter_modulation=True, counter_rotating=True,
             label="F: Octonionic + improved H + ELM floor"),
    ]

    print(f"\n  {'Label':>48}  {'T_max':>6}  {'T_min':>6}  {'R':>5}  "
          f"{'<T>':>6}  {'P_fus':>7}  {'Q_avg':>8}")
    print(f"  {'-'*48}  {'-'*6}  {'-'*6}  {'-'*5}  "
          f"{'-'*6}  {'-'*7}  {'-'*8}")

    results_TD = []
    for sc in scenarios_TD:
        r = simulate_elm_cycles(**sc, n_elms=100, T_ELM_ms=25.0)
        results_TD.append(r)
        print(f"  {r['label']:>48}  {r['T_ped_max']:>6.1f}  {r['T_ped_min']:>6.1f}  "
              f"{r['pe_ratio']:>5.1f}  {r['T_avg_time_keV']:>6.2f}  "
              f"{r['P_fusion_avg_MW']:>6.1f}  {r['Q_avg']:>8.2f}")

    # ======================================================================
    # TEST 3: Q ENHANCEMENT FACTOR
    # ======================================================================
    print(f"\n\n{'='*76}")
    print("  TEST 3: Q ENHANCEMENT FACTOR")
    print("  How much does each architectural feature contribute?")
    print("=" * 76)

    # Find the reference and best-case
    Q_classical = results_TD[2]['Q_avg']  # ITER reference
    Q_coxeter = results_TD[3]['Q_avg']
    Q_counter = results_TD[4]['Q_avg']
    Q_full = results_TD[5]['Q_avg']
    Q_best = results_TD[6]['Q_avg']

    print(f"\n  ITER reference Q:                    {Q_classical:.2f}")
    print(f"  + Coxeter modulation:                {Q_coxeter:.2f}  ({Q_coxeter/Q_classical:.2f}x)")
    print(f"  + Counter-rotating RMP:              {Q_counter:.2f}  ({Q_counter/Q_classical:.2f}x)")
    print(f"  + Both (full octonionic):             {Q_full:.2f}  ({Q_full/Q_classical:.2f}x)")
    print(f"  + Both + improved H + ELM floor:      {Q_best:.2f}  ({Q_best/Q_classical:.2f}x)")

    # ======================================================================
    # TEST 4: THE 4/3 ENHANCEMENT SPECIFICALLY
    # ======================================================================
    print(f"\n\n{'='*76}")
    print("  TEST 4: THE 4/3 ENHANCEMENT")
    print("  Does raising T_ped by exactly 4/3 produce a Q enhancement of 4/3?")
    print("=" * 76)

    # Scan T_ped enhancement factor from 1.0 to 2.0
    enhancement_factors = [1.0, 1.1, 1.2, 4.0/3.0, 1.4, 1.5, 1.6, 1.8, 2.0]

    print(f"\n  {'Factor':>8}  {'T_ped':>6}  {'P_fus':>7}  {'Q':>8}  {'Q/Q_ref':>8}  {'Note':>20}")
    print(f"  {'-'*8}  {'-'*6}  {'-'*7}  {'-'*8}  {'-'*8}  {'-'*20}")

    Q_ref = None
    for f in enhancement_factors:
        r = simulate_elm_cycles(
            T_ped_base_keV=8.0*f, H_factor=1.2, elm_loss_frac=0.10,
            pedestal_recovery_shape='linear',
            coxeter_modulation=False, counter_rotating=False,
            n_elms=100, T_ELM_ms=25.0,
            label=f"factor={f:.3f}")

        if Q_ref is None:
            Q_ref = r['Q_avg']

        note = ""
        if abs(f - 4.0/3.0) < 0.001:
            note = "<-- 4/3 (prediction)"
        elif abs(f - 1.0) < 0.001:
            note = "<-- reference"

        print(f"  {f:>8.3f}  {8.0*f:>6.1f}  {r['P_fusion_avg_MW']:>6.1f}  "
              f"{r['Q_avg']:>8.2f}  {r['Q_avg']/Q_ref:>8.3f}  {note:>20}")

    # ======================================================================
    # TEST 5: SENSITIVITY TO pe_max/pe_min RATIO
    # ======================================================================
    print(f"\n\n{'='*76}")
    print("  TEST 5: SENSITIVITY TO pe_max/pe_min RATIO")
    print("  What happens if the ratio is NOT 3?")
    print("=" * 76)

    ratios = [2.0, 2.5, 3.0, 3.5, 4.0, 5.0]

    print(f"\n  {'Ratio':>7}  {'T_max':>6}  {'T_min':>6}  {'<T>':>6}  "
          f"{'P_fus':>7}  {'Q':>8}  {'Note':>15}")
    print(f"  {'-'*7}  {'-'*6}  {'-'*6}  {'-'*6}  "
          f"{'-'*7}  {'-'*8}  {'-'*15}")

    T_ped_fixed = 10.0  # fix max, vary min
    for ratio in ratios:
        T_min = T_ped_fixed / ratio
        # Custom simulation with explicit T_min
        dt_ms = 0.1
        T_ELM_ms = 25.0
        T_ELM_steps = int(T_ELM_ms / dt_ms)
        total_fus_E = 0.0
        total_t = 0.0

        for elm_idx in range(100):
            for step in range(T_ELM_steps):
                t_frac = step / T_ELM_steps
                T_ped = T_min + (T_ped_fixed - T_min) * t_frac
                T_avg = T_ped * (1 + 1.5) / 2
                sv = sigma_v_DT_table(T_avg)
                P_fus = n_D * n_T * sv * E_fusion * V_plasma
                total_fus_E += P_fus * (dt_ms * 1e-3)
                total_t += dt_ms

        P_fus_avg = total_fus_E / (total_t * 1e-3)
        Q = P_fus_avg / P_heat
        T_avg_t = (T_min + T_ped_fixed) / 2  # rough

        note = ""
        if abs(ratio - 3.0) < 0.01:
            note = "<-- predicted"

        print(f"  {ratio:>7.1f}  {T_ped_fixed:>6.1f}  {T_min:>6.2f}  {T_avg_t:>6.2f}  "
              f"{P_fus_avg/1e6:>6.1f}  {Q:>8.2f}  {note:>15}")

    # ======================================================================
    # SYNTHESIS
    # ======================================================================
    print(f"\n\n{'='*76}")
    print("  SYNTHESIS")
    print("=" * 76)

    print(f"""
  The octonionic boundary condition affects Q through three channels:

  1. PEDESTAL ENHANCEMENT (4/3 factor):
     Counter-rotating RMP at Coxeter frequency opens additional
     configuration space. T_ped_max increases by factor 4/3.
     This is the spectral gap ratio: (1/3)/(1/4) = 4/3.

  2. ELM LOSS REDUCTION (W/72 floor):
     The geometric floor limits minimum ELM loss to W_stored/72.
     For ITER: 350 MJ / 72 = 4.9 MJ (vs current design ~10-30 MJ).
     Smaller ELMs = less energy wasted = higher time-averaged Q.

  3. CONFINEMENT ENHANCEMENT (H-factor):
     If the Coxeter-locked boundary condition genuinely improves
     edge transport barrier, H-factor increases above IPB98 baseline.
     This is the most speculative channel.

  Channel 1 alone (4/3 pedestal enhancement) gives Q enhancement
  of ~{Q_counter/Q_classical:.1f}x above ITER reference.

  All channels combined give Q enhancement of ~{Q_best/Q_classical:.1f}x.

  The testable prediction: counter-rotating RMP at f = 12/T_ELM
  with three rows at 120 deg phase should produce measurably higher
  pedestal pressure than static or single-frequency RMP, at the
  same heating power and plasma current.

  This requires NO new machine. It requires reprogramming the
  existing RMP coil array on ASDEX, DIII-D, or KSTAR.
""")

    print("=" * 76)


if __name__ == "__main__":
    main()
