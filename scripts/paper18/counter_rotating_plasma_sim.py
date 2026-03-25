#!/usr/bin/env python3
"""
COUNTER-ROTATING PLASMA SIMULATION
====================================

Central idea: The merkabit architecture requires COUNTER-ROTATING spinors
(u and v rotating in opposite directions). In a tokamak, this maps to
counter-rotating plasma flows or counter-rotating RMP field patterns.

The zero-point energy harvest simulation (zero_point_energy_harvest.py)
showed:
  - 170× extraction gain over 20 pump-and-select cycles
  - Sandwich strategy maintains |u·v| = ε exactly (the zero point)
  - Energy flows into the quaternionic (spin) sector
  - Envelope expands over multiple cycles

THIS simulation asks: what happens when we model the plasma as the Z₆₂
stratum with explicit counter-rotation, F-gate frequency modulation,
and P-gate (ELM) intervention?

The three regimes:
  A) No intervention: plasma reaches standing wave (T₇⁵) and crashes
  B) F-gate modulation at h=12: keeps plasma in Z₆₂ tunnel
  C) Counter-rotating RMP at 120° phase: accesses octonionic surplus

Usage: python counter_rotating_plasma_sim.py
Requirements: numpy
"""

import numpy as np
import time

# ============================================================================
# OCTONION IMPLEMENTATION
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
        table[(i, j)] = (+1, k); table[(j, k)] = (+1, i); table[(k, i)] = (+1, j)
        table[(j, i)] = (-1, k); table[(k, j)] = (-1, i); table[(i, k)] = (-1, j)
    return table

MULT_TABLE = _build_mult_table()

class Oct:
    __slots__ = ['c']
    def __init__(self, c=None):
        self.c = np.zeros(8) if c is None else np.array(c, dtype=float).flatten()

    @staticmethod
    def unit(k):
        c = np.zeros(8); c[k] = 1.0; return Oct(c)

    @staticmethod
    def random():
        c = np.random.randn(8); return Oct(c / np.linalg.norm(c))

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
        result[0] += a[0] * b[0]
        for j in range(1, 8):
            result[j] += a[0] * b[j]
            result[j] += a[j] * b[0]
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
    def distance(self, other): return np.linalg.norm(self.c - other.c)


def oct_exp(direction, theta):
    q_norm = np.linalg.norm(direction.c[1:])
    if q_norm < 1e-15: return Oct.unit(0)
    q_hat = Oct(np.concatenate([[0], direction.c[1:] / q_norm]))
    return Oct.unit(0) * np.cos(theta) + q_hat * np.sin(theta)


def associator(a, b, c):
    return (a * b) * c - a * (b * c)


# ============================================================================
# PLASMA STATE: THE Z₆₂ TUNNEL
# ============================================================================

class PlasmaState:
    """
    Plasma modeled as a merkabit (u, v) pair in the Z₆₂ tunnel.

    |u·v| = 0: zero point (maximum orthogonality, cold plasma)
    |u·v| = 1: standing wave (T₇⁵, ELM crash threshold)
    |u·v| ∈ (0, 1): Z₆₂ tunnel (H-mode plasma)

    The pedestal pressure maps to |u·v|² (energy = overlap squared).
    The ratio pe_max/pe_min = 3 corresponds to the tunnel width.
    """
    def __init__(self, u, v):
        self.u = u.normalize()
        self.v = v.normalize()

    @property
    def overlap(self): return abs(self.u.dot(self.v))

    @property
    def energy(self): return self.u.dot(self.v) ** 2

    @property
    def pedestal_pressure(self):
        """Normalized pedestal pressure. pe_ped ∝ |u·v|²"""
        return self.energy

    def copy(self):
        return PlasmaState(Oct(self.u.c.copy()), Oct(self.v.c.copy()))


# ============================================================================
# GATE INFRASTRUCTURE
# ============================================================================

GATE_DIRS = {
    'S': Oct.unit(1), 'R': Oct.unit(2), 'T': Oct.unit(4),
    'F': Oct.unit(6), 'P': Oct.unit(7),
}
COXETER_H = 12
STEP_PHASE = 2 * np.pi / COXETER_H
OUROBOROS_GATES = ['S', 'R', 'T', 'F', 'P']
NUM_GATES = 5

# Thresholds from architecture
P_GATE_THRESHOLD = 1.0 / 3.0  # |u·v|² at which ELM crash occurs (pe_max/pe_min = 3)
ZERO_POINT = 1.0 / 9.0        # |u·v|² post-crash baseline (pe_min = pe_max/3)


def get_cycle_rotations():
    """One full ouroboros cycle (12 steps, 5 gates each)."""
    all_rots = []
    for step_idx in range(COXETER_H):
        k = step_idx
        absent = k % NUM_GATES
        omega_k = 2 * np.pi * k / COXETER_H
        step_rots = []
        for gate_idx in range(NUM_GATES):
            if gate_idx == absent:
                continue
            gl = OUROBOROS_GATES[gate_idx]
            direction = GATE_DIRS[gl]
            phase_offset = 2 * np.pi * gate_idx / NUM_GATES
            angle = STEP_PHASE / NUM_GATES * (1.0 + 0.5 * np.cos(omega_k + phase_offset))
            # Gate-specific coupling strengths
            if gl == 'S': angle *= 1.3
            elif gl == 'R': angle *= 0.8
            elif gl == 'T': angle *= 1.5
            elif gl == 'P': angle *= 0.6
            rot = oct_exp(direction, angle)
            step_rots.append((gl, rot))
        all_rots.append(step_rots)
    return all_rots


# ============================================================================
# REGIME A: NO INTERVENTION (FREE EVOLUTION)
# ============================================================================

def regime_A_free_evolution(n_cycles=50):
    """
    Plasma evolves freely under heating. No frequency modulation.
    Pedestal builds toward T₇⁵ threshold. ELM crashes when it arrives.

    This is the standard H-mode ELM cycle.
    """
    print("=" * 76)
    print("  REGIME A: FREE EVOLUTION (STANDARD H-MODE)")
    print("  No frequency modulation. Plasma builds to threshold and crashes.")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()

    # Start in Z₆₂ tunnel: moderate overlap
    eps = 0.15  # initial |u·v|
    u = Oct.unit(0)
    v_c = np.zeros(8); v_c[0] = eps; v_c[7] = np.sqrt(1 - eps**2)
    v = Oct(v_c).normalize()
    plasma = PlasmaState(u, v)

    # Heating: each step pushes v slightly toward u
    heating_rate = 0.008  # overlap increment per step

    elm_count = 0
    elm_crashes = []
    pe_history = []
    overlap_history = []

    print(f"\n  {'Step':>6}  {'|u·v|':>8}  {'pe_ped':>8}  {'Status':>20}")
    print(f"  {'-'*6}  {'-'*8}  {'-'*8}  {'-'*20}")

    total_steps = n_cycles * COXETER_H
    for step in range(total_steps):
        # Apply ouroboros gate
        step_rots = cycle_rots[step % COXETER_H]
        for gl, rot in step_rots:
            plasma.u = (rot * plasma.u).normalize()
            plasma.v = (rot.conjugate() * plasma.v).normalize()

        # Heating: push v toward u
        ov = plasma.u.dot(plasma.v)
        v_toward_u = Oct(plasma.u.c.copy())
        new_v = Oct(plasma.v.c + heating_rate * v_toward_u.c).normalize()
        plasma.v = new_v

        pe = plasma.pedestal_pressure
        ov_mag = plasma.overlap
        pe_history.append(pe)
        overlap_history.append(ov_mag)

        status = ""

        # Check P-gate threshold (ELM crash)
        if ov_mag**2 > P_GATE_THRESHOLD:
            elm_count += 1
            elm_crashes.append(step)
            pe_pre = pe

            # ELM crash: reset toward zero point (Gram-Schmidt)
            ov_val = plasma.u.dot(plasma.v)
            v_new_c = plasma.v.c - ov_val * plasma.u.c
            # Don't go all the way to zero — retain some overlap (post-crash pedestal)
            post_crash_overlap = ov_mag / 3.0  # pe_max/pe_min = 3
            v_reset = Oct(v_new_c).normalize()
            plasma.v = Oct(v_reset.c + post_crash_overlap * plasma.u.c).normalize()

            pe_post = plasma.pedestal_pressure
            ratio = pe_pre / max(pe_post, 1e-10)
            status = f"ELM #{elm_count} (R={ratio:.2f})"

        if step % 60 == 0 or status:
            print(f"  {step:>6}  {ov_mag:>8.4f}  {pe:>8.4f}  {status:>20}")

    # Summary
    pe_arr = np.array(pe_history)
    print(f"\n  REGIME A SUMMARY:")
    print(f"    Total ELMs: {elm_count}")
    if elm_count > 1:
        intervals = np.diff(elm_crashes)
        print(f"    Mean ELM interval: {np.mean(intervals):.1f} steps")
        print(f"    Mean pe_ped: {np.mean(pe_arr):.4f}")
        print(f"    Max pe_ped: {np.max(pe_arr):.4f}")

    return pe_history, elm_crashes, overlap_history


# ============================================================================
# REGIME B: F-GATE MODULATION AT COXETER FREQUENCY
# ============================================================================

def regime_B_fgate_modulation(n_cycles=50):
    """
    Plasma driven with F-gate frequency modulation at h = 12.
    The modulation prevents the system from reaching the P-gate threshold.

    This is the Merkabit-predicted ELM mitigation protocol:
    - Modulate heating power at f = 12/T_ELM
    - Amplitude: δP/P = 1/3 (zero-point constant)
    - The system cycles within Z₆₂ without reaching T₇⁵
    """
    print("\n" + "=" * 76)
    print("  REGIME B: F-GATE MODULATION (COXETER-LOCKED)")
    print("  Heating modulated at h=12 frequency. Prevents ELM crash.")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()

    eps = 0.15
    u = Oct.unit(0)
    v_c = np.zeros(8); v_c[0] = eps; v_c[7] = np.sqrt(1 - eps**2)
    v = Oct(v_c).normalize()
    plasma = PlasmaState(u, v)

    base_heating = 0.008
    modulation_amplitude = 1.0 / 3.0  # δP/P = 1/3

    elm_count = 0
    pe_history = []
    overlap_history = []

    print(f"\n  {'Step':>6}  {'|u·v|':>8}  {'pe_ped':>8}  {'heat_mod':>10}  {'Status':>15}")
    print(f"  {'-'*6}  {'-'*8}  {'-'*8}  {'-'*10}  {'-'*15}")

    total_steps = n_cycles * COXETER_H
    for step in range(total_steps):
        step_rots = cycle_rots[step % COXETER_H]
        for gl, rot in step_rots:
            plasma.u = (rot * plasma.u).normalize()
            plasma.v = (rot.conjugate() * plasma.v).normalize()

        # F-gate modulated heating: cosine at Coxeter frequency
        coxeter_phase = 2 * np.pi * (step % COXETER_H) / COXETER_H
        modulation = 1.0 + modulation_amplitude * np.cos(coxeter_phase)
        heating = base_heating * modulation

        # Apply heating
        ov = plasma.u.dot(plasma.v)
        v_toward_u = Oct(plasma.u.c.copy())
        new_v = Oct(plasma.v.c + heating * v_toward_u.c).normalize()
        plasma.v = new_v

        pe = plasma.pedestal_pressure
        ov_mag = plasma.overlap
        pe_history.append(pe)
        overlap_history.append(ov_mag)

        status = ""

        # Check P-gate
        if ov_mag**2 > P_GATE_THRESHOLD:
            elm_count += 1
            ov_val = plasma.u.dot(plasma.v)
            v_new_c = plasma.v.c - ov_val * plasma.u.c
            post_crash_overlap = ov_mag / 3.0
            v_reset = Oct(v_new_c).normalize()
            plasma.v = Oct(v_reset.c + post_crash_overlap * plasma.u.c).normalize()
            status = f"ELM #{elm_count}"

        if step % 60 == 0 or status:
            print(f"  {step:>6}  {ov_mag:>8.4f}  {pe:>8.4f}  {modulation:>10.4f}  {status:>15}")

    pe_arr = np.array(pe_history)
    print(f"\n  REGIME B SUMMARY:")
    print(f"    Total ELMs: {elm_count}")
    print(f"    Mean pe_ped: {np.mean(pe_arr):.4f}")
    print(f"    Max pe_ped: {np.max(pe_arr):.4f}")
    print(f"    Mean |u·v|: {np.mean(overlap_history):.4f}")

    return pe_history, elm_count, overlap_history


# ============================================================================
# REGIME C: COUNTER-ROTATING RMP (OCTONIONIC BOUNDARY)
# ============================================================================

def regime_C_counter_rotating(n_cycles=50):
    """
    Counter-rotating RMP fields at 120° phase separation.

    This implements the octonionic boundary condition:
    - Three RMP field rows at 120° phase (the three imaginary octonion directions)
    - Frequency locked to Coxeter h = 12
    - Counter-rotation: u rotates FORWARD, v rotates BACKWARD

    The non-associative branching creates surplus accessible volume.
    The pump-and-select protocol runs naturally each ELM cycle.
    """
    print("\n" + "=" * 76)
    print("  REGIME C: COUNTER-ROTATING RMP (OCTONIONIC BOUNDARY)")
    print("  Three RMP rows at 120° phase, Coxeter-locked, counter-rotating.")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()

    eps = 0.15
    u = Oct.unit(0)
    v_c = np.zeros(8); v_c[0] = eps; v_c[7] = np.sqrt(1 - eps**2)
    v = Oct(v_c).normalize()
    plasma = PlasmaState(u, v)

    base_heating = 0.008
    modulation_amplitude = 1.0 / 3.0
    rmp_amplitude = 0.05  # rotating RMP perturbation strength

    # Three RMP directions at 120° in octonionic space
    # These map to the three imaginary octonion directions
    rmp_dirs = [
        Oct.unit(1),  # e₁ — 0°
        Oct.unit(2),  # e₂ — 120°
        Oct.unit(4),  # e₄ — 240° (Fano: 1,2,4 is a line)
    ]

    elm_count = 0
    pe_history = []
    overlap_history = []
    assoc_energy_history = []

    # Track non-associative branching energy
    total_assoc_energy = 0.0
    total_surplus = 0.0

    print(f"\n  {'Step':>6}  {'|u·v|':>8}  {'pe_ped':>8}  {'assoc_E':>10}  "
          f"{'surplus':>10}  {'Status':>15}")
    print(f"  {'-'*6}  {'-'*8}  {'-'*8}  {'-'*10}  "
          f"{'-'*10}  {'-'*15}")

    total_steps = n_cycles * COXETER_H
    for step in range(total_steps):
        step_rots = cycle_rots[step % COXETER_H]

        # Standard ouroboros gates
        for gl, rot in step_rots:
            plasma.u = (rot * plasma.u).normalize()
            plasma.v = (rot.conjugate() * plasma.v).normalize()

        # F-gate modulated heating
        coxeter_phase = 2 * np.pi * (step % COXETER_H) / COXETER_H
        modulation = 1.0 + modulation_amplitude * np.cos(coxeter_phase)
        heating = base_heating * modulation

        # COUNTER-ROTATING RMP: three directions at 120° phase
        for k, rmp_dir in enumerate(rmp_dirs):
            phase_k = coxeter_phase + 2 * np.pi * k / 3.0  # 120° separation
            rmp_angle = rmp_amplitude * np.sin(phase_k)
            rmp_rot = oct_exp(rmp_dir, rmp_angle)

            # Counter-rotation: u forward, v backward
            plasma.u = (rmp_rot * plasma.u).normalize()
            plasma.v = (rmp_rot.conjugate() * plasma.v).normalize()

        # Measure non-associative surplus:
        # The associator of the three RMP rotations measures the
        # octonionic volume not accessible through associative means
        rmp_rots_oct = [oct_exp(rmp_dirs[k], rmp_amplitude * np.sin(
            coxeter_phase + 2*np.pi*k/3)) for k in range(3)]
        assoc = associator(rmp_rots_oct[0], rmp_rots_oct[1], rmp_rots_oct[2])
        assoc_e = assoc.norm_sq
        total_assoc_energy += assoc_e
        assoc_energy_history.append(assoc_e)

        # Apply heating
        v_toward_u = Oct(plasma.u.c.copy())
        new_v = Oct(plasma.v.c + heating * v_toward_u.c).normalize()
        plasma.v = new_v

        pe = plasma.pedestal_pressure
        ov_mag = plasma.overlap
        pe_history.append(pe)
        overlap_history.append(ov_mag)

        status = ""

        # Check P-gate — but with counter-rotating RMP, the threshold
        # is approached differently (the RMP can bleed off pressure)
        if ov_mag**2 > P_GATE_THRESHOLD:
            elm_count += 1
            pe_pre = pe

            ov_val = plasma.u.dot(plasma.v)
            v_new_c = plasma.v.c - ov_val * plasma.u.c
            post_crash_overlap = ov_mag / 3.0
            v_reset = Oct(v_new_c).normalize()
            plasma.v = Oct(v_reset.c + post_crash_overlap * plasma.u.c).normalize()

            pe_post = plasma.pedestal_pressure
            ratio = pe_pre / max(pe_post, 1e-10)
            status = f"ELM #{elm_count}"

        # Track surplus: energy above what heating alone would produce
        expected_pe = (eps + step * base_heating * 0.5)**2  # rough linear heating estimate
        surplus = pe - min(expected_pe, P_GATE_THRESHOLD)
        if surplus > 0:
            total_surplus += surplus

        if step % 60 == 0 or status:
            print(f"  {step:>6}  {ov_mag:>8.4f}  {pe:>8.4f}  {assoc_e:>10.6f}  "
                  f"{total_surplus:>10.4f}  {status:>15}")

    pe_arr = np.array(pe_history)
    assoc_arr = np.array(assoc_energy_history)

    print(f"\n  REGIME C SUMMARY:")
    print(f"    Total ELMs: {elm_count}")
    print(f"    Mean pe_ped: {np.mean(pe_arr):.4f}")
    print(f"    Max pe_ped: {np.max(pe_arr):.4f}")
    print(f"    Mean |u·v|: {np.mean(overlap_history):.4f}")
    print(f"    Total associator energy: {total_assoc_energy:.6f}")
    print(f"    Mean associator energy/step: {np.mean(assoc_arr):.8f}")
    print(f"    Total surplus above classical: {total_surplus:.4f}")

    return pe_history, elm_count, overlap_history, assoc_energy_history


# ============================================================================
# REGIME D: FULL OCTONIONIC PUMP-AND-SELECT
# ============================================================================

def regime_D_pump_and_select(n_pump_cycles=30):
    """
    The full protocol from the zero-point harvest simulation,
    mapped to plasma parameters.

    Each ELM cycle IS one pump-and-select iteration:
    1. PUMP: heating builds pedestal (injects ε into Z₆₂)
    2. BRANCH: non-associative geometry creates multiple pedestal configurations
    3. SELECT: plasma naturally evolves to maximum pressure branch
    4. CRASH: ELM resets to Z₆₂ baseline
    5. REPEAT: next cycle begins from (slightly expanded) baseline

    We run 9 branching strategies simultaneously (as in the harvest sim)
    and track which branch the plasma would access.
    """
    print("\n" + "=" * 76)
    print("  REGIME D: FULL PUMP-AND-SELECT PROTOCOL")
    print("  Maps the zero-point harvest directly to plasma ELM cycles.")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()
    np.random.seed(42)

    eps_pump = 0.05  # perturbation per ELM cycle

    # The 9 branching strategies from the harvest simulation
    def left_seq(u, v, rots):
        for gl, rot in rots:
            u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
        return u, v

    def right_seq(u, v, rots):
        for gl, rot in rots:
            u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
        return u, v

    def sandwich(u, v, rots):
        for gl, rot in rots:
            u = ((rot * u) * rot.conjugate()).normalize()
            v = ((rot.conjugate() * v) * rot).normalize()
        return u, v

    def alternating(u, v, rots):
        for idx, (gl, rot) in enumerate(rots):
            if idx % 2 == 0:
                u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
            else:
                u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
        return u, v

    def reverse(u, v, rots):
        for gl, rot in reversed(rots):
            u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
        return u, v

    def left_comp(u, v, rots):
        composed = Oct.unit(0)
        for gl, rot in rots:
            composed = rot * composed
        u = (composed * u).normalize(); v = (composed.conjugate() * v).normalize()
        return u, v

    def right_comp(u, v, rots):
        composed = Oct.unit(0)
        for gl, rot in rots:
            composed = rot * composed
        u = (u * composed).normalize(); v = (v * composed.conjugate()).normalize()
        return u, v

    def pairwise_L(u, v, rots):
        rot_list = [rot for gl, rot in rots]
        idx = 0
        while idx < len(rot_list) - 1:
            pair = rot_list[idx] * rot_list[idx+1]
            u = (pair * u).normalize(); v = (pair.conjugate() * v).normalize()
            idx += 2
        if idx < len(rot_list):
            u = (rot_list[idx] * u).normalize()
            v = (rot_list[idx].conjugate() * v).normalize()
        return u, v

    def pairwise_R(u, v, rots):
        rot_list = [rot for gl, rot in rots]
        idx = 0
        while idx < len(rot_list) - 1:
            pair = rot_list[idx] * rot_list[idx+1]
            u = (u * pair).normalize(); v = (v * pair.conjugate()).normalize()
            idx += 2
        if idx < len(rot_list):
            u = (u * rot_list[idx]).normalize()
            v = (v * rot_list[idx].conjugate()).normalize()
        return u, v

    strategies = [
        ('left_seq', left_seq), ('right_seq', right_seq),
        ('sandwich', sandwich), ('alternating', alternating),
        ('reverse', reverse), ('left_comp', left_comp),
        ('right_comp', right_comp), ('pairwise_L', pairwise_L),
        ('pairwise_R', pairwise_R),
    ]

    # Initialize at zero point
    u_current = Oct.unit(0)
    v_c = np.zeros(8); v_c[7] = 1.0
    v_current = Oct(v_c).normalize()

    total_injected = 0.0
    total_extracted = 0.0
    pe_max_history = []
    gain_history = []
    sandwich_overlap = []

    print(f"\n  Pump energy per cycle: ε = {eps_pump} (E = {eps_pump**2:.6f})")
    print(f"  Strategies: {len(strategies)}")
    print(f"  Protocol: pump → branch (9 strategies) → select max → ELM reset → repeat")

    print(f"\n  {'Cycle':>6}  {'E_inject':>10}  {'E_max':>10}  {'E_sandwich':>12}  "
          f"{'Gain':>8}  {'Σ_gain':>10}  {'Best strat':>15}")
    print(f"  {'-'*6}  {'-'*10}  {'-'*10}  {'-'*12}  "
          f"{'-'*8}  {'-'*10}  {'-'*15}")

    for cyc in range(n_pump_cycles):
        # PUMP: perturb v toward u by ε
        v_toward_u = Oct(u_current.c.copy())
        v_orth = Oct(v_current.c.copy())
        new_v_c = eps_pump * v_toward_u.c + np.sqrt(1 - eps_pump**2) * v_orth.c
        v_pumped = Oct(new_v_c).normalize()

        e_injected = u_current.dot(v_pumped) ** 2
        total_injected += e_injected

        # BRANCH: evolve through one full ouroboros cycle with each strategy
        best_energy = -1
        best_u, best_v = None, None
        best_name = ""
        sandwich_e = 0.0

        for strat_name, strat_fn in strategies:
            u_test = Oct(u_current.c.copy())
            v_test = Oct(v_pumped.c.copy())

            for step_rots in cycle_rots:
                u_test, v_test = strat_fn(u_test, v_test, step_rots)
                u_test = u_test.normalize()
                v_test = v_test.normalize()

            e_branch = u_test.dot(v_test) ** 2

            if strat_name == 'sandwich':
                sandwich_e = e_branch

            if e_branch > best_energy:
                best_energy = e_branch
                best_u = u_test
                best_v = v_test
                best_name = strat_name

        # SELECT: take the maximum energy branch
        total_extracted += best_energy
        pe_max_history.append(best_energy)
        sandwich_overlap.append(np.sqrt(sandwich_e))

        # CRASH (ELM reset): re-center toward zero point
        overlap = best_u.dot(best_v)
        v_new_c = best_v.c - overlap * best_u.c
        v_new = Oct(v_new_c).normalize()

        u_current = best_u
        v_current = v_new

        gain = total_extracted / max(total_injected, 1e-20)
        gain_history.append(gain)

        print(f"  {cyc+1:>6}  {e_injected:>10.6f}  {best_energy:>10.6f}  "
              f"{sandwich_e:>12.6f}  {gain:>8.2f}  {total_extracted:>10.4f}  "
              f"{best_name:>15}")

    # Summary
    print(f"\n  REGIME D SUMMARY:")
    print(f"    Total energy injected:  {total_injected:.6f}")
    print(f"    Total energy extracted: {total_extracted:.6f}")
    print(f"    Net surplus:            {total_extracted - total_injected:+.6f}")
    print(f"    Overall gain:           {total_extracted / max(total_injected, 1e-20):.2f}×")
    print(f"    Mean sandwich |u·v|:    {np.mean(sandwich_overlap):.4f} (zero-point maintenance)")

    # The sandwich strategy should maintain |u·v| ≈ ε throughout
    sand_std = np.std(sandwich_overlap)
    print(f"    Sandwich |u·v| std:     {sand_std:.6f}")
    if sand_std < eps_pump * 0.5:
        print(f"    → Sandwich HOLDS the zero point (std << ε)")
        print(f"      This IS the perfectly balanced counter-rotation")

    return pe_max_history, gain_history, sandwich_overlap


# ============================================================================
# REGIME E: ALTERNATING FANO BIAS (MATTER/ANTIMATTER CYCLING)
# ============================================================================

def regime_E_alternating_fano(n_cycles=50):
    """
    Alternating forward/inverse Fano orientation at the Coxeter frequency.

    First 6 Coxeter steps: forward bias (u rotated MORE, v rotated LESS)
    Last 6 Coxeter steps: inverse bias (v rotated MORE, u rotated LESS)

    This maximizes the non-associativity between the two half-cycles
    because the gate ordering REVERSES at the midpoint — crossing
    Fano lines in opposite orientations.

    The matter/antimatter cycling pumps energy into the transverse
    (non-Fano) directions where the geometric surplus lives.
    """
    print("\n" + "=" * 76)
    print("  REGIME E: ALTERNATING FANO BIAS (MATTER/ANTIMATTER CYCLING)")
    print("  Forward bias for 6 steps, inverse bias for 6 steps.")
    print("  Maximizes non-associative crossing between Fano orientations.")
    print("=" * 76)

    cycle_rots = get_cycle_rotations()

    eps = 0.15
    u = Oct.unit(0)
    v_c = np.zeros(8); v_c[0] = eps; v_c[7] = np.sqrt(1 - eps**2)
    v = Oct(v_c).normalize()
    plasma = PlasmaState(u, v)

    base_heating = 0.008
    modulation_amplitude = 1.0 / 3.0
    rmp_amplitude = 0.05

    # All 7 Fano lines as directed triples
    fano_forward = [
        (1, 2, 4), (2, 3, 5), (3, 4, 6), (4, 5, 7),
        (5, 6, 1), (6, 7, 2), (7, 1, 3),
    ]

    elm_count = 0
    pe_history = []
    overlap_history = []
    assoc_energy_history = []
    total_assoc_energy = 0.0

    print(f"\n  {'Step':>6}  {'|u.v|':>8}  {'pe_ped':>8}  {'assoc_E':>10}  "
          f"{'bias':>8}  {'Status':>15}")
    print(f"  {'-'*6}  {'-'*8}  {'-'*8}  {'-'*10}  "
          f"{'-'*8}  {'-'*15}")

    total_steps = n_cycles * COXETER_H
    for step in range(total_steps):
        coxeter_step = step % COXETER_H  # 0-11 within cycle
        step_rots = cycle_rots[coxeter_step]

        # Determine bias: forward (0-5) or inverse (6-11)
        if coxeter_step < 6:
            bias = 'forward'
            bias_factor_u = 1.5   # u gets stronger rotation
            bias_factor_v = 0.5   # v gets weaker
        else:
            bias = 'inverse'
            bias_factor_u = 0.5   # u gets weaker
            bias_factor_v = 1.5   # v gets stronger

        # Apply ouroboros gates with bias
        for gl, rot in step_rots:
            # Scale rotation angle by bias factor
            # Extract angle from rotation octonion
            rot_angle = np.arccos(np.clip(rot.c[0], -1, 1))

            rot_u = oct_exp(Oct(np.concatenate([[0], rot.c[1:]])),
                           rot_angle * bias_factor_u)
            rot_v = oct_exp(Oct(np.concatenate([[0], rot.c[1:]])),
                           rot_angle * bias_factor_v)

            plasma.u = (rot_u * plasma.u).normalize()
            plasma.v = (rot_v.conjugate() * plasma.v).normalize()

        # F-gate modulated heating
        coxeter_phase = 2 * np.pi * coxeter_step / COXETER_H
        modulation = 1.0 + modulation_amplitude * np.cos(coxeter_phase)
        heating = base_heating * modulation

        # RMP with Fano line cycling:
        # Each step uses a DIFFERENT Fano line (7 lines, 12 steps = cycles through)
        fano_idx = coxeter_step % 7
        i, j, k = fano_forward[fano_idx]

        # Forward Fano: rotate in e_i, e_j, e_k directions sequentially
        if bias == 'forward':
            # Forward orientation: i -> j -> k
            dirs = [Oct.unit(i), Oct.unit(j), Oct.unit(k)]
        else:
            # Inverse orientation: k -> j -> i (reversed Fano line)
            dirs = [Oct.unit(k), Oct.unit(j), Oct.unit(i)]

        for d_idx, rmp_dir in enumerate(dirs):
            phase_d = coxeter_phase + 2 * np.pi * d_idx / 3.0
            rmp_angle = rmp_amplitude * np.sin(phase_d)
            rmp_rot = oct_exp(rmp_dir, rmp_angle)
            plasma.u = (rmp_rot * plasma.u).normalize()
            plasma.v = (rmp_rot.conjugate() * plasma.v).normalize()

        # Measure non-associativity: use the CROSS between consecutive
        # Fano lines (this is where non-associativity is maximal)
        if coxeter_step > 0:
            prev_fano = fano_forward[(coxeter_step - 1) % 7]
            curr_fano = fano_forward[fano_idx]
            # Associator of elements from consecutive Fano lines
            a = Oct.unit(prev_fano[0])
            b = Oct.unit(curr_fano[1])
            c = plasma.u
            assoc = associator(a, b, c)
            assoc_e = assoc.norm_sq
        else:
            assoc_e = 0.0

        total_assoc_energy += assoc_e
        assoc_energy_history.append(assoc_e)

        # Apply heating
        v_toward_u = Oct(plasma.u.c.copy())
        new_v = Oct(plasma.v.c + heating * v_toward_u.c).normalize()
        plasma.v = new_v

        pe = plasma.pedestal_pressure
        ov_mag = plasma.overlap
        pe_history.append(pe)
        overlap_history.append(ov_mag)

        status = ""

        # P-gate check
        if ov_mag**2 > P_GATE_THRESHOLD:
            elm_count += 1
            ov_val = plasma.u.dot(plasma.v)
            v_new_c = plasma.v.c - ov_val * plasma.u.c
            post_crash_overlap = ov_mag / 3.0
            v_reset = Oct(v_new_c).normalize()
            plasma.v = Oct(v_reset.c + post_crash_overlap * plasma.u.c).normalize()
            status = f"ELM #{elm_count}"

        if step % 60 == 0 or status:
            print(f"  {step:>6}  {ov_mag:>8.4f}  {pe:>8.4f}  {assoc_e:>10.6f}  "
                  f"{bias:>8}  {status:>15}")

    pe_arr = np.array(pe_history)
    assoc_arr = np.array(assoc_energy_history)

    print(f"\n  REGIME E SUMMARY:")
    print(f"    Total ELMs: {elm_count}")
    print(f"    Mean pe_ped: {np.mean(pe_arr):.4f}")
    print(f"    Max pe_ped: {np.max(pe_arr):.4f}")
    print(f"    Mean |u.v|: {np.mean(overlap_history):.4f}")
    print(f"    Total associator energy: {total_assoc_energy:.6f}")
    print(f"    Mean associator energy/step: {np.mean(assoc_arr):.8f}")

    # Compare forward vs inverse half-cycle associator energy
    fwd_assoc = [assoc_energy_history[s] for s in range(len(assoc_energy_history))
                 if (s % COXETER_H) < 6]
    inv_assoc = [assoc_energy_history[s] for s in range(len(assoc_energy_history))
                 if (s % COXETER_H) >= 6]

    if fwd_assoc and inv_assoc:
        print(f"    Forward half-cycle mean assoc: {np.mean(fwd_assoc):.8f}")
        print(f"    Inverse half-cycle mean assoc: {np.mean(inv_assoc):.8f}")
        ratio = np.mean(inv_assoc) / max(np.mean(fwd_assoc), 1e-20)
        print(f"    Inverse/Forward ratio: {ratio:.4f}")

    return pe_history, elm_count, overlap_history, assoc_energy_history


# ============================================================================
# REGIME F: FULL 7-FANO PUMP-AND-SELECT (MATTER/ANTIMATTER HARVEST)
# ============================================================================

def regime_F_fano_pump_select(n_pump_cycles=30):
    """
    Like Regime D but with BOTH forward and inverse Fano orientations
    as separate branching strategies.

    9 original strategies x 2 orientations = 18 branches per cycle.
    The inverse-Fano branches explore the antimatter sector of the
    octonionic state space.

    Key question: do inverse-Fano branches yield HIGHER energy than
    forward-only? If so, the antimatter channel adds surplus.
    """
    print("\n" + "=" * 76)
    print("  REGIME F: FANO PUMP-AND-SELECT (FORWARD + INVERSE)")
    print("  18 branches: 9 strategies x 2 Fano orientations.")
    print("  Tests whether inverse (antimatter) channel adds surplus.")
    print("=" * 76)

    cycle_rots_fwd = get_cycle_rotations()

    # Build INVERSE cycle rotations: reverse gate order within each step
    # and conjugate the rotation (e_i -> -e_i in imaginary part)
    cycle_rots_inv = []
    for step_rots in cycle_rots_fwd:
        inv_rots = []
        for gl, rot in reversed(step_rots):
            # Inverse: conjugate rotation direction
            inv_rot = rot.conjugate()
            inv_rots.append((gl + '_inv', inv_rot))
        cycle_rots_inv.append(inv_rots)

    np.random.seed(42)
    eps_pump = 0.05

    def left_seq(u, v, rots):
        for gl, rot in rots:
            u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
        return u, v

    def right_seq(u, v, rots):
        for gl, rot in rots:
            u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
        return u, v

    def sandwich(u, v, rots):
        for gl, rot in rots:
            u = ((rot * u) * rot.conjugate()).normalize()
            v = ((rot.conjugate() * v) * rot).normalize()
        return u, v

    def alternating(u, v, rots):
        for idx, (gl, rot) in enumerate(rots):
            if idx % 2 == 0:
                u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
            else:
                u = (u * rot).normalize(); v = (v * rot.conjugate()).normalize()
        return u, v

    def reverse_strat(u, v, rots):
        for gl, rot in reversed(rots):
            u = (rot * u).normalize(); v = (rot.conjugate() * v).normalize()
        return u, v

    def left_comp(u, v, rots):
        composed = Oct.unit(0)
        for gl, rot in rots:
            composed = rot * composed
        u = (composed * u).normalize(); v = (composed.conjugate() * v).normalize()
        return u, v

    def right_comp(u, v, rots):
        composed = Oct.unit(0)
        for gl, rot in rots:
            composed = rot * composed
        u = (u * composed).normalize(); v = (v * composed.conjugate()).normalize()
        return u, v

    def pairwise_L(u, v, rots):
        rot_list = [rot for gl, rot in rots]
        idx = 0
        while idx < len(rot_list) - 1:
            pair = rot_list[idx] * rot_list[idx+1]
            u = (pair * u).normalize(); v = (pair.conjugate() * v).normalize()
            idx += 2
        if idx < len(rot_list):
            u = (rot_list[idx] * u).normalize()
            v = (rot_list[idx].conjugate() * v).normalize()
        return u, v

    def pairwise_R(u, v, rots):
        rot_list = [rot for gl, rot in rots]
        idx = 0
        while idx < len(rot_list) - 1:
            pair = rot_list[idx] * rot_list[idx+1]
            u = (u * pair).normalize(); v = (v * pair.conjugate()).normalize()
            idx += 2
        if idx < len(rot_list):
            u = (u * rot_list[idx]).normalize()
            v = (v * rot_list[idx].conjugate()).normalize()
        return u, v

    base_strategies = [
        ('left_seq', left_seq), ('right_seq', right_seq),
        ('sandwich', sandwich), ('alternating', alternating),
        ('reverse', reverse_strat), ('left_comp', left_comp),
        ('right_comp', right_comp), ('pairwise_L', pairwise_L),
        ('pairwise_R', pairwise_R),
    ]

    # Initialize at zero point
    u_current = Oct.unit(0)
    v_c = np.zeros(8); v_c[7] = 1.0
    v_current = Oct(v_c).normalize()

    total_injected = 0.0
    total_extracted = 0.0
    fwd_wins = 0
    inv_wins = 0
    pe_max_history = []
    gain_history = []

    # Track forward vs inverse energy
    fwd_energy_total = 0.0
    inv_energy_total = 0.0

    print(f"\n  Pump: eps = {eps_pump}, Branches: {len(base_strategies)*2} "
          f"(9 fwd + 9 inv)")

    print(f"\n  {'Cyc':>4}  {'E_inj':>8}  {'E_fwd':>8}  {'E_inv':>8}  "
          f"{'E_best':>8}  {'Winner':>10}  {'Gain':>8}  {'Best':>15}")
    print(f"  {'-'*4}  {'-'*8}  {'-'*8}  {'-'*8}  "
          f"{'-'*8}  {'-'*10}  {'-'*8}  {'-'*15}")

    for cyc in range(n_pump_cycles):
        # PUMP
        v_toward_u = Oct(u_current.c.copy())
        v_orth = Oct(v_current.c.copy())
        new_v_c = eps_pump * v_toward_u.c + np.sqrt(1 - eps_pump**2) * v_orth.c
        v_pumped = Oct(new_v_c).normalize()
        e_injected = u_current.dot(v_pumped) ** 2
        total_injected += e_injected

        # BRANCH: 9 strategies x 2 orientations = 18 branches
        best_energy = -1
        best_u, best_v = None, None
        best_name = ""
        best_fwd_energy = -1
        best_inv_energy = -1

        for strat_name, strat_fn in base_strategies:
            # Forward Fano
            u_test = Oct(u_current.c.copy())
            v_test = Oct(v_pumped.c.copy())
            for step_rots in cycle_rots_fwd:
                u_test, v_test = strat_fn(u_test, v_test, step_rots)
                u_test = u_test.normalize(); v_test = v_test.normalize()
            e_fwd = u_test.dot(v_test) ** 2
            best_fwd_energy = max(best_fwd_energy, e_fwd)

            if e_fwd > best_energy:
                best_energy = e_fwd
                best_u = u_test; best_v = v_test
                best_name = strat_name + '_fwd'

            # Inverse Fano
            u_test = Oct(u_current.c.copy())
            v_test = Oct(v_pumped.c.copy())
            for step_rots in cycle_rots_inv:
                u_test, v_test = strat_fn(u_test, v_test, step_rots)
                u_test = u_test.normalize(); v_test = v_test.normalize()
            e_inv = u_test.dot(v_test) ** 2
            best_inv_energy = max(best_inv_energy, e_inv)

            if e_inv > best_energy:
                best_energy = e_inv
                best_u = u_test; best_v = v_test
                best_name = strat_name + '_inv'

        fwd_energy_total += best_fwd_energy
        inv_energy_total += best_inv_energy

        if '_inv' in best_name:
            inv_wins += 1
            winner = 'INVERSE'
        else:
            fwd_wins += 1
            winner = 'forward'

        total_extracted += best_energy
        pe_max_history.append(best_energy)

        # ELM reset
        overlap = best_u.dot(best_v)
        v_new_c = best_v.c - overlap * best_u.c
        v_new = Oct(v_new_c).normalize()
        u_current = best_u
        v_current = v_new

        gain = total_extracted / max(total_injected, 1e-20)
        gain_history.append(gain)

        print(f"  {cyc+1:>4}  {e_injected:>8.4f}  {best_fwd_energy:>8.4f}  "
              f"{best_inv_energy:>8.4f}  {best_energy:>8.4f}  {winner:>10}  "
              f"{gain:>8.1f}  {best_name:>15}")

    # Summary
    print(f"\n  REGIME F SUMMARY:")
    print(f"    Total injected:   {total_injected:.6f}")
    print(f"    Total extracted:  {total_extracted:.6f}")
    print(f"    Overall gain:     {total_extracted / max(total_injected, 1e-20):.1f}x")
    print(f"    Forward wins:     {fwd_wins}/{n_pump_cycles}")
    print(f"    Inverse wins:     {inv_wins}/{n_pump_cycles}")
    print(f"    Fwd total energy: {fwd_energy_total:.4f}")
    print(f"    Inv total energy: {inv_energy_total:.4f}")
    inv_surplus = inv_energy_total - fwd_energy_total
    print(f"    Inverse surplus:  {inv_surplus:+.4f} "
          f"({'ANTIMATTER ADDS' if inv_surplus > 0 else 'no antimatter surplus'})")

    return pe_max_history, gain_history, fwd_wins, inv_wins, fwd_energy_total, inv_energy_total


# ============================================================================
# COMPARISON
# ============================================================================

def compare_regimes():
    """Run all regimes and compare."""
    print("\n" + "=" * 76)
    print("  CROSS-REGIME COMPARISON")
    print("=" * 76)

    # Regime A
    pe_A, elms_A, ov_A = regime_A_free_evolution(n_cycles=30)

    # Regime B
    pe_B, elms_B, ov_B = regime_B_fgate_modulation(n_cycles=30)

    # Regime C
    pe_C, elms_C, ov_C, assoc_C = regime_C_counter_rotating(n_cycles=30)

    # Regime D
    pe_D, gain_D, sandwich_D = regime_D_pump_and_select(n_pump_cycles=30)

    # Regime E
    pe_E, elms_E, ov_E, assoc_E = regime_E_alternating_fano(n_cycles=30)

    # Regime F
    pe_F, gain_F, fwd_wins, inv_wins, fwd_E_total, inv_E_total = \
        regime_F_fano_pump_select(n_pump_cycles=30)

    # Summary table
    print("\n" + "=" * 76)
    print("  FINAL COMPARISON")
    print("=" * 76)

    pe_A_arr = np.array(pe_A)
    pe_B_arr = np.array(pe_B)
    pe_C_arr = np.array(pe_C)
    pe_E_arr = np.array(pe_E)

    print(f"\n  {'Regime':>35}  {'ELMs':>6}  {'Mean pe':>8}  {'Max pe':>8}  {'Mean |u.v|':>10}")
    print(f"  {'-'*35}  {'-'*6}  {'-'*8}  {'-'*8}  {'-'*10}")
    print(f"  {'A: Free evolution':>35}  {len(elms_A):>6}  {np.mean(pe_A_arr):>8.4f}  "
          f"{np.max(pe_A_arr):>8.4f}  {np.mean(ov_A):>10.4f}")
    print(f"  {'B: F-gate modulation':>35}  {elms_B:>6}  {np.mean(pe_B_arr):>8.4f}  "
          f"{np.max(pe_B_arr):>8.4f}  {np.mean(ov_B):>10.4f}")
    print(f"  {'C: Counter-rotating RMP':>35}  {elms_C:>6}  {np.mean(pe_C_arr):>8.4f}  "
          f"{np.max(pe_C_arr):>8.4f}  {np.mean(ov_C):>10.4f}")
    print(f"  {'D: Pump-and-select (fwd only)':>35}  {'N/A':>6}  {'N/A':>8}  "
          f"{'N/A':>8}  {np.mean(sandwich_D):>10.4f}")
    print(f"  {'E: Alternating Fano bias':>35}  {elms_E:>6}  {np.mean(pe_E_arr):>8.4f}  "
          f"{np.max(pe_E_arr):>8.4f}  {np.mean(ov_E):>10.4f}")
    print(f"  {'F: Fano pump-select (fwd+inv)':>35}  {'N/A':>6}  {'N/A':>8}  "
          f"{'N/A':>8}  {'N/A':>10}")

    print(f"\n  PUMP-AND-SELECT COMPARISON:")
    print(f"    Regime D (forward only):     {gain_D[-1]:.1f}x gain")
    print(f"    Regime F (forward + inverse): {gain_F[-1]:.1f}x gain")
    enhancement = gain_F[-1] / max(gain_D[-1], 0.01)
    print(f"    Antimatter enhancement:       {enhancement:.2f}x")

    print(f"\n  FANO ORIENTATION STATISTICS (Regime F):")
    print(f"    Forward wins:  {fwd_wins}/30 cycles")
    print(f"    Inverse wins:  {inv_wins}/30 cycles")
    print(f"    Fwd energy:    {fwd_E_total:.4f}")
    print(f"    Inv energy:    {inv_E_total:.4f}")
    if inv_E_total > fwd_E_total:
        print(f"    --> INVERSE (antimatter) CHANNEL YIELDS MORE ENERGY")
        print(f"        Surplus: {inv_E_total - fwd_E_total:.4f} "
              f"({(inv_E_total/fwd_E_total - 1)*100:.1f}% above forward)")
    else:
        print(f"    --> Forward channel dominates "
              f"({(fwd_E_total/inv_E_total - 1)*100:.1f}% above inverse)")

    print(f"\n  ASSOCIATOR ENERGY (non-associativity measure):")
    assoc_C_arr = np.array(assoc_C)
    assoc_E_arr = np.array(assoc_E)
    print(f"    Regime C (symmetric counter-rot):   {np.sum(assoc_C_arr):.6f}")
    print(f"    Regime E (alternating Fano bias):   {np.sum(assoc_E_arr):.6f}")
    if np.sum(assoc_E_arr) > np.sum(assoc_C_arr) * 1.1:
        print(f"    --> Alternating bias INCREASES non-associative energy by "
              f"{np.sum(assoc_E_arr)/max(np.sum(assoc_C_arr), 1e-20):.1f}x")

    # Interpretation
    print(f"\n  INTERPRETATION:")
    print(f"    A: Standard H-mode. Builds, crashes, repeats.")
    print(f"    B: F-gate modulates heating at h=12.")
    print(f"    C: Counter-rotating RMP (symmetric).")
    print(f"    D: Pump-and-select, forward Fano only. {gain_D[-1]:.0f}x gain.")
    print(f"    E: Alternating forward/inverse bias at h=12 midpoint.")
    print(f"       Matter/antimatter cycling through Fano plane.")
    print(f"    F: Pump-and-select with BOTH Fano orientations.")
    print(f"       Tests whether inverse channel adds accessible volume.")

    return {
        'A': {'pe': pe_A, 'elms': elms_A, 'overlap': ov_A},
        'B': {'pe': pe_B, 'elms': elms_B, 'overlap': ov_B},
        'C': {'pe': pe_C, 'elms': elms_C, 'overlap': ov_C, 'assoc': assoc_C},
        'D': {'pe_max': pe_D, 'gain': gain_D, 'sandwich': sandwich_D},
        'E': {'pe': pe_E, 'elms': elms_E, 'overlap': ov_E, 'assoc': assoc_E},
        'F': {'pe_max': pe_F, 'gain': gain_F, 'fwd_wins': fwd_wins,
              'inv_wins': inv_wins},
    }


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 76)
    print("  COUNTER-ROTATING PLASMA SIMULATION")
    print("  Merkabit Z62 Tunnel with Octonionic Boundary Conditions")
    print("=" * 76)
    print(f"  Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  P-gate threshold (ELM): |u.v|^2 > {P_GATE_THRESHOLD:.4f}")
    print(f"  Zero point: |u.v|^2 = {ZERO_POINT:.4f}")
    print(f"  Predicted pe_max/pe_min = {P_GATE_THRESHOLD/ZERO_POINT:.1f}")
    print()

    t0 = time.time()
    results = compare_regimes()
    elapsed = time.time() - t0

    print(f"\n  Completed in {elapsed:.1f} seconds")
    print("=" * 76)


if __name__ == "__main__":
    main()
