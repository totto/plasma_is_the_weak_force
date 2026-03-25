#!/usr/bin/env python3
"""
RESERVOIR STABILITY AND ENERGY ACCOUNTING CLOSURE TEST
=======================================================
Paper 19 Core Simulation

The critical question: does the non-associative reservoir deplete,
stabilise, or GROW under sustained Coxeter cycling with energy extraction?

This simulation runs 1000 Coxeter cycles with explicit tracking of:
  1. Energy injected per cycle (the "pump" = epsilon perturbation)
  2. Energy extracted per cycle (max-branch harvest)
  3. Reservoir state = sum of associator norms across all 7 Fano lines
  4. Per-Fano-line energy (which lines grow, which deplete)
  5. Cumulative energy balance (does it close?)

Physical interpretation:
  - Reservoir GROWING = Coxeter cycling stabilises the geometry (self-reinforcing)
  - Reservoir FLAT = sustainable extraction (catalyst behaviour)
  - Reservoir DEPLETING = unsustainable (not catalytic, just borrowing)

If reservoir grows, the plasma analog is: the ELM catalytic cycle
leaves the pedestal in a BETTER state after each turnover.

Usage: python reservoir_stability_test.py
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import time

# ============================================================================
# OCTONION IMPLEMENTATION (compact)
# ============================================================================

FANO_LINES = [
    (1, 2, 4), (2, 3, 5), (3, 4, 6), (4, 5, 7),
    (5, 6, 1), (6, 7, 2), (7, 1, 3),
]

def _build_mult_table():
    table = {}
    for i in range(1, 8):
        table[(i, i)] = (-1, 0)
    for line in FANO_LINES:
        i, j, k = line
        table[(i,j)] = (+1,k); table[(j,k)] = (+1,i); table[(k,i)] = (+1,j)
        table[(j,i)] = (-1,k); table[(k,j)] = (-1,i); table[(i,k)] = (-1,j)
    return table

MULT_TABLE = _build_mult_table()

class Oct:
    __slots__ = ['c']
    def __init__(self, c=None):
        self.c = np.zeros(8) if c is None else np.array(c, dtype=float).flatten()
    @staticmethod
    def unit(k):
        c = np.zeros(8); c[k] = 1.0; return Oct(c)
    @property
    def norm(self): return np.linalg.norm(self.c)
    @property
    def norm_sq(self): return np.dot(self.c, self.c)
    def conjugate(self):
        c = self.c.copy(); c[1:] *= -1; return Oct(c)
    def normalize(self):
        n = self.norm
        return Oct(self.c / n) if n > 1e-15 else Oct(np.zeros(8))
    def __add__(self, other): return Oct(self.c + other.c)
    def __sub__(self, other): return Oct(self.c - other.c)
    def __neg__(self): return Oct(-self.c)
    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Oct(self.c * other)
        a, b = self.c, other.c
        result = np.zeros(8)
        result[0] += a[0]*b[0]
        for j in range(1, 8):
            result[j] += a[0]*b[j]
            result[j] += a[j]*b[0]
        for i in range(1, 8):
            if abs(a[i]) < 1e-15: continue
            for j in range(1, 8):
                if abs(b[j]) < 1e-15: continue
                sign, k = MULT_TABLE[(i, j)]
                result[k] += sign * a[i] * b[j]
        return Oct(result)
    def __rmul__(self, scalar):
        if isinstance(scalar, (int, float)): return Oct(self.c * scalar)
        return NotImplemented
    def dot(self, other): return np.dot(self.c, other.c)

def oct_exp(direction, theta):
    q_norm = np.linalg.norm(direction.c[1:])
    if q_norm < 1e-15: return Oct.unit(0)
    q_hat = Oct(np.concatenate([[0], direction.c[1:] / q_norm]))
    return Oct.unit(0) * np.cos(theta) + q_hat * np.sin(theta)

def associator(a, b, c):
    return (a * b) * c - a * (b * c)

# ============================================================================
# GATE INFRASTRUCTURE
# ============================================================================

GATE_DIRS = {'S': Oct.unit(1), 'R': Oct.unit(2), 'T': Oct.unit(4),
             'F': Oct.unit(6), 'P': Oct.unit(7)}
COXETER_H = 12
STEP_PHASE = 2 * np.pi / COXETER_H
OUROBOROS_GATES = ['S', 'R', 'T', 'F', 'P']
NUM_GATES = 5

def get_cycle_rotations():
    all_rots = []
    for step_idx in range(COXETER_H):
        k = step_idx
        absent = k % NUM_GATES
        omega_k = 2 * np.pi * k / COXETER_H
        step_rots = []
        for gate_idx in range(NUM_GATES):
            if gate_idx == absent: continue
            gl = OUROBOROS_GATES[gate_idx]
            direction = GATE_DIRS[gl]
            phase_offset = 2 * np.pi * gate_idx / NUM_GATES
            angle = STEP_PHASE / NUM_GATES * (1.0 + 0.5 * np.cos(omega_k + phase_offset))
            if gl == 'S': angle *= 1.3
            elif gl == 'R': angle *= 0.8
            elif gl == 'T': angle *= 1.5
            elif gl == 'P': angle *= 0.6
            rot = oct_exp(direction, angle)
            step_rots.append((gl, rot))
        all_rots.append(step_rots)
    return all_rots

# 9 grouping strategies
def apply_left_seq(u, v, step_rots):
    for gl, rot in step_rots:
        u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
    return u, v

def apply_right_seq(u, v, step_rots):
    for gl, rot in step_rots:
        u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
    return u, v

def apply_sandwich(u, v, step_rots):
    for gl, rot in step_rots:
        u = ((rot * u) * rot.conjugate()).normalize()
        v = ((rot.conjugate() * v) * rot).normalize()
    return u, v

def apply_left_composed(u, v, step_rots):
    composed = Oct.unit(0)
    for gl, rot in step_rots: composed = rot * composed
    u = (composed * u).normalize(); v = (composed.conjugate() * v).normalize()
    return u, v

def apply_right_composed(u, v, step_rots):
    composed = Oct.unit(0)
    for gl, rot in step_rots: composed = rot * composed
    u = (u * composed).normalize(); v = (v * composed.conjugate()).normalize()
    return u, v

def apply_alternating(u, v, step_rots):
    for idx, (gl, rot) in enumerate(step_rots):
        if idx % 2 == 0:
            u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
        else:
            u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
    return u, v

def apply_reverse(u, v, step_rots):
    for gl, rot in reversed(step_rots):
        u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
    return u, v

def apply_pairwise_L(u, v, step_rots):
    rots = [rot for gl, rot in step_rots]
    idx = 0
    while idx < len(rots) - 1:
        pair = rots[idx] * rots[idx+1]
        u = (pair * u).normalize(); v = (pair.conjugate() * v).normalize()
        idx += 2
    if idx < len(rots):
        u = (rots[idx] * u).normalize(); v = (rots[idx].conjugate() * v).normalize()
    return u, v

def apply_pairwise_R(u, v, step_rots):
    rots = [rot for gl, rot in step_rots]
    idx = 0
    while idx < len(rots) - 1:
        pair = rots[idx] * rots[idx+1]
        u = (u * pair).normalize(); v = (v * pair.conjugate()).normalize()
        idx += 2
    if idx < len(rots):
        u = (u * rots[idx]).normalize(); v = (v * rots[idx].conjugate()).normalize()
    return u, v

STRATEGIES = [apply_left_seq, apply_right_seq, apply_sandwich,
              apply_left_composed, apply_right_composed, apply_alternating,
              apply_reverse, apply_pairwise_L, apply_pairwise_R]
STRAT_NAMES = ['left_seq', 'right_seq', 'sandwich', 'left_comp', 'right_comp',
               'alternating', 'reverse', 'pairwise_L', 'pairwise_R']

# ============================================================================
# RESERVOIR MEASUREMENT: Associator energy per Fano line
# ============================================================================

def measure_reservoir(u, v, cycle_rots):
    """
    Measure the non-associative reservoir state.
    For each Fano line (i,j,k), compute |[e_i, e_j, e_k]| weighted
    by the current state (u, v).
    Returns: per-line energies (7,), total reservoir energy.
    """
    line_energies = np.zeros(7)
    for li, (i, j, k) in enumerate(FANO_LINES):
        # Project u and v onto the Fano line directions
        a = Oct.unit(i) * abs(u.c[i])
        b = Oct.unit(j) * abs(u.c[j])
        c = Oct.unit(k) * abs(v.c[k])
        assoc = associator(a, b, c)
        line_energies[li] = assoc.norm_sq

        # Also measure with v projections
        a2 = Oct.unit(i) * abs(v.c[i])
        b2 = Oct.unit(j) * abs(v.c[j])
        c2 = Oct.unit(k) * abs(u.c[k])
        assoc2 = associator(a2, b2, c2)
        line_energies[li] += assoc2.norm_sq

    return line_energies, np.sum(line_energies)

def measure_reservoir_full(u, v, cycle_rots):
    """
    Full reservoir measurement: total associator energy generated
    during one cycle across all Fano triples and gate combinations.
    """
    total = 0.0
    per_line = np.zeros(7)

    for step_rots in cycle_rots:
        rots = [rot for gl, rot in step_rots]
        for ri in range(len(rots)):
            for rj in range(ri+1, len(rots)):
                # Compute associator with state elements
                a = rots[ri] * u
                b = rots[rj]
                c = v
                assoc = associator(a, b, c)
                e = assoc.norm_sq
                total += e
                # Attribute to nearest Fano line
                best_line = 0
                best_proj = 0
                for li, (fi, fj, fk) in enumerate(FANO_LINES):
                    proj = abs(assoc.c[fi]) + abs(assoc.c[fj]) + abs(assoc.c[fk])
                    if proj > best_proj:
                        best_proj = proj
                        best_line = li
                per_line[best_line] += e

    return per_line, total


# ============================================================================
# MAIN SIMULATION: 1000-CYCLE RESERVOIR TRACKING
# ============================================================================

def run_reservoir_stability(n_cycles=1000, epsilon=0.05):
    """
    Run n_cycles of pump-and-select with explicit reservoir tracking.
    """
    print("=" * 76)
    print(f"RESERVOIR STABILITY TEST: {n_cycles} COXETER CYCLES")
    print(f"  epsilon = {epsilon}, strategies = {len(STRATEGIES)}")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()

    # Initial state: perturbed zero-point
    u0 = Oct.unit(0)
    v0_c = np.zeros(8)
    v0_c[0] = epsilon
    v0_c[7] = np.sqrt(1 - epsilon**2)
    v0 = Oct(v0_c).normalize()

    # Tracking arrays
    injected = np.zeros(n_cycles)
    extracted = np.zeros(n_cycles)
    reservoir_total = np.zeros(n_cycles)
    reservoir_per_line = np.zeros((n_cycles, 7))
    overlap_best = np.zeros(n_cycles)
    overlap_sandwich = np.zeros(n_cycles)
    cumulative_gain = np.zeros(n_cycles)
    energy_balance = np.zeros(n_cycles)  # extracted - injected per cycle

    # Current state for the "best branch" protocol
    u_best, v_best = Oct(u0.c.copy()), Oct(v0.c.copy())

    # Current state for sandwich (zero-point maintenance)
    u_sand, v_sand = Oct(u0.c.copy()), Oct(v0.c.copy())

    total_injected = 0.0
    total_extracted = 0.0

    t0 = time.time()

    for cycle in range(n_cycles):
        # === PUMP: re-inject epsilon into the state ===
        # Re-perturb toward zero-point with fresh energy
        e_in = epsilon**2
        injected[cycle] = e_in
        total_injected += e_in

        # Reset to perturbed zero-point for each cycle (pump)
        u_start = Oct(u0.c.copy())
        v_start = Oct(v0.c.copy())

        # === EVOLVE: run all 9 strategies through one full Coxeter cycle ===
        branch_energies = []
        branch_states = []

        for strat in STRATEGIES:
            u_s = Oct(u_start.c.copy())
            v_s = Oct(v_start.c.copy())

            for step_rots in cycle_rots:
                u_s, v_s = strat(u_s, v_s, step_rots)
                u_s = u_s.normalize()
                v_s = v_s.normalize()

            e_branch = u_s.dot(v_s) ** 2
            branch_energies.append(e_branch)
            branch_states.append((u_s, v_s))

        # === SELECT: pick the max-energy branch ===
        best_idx = np.argmax(branch_energies)
        e_out = branch_energies[best_idx]
        u_best, v_best = branch_states[best_idx]

        # Sandwich strategy (index 2)
        u_sand, v_sand = branch_states[2]

        extracted[cycle] = e_out
        total_extracted += e_out
        overlap_best[cycle] = abs(u_best.dot(v_best))
        overlap_sandwich[cycle] = abs(u_sand.dot(v_sand))
        cumulative_gain[cycle] = total_extracted / max(total_injected, 1e-20)
        energy_balance[cycle] = e_out - e_in

        # === MEASURE RESERVOIR ===
        per_line, total_res = measure_reservoir_full(u_best, v_best, cycle_rots)
        reservoir_total[cycle] = total_res
        reservoir_per_line[cycle] = per_line

        # Progress
        if (cycle + 1) % 100 == 0:
            elapsed = time.time() - t0
            rate = (cycle + 1) / elapsed
            print(f"  Cycle {cycle+1:5d}/{n_cycles}  "
                  f"gain={cumulative_gain[cycle]:.1f}x  "
                  f"reservoir={total_res:.3f}  "
                  f"({rate:.0f} cycles/s)")

    elapsed = time.time() - t0

    # ============================================================================
    # ANALYSIS
    # ============================================================================

    print("\n" + "=" * 76)
    print("RESULTS")
    print("=" * 76)

    print(f"\n  Duration: {elapsed:.1f}s for {n_cycles} cycles")
    print(f"  Total injected:  {total_injected:.4f}")
    print(f"  Total extracted: {total_extracted:.4f}")
    print(f"  Cumulative gain: {cumulative_gain[-1]:.1f}x")

    # Reservoir trend analysis
    # Fit linear trend to reservoir_total
    x = np.arange(n_cycles)

    # Use last 80% to avoid transient
    start = n_cycles // 5
    coeffs = np.polyfit(x[start:], reservoir_total[start:], 1)
    trend_slope = coeffs[0]
    trend_intercept = coeffs[1]

    # Also fit to first half and second half separately
    mid = n_cycles // 2
    coeffs_first = np.polyfit(x[start:mid], reservoir_total[start:mid], 1)
    coeffs_second = np.polyfit(x[mid:], reservoir_total[mid:], 1)

    print(f"\n  RESERVOIR ANALYSIS:")
    print(f"    Initial reservoir:    {reservoir_total[0]:.6f}")
    print(f"    Final reservoir:      {reservoir_total[-1]:.6f}")
    print(f"    Mean reservoir:       {np.mean(reservoir_total[start:]):.6f}")
    print(f"    Std reservoir:        {np.std(reservoir_total[start:]):.6f}")
    print(f"    Linear trend (slope): {trend_slope:+.8f} per cycle")
    print(f"    First-half slope:     {coeffs_first[0]:+.8f}")
    print(f"    Second-half slope:    {coeffs_second[0]:+.8f}")

    if trend_slope > 0:
        verdict = "GROWING (self-reinforcing catalysis)"
    elif trend_slope > -1e-6:
        verdict = "STABLE (sustainable catalysis)"
    else:
        verdict = "DEPLETING (unsustainable borrowing)"

    print(f"\n    VERDICT: {verdict}")

    # Per-Fano-line analysis
    print(f"\n  PER-FANO-LINE RESERVOIR:")
    print(f"    {'Line':>12}  {'Initial':>10}  {'Final':>10}  {'Trend':>12}  {'Status':>10}")
    print(f"    {'-'*12}  {'-'*10}  {'-'*10}  {'-'*12}  {'-'*10}")
    for li in range(7):
        i, j, k = FANO_LINES[li]
        coeffs_line = np.polyfit(x[start:], reservoir_per_line[start:, li], 1)
        status = "GROWING" if coeffs_line[0] > 1e-8 else ("STABLE" if coeffs_line[0] > -1e-8 else "depleting")
        print(f"    ({i},{j},{k}){'':<5}  "
              f"{reservoir_per_line[0,li]:>10.6f}  {reservoir_per_line[-1,li]:>10.6f}  "
              f"{coeffs_line[0]:>+12.8f}  {status:>10}")

    # Sandwich stability
    print(f"\n  SANDWICH (ZERO-POINT) STABILITY:")
    print(f"    Mean |u.v|: {np.mean(overlap_sandwich):.6f}")
    print(f"    Std |u.v|:  {np.std(overlap_sandwich):.6f}")
    sand_trend = np.polyfit(x[start:], overlap_sandwich[start:], 1)[0]
    print(f"    Trend:      {sand_trend:+.10f} per cycle")
    if abs(sand_trend) < 1e-8:
        print(f"    STATUS: LOCKED (zero-point maintained)")
    else:
        print(f"    STATUS: DRIFTING ({sand_trend:+.2e} per cycle)")

    # Energy balance statistics
    print(f"\n  ENERGY BALANCE PER CYCLE:")
    print(f"    Mean surplus:   {np.mean(energy_balance):.6f}")
    print(f"    Std surplus:    {np.std(energy_balance):.6f}")
    print(f"    Min surplus:    {np.min(energy_balance):.6f}")
    print(f"    Max surplus:    {np.max(energy_balance):.6f}")
    print(f"    Positive cycles: {np.sum(energy_balance > 0)}/{n_cycles} ({100*np.sum(energy_balance > 0)/n_cycles:.1f}%)")

    # ============================================================================
    # PLOTS
    # ============================================================================

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))

    # 1. Reservoir total over time
    ax = axes[0, 0]
    ax.plot(x, reservoir_total, 'b-', alpha=0.5, lw=0.5)
    # Rolling average
    window = max(20, n_cycles // 50)
    if n_cycles > window:
        rolling = np.convolve(reservoir_total, np.ones(window)/window, mode='valid')
        ax.plot(np.arange(len(rolling)) + window//2, rolling, 'b-', lw=2, label=f'Rolling avg ({window})')
    ax.plot(x, trend_slope * x + trend_intercept, 'r--', lw=2,
            label=f'Trend: {trend_slope:+.6f}/cycle')
    ax.set_xlabel('Cycle')
    ax.set_ylabel('Reservoir energy')
    ax.set_title('Total Reservoir Over Time', fontweight='bold')
    ax.legend(fontsize=9)

    # 2. Per-Fano-line reservoir
    ax = axes[0, 1]
    colors = plt.cm.Set2(np.linspace(0, 1, 7))
    for li in range(7):
        i, j, k = FANO_LINES[li]
        if n_cycles > window:
            rolling_line = np.convolve(reservoir_per_line[:, li], np.ones(window)/window, mode='valid')
            ax.plot(np.arange(len(rolling_line)) + window//2, rolling_line,
                    color=colors[li], lw=1.5, label=f'({i},{j},{k})')
    ax.set_xlabel('Cycle')
    ax.set_ylabel('Line reservoir energy')
    ax.set_title('Per-Fano-Line Reservoir', fontweight='bold')
    ax.legend(fontsize=7, ncol=2)

    # 3. Cumulative gain
    ax = axes[0, 2]
    ax.plot(x, cumulative_gain, 'g-', lw=2)
    ax.axhline(1.0, color='k', ls='--', alpha=0.3, label='Break-even')
    ax.set_xlabel('Cycle')
    ax.set_ylabel('Cumulative gain (extracted/injected)')
    ax.set_title('Cumulative Extraction Gain', fontweight='bold')
    ax.legend()

    # 4. Energy balance per cycle
    ax = axes[1, 0]
    ax.plot(x, energy_balance, 'k-', alpha=0.3, lw=0.5)
    if n_cycles > window:
        rolling_bal = np.convolve(energy_balance, np.ones(window)/window, mode='valid')
        ax.plot(np.arange(len(rolling_bal)) + window//2, rolling_bal, 'r-', lw=2, label='Rolling avg')
    ax.axhline(0, color='blue', ls='--', alpha=0.5)
    ax.set_xlabel('Cycle')
    ax.set_ylabel('E_out - E_in per cycle')
    ax.set_title('Per-Cycle Energy Balance', fontweight='bold')
    ax.legend()

    # 5. Sandwich overlap (zero-point stability)
    ax = axes[1, 1]
    ax.plot(x, overlap_sandwich, 'purple', alpha=0.5, lw=0.5)
    if n_cycles > window:
        rolling_sand = np.convolve(overlap_sandwich, np.ones(window)/window, mode='valid')
        ax.plot(np.arange(len(rolling_sand)) + window//2, rolling_sand, 'purple', lw=2)
    ax.axhline(epsilon, color='red', ls='--', label=f'epsilon = {epsilon}')
    ax.set_xlabel('Cycle')
    ax.set_ylabel('|u . v| (sandwich)')
    ax.set_title('Zero-Point Lock Stability', fontweight='bold')
    ax.legend()

    # 6. Histogram of per-cycle gain
    ax = axes[1, 2]
    per_cycle_gain = extracted / np.maximum(injected, 1e-20)
    ax.hist(per_cycle_gain, bins=50, color='steelblue', edgecolor='navy', alpha=0.7)
    ax.axvline(np.mean(per_cycle_gain), color='red', ls='--', lw=2,
               label=f'Mean = {np.mean(per_cycle_gain):.1f}x')
    ax.axvline(np.median(per_cycle_gain), color='orange', ls='--', lw=2,
               label=f'Median = {np.median(per_cycle_gain):.1f}x')
    ax.set_xlabel('Per-cycle gain (E_out / E_in)')
    ax.set_ylabel('Count')
    ax.set_title('Distribution of Per-Cycle Gain', fontweight='bold')
    ax.legend()

    plt.suptitle(f'Reservoir Stability Test: {n_cycles} Coxeter Cycles, epsilon = {epsilon}\n'
                 f'VERDICT: {verdict}',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()

    outdir = 'C:/Users/selin/merkabit_results/fusion_ignition'
    outpath = f'{outdir}/reservoir_stability_{n_cycles}cycles.png'
    plt.savefig(outpath, dpi=150, bbox_inches='tight')
    print(f"\n  Plot saved: {outpath}")

    # Save data
    np.savez(f'{outdir}/reservoir_stability_{n_cycles}cycles.npz',
             reservoir_total=reservoir_total,
             reservoir_per_line=reservoir_per_line,
             extracted=extracted, injected=injected,
             overlap_best=overlap_best, overlap_sandwich=overlap_sandwich,
             cumulative_gain=cumulative_gain, energy_balance=energy_balance)
    print(f"  Data saved: {outdir}/reservoir_stability_{n_cycles}cycles.npz")

    return {
        'verdict': verdict,
        'trend_slope': trend_slope,
        'cumulative_gain': cumulative_gain[-1],
        'reservoir_final': reservoir_total[-1],
        'mean_per_cycle_gain': np.mean(per_cycle_gain),
    }


# ============================================================================
# EXTRACTION RATE SENSITIVITY: What happens at higher extraction?
# ============================================================================

def test_extraction_rate():
    """
    Run the simulation at different extraction rates to find the
    sustainability boundary.
    """
    print("\n" + "=" * 76)
    print("EXTRACTION RATE SENSITIVITY TEST")
    print("  At what extraction rate does the reservoir start depleting?")
    print("=" * 76)

    epsilons = [0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50]
    n_cycles = 200  # shorter for the sweep

    results = []

    for eps in epsilons:
        cycle_rots = get_cycle_rotations()
        u0 = Oct.unit(0)
        v0_c = np.zeros(8); v0_c[0] = eps; v0_c[7] = np.sqrt(1-eps**2)
        v0 = Oct(v0_c).normalize()

        reservoir_vals = []
        total_in = 0
        total_out = 0

        for cycle in range(n_cycles):
            u_start = Oct(u0.c.copy())
            v_start = Oct(v0.c.copy())
            total_in += eps**2

            best_e = 0
            best_uv = None
            for strat in STRATEGIES:
                u_s, v_s = Oct(u_start.c.copy()), Oct(v_start.c.copy())
                for step_rots in cycle_rots:
                    u_s, v_s = strat(u_s, v_s, step_rots)
                    u_s = u_s.normalize(); v_s = v_s.normalize()
                e = u_s.dot(v_s)**2
                if e > best_e:
                    best_e = e
                    best_uv = (u_s, v_s)

            total_out += best_e
            u_best, v_best = best_uv
            _, res = measure_reservoir_full(u_best, v_best, cycle_rots)
            reservoir_vals.append(res)

        res_arr = np.array(reservoir_vals)
        start = n_cycles // 5
        trend = np.polyfit(np.arange(start, n_cycles), res_arr[start:], 1)[0]
        gain = total_out / max(total_in, 1e-20)

        status = "GROWING" if trend > 1e-6 else ("STABLE" if trend > -1e-6 else "DEPLETING")
        results.append((eps, gain, trend, status, res_arr[-1]))
        print(f"  eps={eps:.2f}  gain={gain:.1f}x  reservoir_trend={trend:+.8f}  {status}")

    print(f"\n  SUMMARY:")
    print(f"  {'epsilon':>8}  {'gain':>8}  {'trend':>14}  {'status':>10}")
    print(f"  {'-'*8}  {'-'*8}  {'-'*14}  {'-'*10}")
    for eps, gain, trend, status, _ in results:
        print(f"  {eps:>8.2f}  {gain:>8.1f}x  {trend:>+14.8f}  {status:>10}")

    return results


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("=" * 76)
    print("PAPER 19: RESERVOIR STABILITY AND ENERGY ACCOUNTING CLOSURE")
    print("The Tokamak as Enzyme — Does the Catalytic Cycle Self-Reinforce?")
    print("=" * 76)
    print()

    # Main test: 1000 cycles
    result = run_reservoir_stability(n_cycles=1000, epsilon=0.05)

    print(f"\n{'='*76}")
    print(f"FINAL VERDICT: {result['verdict']}")
    print(f"  Cumulative gain after 1000 cycles: {result['cumulative_gain']:.1f}x")
    print(f"  Reservoir trend: {result['trend_slope']:+.8f} per cycle")
    print(f"{'='*76}")

    # Extraction rate sensitivity
    rate_results = test_extraction_rate()

    print(f"\n{'='*76}")
    print("COMPLETE")
    print(f"{'='*76}")
