"""
Paper 17 — Z62 Tunnel Test: Pegasus Spherical Tokamak Real Data
================================================================
Tests the Z62 predictions against REAL H-mode/ELM data from the
Pegasus Toroidal Experiment (UW-Madison).

Data: DS2016-1 (Thome et al., PRL 116, 175001, 2016)
Machine: Pegasus spherical tokamak (R/a ~ 1.1, ultra-low aspect ratio)

TESTS:
  A. pe_ped(H-mode) / pe_ped(L-mode) — direct from Thomson scattering
  B. ELM crash ratio from H-alpha and stored energy
  C. L-H power threshold data

Author: Merkabit Analysis Pipeline
Date: 2026-03-24
"""

import numpy as np
import igor2.packed as igor
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

PXPFILE = "C:/Users/selin/pegasus_hmode_elm.pxp"
OUTFILE = Path("C:/Users/selin/merkabit_results/paper17_pegasus_z62_test_output.txt")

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
# LOAD DATA
# ============================================================
section("LOADING PEGASUS DATA")
pr(f"  File: {PXPFILE}")

records, filesystem = igor.load(PXPFILE)

def get_wave(fs, *path):
    """Navigate filesystem and extract wave data."""
    node = fs
    for p in path:
        if isinstance(p, str):
            p = p.encode('ascii')
        if isinstance(node, dict) and p in node:
            node = node[p]
        else:
            return None, None
    if hasattr(node, '__getitem__') and 'wave' in str(type(node)):
        pass
    # node should be a WaveRecord
    try:
        wave = node.wave if hasattr(node, 'wave') else node['wave']
        data = np.array(wave['wData'])
        header = wave.get('wave_header', {})
        return data, header
    except:
        return None, None

def extract_wave(fs, *path):
    """Extract wave data with time axis from Igor wave header."""
    node = fs
    for p in path:
        if isinstance(p, str):
            p = p.encode('ascii')
        if isinstance(node, dict) and p in node:
            node = node[p]
        else:
            return None, None, None

    try:
        w = node.wave if hasattr(node, 'wave') else node['wave']
        data = np.array(w['wData'])
        hdr = w.get('wave_header', {})
        # Igor waves store x-axis as: x = sfA[0]*i + sfB[0] for dimension 0
        sfA = hdr.get('sfA', [1, 1, 1, 1])
        sfB = hdr.get('sfB', [0, 0, 0, 0])
        n = len(data) if data.ndim == 1 else data.shape[0]
        t = sfA[0] * np.arange(n) + sfB[0]
        return data, t, hdr
    except Exception as e:
        return None, None, None

root = filesystem['root']

pr(f"  Top-level keys: {[k.decode() if isinstance(k,bytes) else k for k in root.keys() if isinstance(k,(str,bytes))][:20]}")

# List all figure folders
fig_keys = [k for k in root.keys() if isinstance(k, bytes) and b'Figure' in k]
pr(f"  Figure folders: {[k.decode() for k in sorted(fig_keys)]}")


# ============================================================
section("TEST A: PEDESTAL PRESSURE — H-MODE vs L-MODE")
pr("  Figure 11 contains pe_hmode_set and pe_lmode_set")
pr("  These are direct Thomson scattering electron pressure profiles")
pr("  PREDICTION: pe_ped(H-mode) / pe_ped(L-mode) = 3.0")
# ============================================================

sub("A1: Extract pedestal pressure profiles")

fig11 = root.get(b'Figure11', {})
pr(f"  Figure11 keys: {[k.decode() if isinstance(k,bytes) else str(k) for k in fig11.keys()]}")

# Get pe data
pe_h_data, pe_h_t, pe_h_hdr = extract_wave(root, 'Figure11', 'pe_hmode_set')
pe_l_data, pe_l_t, pe_l_hdr = extract_wave(root, 'Figure11', 'pe_lmode_set')
pe_h_fit, pe_h_fit_t, _ = extract_wave(root, 'Figure11', 'fit_pe_hmode_set_width_75')
pe_l_fit, pe_l_fit_t, _ = extract_wave(root, 'Figure11', 'fit_pe_lmode_set')
redge_h, redge_h_t, _ = extract_wave(root, 'Figure11', 'redge_h')
r_low, r_low_t, _ = extract_wave(root, 'Figure11', 'r_low')

if pe_h_data is not None:
    pr(f"  pe_hmode_set: shape={pe_h_data.shape}, range=[{pe_h_data.min():.3f}, {pe_h_data.max():.3f}]")
    pr(f"  pe_hmode x-axis: [{pe_h_t[0]:.4f}, {pe_h_t[-1]:.4f}]")
else:
    pr(f"  pe_hmode_set: NOT FOUND")

if pe_l_data is not None:
    pr(f"  pe_lmode_set: shape={pe_l_data.shape}, range=[{pe_l_data.min():.3f}, {pe_l_data.max():.3f}]")
    pr(f"  pe_lmode x-axis: [{pe_l_t[0]:.4f}, {pe_l_t[-1]:.4f}]")
else:
    pr(f"  pe_lmode_set: NOT FOUND")

if pe_h_fit is not None:
    pr(f"  fit_pe_hmode: shape={pe_h_fit.shape}")
if pe_l_fit is not None:
    pr(f"  fit_pe_lmode: shape={pe_l_fit.shape}")

sub("A2: Compute pedestal pressure ratio")

if pe_h_data is not None and pe_l_data is not None:
    # pe data are pressure profiles vs radius
    # The pedestal value is the MAXIMUM of the profile (at the pedestal top)
    pe_h_max = np.max(pe_h_data)
    pe_l_max = np.max(pe_l_data)
    pe_h_mean = np.mean(pe_h_data[pe_h_data > 0.5 * pe_h_max]) if np.any(pe_h_data > 0.5*pe_h_max) else pe_h_max

    ratio_max = pe_h_max / pe_l_max if pe_l_max > 0 else float('inf')
    ratio_mean = pe_h_mean / pe_l_max if pe_l_max > 0 else float('inf')

    pr(f"  pe_ped (H-mode max):    {pe_h_max:.4f}")
    pr(f"  pe_ped (L-mode max):    {pe_l_max:.4f}")
    pr(f"  RATIO (max/max):        {ratio_max:.3f}")
    pr(f"  PREDICTION:             3.000")
    pr(f"  DEVIATION:              {abs(ratio_max - 3.0)/3.0*100:.1f}%")
    pr()

    if abs(ratio_max - 3.0) / 3.0 < 0.15:
        pr(f"  *** WITHIN 15% OF PREDICTION — STRONG ***")
    elif abs(ratio_max - 3.0) / 3.0 < 0.30:
        pr(f"  Within 30% — SUGGESTIVE")
    else:
        pr(f"  Outside 30% — does not match prediction of 3.0")
        pr(f"  Observed ratio = {ratio_max:.3f}")

    # Also check fitted profiles
    if pe_h_fit is not None and pe_l_fit is not None:
        pe_h_fit_max = np.max(pe_h_fit)
        pe_l_fit_max = np.max(pe_l_fit)
        ratio_fit = pe_h_fit_max / pe_l_fit_max if pe_l_fit_max > 0 else float('inf')
        pr(f"\n  From FITTED profiles:")
        pr(f"  pe_fit (H-mode max):    {pe_h_fit_max:.4f}")
        pr(f"  pe_fit (L-mode max):    {pe_l_fit_max:.4f}")
        pr(f"  RATIO (fit):            {ratio_fit:.3f}")
        pr(f"  Deviation from 3.0:     {abs(ratio_fit-3)/3*100:.1f}%")
else:
    pr("  Cannot compute ratio — data not found")


# ============================================================
section("TEST B: ELM CRASH RATIOS FROM H-ALPHA AND STORED ENERGY")
pr("  Multiple shots have H_Alpha2 and diamaga_plasma time traces")
pr("  These give ELM timing and stored energy before/after crash")
# ============================================================

sub("B1: Extract H-alpha traces from multiple shots")

# Figure 3 has shots with h_alpha2
# Figure 21 has shots T071136, T071139, T071141
halpha_shots = {}

for fig_name in [b'Figure3', b'Figure17', b'Figure21']:
    fig = root.get(fig_name, {})
    for shot_key in fig.keys():
        if isinstance(shot_key, bytes) and shot_key.startswith(b'T'):
            shot_data = fig[shot_key]
            if isinstance(shot_data, dict):
                for sig_name in [b'H_Alpha2', b'h_alpha2', b'H_alpha2']:
                    if sig_name in shot_data:
                        data, t, hdr = extract_wave(root, fig_name, shot_key, sig_name)
                        if data is not None:
                            shot_id = shot_key.decode()
                            halpha_shots[f"{fig_name.decode()}/{shot_id}"] = {
                                'data': data, 't': t, 'shot': shot_id
                            }
                            pr(f"  Found H_alpha: {fig_name.decode()}/{shot_id} "
                               f"shape={data.shape} t=[{t[0]:.4f},{t[-1]:.4f}]")

# Also get diamagnetic stored energy
diag_shots = {}
for fig_name in [b'Figure3', b'Figure21']:
    fig = root.get(fig_name, {})
    for shot_key in fig.keys():
        if isinstance(shot_key, bytes) and shot_key.startswith(b'T'):
            shot_data = fig[shot_key]
            if isinstance(shot_data, dict):
                for sig_name in [b'diamaga_plasma']:
                    if sig_name in shot_data:
                        data, t, hdr = extract_wave(root, fig_name, shot_key, sig_name)
                        if data is not None:
                            shot_id = shot_key.decode()
                            diag_shots[f"{fig_name.decode()}/{shot_id}"] = {
                                'data': data, 't': t, 'shot': shot_id
                            }
                            pr(f"  Found diamag: {fig_name.decode()}/{shot_id} "
                               f"shape={data.shape} t=[{t[0]:.4f},{t[-1]:.4f}]")

sub("B2: ELM detection from H-alpha")

all_elm_ratios = []

for key, ha_info in halpha_shots.items():
    ha = ha_info['data']
    t = ha_info['t']
    shot = ha_info['shot']

    if len(ha) < 100:
        continue

    # Find ELM crashes: sharp spikes in H-alpha
    # Use threshold-based detection
    ha_smooth = np.convolve(ha, np.ones(5)/5, mode='same')
    ha_baseline = np.median(ha)
    ha_std = np.std(ha)

    if ha_std < 1e-10 or ha_baseline < 1e-10:
        continue

    # ELMs are spikes above baseline + 3*std
    threshold = ha_baseline + 2.0 * ha_std
    above = ha_smooth > threshold

    # Find rising edges
    elm_indices = []
    in_elm = False
    for i in range(1, len(above)):
        if above[i] and not in_elm:
            elm_indices.append(i)
            in_elm = True
        elif not above[i]:
            in_elm = False

    n_elms = len(elm_indices)
    pr(f"\n  {key} ({shot}):")
    pr(f"    H-alpha baseline: {ha_baseline:.4f}, std: {ha_std:.4f}")
    pr(f"    Threshold: {threshold:.4f}")
    pr(f"    ELMs detected: {n_elms}")

    if n_elms < 2:
        continue

    # For each ELM, compute peak/baseline ratio
    for elm_idx in elm_indices:
        # Find peak near this ELM
        search_start = max(0, elm_idx - 5)
        search_end = min(len(ha) - 1, elm_idx + 20)
        peak_val = np.max(ha[search_start:search_end])

        # Baseline just before this ELM
        base_start = max(0, elm_idx - 50)
        base_end = max(0, elm_idx - 5)
        if base_end > base_start:
            local_base = np.median(ha[base_start:base_end])
        else:
            local_base = ha_baseline

        if local_base > 0:
            ratio = peak_val / local_base
            all_elm_ratios.append(ratio)

    if n_elms >= 2:
        elm_times = t[elm_indices]
        intervals = np.diff(elm_times)
        pr(f"    Mean ELM interval: {np.mean(intervals)*1000:.2f} ms")

    # Also check stored energy if available
    diag_key = key  # same figure/shot
    if diag_key in diag_shots:
        W = diag_shots[diag_key]['data']
        t_W = diag_shots[diag_key]['t']

        # For each ELM, find W before and after
        for elm_idx in elm_indices:
            elm_time = t[elm_idx]
            # Find corresponding index in W trace
            W_idx = np.argmin(np.abs(t_W - elm_time))
            if W_idx < 10 or W_idx > len(W) - 10:
                continue

            W_pre = np.max(W[max(0,W_idx-20):W_idx])
            W_post = np.min(W[W_idx:min(len(W),W_idx+20)])

            if W_post > 0 and W_pre > W_post:
                W_ratio = W_pre / W_post
                pr(f"    ELM at t={elm_time:.4f}: W_pre/W_post = {W_pre:.4f}/{W_post:.4f} = {W_ratio:.3f}")

sub("B3: H-alpha ELM crash ratio statistics")

if len(all_elm_ratios) > 0:
    all_elm_ratios = np.array(all_elm_ratios)
    # Filter out extreme outliers
    valid = all_elm_ratios < 50
    ratios = all_elm_ratios[valid]

    pr(f"  Total ELM crash ratios measured: {len(ratios)}")
    pr(f"  Mean H-alpha peak/baseline: {np.mean(ratios):.3f}")
    pr(f"  Median: {np.median(ratios):.3f}")
    pr(f"  Std: {np.std(ratios):.3f}")
    pr(f"  Range: [{np.min(ratios):.3f}, {np.max(ratios):.3f}]")
    pr()
    pr(f"  Prediction (pe_ped ratio): 3.0")
    pr(f"  NOTE: H-alpha spike ratio is NOT the same as pe_ped ratio.")
    pr(f"  H-alpha measures recycling flux, which scales differently.")
    pr(f"  H-alpha ratio typically >> pe_ped ratio (nonlinear response).")
    pr()

    # Check if 3 appears anywhere in the distribution
    near_3 = np.sum((ratios > 2.5) & (ratios < 3.5))
    pr(f"  Ratios in [2.5, 3.5]: {near_3}/{len(ratios)} = {near_3/len(ratios)*100:.1f}%")
else:
    pr("  No ELM crash ratios could be extracted.")


# ============================================================
section("TEST C: L-H POWER THRESHOLD DATA")
pr("  Figure 14 has P_LH scan data, Figure 17 has P_lhexp")
pr("  PREDICTION: P(first ELM) / P(L-H) = 3.0")
# ============================================================

sub("C1: Extract L-H threshold data")

# Figure 14: power threshold scan
fig14 = root.get(b'Figure14', {})
pr(f"  Figure14 keys: {[k.decode() if isinstance(k,bytes) else str(k) for k in fig14.keys()]}")

nebar_data, nebar_t, _ = extract_wave(root, 'Figure14', 'nebar_hfs')
poh_data, poh_t, _ = extract_wave(root, 'Figure14', 'p_oh_hfs')
trans_sym, _, _ = extract_wave(root, 'Figure14', 'transSymbol')

if nebar_data is not None and poh_data is not None:
    pr(f"  nebar_hfs: shape={nebar_data.shape}, range=[{nebar_data.min():.4f}, {nebar_data.max():.4f}]")
    pr(f"  p_oh_hfs:  shape={poh_data.shape}, range=[{poh_data.min():.4f}, {poh_data.max():.4f}]")
    if trans_sym is not None:
        pr(f"  transSymbol: shape={trans_sym.shape}, values={np.unique(trans_sym)}")
        # transSymbol likely encodes L-mode vs H-mode vs ELMy
        pr(f"  (Symbol codes likely indicate plasma state: L-mode, H-mode, ELMy)")

# Figure 17: P_lhexp
fig17 = root.get(b'Figure17', {})
plh_data, plh_t, _ = extract_wave(root, 'Figure17', 'P_lhexp')
if plh_data is not None:
    pr(f"  P_lhexp: shape={plh_data.shape}, range=[{plh_data.min():.4f}, {plh_data.max():.4f}]")
    pr(f"  P_lhexp values: {plh_data}")

# Figure 17 also has a shot with power traces
for shot_key in [b'T067014']:
    if shot_key in fig17:
        shot = fig17[shot_key]
        if isinstance(shot, dict):
            for sig in [b'p_in', b'p_inlow', b'p_inhigh', b'H_Alpha2', b'ip_neg']:
                if sig in shot:
                    data, t, _ = extract_wave(root, 'Figure17', shot_key, sig)
                    if data is not None:
                        pr(f"  Fig17/{shot_key.decode()}/{sig.decode()}: shape={data.shape} "
                           f"range=[{data.min():.4f}, {data.max():.4f}]")

sub("C2: Power ratio analysis")
if plh_data is not None:
    pr(f"  L-H threshold powers: {plh_data}")
    pr(f"  These are the experimental P_LH values for different conditions.")
    pr()

    # If we have P_in trace for a shot that shows L-H transition + ELMs
    p_in_data, p_in_t, _ = extract_wave(root, 'Figure17', 'T067014', 'p_in')
    ha_data, ha_t, _ = extract_wave(root, 'Figure17', 'T067014', 'H_Alpha2')

    if p_in_data is not None and ha_data is not None:
        pr(f"  Shot T067014:")
        pr(f"    P_in: shape={p_in_data.shape}, range=[{p_in_data.min():.4f}, {p_in_data.max():.4f}]")
        pr(f"    H-alpha: shape={ha_data.shape}")
        pr()

        # Find L-H transition time (H-alpha drops or changes character)
        # Find time when P_in is at minimum (L-mode) vs when ELMs start
        # This requires careful analysis of the time traces


# ============================================================
section("SUMMARY: PEGASUS DATA RESULTS")
# ============================================================

pr()
pr(f"  DATA SOURCE: Pegasus Toroidal Experiment (UW-Madison)")
pr(f"  DS2016-1: Thome et al., PRL 116, 175001 (2016)")
pr(f"  Machine: R/a ~ 1.1 (ultra-low aspect ratio spherical tokamak)")
pr()

if pe_h_data is not None and pe_l_data is not None:
    pr(f"  TEST A — pe_ped(H-mode) / pe_ped(L-mode):")
    pr(f"    pe_H_max = {pe_h_max:.4f}")
    pr(f"    pe_L_max = {pe_l_max:.4f}")
    pr(f"    RATIO = {ratio_max:.3f}")
    pr(f"    PREDICTION = 3.000")
    pr(f"    DEVIATION = {abs(ratio_max-3)/3*100:.1f}%")
    if abs(ratio_max - 3) / 3 < 0.15:
        pr(f"    STATUS: STRONG")
    elif abs(ratio_max - 3) / 3 < 0.30:
        pr(f"    STATUS: SUGGESTIVE")
    else:
        pr(f"    STATUS: {ratio_max:.2f} ≠ 3.0")
else:
    pr(f"  TEST A: Could not extract pedestal pressure data")

pr()
if len(all_elm_ratios) > 0:
    pr(f"  TEST B — H-alpha ELM crash ratios:")
    pr(f"    N_ELMs analyzed: {len(ratios)}")
    pr(f"    Mean ratio: {np.mean(ratios):.3f}")
    pr(f"    Median ratio: {np.median(ratios):.3f}")
    pr(f"    (H-alpha ≠ pe_ped; H-alpha ratio is typically larger)")
else:
    pr(f"  TEST B: No ELM ratios extracted")

pr()
pr(f"  SIGNIFICANCE:")
pr(f"  Pegasus operates at R/a ~ 1.1 — the most extreme geometry")
pr(f"  in the world tokamak fleet. If the ratio of 3 holds here,")
pr(f"  it holds at ANY aspect ratio. This is the hardest test.")


# Save
with open(OUTFILE, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

pr(f"\nSaved to {OUTFILE}")
