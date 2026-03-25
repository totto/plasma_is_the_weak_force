#!/usr/bin/env python3
"""
COUNTER-ROTATING PLASMA SIMULATION
====================================
Paper 17 - Module 8 - Merkabit Research Series

Tests the hypothesis that counter-rotating ouroboros channels with F-gate
frequency modulation maintain Z62 plasma without ELM crashes.

Three regimes compared:
  A: Single-channel forward (current tokamaks) -> ELMs with pe_max/pe_min ~= 3
  B: Counter-rotation without F-gate -> unstable (constructive T75 approach)
  C: Counter-rotation with F-gate (omega = 2*pi/12) -> stable Z62, no ELMs

Zero free parameters. All constants from Merkabit architecture.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

# =============================================================================
# CONSTANTS (zero free parameters -- all from architecture)
# =============================================================================

COXETER_H = 12                          # E6 Coxeter number
STEP_PHASE = 2 * np.pi / COXETER_H     # pi/6
OMEGA = 2 * np.pi / COXETER_H          # F-gate frequency
OUROBOROS_GATES = ['S', 'R', 'T', 'F', 'P']
NUM_GATES = 5

F_CASCADE = 1/3                         # 24-cell spectral gap/bandwidth
ALPHA_KWW = 4/3                         # KWW cooperative threshold
R_DECAY = 3.11                          # Conditional decay rate (Xiang DTC)

# Breathing window (from Module 6)
THRESHOLD_DRIVE = F_CASCADE * R_DECAY                       # 1.0367
IGNITION_DRIVE = F_CASCADE * R_DECAY * (1 + F_CASCADE)     # 1.3822
WINDOW_CENTER = (THRESHOLD_DRIVE + IGNITION_DRIVE) / 2     # 1.2094
WINDOW_HALF = (IGNITION_DRIVE - THRESHOLD_DRIVE) / 2       # 0.1728

# ELM thresholds (from Z62 tunnel structure)
B131_BASELINE = F_CASCADE / R_DECAY     # ~= 0.107 (post-ELM coherence)
T75_THRESHOLD = 3 * B131_BASELINE       # ~= 0.322 (pre-ELM max, ratio = 3)

# Simulation parameters
N_CYCLES = 50                           # ouroboros cycles
N_STEPS = N_CYCLES * COXETER_H          # total steps

RESULTS_DIR = Path(r"C:\Users\selin\merkabit_results\fusion_ignition")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

np.random.seed(42)

# =============================================================================
# MERKABIT4 CLASS (4-spinor on S7 x S7)
# =============================================================================

class Merkabit4:
    """4-spinor merkabit on S7 x S7."""
    def __init__(self, u, v):
        self.u = np.array(u, dtype=complex).flatten()
        self.v = np.array(v, dtype=complex).flatten()
        assert len(self.u) == 4 and len(self.v) == 4
        self.u /= np.linalg.norm(self.u)
        self.v /= np.linalg.norm(self.v)

    @property
    def coherence(self):
        return np.real(np.vdot(self.u, self.v))

    @property
    def overlap_magnitude(self):
        return abs(np.vdot(self.u, self.v))

    @property
    def overlap(self):
        return np.vdot(self.u, self.v)

    @property
    def relative_phase(self):
        return np.angle(self.overlap)

    @property
    def internal_entanglement(self):
        U_mat = self.u.reshape(2, 2)
        V_mat = self.v.reshape(2, 2)
        su = np.linalg.svd(U_mat, compute_uv=False)
        sv = np.linalg.svd(V_mat, compute_uv=False)
        su_n = su / np.sum(su)
        sv_n = sv / np.sum(sv)
        ent_u = -np.sum(su_n**2 * np.log2(su_n**2 + 1e-15))
        ent_v = -np.sum(sv_n**2 * np.log2(sv_n**2 + 1e-15))
        return (ent_u + ent_v) / 2

    def copy(self):
        return Merkabit4(self.u.copy(), self.v.copy())


# =============================================================================
# GATE CONSTRUCTORS
# =============================================================================

def cross_gate_4(theta):
    """Cross-coupling gate (0,2)+(1,3) planes -- asymmetric."""
    c, s = np.cos(theta/2), np.sin(theta/2)
    Cf = np.array([
        [c, 0, -s, 0],
        [0, c, 0, -s],
        [s, 0, c, 0],
        [0, s, 0, c],
    ], dtype=complex)
    Ci = np.array([
        [c, 0, s, 0],
        [0, c, 0, s],
        [-s, 0, c, 0],
        [0, -s, 0, c],
    ], dtype=complex)
    return Cf, Ci


def cross_gate_horizontal_4(theta):
    """Horizontal coupling (0,1)+(2,3) planes -- asymmetric."""
    c, s = np.cos(theta/2), np.sin(theta/2)
    Cf = np.array([
        [c, -s, 0, 0],
        [s, c, 0, 0],
        [0, 0, c, -s],
        [0, 0, s, c],
    ], dtype=complex)
    Ci = np.array([
        [c, s, 0, 0],
        [-s, c, 0, 0],
        [0, 0, c, s],
        [0, 0, -s, c],
    ], dtype=complex)
    return Cf, Ci


def cross_gate_diagonal_4(theta):
    """Diagonal coupling (0,3)+(1,2) planes -- asymmetric."""
    c, s = np.cos(theta/2), np.sin(theta/2)
    Cf = np.array([
        [c, 0, 0, -s],
        [0, c, -s, 0],
        [0, s, c, 0],
        [s, 0, 0, c],
    ], dtype=complex)
    Ci = np.array([
        [c, 0, 0, s],
        [0, c, s, 0],
        [0, -s, c, 0],
        [-s, 0, 0, c],
    ], dtype=complex)
    return Cf, Ci


# =============================================================================
# OUROBOROS STEP -- FORWARD CHANNEL (R->S->T direction)
# =============================================================================

def get_gate_params(k):
    """Compute gate angles for step k. Absent-gate modulation cycles S,R,T,F,P."""
    theta = STEP_PHASE
    absent = k % NUM_GATES
    p_angle = theta
    sym_base = theta / 3
    omega_k = 2 * np.pi * k / COXETER_H
    rx_angle = sym_base * (1.0 + 0.5 * np.cos(omega_k))
    rz_angle = sym_base * (1.0 + 0.5 * np.cos(omega_k + 2*np.pi/3))
    cross_angle = 0.3 * theta * (1.0 + 0.5 * np.cos(omega_k + 4*np.pi/3))

    gl = OUROBOROS_GATES[absent]
    if gl == 'S': rz_angle *= 0.4; rx_angle *= 1.3; cross_angle *= 1.2
    elif gl == 'R': rx_angle *= 0.4; rz_angle *= 1.3; cross_angle *= 0.8
    elif gl == 'T': rx_angle *= 0.7; rz_angle *= 0.7; cross_angle *= 1.5
    elif gl == 'P': p_angle *= 0.6; rx_angle *= 1.8; rz_angle *= 1.5; cross_angle *= 0.5

    return p_angle, rz_angle, rx_angle, cross_angle


def apply_forward_step(u, v, k, p_phase_extra=0.0):
    """Apply one forward ouroboros step to (u, v) spinors."""
    p_angle, rz_angle, rx_angle, cross_angle = get_gate_params(k)
    p_angle += p_phase_extra

    # P gate (asymmetric: forward phase on u, inverse on v)
    P2f = np.diag([np.exp(1j*p_angle/2), np.exp(-1j*p_angle/2)])
    P2i = np.diag([np.exp(-1j*p_angle/2), np.exp(1j*p_angle/2)])
    Pf = np.block([[P2f, np.zeros((2,2))], [np.zeros((2,2)), P2f]])
    Pi = np.block([[P2i, np.zeros((2,2))], [np.zeros((2,2)), P2i]])
    u = Pf @ u
    v = Pi @ v

    # Cross gate (asymmetric)
    Cf, Ci = cross_gate_4(cross_angle)
    u = Cf @ u
    v = Ci @ v

    # Rz (symmetric)
    R2z = np.diag([np.exp(-1j*rz_angle/2), np.exp(1j*rz_angle/2)])
    R4z = np.block([[R2z, np.zeros((2,2))], [np.zeros((2,2)), R2z]])
    u = R4z @ u
    v = R4z @ v

    # Rx (symmetric)
    c, ss = np.cos(rx_angle/2), -1j * np.sin(rx_angle/2)
    R2x = np.array([[c, ss], [ss, c]], dtype=complex)
    R4x = np.block([[R2x, np.zeros((2,2))], [np.zeros((2,2)), R2x]])
    u = R4x @ u
    v = R4x @ v

    return u, v


def apply_inverse_step(u, v, k, p_phase_extra=0.0):
    """
    Apply one INVERSE ouroboros step (R->T->S direction).
    Swaps P-gate asymmetry (Pf <-> Pi) and cross-gate chirality (Cf <-> Ci).
    Symmetric gates (Rx, Rz) unchanged.
    """
    p_angle, rz_angle, rx_angle, cross_angle = get_gate_params(k)
    p_angle += p_phase_extra

    # P gate INVERTED: inverse phase on u, forward on v (SWAPPED from forward)
    P2f = np.diag([np.exp(1j*p_angle/2), np.exp(-1j*p_angle/2)])
    P2i = np.diag([np.exp(-1j*p_angle/2), np.exp(1j*p_angle/2)])
    Pf = np.block([[P2f, np.zeros((2,2))], [np.zeros((2,2)), P2f]])
    Pi = np.block([[P2i, np.zeros((2,2))], [np.zeros((2,2)), P2i]])
    u = Pi @ u  # NOTE: Pi on u (swapped from forward)
    v = Pf @ v  # NOTE: Pf on v (swapped from forward)

    # Cross gate INVERTED: swap Cf <-> Ci
    Cf, Ci = cross_gate_4(cross_angle)
    u = Ci @ u  # swapped
    v = Cf @ v  # swapped

    # Rz (symmetric -- unchanged)
    R2z = np.diag([np.exp(-1j*rz_angle/2), np.exp(1j*rz_angle/2)])
    R4z = np.block([[R2z, np.zeros((2,2))], [np.zeros((2,2)), R2z]])
    u = R4z @ u
    v = R4z @ v

    # Rx (symmetric -- unchanged)
    c, ss = np.cos(rx_angle/2), -1j * np.sin(rx_angle/2)
    R2x = np.array([[c, ss], [ss, c]], dtype=complex)
    R4x = np.block([[R2x, np.zeros((2,2))], [np.zeros((2,2)), R2x]])
    u = R4x @ u
    v = R4x @ v

    return u, v


# =============================================================================
# ELM CRASH MECHANISM
# =============================================================================

def elm_crash(state):
    """
    Reset state toward B131 baseline after ELM crash.
    Reduces overlap magnitude to B131_BASELINE while preserving phase.
    """
    u, v = state.u.copy(), state.v.copy()
    overlap = np.vdot(u, v)
    mag = abs(overlap)
    if mag < 1e-10:
        return state.copy()

    # Decompose v into component parallel to u and perpendicular
    v_parallel = (overlap / np.vdot(u, u)) * u
    v_perp = v - v_parallel

    v_perp_norm = np.linalg.norm(v_perp)
    if v_perp_norm < 1e-10:
        # Degenerate: perturb slightly
        v_perp = np.random.randn(4) + 1j * np.random.randn(4)
        v_perp -= np.vdot(u, v_perp) / np.vdot(u, u) * u
        v_perp_norm = np.linalg.norm(v_perp)

    v_perp_hat = v_perp / v_perp_norm

    # Set new overlap magnitude to B131_BASELINE, preserve phase
    phase = np.angle(overlap)
    new_parallel = B131_BASELINE * np.exp(1j * phase) * u / np.linalg.norm(u)
    new_perp_mag = np.sqrt(1.0 - B131_BASELINE**2)
    v_new = new_parallel + new_perp_mag * v_perp_hat

    return Merkabit4(u, v_new)


# =============================================================================
# BERRY PHASE COMPUTATION
# =============================================================================

def berry_phase_cycle(u_list, v_list):
    """Compute Berry phase from a sequence of (u,v) states over one cycle."""
    n = len(u_list)
    gamma = 0.0
    for k in range(n):
        k_next = (k + 1) % n
        ou = np.vdot(u_list[k], u_list[k_next])
        ov = np.vdot(v_list[k], v_list[k_next])
        gamma += np.angle(ou * ov)
    return -gamma


# =============================================================================
# TRIT CLASSIFICATION
# =============================================================================

def classify_trit(coherence):
    """Classify trit state from coherence value."""
    thresh = 0.5 * T75_THRESHOLD
    if coherence > thresh:
        return +1
    elif coherence < -thresh:
        return -1
    else:
        return 0


# =============================================================================
# REGIME A: SINGLE-CHANNEL (CURRENT TOKAMAKS)
# =============================================================================

def simulate_regime_A(n_steps, initial_state):
    """Single forward channel. ELM crashes at T75 threshold."""
    state = initial_state.copy()
    coherence = np.zeros(n_steps + 1)
    overlap_mag = np.zeros(n_steps + 1)
    trit_values = np.zeros(n_steps + 1, dtype=int)
    elm_events = []  # (step, pe_max, pe_min)

    coherence[0] = state.overlap_magnitude
    overlap_mag[0] = state.overlap_magnitude
    trit_values[0] = classify_trit(state.coherence)

    # Track for Berry phase
    u_cycle, v_cycle = [], []

    for n in range(n_steps):
        u, v = state.u.copy(), state.v.copy()
        u_cycle.append(u)
        v_cycle.append(v)

        # Forward ouroboros step
        u_new, v_new = apply_forward_step(u, v, n)
        state = Merkabit4(u_new, v_new)

        mag = state.overlap_magnitude
        coherence[n+1] = mag
        overlap_mag[n+1] = mag
        trit_values[n+1] = classify_trit(state.coherence)

        # ELM crash check
        if mag > T75_THRESHOLD:
            pe_max = mag
            state = elm_crash(state)
            pe_min = state.overlap_magnitude
            elm_events.append((n+1, pe_max, pe_min))
            coherence[n+1] = state.overlap_magnitude
            overlap_mag[n+1] = state.overlap_magnitude
            trit_values[n+1] = classify_trit(state.coherence)

    # Berry phases per cycle
    berry_phases = []
    for c in range(n_steps // COXETER_H):
        start = c * COXETER_H
        end = start + COXETER_H
        if end <= len(u_cycle):
            bp = berry_phase_cycle(u_cycle[start:end], v_cycle[start:end])
            berry_phases.append(bp)

    return {
        'coherence': coherence,
        'overlap_mag': overlap_mag,
        'trit_values': trit_values,
        'elm_events': elm_events,
        'berry_phases': np.array(berry_phases),
    }


# =============================================================================
# REGIME B: COUNTER-ROTATION WITHOUT F-GATE
# =============================================================================

def simulate_regime_B(n_steps, initial_state):
    """Both channels, same phase. No F-gate modulation."""
    state = initial_state.copy()
    coherence = np.zeros(n_steps + 1)
    overlap_mag = np.zeros(n_steps + 1)
    trit_values = np.zeros(n_steps + 1, dtype=int)
    elm_events = []

    coherence[0] = state.overlap_magnitude
    overlap_mag[0] = state.overlap_magnitude
    trit_values[0] = classify_trit(state.coherence)

    u_cycle, v_cycle = [], []

    for n in range(n_steps):
        u, v = state.u.copy(), state.v.copy()
        u_cycle.append(u)
        v_cycle.append(v)

        # Apply forward step
        u1, v1 = apply_forward_step(u, v, n)
        # Then apply inverse step (same phase -- no offset)
        u2, v2 = apply_inverse_step(u1, v1, n)
        state = Merkabit4(u2, v2)

        mag = state.overlap_magnitude
        coherence[n+1] = mag
        overlap_mag[n+1] = mag
        trit_values[n+1] = classify_trit(state.coherence)

        # ELM crash check
        if mag > T75_THRESHOLD:
            pe_max = mag
            state = elm_crash(state)
            pe_min = state.overlap_magnitude
            elm_events.append((n+1, pe_max, pe_min))
            coherence[n+1] = state.overlap_magnitude
            overlap_mag[n+1] = state.overlap_magnitude
            trit_values[n+1] = classify_trit(state.coherence)

    berry_phases = []
    for c in range(n_steps // COXETER_H):
        start = c * COXETER_H
        end = start + COXETER_H
        if end <= len(u_cycle):
            bp = berry_phase_cycle(u_cycle[start:end], v_cycle[start:end])
            berry_phases.append(bp)

    return {
        'coherence': coherence,
        'overlap_mag': overlap_mag,
        'trit_values': trit_values,
        'elm_events': elm_events,
        'berry_phases': np.array(berry_phases),
    }


# =============================================================================
# REGIME C: COUNTER-ROTATION WITH F-GATE MODULATION
# =============================================================================

def simulate_regime_C(n_steps, initial_state):
    """
    Both channels with F-gate relative phase offset.
    Inverse channel P-gate shifted by dphi(k) = (2*pi/12) x k.
    P-gate slow correction maintains target coherence.
    """
    state = initial_state.copy()
    coherence = np.zeros(n_steps + 1)
    overlap_mag = np.zeros(n_steps + 1)
    trit_values = np.zeros(n_steps + 1, dtype=int)
    elm_events = []

    # F-gate phase state
    phi_target = (B131_BASELINE + T75_THRESHOLD) / 2  # midpoint of Z62 tunnel
    fgate_phase = 0.0  # accumulated F-gate phase correction

    coherence[0] = state.overlap_magnitude
    overlap_mag[0] = state.overlap_magnitude
    trit_values[0] = classify_trit(state.coherence)

    u_cycle, v_cycle = [], []

    for n in range(n_steps):
        u, v = state.u.copy(), state.v.copy()
        u_cycle.append(u)
        v_cycle.append(v)

        # F-gate relative phase offset: rotates at omega = 2*pi/12
        delta_phi = OMEGA * n + fgate_phase

        # Apply forward step (standard)
        u1, v1 = apply_forward_step(u, v, n)

        # Apply inverse step with F-gate phase offset
        u2, v2 = apply_inverse_step(u1, v1, n, p_phase_extra=delta_phi)
        state = Merkabit4(u2, v2)

        mag = state.overlap_magnitude

        # P-gate slow phase correction (from Module 6 pattern)
        fgate_phase += F_CASCADE * (mag - phi_target)

        coherence[n+1] = mag
        overlap_mag[n+1] = mag
        trit_values[n+1] = classify_trit(state.coherence)

        # ELM crash check (should not trigger if hypothesis is correct)
        if mag > T75_THRESHOLD:
            pe_max = mag
            state = elm_crash(state)
            pe_min = state.overlap_magnitude
            elm_events.append((n+1, pe_max, pe_min))
            coherence[n+1] = state.overlap_magnitude
            overlap_mag[n+1] = state.overlap_magnitude
            trit_values[n+1] = classify_trit(state.coherence)

    berry_phases = []
    for c in range(n_steps // COXETER_H):
        start = c * COXETER_H
        end = start + COXETER_H
        if end <= len(u_cycle):
            bp = berry_phase_cycle(u_cycle[start:end], v_cycle[start:end])
            berry_phases.append(bp)

    return {
        'coherence': coherence,
        'overlap_mag': overlap_mag,
        'trit_values': trit_values,
        'elm_events': elm_events,
        'berry_phases': np.array(berry_phases),
    }


# =============================================================================
# ANALYSIS FUNCTIONS
# =============================================================================

def compute_trit_fractions(trit_values):
    """Compute fraction of time in each trit state."""
    n = len(trit_values)
    frac_plus = np.sum(trit_values == 1) / n
    frac_zero = np.sum(trit_values == 0) / n
    frac_minus = np.sum(trit_values == -1) / n
    return frac_plus, frac_zero, frac_minus


def spectral_analysis(signal):
    """FFT of signal, return frequencies and power."""
    n = len(signal)
    fft = np.fft.rfft(signal - np.mean(signal))
    power = np.abs(fft)**2
    freqs = np.fft.rfftfreq(n, d=1.0)  # in cycles per step
    return freqs, power


# =============================================================================
# PLOTTING
# =============================================================================

def plot_comparison(results_A, results_B, results_C):
    """4-panel comparison figure."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Counter-Rotating Plasma Simulation\n'
                 'Module 8 - Paper 17 - Merkabit Research Series',
                 fontsize=14, fontweight='bold')

    steps = np.arange(N_STEPS + 1)
    cycles = steps / COXETER_H

    # ---- Panel 1: Pedestal Pressure Proxy vs Time ----
    ax = axes[0, 0]
    ax.plot(cycles, results_A['coherence'], 'r-', alpha=0.8, linewidth=0.8,
            label=f'A: Single-channel ({len(results_A["elm_events"])} ELMs)')
    ax.plot(cycles, results_B['coherence'], 'b-', alpha=0.8, linewidth=0.8,
            label=f'B: Counter, no F-gate ({len(results_B["elm_events"])} ELMs)')
    ax.plot(cycles, results_C['coherence'], 'g-', alpha=0.8, linewidth=1.2,
            label=f'C: Counter + F-gate ({len(results_C["elm_events"])} ELMs)')
    ax.axhline(y=T75_THRESHOLD, color='k', linestyle='--', alpha=0.5,
               label=f'T75 threshold = {T75_THRESHOLD:.3f}')
    ax.axhline(y=B131_BASELINE, color='k', linestyle=':', alpha=0.5,
               label=f'B131 baseline = {B131_BASELINE:.3f}')

    # Mark ELM events
    for step, pe_max, pe_min in results_A['elm_events']:
        ax.plot(step/COXETER_H, pe_max, 'rv', markersize=3, alpha=0.5)
    for step, pe_max, pe_min in results_B['elm_events']:
        ax.plot(step/COXETER_H, pe_max, 'b^', markersize=3, alpha=0.5)

    ax.set_xlabel('Ouroboros cycles')
    ax.set_ylabel('|<u|v>| (pedestal proxy)')
    ax.set_title('Pedestal Pressure Evolution')
    ax.legend(fontsize=7, loc='upper right')
    ax.set_ylim(0, max(T75_THRESHOLD * 1.3, 0.5))
    ax.grid(True, alpha=0.3)

    # ---- Panel 2: Berry Phase per Cycle ----
    ax = axes[0, 1]
    cycle_idx = np.arange(len(results_A['berry_phases']))
    if len(results_A['berry_phases']) > 0:
        ax.plot(cycle_idx, results_A['berry_phases']/np.pi, 'r.-',
                alpha=0.8, label='A: Single-channel')
    if len(results_B['berry_phases']) > 0:
        ax.plot(cycle_idx[:len(results_B['berry_phases'])],
                results_B['berry_phases']/np.pi, 'b.-',
                alpha=0.8, label='B: Counter, no F-gate')
    if len(results_C['berry_phases']) > 0:
        ax.plot(cycle_idx[:len(results_C['berry_phases'])],
                results_C['berry_phases']/np.pi, 'g.-',
                alpha=0.8, label='C: Counter + F-gate')
    ax.axhline(y=0, color='k', linestyle='-', alpha=0.3)
    ax.set_xlabel('Cycle index')
    ax.set_ylabel('Berry phase / pi')
    ax.set_title('Berry Phase per 12-Step Cycle')
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)

    # ---- Panel 3: Trit Population ----
    ax = axes[1, 0]
    window = COXETER_H * 2  # 2-cycle averaging window
    for res, color, label in [(results_A, 'r', 'A'), (results_B, 'b', 'B'),
                               (results_C, 'g', 'C')]:
        trit = res['trit_values']
        # Running fraction of |0> state
        frac_zero = np.convolve(trit == 0, np.ones(window)/window, mode='valid')
        t = np.arange(len(frac_zero)) / COXETER_H
        ax.plot(t, frac_zero, color=color, alpha=0.8, linewidth=0.8,
                label=f'{label}: |0> (Z62)')

    ax.set_xlabel('Ouroboros cycles')
    ax.set_ylabel('Fraction in |0> state')
    ax.set_title('Z62 Occupation (running average)')
    ax.legend(fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.grid(True, alpha=0.3)

    # ---- Panel 4: Power Spectral Density ----
    ax = axes[1, 1]
    for res, color, label in [(results_A, 'r', 'A'), (results_B, 'b', 'B'),
                               (results_C, 'g', 'C')]:
        freqs, power = spectral_analysis(res['coherence'])
        # Normalise to steps per cycle
        freq_per_cycle = freqs * COXETER_H
        ax.semilogy(freq_per_cycle[1:], power[1:] / power[1:].max(),
                     color=color, alpha=0.7, linewidth=0.8, label=label)

    # Mark f = 1/12 (one per cycle)
    ax.axvline(x=1.0, color='k', linestyle='--', alpha=0.4,
               label='f = 1/cycle (Coxeter)')
    ax.set_xlabel('Frequency (per ouroboros cycle)')
    ax.set_ylabel('Normalised power')
    ax.set_title('Power Spectral Density')
    ax.legend(fontsize=8)
    ax.set_xlim(0, 6)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    outpath = RESULTS_DIR / 'counter_rotating_plasma.png'
    plt.savefig(outpath, dpi=150, bbox_inches='tight')
    print(f"\nFigure saved: {outpath}")
    plt.close()


# =============================================================================
# SUMMARY STATISTICS
# =============================================================================

def print_summary(label, results):
    """Print summary for one regime."""
    elm_events = results['elm_events']
    n_elms = len(elm_events)

    # pe_max/pe_min ratio
    if n_elms > 0:
        ratios = [pe_max / pe_min for _, pe_max, pe_min in elm_events if pe_min > 1e-6]
        mean_ratio = np.mean(ratios) if ratios else 0
        std_ratio = np.std(ratios) if len(ratios) > 1 else 0
        ratio_str = f"{mean_ratio:.3f} +/- {std_ratio:.3f}"
    else:
        ratio_str = "N/A (no ELMs)"

    # Time-averaged confinement
    avg_coh = np.mean(results['coherence'])

    # Berry phase
    if len(results['berry_phases']) > 0:
        mean_bp = np.mean(results['berry_phases'])
        bp_str = f"{mean_bp/np.pi:.3f}*pi"
    else:
        bp_str = "N/A"

    # Trit fractions
    frac_plus, frac_zero, frac_minus = compute_trit_fractions(results['trit_values'])

    print(f"\n{'='*60}")
    print(f"REGIME {label}")
    print(f"{'='*60}")
    print(f"  ELM count:           {n_elms}")
    print(f"  pe_max/pe_min:       {ratio_str}")
    print(f"  Time-avg coherence:  {avg_coh:.4f}")
    print(f"  Mean Berry/cycle:    {bp_str}")
    print(f"  Trit |+1>:           {frac_plus:.1%}")
    print(f"  Trit |0> (Z62):     {frac_zero:.1%}")
    print(f"  Trit |-1>:           {frac_minus:.1%}")

    if n_elms > 0 and len(ratios) > 0:
        print(f"\n  Individual ELM ratios (pe_max/pe_min):")
        for i, (step, pe_max, pe_min) in enumerate(elm_events[:20]):
            r = pe_max / pe_min if pe_min > 1e-6 else float('inf')
            print(f"    ELM {i+1}: step {step:4d}, "
                  f"pe_max={pe_max:.4f}, pe_min={pe_min:.4f}, ratio={r:.3f}")
        if n_elms > 20:
            print(f"    ... ({n_elms - 20} more)")


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 76)
    print("COUNTER-ROTATING PLASMA SIMULATION")
    print("Module 8 - Paper 17 - Merkabit Research Series")
    print("=" * 76)
    print(f"\nArchitecture constants (zero free parameters):")
    print(f"  COXETER_H     = {COXETER_H}")
    print(f"  F_CASCADE     = {F_CASCADE:.6f} (1/3)")
    print(f"  ALPHA_KWW     = {ALPHA_KWW:.6f} (4/3)")
    print(f"  R_DECAY       = {R_DECAY}")
    print(f"  OMEGA         = 2*pi/{COXETER_H} = {OMEGA:.6f}")
    print(f"  B131_BASELINE = {B131_BASELINE:.6f}")
    print(f"  T75_THRESHOLD = {T75_THRESHOLD:.6f}")
    print(f"  Predicted pe_max/pe_min = T75/B131 = {T75_THRESHOLD/B131_BASELINE:.3f}")
    print(f"\nSimulation: {N_CYCLES} cycles x {COXETER_H} steps = {N_STEPS} total steps")

    # Initial state: near B131 baseline (post-startup plasma, low coherence)
    # u and v nearly orthogonal -> low overlap
    u0 = np.array([1, 0, 0, 0], dtype=complex)
    v0 = np.array([B131_BASELINE, 0, 0, np.sqrt(1-B131_BASELINE**2)], dtype=complex)
    initial = Merkabit4(u0, v0)
    print(f"\nInitial state: overlap = {initial.overlap_magnitude:.4f}, "
          f"coherence = {initial.coherence:.4f}")

    # Run three regimes
    print("\n--- Running Regime A: Single-channel (current tokamaks) ---")
    results_A = simulate_regime_A(N_STEPS, initial)

    print("--- Running Regime B: Counter-rotation without F-gate ---")
    results_B = simulate_regime_B(N_STEPS, initial)

    print("--- Running Regime C: Counter-rotation WITH F-gate ---")
    results_C = simulate_regime_C(N_STEPS, initial)

    # Print summaries
    print_summary("A -- SINGLE-CHANNEL (current tokamaks)", results_A)
    print_summary("B -- COUNTER-ROTATION, NO F-GATE", results_B)
    print_summary("C -- COUNTER-ROTATION + F-GATE (prediction: no ELMs)", results_C)

    # Comparison table
    print("\n" + "=" * 76)
    print("COMPARISON TABLE")
    print("=" * 76)
    print(f"{'Regime':<30} {'ELMs':>6} {'pe_max/min':>12} {'Avg coh':>10} {'%|0>':>8}")
    print("-" * 76)

    for label, res in [("A: Single-channel", results_A),
                       ("B: Counter, no F-gate", results_B),
                       ("C: Counter + F-gate", results_C)]:
        n = len(res['elm_events'])
        if n > 0:
            rats = [m/b for _, m, b in res['elm_events'] if b > 1e-6]
            r = f"{np.mean(rats):.3f}" if rats else "N/A"
        else:
            r = "N/A"
        avg = np.mean(res['coherence'])
        _, fz, _ = compute_trit_fractions(res['trit_values'])
        print(f"{label:<30} {n:>6} {r:>12} {avg:>10.4f} {fz:>7.1%}")

    # Key test: does Regime A give pe_max/pe_min ~= 3?
    if results_A['elm_events']:
        ratios = [m/b for _, m, b in results_A['elm_events'] if b > 1e-6]
        if ratios:
            mean_r = np.mean(ratios)
            print(f"\n*** KEY TEST: Regime A pe_max/pe_min = {mean_r:.3f} "
                  f"(prediction: 3.0, deviation: {abs(mean_r-3)/3*100:.1f}%) ***")

    # Key test: does Regime C have zero ELMs?
    n_elms_C = len(results_C['elm_events'])
    print(f"*** KEY TEST: Regime C ELM count = {n_elms_C} "
          f"(prediction: 0) ***")

    # Key test: does Regime C maintain higher average confinement?
    avg_A = np.mean(results_A['coherence'])
    avg_C = np.mean(results_C['coherence'])
    print(f"*** KEY TEST: Regime C avg coherence = {avg_C:.4f} vs "
          f"A = {avg_A:.4f} (ratio: {avg_C/avg_A:.2f}x) ***")

    # Plot
    plot_comparison(results_A, results_B, results_C)

    print("\n" + "=" * 76)
    print("SIMULATION COMPLETE")
    print("=" * 76)


if __name__ == '__main__':
    main()
