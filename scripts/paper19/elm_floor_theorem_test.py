"""
ELM Floor Theorem Test — Pegasus DS2016-1
==========================================
Prediction (Paper 17, Section 7):
    W_ELM(min) / W_stored = 1/72 = 1.389%
    Product of two geometric invariants:
        f_sym = 1/3 (Level 1 pi-lock cancellation)
        Delta = 1/24 (Yang-Mills mass gap)
    W_ELM(min) = W_stored * (1/3) * (1/24) = W_stored / 72

Test: Compute dW_ELM / W_stored for each ELM crash in the Pegasus dataset.
    - If ALL Type-I ELMs have dW/W >= 1/72 = 1.389%, theorem is consistent.
    - If ANY Type-I ELM has dW/W < 1.389% with clear margin, theorem is falsified.

Data: Pegasus spherical tokamak (A=1.1), DS2016-1 (Thome et al. PRL 2016)
    - H_Alpha2: ELM timing diagnostic
    - diamaga_plasma: diamagnetic stored energy
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import pickle
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

# Load extracted waves
waves = pickle.load(open('C:/Users/selin/merkabit_results/data_exploration/pegasus_waves.pkl', 'rb'))
outdir = 'C:/Users/selin/merkabit_results'

def get_wave(path):
    """Get wave data and construct x-axis."""
    w = waves[path]
    d = w['data']
    sfA = w['sfA']
    sfB = w['sfB']
    n = d.shape[0]
    x = sfB[0] + sfA[0] * np.arange(n)
    return x, d, w

# The prediction
FLOOR_RATIO = 1.0 / 72.0  # = 0.013889 = 1.389%
print("=" * 70)
print("ELM FLOOR THEOREM TEST")
print("=" * 70)
print(f"Prediction: W_ELM(min) / W_stored = 1/72 = {FLOOR_RATIO:.6f} = {FLOOR_RATIO*100:.3f}%")
print(f"Falsified by: ANY Type-I ELM with dW/W < {FLOOR_RATIO*100:.3f}%")
print()

# Define all shots with both H-alpha and diamagnetic energy
shot_configs = {
    'T071136': {
        'halpha': 'Figure21/T071136/H_Alpha2',
        'diamag': 'Figure21/T071136/diamaga_plasma',
    },
    'T071139': {
        'halpha': 'Figure21/T071139/H_Alpha2',
        'diamag': 'Figure21/T071139/diamaga_plasma',
    },
    'T065678': {
        'halpha': 'Figure3/T065678/h_alpha2',
        'diamag': 'Figure3/T065678/diamaga_plasma',
    },
    'T065679': {
        'halpha': 'Figure3/T065679/h_alpha2',
        'diamag': 'Figure3/T065679/diamaga_plasma',
    },
}

all_results = []

for shot_name, signals in shot_configs.items():
    print(f"\n--- Shot {shot_name} ---")

    # Load signals
    t_ha, ha, _ = get_wave(signals['halpha'])
    t_dia, dia, _ = get_wave(signals['diamag'])

    dt_ha = t_ha[1] - t_ha[0]

    print(f"  H_alpha: {ha.shape[0]} pts, dt={dt_ha*1e6:.1f} us")
    print(f"  diamag range: [{dia.min():.6f}, {dia.max():.6f}]")

    # Determine sign convention for diamag
    # Pegasus stores diamag as negative in some shots
    dia_work = np.abs(dia)  # work with absolute values

    # Find H-mode phase (where stored energy is elevated)
    dia_med = np.median(dia_work)
    dia_max = dia_work.max()
    hmode_thresh = dia_med + 0.3 * (dia_max - dia_med)

    # ELM detection from H-alpha
    ha_med = np.median(ha)
    ha_std = np.std(ha)
    min_dist = max(int(0.0005 / dt_ha), 10)  # 0.5 ms min separation

    peaks, props = find_peaks(ha, height=ha_med + 2*ha_std,
                               distance=min_dist, prominence=ha_std)

    print(f"  H-alpha ELM peaks: {len(peaks)}")

    for ip_elm, p in enumerate(peaks):
        t_elm = t_ha[p]

        # W_stored: mean diamag in 1-3 ms window BEFORE ELM crash
        pre_mask = (t_dia > t_elm - 0.003) & (t_dia < t_elm - 0.0005)
        # W_post: mean diamag in 0.5-3 ms window AFTER ELM crash
        post_mask = (t_dia > t_elm + 0.0005) & (t_dia < t_elm + 0.003)

        if not (pre_mask.any() and post_mask.any()):
            continue

        W_pre = np.mean(dia_work[pre_mask])
        W_post = np.mean(dia_work[post_mask])

        # Skip if not in H-mode or if energy is negligible
        if W_pre < hmode_thresh * 0.5:
            continue
        if W_pre <= 0 or W_post <= 0:
            continue

        # dW_ELM = energy lost in the crash
        dW = W_pre - W_post

        # The critical ratio
        dW_over_W = dW / W_pre

        # Check if this is a real ELM (positive energy loss)
        if dW <= 0:
            continue

        # Store result
        result = {
            'shot': shot_name,
            'elm_idx': ip_elm,
            't_elm': t_elm,
            'W_pre': W_pre,
            'W_post': W_post,
            'dW': dW,
            'dW_over_W': dW_over_W,
            'above_floor': dW_over_W >= FLOOR_RATIO,
        }
        all_results.append(result)

        status = "ABOVE FLOOR" if result['above_floor'] else "*** BELOW FLOOR ***"
        print(f"    ELM {ip_elm}: t={t_elm*1e3:.2f}ms  W_pre={W_pre:.6f}  dW/W={dW_over_W*100:.3f}%  {status}")

# ============================================================
# ANALYSIS
# ============================================================
print("\n" + "=" * 70)
print("ELM FLOOR THEOREM — RESULTS")
print("=" * 70)

if not all_results:
    print("No valid ELMs found!")
else:
    dW_W_all = np.array([r['dW_over_W'] for r in all_results])
    W_pre_all = np.array([r['W_pre'] for r in all_results])

    n_total = len(all_results)
    n_above = sum(1 for r in all_results if r['above_floor'])
    n_below = sum(1 for r in all_results if not r['above_floor'])

    print(f"\nTotal ELMs analyzed: {n_total}")
    print(f"Above floor (dW/W >= {FLOOR_RATIO*100:.3f}%): {n_above}")
    print(f"Below floor (dW/W <  {FLOOR_RATIO*100:.3f}%): {n_below}")
    print()
    print(f"dW/W statistics:")
    print(f"  Min:    {dW_W_all.min()*100:.4f}%")
    print(f"  Max:    {dW_W_all.max()*100:.4f}%")
    print(f"  Mean:   {np.mean(dW_W_all)*100:.4f}%")
    print(f"  Median: {np.median(dW_W_all)*100:.4f}%")
    print(f"  Std:    {np.std(dW_W_all)*100:.4f}%")
    print()
    print(f"Floor prediction: {FLOOR_RATIO*100:.4f}%")
    print(f"Minimum observed: {dW_W_all.min()*100:.4f}%")
    print(f"Margin: {(dW_W_all.min() - FLOOR_RATIO)*100:.4f} percentage points")
    print()

    if n_below == 0:
        print("=" * 50)
        print("VERDICT: THEOREM CONSISTENT")
        print(f"All {n_total} ELMs have dW/W >= 1/72 = {FLOOR_RATIO*100:.3f}%")
        print(f"Smallest observed: {dW_W_all.min()*100:.3f}% (margin: {(dW_W_all.min()/FLOOR_RATIO - 1)*100:.1f}% above floor)")
        print("=" * 50)
    else:
        print("=" * 50)
        print("VERDICT: THEOREM FALSIFIED")
        print(f"{n_below} ELMs found below floor of {FLOOR_RATIO*100:.3f}%")
        for r in all_results:
            if not r['above_floor']:
                print(f"  Shot {r['shot']} ELM {r['elm_idx']}: dW/W = {r['dW_over_W']*100:.4f}%")
        print("=" * 50)

    # Distribution relative to floor
    print(f"\ndW/W distribution (sorted):")
    for r in sorted(all_results, key=lambda x: x['dW_over_W']):
        flag = " <-- BELOW FLOOR" if not r['above_floor'] else ""
        print(f"  {r['shot']} ELM {r['elm_idx']:2d}: dW/W = {r['dW_over_W']*100:.4f}%  "
              f"(W_pre={r['W_pre']:.6f}, dW={r['dW']:.6f}){flag}")

    # ============================================================
    # PLOT
    # ============================================================
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    # Panel 1: Histogram of dW/W with floor line
    ax = axes[0]
    ax.hist(dW_W_all * 100, bins=15, color='#2E75B6', edgecolor='white', alpha=0.8)
    ax.axvline(FLOOR_RATIO * 100, color='red', lw=2, ls='--', label=f'Floor = 1/72 = {FLOOR_RATIO*100:.2f}%')
    ax.set_xlabel('dW_ELM / W_stored (%)', fontsize=12)
    ax.set_ylabel('Count', fontsize=12)
    ax.set_title('ELM Energy Loss Distribution', fontsize=13, fontweight='bold')
    ax.legend(fontsize=10)

    # Panel 2: dW/W vs W_stored (scatter)
    ax = axes[1]
    colors = ['green' if r['above_floor'] else 'red' for r in all_results]
    ax.scatter(W_pre_all, dW_W_all * 100, c=colors, s=80, edgecolors='black', zorder=3)
    ax.axhline(FLOOR_RATIO * 100, color='red', lw=2, ls='--', label='Floor = 1/72')
    ax.set_xlabel('W_stored (pre-ELM)', fontsize=12)
    ax.set_ylabel('dW_ELM / W_stored (%)', fontsize=12)
    ax.set_title('ELM Floor vs Stored Energy', fontsize=13, fontweight='bold')
    ax.legend(fontsize=10)

    # Panel 3: Sorted dW/W with floor
    ax = axes[2]
    sorted_dW = np.sort(dW_W_all) * 100
    ax.bar(range(len(sorted_dW)), sorted_dW, color=['red' if v < FLOOR_RATIO*100 else '#2E75B6' for v in sorted_dW],
           edgecolor='white')
    ax.axhline(FLOOR_RATIO * 100, color='red', lw=2, ls='--', label=f'Floor = 1/72 = {FLOOR_RATIO*100:.2f}%')
    ax.set_xlabel('ELM index (sorted)', fontsize=12)
    ax.set_ylabel('dW_ELM / W_stored (%)', fontsize=12)
    ax.set_title('All ELMs Sorted by Energy Loss', fontsize=13, fontweight='bold')
    ax.legend(fontsize=10)

    plt.suptitle('ELM Floor Theorem Test — Pegasus DS2016-1\n'
                 f'Prediction: dW/W ≥ 1/72 = {FLOOR_RATIO*100:.3f}%  |  '
                 f'N = {n_total} ELMs  |  Min observed = {dW_W_all.min()*100:.3f}%',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(f'{outdir}/elm_floor_theorem_test.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved: {outdir}/elm_floor_theorem_test.png")
