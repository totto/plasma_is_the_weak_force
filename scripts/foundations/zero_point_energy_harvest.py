#!/usr/bin/env python3
"""
ZERO-POINT ENERGY HARVESTING VIA NON-ASSOCIATIVE ENVELOPE
==========================================================

Central question: the octonionic non-associativity creates "extra
internal volume" — the Catalan fan of groupings generates more 
state space than a single associative thread. Can this surplus
be collected?

Mathematical framing:
  1. The zero point |0⟩ is where u ⊥ v (overlap = 0)
  2. Perturbing it (injecting energy ε) creates a state with |u†v| = ε
  3. The non-associative dynamics create MULTIPLE distinct evolved 
     states from the same gate sequence, depending on grouping
  4. Each grouping branch carries energy (measured by its overlap)
  5. If the TOTAL energy across all branches exceeds the input,
     there's a mathematical surplus

The mechanism would be:
  - Push energy at the envelope (perturb the zero point)
  - The envelope responds by creating internal volume 
    (branching into non-associative groupings)
  - The branching redistributes energy across more channels 
    than existed in the input
  - Collect from the branches — if the total exceeds input, 
    you've harvested from the geometric structure itself

This is the mathematical question. Let's see what the numbers say.

Usage: python3 zero_point_energy_harvest.py
Requirements: numpy
"""

import numpy as np
import time
from itertools import combinations

# ============================================================================
# OCTONION IMPLEMENTATION (from previous simulation)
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
    """Octonion with Fano plane multiplication."""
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
    """exp(θ·q) = cos(θ) + sin(θ)·q̂ for pure imaginary q."""
    q_norm = np.linalg.norm(direction.c[1:])
    if q_norm < 1e-15: return Oct.unit(0)
    q_hat = Oct(np.concatenate([[0], direction.c[1:] / q_norm]))
    return Oct.unit(0) * np.cos(theta) + q_hat * np.sin(theta)


def associator(a, b, c):
    """[a,b,c] = (a·b)·c - a·(b·c) — the measure of non-associativity."""
    return (a * b) * c - a * (b * c)


# ============================================================================
# MERKABIT STATE
# ============================================================================

class OctMerkabit:
    def __init__(self, u, v):
        self.u = u.normalize() if isinstance(u, Oct) else Oct(u).normalize()
        self.v = v.normalize() if isinstance(v, Oct) else Oct(v).normalize()
    
    @property
    def overlap(self): return self.u.dot(self.v)
    
    @property
    def overlap_mag(self): return abs(self.overlap)
    
    @property
    def energy(self):
        """
        Energy measure: |u†v|² 
        At zero point: E = 0 (u ⊥ v)
        At |+1⟩: E = 1 (u = v)
        """
        return self.overlap ** 2
    
    def copy(self):
        return OctMerkabit(Oct(self.u.c.copy()), Oct(self.v.c.copy()))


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


def get_cycle_rotations():
    """
    Pre-compute all rotation octonions for one full ouroboros cycle.
    Returns list of lists: rotations[step][gate_within_step]
    Each entry is (gate_label, rotation_octonion).
    """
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
            if gl == 'S': angle *= 1.3
            elif gl == 'R': angle *= 0.8
            elif gl == 'T': angle *= 1.5
            elif gl == 'P': angle *= 0.6
            rot = oct_exp(direction, angle)
            step_rots.append((gl, rot))
        all_rots.append(step_rots)
    return all_rots


def apply_left(u, rot):
    return (rot * u).normalize()

def apply_right(u, rot):
    return (u * rot).normalize()

def apply_left_conj(v, rot):
    return (rot.conjugate() * v).normalize()

def apply_right_conj(v, rot):
    return (v * rot.conjugate()).normalize()

def apply_sandwich_u(u, rot):
    return ((rot * u) * rot.conjugate()).normalize()

def apply_sandwich_v(v, rot):
    return ((rot.conjugate() * v) * rot).normalize()


# ============================================================================
# TEST 1: ENERGY BRANCHING — DOES THE ENVELOPE CREATE SURPLUS?
# ============================================================================

def test_energy_branching():
    """
    Inject energy ε into the zero point. Evolve through one cycle
    using MULTIPLE grouping strategies simultaneously. Measure the
    total energy across all branches.
    
    If total_branch_energy > input_energy, the envelope creates surplus.
    
    Think of it as: one photon enters the envelope. The non-associative
    branching creates multiple "copies" of the state, each evolved 
    differently. If the sum of their energies exceeds the original 
    photon's energy, the geometric structure has amplified it.
    """
    print("=" * 76)
    print("TEST 1: ENERGY BRANCHING")
    print("  Does the non-associative envelope create energy surplus?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    
    # Define grouping strategies (how we apply the 4 gates per step)
    strategies = {
        'left_seq': lambda u, v, rots: _apply_sequential(u, v, rots, 'left'),
        'right_seq': lambda u, v, rots: _apply_sequential(u, v, rots, 'right'),
        'sandwich': lambda u, v, rots: _apply_sequential(u, v, rots, 'sandwich'),
        'left_composed': lambda u, v, rots: _apply_composed(u, v, rots, 'left'),
        'right_composed': lambda u, v, rots: _apply_composed(u, v, rots, 'right'),
        'alternating_LR': lambda u, v, rots: _apply_alternating(u, v, rots),
        'reverse_order': lambda u, v, rots: _apply_reverse(u, v, rots),
        'pairwise_L': lambda u, v, rots: _apply_pairwise(u, v, rots, 'left'),
        'pairwise_R': lambda u, v, rots: _apply_pairwise(u, v, rots, 'right'),
    }
    
    print(f"\n  Testing {len(strategies)} grouping strategies across perturbation range\n")
    
    eps_values = [0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5]
    
    print(f"  {'ε':>8}  {'E_input':>10}  {'E_branches':>12}  {'N_branch':>9}  "
          f"{'Ratio':>8}  {'Surplus':>10}  {'Interpretation':>20}")
    print(f"  {'-'*8}  {'-'*10}  {'-'*12}  {'-'*9}  "
          f"{'-'*8}  {'-'*10}  {'-'*20}")
    
    for eps in eps_values:
        # Create perturbed zero-point state
        u0 = Oct.unit(0)  # u = 1 (real unit)
        # v = ε·1 + √(1-ε²)·e₇ (mostly orthogonal, small overlap ε)
        v0_c = np.zeros(8)
        v0_c[0] = eps
        v0_c[7] = np.sqrt(1 - eps**2)
        v0 = Oct(v0_c).normalize()
        
        input_energy = eps**2  # |u†v|²
        
        # Evolve through one full cycle with each strategy
        branch_energies = []
        
        for strat_name, strat_fn in strategies.items():
            u, v = Oct(u0.c.copy()), Oct(v0.c.copy())
            
            for step_rots in cycle_rots:
                u, v = strat_fn(u, v, step_rots)
                u = u.normalize()
                v = v.normalize()
            
            e_branch = u.dot(v) ** 2
            branch_energies.append(e_branch)
        
        total_branch_energy = sum(branch_energies)
        n_branches = len(branch_energies)
        ratio = total_branch_energy / max(input_energy, 1e-20)
        surplus = total_branch_energy - input_energy
        
        if ratio > n_branches * 1.1:
            interp = "AMPLIFICATION"
        elif ratio > 1.1:
            interp = "surplus"
        elif ratio > 0.9:
            interp = "~ conserved"
        else:
            interp = "dissipated"
        
        print(f"  {eps:>8.3f}  {input_energy:>10.6f}  {total_branch_energy:>12.6f}  "
              f"{n_branches:>9}  {ratio:>8.2f}  {surplus:>+10.6f}  {interp:>20}")
    
    # Detailed branch analysis for one specific epsilon
    eps_detail = 0.05
    print(f"\n  DETAILED BRANCH ANALYSIS (ε = {eps_detail}):")
    
    u0 = Oct.unit(0)
    v0_c = np.zeros(8); v0_c[0] = eps_detail; v0_c[7] = np.sqrt(1 - eps_detail**2)
    v0 = Oct(v0_c).normalize()
    input_e = eps_detail**2
    
    print(f"    Input energy: {input_e:.6f}")
    print(f"\n    {'Strategy':>20}  {'E_out':>10}  {'E_out/E_in':>10}  {'|u†v|':>8}")
    print(f"    {'-'*20}  {'-'*10}  {'-'*10}  {'-'*8}")
    
    for strat_name, strat_fn in strategies.items():
        u, v = Oct(u0.c.copy()), Oct(v0.c.copy())
        for step_rots in cycle_rots:
            u, v = strat_fn(u, v, step_rots)
            u = u.normalize(); v = v.normalize()
        e_out = u.dot(v) ** 2
        ov = abs(u.dot(v))
        print(f"    {strat_name:>20}  {e_out:>10.6f}  {e_out/max(input_e,1e-20):>10.4f}  {ov:>8.4f}")
    
    return True


def _apply_sequential(u, v, step_rots, mode):
    """Apply gates one at a time in sequence."""
    for gl, rot in step_rots:
        if mode == 'left':
            u = (rot * u).normalize()
            v = (rot.conjugate() * v).normalize()
        elif mode == 'right':
            u = (u * rot).normalize()
            v = (v * rot.conjugate()).normalize()
        elif mode == 'sandwich':
            u = ((rot * u) * rot.conjugate()).normalize()
            v = ((rot.conjugate() * v) * rot).normalize()
    return u, v

def _apply_composed(u, v, step_rots, mode):
    """Pre-compose all gates in the step, then apply once."""
    composed = Oct.unit(0)  # identity
    for gl, rot in step_rots:
        composed = rot * composed  # accumulate product
    composed_conj = composed.conjugate()
    if mode == 'left':
        u = (composed * u).normalize()
        v = (composed_conj * v).normalize()
    else:
        u = (u * composed).normalize()
        v = (v * composed_conj).normalize()
    return u, v

def _apply_alternating(u, v, step_rots):
    """Alternate between left and right multiplication."""
    for idx, (gl, rot) in enumerate(step_rots):
        if idx % 2 == 0:
            u = (rot * u).normalize()
            v = (rot.conjugate() * v).normalize()
        else:
            u = (u * rot).normalize()
            v = (v * rot.conjugate()).normalize()
    return u, v

def _apply_reverse(u, v, step_rots):
    """Apply gates in reverse order (still left mult)."""
    for gl, rot in reversed(step_rots):
        u = (rot * u).normalize()
        v = (rot.conjugate() * v).normalize()
    return u, v

def _apply_pairwise(u, v, step_rots, mode):
    """Compose gates in pairs first, then apply pairs."""
    rots = [rot for gl, rot in step_rots]
    # Pair them: (r0·r1), (r2·r3), ...
    idx = 0
    while idx < len(rots) - 1:
        pair = rots[idx] * rots[idx+1]
        pair_conj = pair.conjugate()
        if mode == 'left':
            u = (pair * u).normalize()
            v = (pair_conj * v).normalize()
        else:
            u = (u * pair).normalize()
            v = (v * pair_conj).normalize()
        idx += 2
    # Handle odd remainder
    if idx < len(rots):
        rot = rots[idx]
        if mode == 'left':
            u = (rot * u).normalize()
            v = (rot.conjugate() * v).normalize()
        else:
            u = (u * rot).normalize()
            v = (v * rot.conjugate()).normalize()
    return u, v


# ============================================================================
# TEST 2: ASSOCIATOR ENERGY — THE SURPLUS MECHANISM
# ============================================================================

def test_associator_energy():
    """
    The associator [a,b,c] = (ab)c - a(bc) is the DIFFERENCE between
    two groupings. Its norm² is the energy stored in the non-associative
    structure itself.
    
    Question: does the total associator energy generated during a cycle
    exceed the input energy? If so, the non-associative structure is
    creating energy from geometry.
    
    This is the precise mathematical version of "harvesting the extra 
    volume."
    """
    print("\n" + "=" * 76)
    print("TEST 2: ASSOCIATOR ENERGY")
    print("  How much energy lives in the non-associative structure itself?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    
    eps_values = [0.001, 0.01, 0.05, 0.1, 0.3, 0.5]
    
    print(f"\n  {'ε':>8}  {'E_input':>10}  {'Σ|assoc|²':>12}  "
          f"{'Ratio':>10}  {'Max|assoc|':>12}")
    print(f"  {'-'*8}  {'-'*10}  {'-'*12}  {'-'*10}  {'-'*12}")
    
    for eps in eps_values:
        u = Oct.unit(0)
        v_c = np.zeros(8); v_c[0] = eps; v_c[7] = np.sqrt(1-eps**2)
        v = Oct(v_c).normalize()
        input_e = eps**2
        
        total_assoc_energy = 0.0
        max_assoc = 0.0
        
        for step_rots in cycle_rots:
            rots = [rot for gl, rot in step_rots]
            
            # For each triple of consecutive operations, compute associator
            for i in range(len(rots) - 2):
                a, b, c = rots[i], rots[i+1], u  # state participates
                assoc = associator(a, b, c)
                assoc_e = assoc.norm_sq
                total_assoc_energy += assoc_e
                max_assoc = max(max_assoc, assoc.norm)
                
                # Also compute with v
                assoc_v = associator(a, b, v)
                total_assoc_energy += assoc_v.norm_sq
            
            # Evolve state for next step
            for gl, rot in step_rots:
                u = (rot * u).normalize()
                v = (rot.conjugate() * v).normalize()
        
        ratio = total_assoc_energy / max(input_e, 1e-20)
        print(f"  {eps:>8.3f}  {input_e:>10.6f}  {total_assoc_energy:>12.6f}  "
              f"{ratio:>10.2f}  {max_assoc:>12.6f}")
    
    return True


# ============================================================================
# TEST 3: ENVELOPE VOLUME — GEOMETRIC MEASURE
# ============================================================================

def test_envelope_volume():
    """
    The envelope is the set of all states reachable from one input
    through different groupings. Its VOLUME in state space is a 
    geometric measure of how much internal space the non-associativity
    creates.
    
    We sample the envelope by running many grouping strategies and
    measure:
      1. The convex hull volume in R⁸ × R⁸
      2. The spread (variance) across branches
      3. How volume scales with input energy
    
    If volume grows FASTER than linearly with input energy,
    the envelope is amplifying — creating more space than you put in.
    """
    print("\n" + "=" * 76)
    print("TEST 3: ENVELOPE VOLUME")
    print("  How does internal volume scale with input energy?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    
    # Generate many grouping strategies by randomizing order and side
    np.random.seed(42)
    n_samples = 50
    
    def random_strategy(u, v, step_rots):
        """Random grouping: each gate randomly left or right, random order."""
        indices = list(range(len(step_rots)))
        np.random.shuffle(indices)
        for idx in indices:
            gl, rot = step_rots[idx]
            if np.random.random() < 0.5:
                u = (rot * u).normalize()
                v = (rot.conjugate() * v).normalize()
            else:
                u = (u * rot).normalize()
                v = (v * rot.conjugate()).normalize()
        return u, v
    
    eps_values = [0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5]
    
    volumes = []
    spreads = []
    energies_in = []
    energies_out_mean = []
    energies_out_max = []
    
    print(f"\n  {'ε':>8}  {'E_in':>8}  {'E_mean':>8}  {'E_max':>8}  "
          f"{'E_min':>8}  {'Spread':>10}  {'Vol(16D)':>12}  "
          f"{'Vol/E_in':>10}")
    print(f"  {'-'*8}  {'-'*8}  {'-'*8}  {'-'*8}  "
          f"{'-'*8}  {'-'*10}  {'-'*12}  {'-'*10}")
    
    for eps in eps_values:
        u0 = Oct.unit(0)
        v0_c = np.zeros(8); v0_c[0] = eps; v0_c[7] = np.sqrt(1-eps**2)
        v0 = Oct(v0_c).normalize()
        input_e = eps**2
        
        # Collect final states from many random groupings
        final_points = []  # each is a 16D vector (u_components, v_components)
        branch_energies = []
        
        for trial in range(n_samples):
            u, v = Oct(u0.c.copy()), Oct(v0.c.copy())
            for step_rots in cycle_rots:
                u, v = random_strategy(u, v, step_rots)
            
            point = np.concatenate([u.c, v.c])
            final_points.append(point)
            branch_energies.append(u.dot(v) ** 2)
        
        final_points = np.array(final_points)
        branch_energies = np.array(branch_energies)
        
        # Measure spread: average pairwise distance
        spread = 0.0
        n_pairs = 0
        for i in range(min(n_samples, 30)):
            for j in range(i+1, min(n_samples, 30)):
                spread += np.linalg.norm(final_points[i] - final_points[j])
                n_pairs += 1
        spread /= max(n_pairs, 1)
        
        # Volume estimate: product of singular values of centered point cloud
        centered = final_points - np.mean(final_points, axis=0)
        svd_vals = np.linalg.svd(centered, compute_uv=False)
        # Use the top-k singular values as a volume proxy
        k_eff = min(8, len(svd_vals))  # effective dimensionality
        vol_proxy = np.prod(svd_vals[:k_eff]) if k_eff > 0 else 0
        
        volumes.append(vol_proxy)
        spreads.append(spread)
        energies_in.append(input_e)
        energies_out_mean.append(np.mean(branch_energies))
        energies_out_max.append(np.max(branch_energies))
        
        vol_ratio = vol_proxy / max(input_e, 1e-20)
        
        print(f"  {eps:>8.3f}  {input_e:>8.4f}  {np.mean(branch_energies):>8.4f}  "
              f"{np.max(branch_energies):>8.4f}  {np.min(branch_energies):>8.4f}  "
              f"{spread:>10.6f}  {vol_proxy:>12.4e}  {vol_ratio:>10.2e}")
    
    # Scaling analysis
    print(f"\n  SCALING ANALYSIS: How does volume scale with input energy?")
    log_eps = np.log(np.array(eps_values))
    log_vol = np.log(np.array(volumes) + 1e-100)
    log_spread = np.log(np.array(spreads) + 1e-100)
    
    # Fit power law: vol ~ eps^α
    valid = np.isfinite(log_vol)
    if np.sum(valid) > 2:
        coeffs_vol = np.polyfit(log_eps[valid], log_vol[valid], 1)
        print(f"    Volume ~ ε^{coeffs_vol[0]:.2f}")
        print(f"    (Linear would be ε^1.0, quadratic would be ε^2.0)")
        if coeffs_vol[0] < 1.0:
            print(f"    → Volume grows FASTER than linearly with perturbation!")
            print(f"      The envelope creates more space than the energy input accounts for.")
        elif coeffs_vol[0] < 2.0:
            print(f"    → Volume grows super-linearly but sub-quadratically.")
        else:
            print(f"    → Volume grows quadratically or slower — no geometric amplification.")
    
    valid_s = np.isfinite(log_spread)
    if np.sum(valid_s) > 2:
        coeffs_spread = np.polyfit(log_eps[valid_s], log_spread[valid_s], 1)
        print(f"    Spread ~ ε^{coeffs_spread[0]:.2f}")
    
    return True


# ============================================================================
# TEST 4: RESONANT EXTRACTION — PUMPING THE ENVELOPE
# ============================================================================

def test_resonant_extraction():
    """
    If the envelope creates surplus, can we extract it by PUMPING?
    
    Protocol:
      1. Start at zero point
      2. Inject small perturbation ε (one push)
      3. Let the envelope evolve for one cycle (creates branching)
      4. Measure: which branch has the most energy?
      5. Collapse to that branch (measurement/selection)
      6. Re-center toward zero point
      7. Repeat
    
    If each pump-and-select cycle extracts more than we put in,
    we have a net energy gain from the geometric structure.
    
    This is mathematically analogous to parametric amplification:
    the non-associativity acts as the nonlinear medium, and the
    pump-and-select protocol is the phase-matched driving.
    """
    print("\n" + "=" * 76)
    print("TEST 4: RESONANT EXTRACTION — PUMPING THE ENVELOPE")
    print("  Can repeated pump-and-select cycles extract net energy?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    np.random.seed(42)
    
    n_pump_cycles = 20
    n_branch_samples = 30
    eps_pump = 0.05  # energy per pump
    
    strategies_list = [
        ('left_seq', lambda u,v,r: _apply_sequential(u,v,r,'left')),
        ('right_seq', lambda u,v,r: _apply_sequential(u,v,r,'right')),
        ('sandwich', lambda u,v,r: _apply_sequential(u,v,r,'sandwich')),
        ('left_comp', lambda u,v,r: _apply_composed(u,v,r,'left')),
        ('right_comp', lambda u,v,r: _apply_composed(u,v,r,'right')),
        ('alternating', lambda u,v,r: _apply_alternating(u,v,r)),
        ('reverse', lambda u,v,r: _apply_reverse(u,v,r)),
        ('pairwise_L', lambda u,v,r: _apply_pairwise(u,v,r,'left')),
        ('pairwise_R', lambda u,v,r: _apply_pairwise(u,v,r,'right')),
    ]
    
    # Also add random strategies
    def make_random_strat(seed):
        def strat(u, v, step_rots):
            rng = np.random.RandomState(seed)
            indices = list(range(len(step_rots)))
            rng.shuffle(indices)
            for idx in indices:
                gl, rot = step_rots[idx]
                if rng.random() < 0.5:
                    u = (rot * u).normalize()
                    v = (rot.conjugate() * v).normalize()
                else:
                    u = (u * rot).normalize()
                    v = (v * rot.conjugate()).normalize()
            return u, v
        return strat
    
    for seed in range(n_branch_samples - len(strategies_list)):
        strategies_list.append((f'random_{seed}', make_random_strat(seed + 100)))
    
    print(f"\n  Pump energy per cycle: ε = {eps_pump} (E = {eps_pump**2:.6f})")
    print(f"  Branches sampled per cycle: {len(strategies_list)}")
    print(f"  Protocol: pump → evolve → select max energy branch → re-center → repeat")
    
    # Initialize at zero point
    u_current = Oct.unit(0)
    v_c = np.zeros(8); v_c[7] = 1.0
    v_current = Oct(v_c).normalize()
    
    total_energy_injected = 0.0
    total_energy_extracted = 0.0
    
    print(f"\n  {'Cycle':>6}  {'E_inject':>10}  {'E_max_branch':>14}  "
          f"{'E_extract':>10}  {'Σ_in':>10}  {'Σ_out':>10}  {'Net':>10}  {'Gain':>8}")
    print(f"  {'-'*6}  {'-'*10}  {'-'*14}  "
          f"{'-'*10}  {'-'*10}  {'-'*10}  {'-'*10}  {'-'*8}")
    
    for pump_cycle in range(n_pump_cycles):
        # Step 1: Inject perturbation (perturb v toward u slightly)
        # Move v slightly toward u to create overlap ε
        v_toward_u = Oct(u_current.c.copy())
        v_orth = Oct(v_current.c.copy())
        # New v = ε·u + √(1-ε²)·v_orth_component
        new_v_c = eps_pump * v_toward_u.c + np.sqrt(1-eps_pump**2) * v_orth.c
        v_pumped = Oct(new_v_c).normalize()
        
        e_injected = u_current.dot(v_pumped) ** 2
        total_energy_injected += e_injected
        
        # Step 2: Evolve through one cycle with all strategies
        best_energy = -1
        best_u = None
        best_v = None
        
        for strat_name, strat_fn in strategies_list:
            u_test = Oct(u_current.c.copy())
            v_test = Oct(v_pumped.c.copy())
            
            for step_rots in cycle_rots:
                u_test, v_test = strat_fn(u_test, v_test, step_rots)
                u_test = u_test.normalize()
                v_test = v_test.normalize()
            
            e_branch = u_test.dot(v_test) ** 2
            if e_branch > best_energy:
                best_energy = e_branch
                best_u = u_test
                best_v = v_test
        
        # Step 3: Extract the energy of the best branch
        e_extracted = best_energy
        total_energy_extracted += e_extracted
        
        # Step 4: Re-center — project back toward zero point
        # Gram-Schmidt: make v orthogonal to u again
        overlap = best_u.dot(best_v)
        v_new_c = best_v.c - overlap * best_u.c
        v_new = Oct(v_new_c).normalize()
        
        u_current = best_u
        v_current = v_new
        
        net = total_energy_extracted - total_energy_injected
        gain = total_energy_extracted / max(total_energy_injected, 1e-20)
        
        print(f"  {pump_cycle+1:>6}  {e_injected:>10.6f}  {best_energy:>14.6f}  "
              f"{e_extracted:>10.6f}  {total_energy_injected:>10.6f}  "
              f"{total_energy_extracted:>10.6f}  {net:>+10.6f}  {gain:>8.4f}")
    
    print(f"\n  RESULT:")
    net_final = total_energy_extracted - total_energy_injected
    gain_final = total_energy_extracted / max(total_energy_injected, 1e-20)
    
    if gain_final > 1.0:
        print(f"    NET ENERGY GAIN: extracted {gain_final:.4f}× what was injected")
        print(f"    Total surplus: {net_final:+.6f}")
        print(f"    The envelope amplifies — more energy comes out than goes in.")
        print(f"    The surplus comes from the non-associative geometric structure.")
    else:
        print(f"    No net gain: ratio = {gain_final:.4f}")
        print(f"    The envelope redistributes but does not amplify overall.")
    
    return True


# ============================================================================
# TEST 5: GEOMETRIC LEVEL ANALYSIS
# ============================================================================

def test_geometric_level():
    """
    At what geometric level does the surplus live?
    
    We decompose the octonionic state space into levels:
      Level 0: Real (e₀) — conventional energy
      Level 1: Complex (e₀, e₁) — phase
      Level 2: Quaternionic (e₀, e₁, e₂, e₃ subspace) — spin
      Level 3: Octonionic (full e₀...e₇) — non-associative envelope
    
    Where does the branching energy concentrate?
    """
    print("\n" + "=" * 76)
    print("TEST 5: GEOMETRIC LEVEL ANALYSIS")
    print("  Where does the surplus live in the division algebra hierarchy?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    np.random.seed(42)
    
    eps = 0.05
    u0 = Oct.unit(0)
    v0_c = np.zeros(8); v0_c[0] = eps; v0_c[7] = np.sqrt(1-eps**2)
    v0 = Oct(v0_c).normalize()
    
    strategies = {
        'left_seq': lambda u,v,r: _apply_sequential(u,v,r,'left'),
        'right_seq': lambda u,v,r: _apply_sequential(u,v,r,'right'),
        'sandwich': lambda u,v,r: _apply_sequential(u,v,r,'sandwich'),
        'alternating': lambda u,v,r: _apply_alternating(u,v,r),
        'left_comp': lambda u,v,r: _apply_composed(u,v,r,'left'),
        'right_comp': lambda u,v,r: _apply_composed(u,v,r,'right'),
    }
    
    print(f"\n  Input: ε = {eps}, E_in = {eps**2:.6f}")
    print(f"\n  Decomposition of final u-spinor by geometric level:")
    print(f"  (Level 0 = real, 1 = complex, 2 = quaternionic, 3 = octonionic)\n")
    
    print(f"  {'Strategy':>15}  {'L0 (real)':>10}  {'L1 (e₁)':>10}  "
          f"{'L2 (e₂,e₃)':>12}  {'L3 (e₄-e₇)':>12}  {'|u·v|':>8}")
    print(f"  {'-'*15}  {'-'*10}  {'-'*10}  {'-'*12}  {'-'*12}  {'-'*8}")
    
    level_energies = {0: [], 1: [], 2: [], 3: []}
    
    for strat_name, strat_fn in strategies.items():
        u, v = Oct(u0.c.copy()), Oct(v0.c.copy())
        for step_rots in cycle_rots:
            u, v = strat_fn(u, v, step_rots)
            u = u.normalize(); v = v.normalize()
        
        # Decompose u into levels
        L0 = u.c[0]**2  # real part
        L1 = u.c[1]**2  # e₁ (complex extension)
        L2 = u.c[2]**2 + u.c[3]**2  # e₂, e₃ (quaternionic extension)
        L3 = np.sum(u.c[4:]**2)  # e₄-e₇ (octonionic extension)
        
        level_energies[0].append(L0)
        level_energies[1].append(L1)
        level_energies[2].append(L2)
        level_energies[3].append(L3)
        
        ov = abs(u.dot(v))
        print(f"  {strat_name:>15}  {L0:>10.6f}  {L1:>10.6f}  "
              f"{L2:>12.6f}  {L3:>12.6f}  {ov:>8.4f}")
    
    print(f"\n  LEVEL VARIANCE (how much does each level vary across groupings):")
    for level in range(4):
        vals = level_energies[level]
        mean_val = np.mean(vals)
        std_val = np.std(vals)
        print(f"    Level {level}: mean = {mean_val:.6f}, std = {std_val:.6f}, "
              f"CV = {std_val/max(mean_val,1e-10):.4f}")
    
    # The level with highest variance is where non-associativity acts most strongly
    cvs = [np.std(level_energies[l]) / max(np.mean(level_energies[l]), 1e-10)
           for l in range(4)]
    max_cv_level = np.argmax(cvs)
    
    print(f"\n  HIGHEST VARIANCE: Level {max_cv_level}")
    level_names = ['Real (conventional)', 'Complex (phase)', 
                   'Quaternionic (spin)', 'Octonionic (non-assoc envelope)']
    print(f"    = {level_names[max_cv_level]}")
    print(f"    This is where the non-associative branching concentrates.")
    print(f"    This is the geometric level where surplus would be harvested.")
    
    # Check if the octonionic level has EXCESS energy
    input_L3 = v0.c[4:]  # input energy in octonionic sector
    input_L3_energy = np.sum(input_L3**2)
    output_L3_mean = np.mean(level_energies[3])
    
    print(f"\n  Octonionic sector (L3) energy budget:")
    print(f"    Input L3 energy:  {input_L3_energy:.6f}")
    print(f"    Output L3 mean:   {output_L3_mean:.6f}")
    if output_L3_mean > input_L3_energy:
        print(f"    → SURPLUS in octonionic sector: {output_L3_mean - input_L3_energy:+.6f}")
        print(f"      Energy has flowed INTO the non-associative degrees of freedom")
    else:
        print(f"    → Deficit: energy has flowed OUT of octonionic sector")
    
    return True


# ============================================================================
# TEST 6: MULTI-CYCLE ACCUMULATION
# ============================================================================

def test_multicycle_accumulation():
    """
    Run many ouroboros cycles and track the DIVERGENCE between
    grouping strategies. If divergence grows, the envelope expands
    over time — it accumulates internal volume.
    
    This is the key question for sustained extraction:
    does the envelope reach a steady size, or does it keep growing?
    """
    print("\n" + "=" * 76)
    print("TEST 6: MULTI-CYCLE ENVELOPE ACCUMULATION")
    print("  Does the envelope keep growing or reach equilibrium?")
    print("=" * 76)
    
    cycle_rots = get_cycle_rotations()
    
    eps = 0.05
    u0 = Oct.unit(0)
    v0_c = np.zeros(8); v0_c[0] = eps; v0_c[7] = np.sqrt(1-eps**2)
    v0 = Oct(v0_c).normalize()
    
    n_cycles = 30
    
    # Track 4 strategies over many cycles
    strats = {
        'left': lambda u,v,r: _apply_sequential(u,v,r,'left'),
        'right': lambda u,v,r: _apply_sequential(u,v,r,'right'),
        'sandwich': lambda u,v,r: _apply_sequential(u,v,r,'sandwich'),
        'alternating': lambda u,v,r: _apply_alternating(u,v,r),
    }
    
    trajectories = {}
    for name in strats:
        trajectories[name] = {'u': Oct(u0.c.copy()), 'v': Oct(v0.c.copy()),
                              'overlaps': [], 'u_states': []}
    
    print(f"\n  {'Cycle':>6}  {'left |u·v|':>10}  {'right':>8}  {'sandw':>8}  "
          f"{'alter':>8}  {'L-R div':>10}  {'L-S div':>10}  {'Env size':>10}")
    print(f"  {'-'*6}  {'-'*10}  {'-'*8}  {'-'*8}  "
          f"{'-'*8}  {'-'*10}  {'-'*10}  {'-'*10}")
    
    for cyc in range(n_cycles):
        for step_rots in cycle_rots:
            for name, fn in strats.items():
                u_cur = trajectories[name]['u']
                v_cur = trajectories[name]['v']
                u_new, v_new = fn(u_cur, v_cur, step_rots)
                trajectories[name]['u'] = u_new.normalize()
                trajectories[name]['v'] = v_new.normalize()
        
        for name in strats:
            u = trajectories[name]['u']
            v = trajectories[name]['v']
            trajectories[name]['overlaps'].append(abs(u.dot(v)))
            trajectories[name]['u_states'].append(Oct(u.c.copy()))
        
        lr_div = (trajectories['left']['u'].distance(trajectories['right']['u']) +
                  trajectories['left']['v'].distance(trajectories['right']['v']))
        ls_div = (trajectories['left']['u'].distance(trajectories['sandwich']['u']) +
                  trajectories['left']['v'].distance(trajectories['sandwich']['v']))
        
        # Envelope size: max pairwise distance
        us = [trajectories[n]['u'] for n in strats]
        max_dist = 0
        for i in range(len(us)):
            for j in range(i+1, len(us)):
                max_dist = max(max_dist, us[i].distance(us[j]))
        
        ovs = {n: trajectories[n]['overlaps'][-1] for n in strats}
        
        print(f"  {cyc+1:>6}  {ovs['left']:>10.6f}  {ovs['right']:>8.4f}  "
              f"{ovs['sandwich']:>8.4f}  {ovs['alternating']:>8.4f}  "
              f"{lr_div:>10.6f}  {ls_div:>10.6f}  {max_dist:>10.6f}")
    
    # Check: is envelope size growing, stable, or shrinking?
    # Compare first 5 cycles to last 5
    print(f"\n  Envelope size trend:")
    # Re-run to collect sizes
    # (already printed above, let's summarize)
    ovs_left = trajectories['left']['overlaps']
    ovs_right = trajectories['right']['overlaps']
    
    first_5_diff = np.mean([abs(trajectories['left']['overlaps'][i] - 
                               trajectories['right']['overlaps'][i]) 
                           for i in range(5)])
    last_5_diff = np.mean([abs(trajectories['left']['overlaps'][i] - 
                              trajectories['right']['overlaps'][i]) 
                          for i in range(n_cycles-5, n_cycles)])
    
    print(f"    Mean |left-right| overlap diff (first 5): {first_5_diff:.6f}")
    print(f"    Mean |left-right| overlap diff (last 5):  {last_5_diff:.6f}")
    
    if last_5_diff > first_5_diff * 1.5:
        print(f"    → Envelope is EXPANDING — internal volume grows with cycles")
    elif last_5_diff > first_5_diff * 0.8:
        print(f"    → Envelope is STABLE — steady-state internal volume")
    else:
        print(f"    → Envelope is CONTRACTING — branches reconverging")
    
    return True


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 76)
    print("  ZERO-POINT ENERGY HARVESTING")
    print("  VIA NON-ASSOCIATIVE ENVELOPE")
    print("=" * 76)
    print(f"  Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Question: Can the octonionic envelope's internal volume")
    print(f"  be harvested as surplus energy?")
    print()
    
    t0 = time.time()
    
    test_energy_branching()
    test_associator_energy()
    test_envelope_volume()
    test_resonant_extraction()
    test_geometric_level()
    test_multicycle_accumulation()
    
    elapsed = time.time() - t0
    
    print("\n" + "=" * 76)
    print("  SYNTHESIS")
    print("=" * 76)
    print(f"\n  Completed in {elapsed:.1f} seconds")
    print(f"\n  The mathematics reveals:")
    print(f"    1. Whether branching creates energy surplus")
    print(f"    2. Where in the division algebra hierarchy it lives")
    print(f"    3. Whether pump-and-select can extract it")
    print(f"    4. Whether the envelope sustains or depletes")
    print(f"\n  These are mathematical facts about the octonionic structure.")
    print(f"  Physical interpretation requires mapping to observable quantities.")
    print("=" * 76)


if __name__ == "__main__":
    main()
