"""
42%/58% Transport/Stability Split Test — Pegasus DS2016-1
==========================================================
Prediction (Paper 17, Section 5):
    Z62 internal structure: W26 (Weinberg, orders 3) + N36 (neutral, orders 7)
    Transport phase: W26/Z62 = 26/62 = 41.9%
    Stability phase: N36/Z62 = 36/62 = 58.1%

    In plasma terms: 42% of inter-ELM period is transport-dominated
    (pedestal rebuilding, turbulence active), 58% is stability-dominated
    (gradient near threshold, turbulence suppressed by ExB shear).

Test: For each inter-ELM period in Pegasus H-alpha data:
    1. Normalize time to T_ELM = 1
    2. Find the slope transition point (fast recovery -> slow plateau)
    3. Check whether transition occurs at 42% +/- 3% of T_ELM

Data: Pegasus H_Alpha2 + diamaga_plasma from multiple shots
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import pickle
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import find_peaks, savgol_filter
from scipy.optimize import minimize_scalar

# Load extracted waves
waves = pickle.load(open('C:/Users/selin/merkabit_results/data_exploration/pegasus_waves.pkl', 'rb'))
outdir = 'C:/Users/selin/merkabit_results'

def get_wave(path):
    w = waves[path]
    d = w['data']
    sfA = w['sfA']
    sfB = w['sfB']
    n = d.shape[0]
    x = sfB[0] + sfA[0] * np.arange(n)
    return x, d, w

PREDICTED_SPLIT = 26.0 / 62.0  # = 0.41935 ~ 42%
print("=" * 70)
print("42%/58% TRANSPORT/STABILITY SPLIT TEST")
print("=" * 70)
print(f"Prediction: Transition at {PREDICTED_SPLIT*100:.1f}% of T_ELM")
print(f"  Transport phase (W26): 0 to {PREDICTED_SPLIT*100:.1f}% — fast recovery")
print(f"  Stability phase (N36): {PREDICTED_SPLIT*100:.1f}% to 100% — slow plateau")
print()

# All shots with both H-alpha and diamag
shot_configs = {
    'T071136_Fig21': {
        'halpha': 'Figure21/T071136/H_Alpha2',
        'diamag': 'Figure21/T071136/diamaga_plasma',
    },
    'T071139_Fig21': {
        'halpha': 'Figure21/T071139/H_Alpha2',
        'diamag': 'Figure21/T071139/diamaga_plasma',
    },
    'T065678_Fig3': {
        'halpha': 'Figure3/T065678/h_alpha2',
        'diamag': 'Figure3/T065678/diamaga_plasma',
    },
    'T065679_Fig3': {
        'halpha': 'Figure3/T065679/h_alpha2',
        'diamag': 'Figure3/T065679/diamaga_plasma',
    },
}

def find_slope_transition(t_norm, signal_norm, n_search=50):
    """
    Find the transition point where recovery slope changes.
    Uses piecewise linear fit: fast slope (0 to t_break) + slow slope (t_break to 1).
    Returns t_break that minimizes total residual.
    """
    best_t = 0.5
    best_resid = np.inf

    for frac in np.linspace(0.15, 0.85, n_search):
        mask1 = t_norm <= frac
        mask2 = t_norm > frac

        if mask1.sum() < 5 or mask2.sum() < 5:
            continue

        # Fit line to each segment
        try:
            p1 = np.polyfit(t_norm[mask1], signal_norm[mask1], 1)
            p2 = np.polyfit(t_norm[mask2], signal_norm[mask2], 1)

            resid1 = np.sum((signal_norm[mask1] - np.polyval(p1, t_norm[mask1]))**2)
            resid2 = np.sum((signal_norm[mask2] - np.polyval(p2, t_norm[mask2]))**2)

            total = resid1 + resid2
            if total < best_resid:
                best_resid = total
                best_t = frac
                best_slopes = (p1[0], p2[0])
        except:
            continue

    return best_t, best_slopes if best_resid < np.inf else (0, 0)

def find_curvature_transition(t_norm, signal_smooth):
    """
    Find transition via maximum curvature (second derivative peak).
    The point of maximum bending is where transport → stability.
    """
    if len(signal_smooth) < 20:
        return 0.5

    # Second derivative
    d2 = np.gradient(np.gradient(signal_smooth, t_norm), t_norm)

    # Look for the point of maximum absolute curvature in the middle region
    mid_mask = (t_norm > 0.1) & (t_norm < 0.9)
    if not mid_mask.any():
        return 0.5

    d2_mid = np.abs(d2[mid_mask])
    t_mid = t_norm[mid_mask]

    peak_idx = np.argmax(d2_mid)
    return t_mid[peak_idx]

# Collect all inter-ELM periods and their transition points
all_transitions_piecewise = []
all_transitions_curvature = []
all_normalized_profiles = []
all_elm_periods = []

for shot_name, signals in shot_configs.items():
    print(f"\n--- Shot {shot_name} ---")

    t_ha, ha, _ = get_wave(signals['halpha'])
    t_dia, dia, _ = get_wave(signals['diamag'])
    dia_work = np.abs(dia)

    dt = t_ha[1] - t_ha[0]

    # Detect ELMs
    ha_med = np.median(ha)
    ha_std = np.std(ha)
    min_dist = max(int(0.0005 / dt), 10)

    peaks, _ = find_peaks(ha, height=ha_med + 2*ha_std,
                           distance=min_dist, prominence=ha_std)

    print(f"  ELM peaks: {len(peaks)}")

    if len(peaks) < 2:
        print("  Need >= 2 ELMs to define inter-ELM period")
        continue

    # For each consecutive pair of ELMs, extract the inter-ELM recovery
    for i in range(len(peaks) - 1):
        t_start = t_ha[peaks[i]]
        t_end = t_ha[peaks[i+1]]
        T_elm = t_end - t_start

        if T_elm < 0.0002:  # skip if < 0.2 ms
            continue

        all_elm_periods.append(T_elm)

        # Extract diamag in this inter-ELM window
        # Start slightly after ELM crash (skip the crash itself)
        skip_frac = 0.05  # skip first 5% (the crash)
        t_win_start = t_start + skip_frac * T_elm
        t_win_end = t_end

        win_mask = (t_dia >= t_win_start) & (t_dia < t_win_end)
        if win_mask.sum() < 20:
            continue

        t_win = t_dia[win_mask]
        dia_win = dia_work[win_mask]

        # Normalize time to [0, 1]
        t_norm = (t_win - t_win_start) / (t_win_end - t_win_start)

        # Normalize signal to [0, 1]
        dia_min = dia_win.min()
        dia_max = dia_win.max()
        if dia_max - dia_min < 1e-10:
            continue
        dia_norm = (dia_win - dia_min) / (dia_max - dia_min)

        # Smooth
        win_len = min(51, len(dia_norm) // 3)
        if win_len % 2 == 0:
            win_len -= 1
        if win_len >= 5:
            dia_smooth = savgol_filter(dia_norm, win_len, 3)
        else:
            dia_smooth = dia_norm

        # Method 1: Piecewise linear fit
        t_break, slopes = find_slope_transition(t_norm, dia_smooth)
        all_transitions_piecewise.append(t_break)

        # Method 2: Maximum curvature
        t_curv = find_curvature_transition(t_norm, dia_smooth)
        all_transitions_curvature.append(t_curv)

        # Store normalized profile for ensemble averaging
        # Resample to 100 points
        t_resample = np.linspace(0, 1, 100)
        dia_resample = np.interp(t_resample, t_norm, dia_smooth)
        all_normalized_profiles.append(dia_resample)

        print(f"    Inter-ELM {i}: T_ELM={T_elm*1e3:.2f}ms  "
              f"t_break={t_break*100:.1f}%  t_curv={t_curv*100:.1f}%  "
              f"slopes=({slopes[0]:.2f}, {slopes[1]:.2f})")

# ============================================================
# ENSEMBLE AVERAGE
# ============================================================
print("\n" + "=" * 70)
print("ENSEMBLE AVERAGE ANALYSIS")
print("=" * 70)

if len(all_normalized_profiles) > 0:
    profiles = np.array(all_normalized_profiles)
    mean_profile = np.mean(profiles, axis=0)
    std_profile = np.std(profiles, axis=0)
    t_ensemble = np.linspace(0, 1, 100)

    # Find transition in ensemble average
    t_break_ensemble, slopes_ensemble = find_slope_transition(t_ensemble, mean_profile)
    t_curv_ensemble = find_curvature_transition(t_ensemble, mean_profile)

    print(f"\nEnsemble ({len(all_normalized_profiles)} inter-ELM periods):")
    print(f"  Piecewise linear transition: {t_break_ensemble*100:.1f}%")
    print(f"  Maximum curvature transition: {t_curv_ensemble*100:.1f}%")
    print(f"  Ensemble slopes: fast={slopes_ensemble[0]:.3f}, slow={slopes_ensemble[1]:.3f}")
    print(f"  Slope ratio (fast/slow): {abs(slopes_ensemble[0]/slopes_ensemble[1]) if slopes_ensemble[1] != 0 else 'inf':.2f}")

# ============================================================
# INDIVIDUAL STATISTICS
# ============================================================
print("\n" + "=" * 70)
print("42%/58% SPLIT — RESULTS")
print("=" * 70)

pw = np.array(all_transitions_piecewise)
cv = np.array(all_transitions_curvature)

if len(pw) > 0:
    print(f"\nMethod 1 — Piecewise Linear (N={len(pw)}):")
    print(f"  Mean:   {np.mean(pw)*100:.1f}%")
    print(f"  Median: {np.median(pw)*100:.1f}%")
    print(f"  Std:    {np.std(pw)*100:.1f}%")
    print(f"  |mean - 42%| = {abs(np.mean(pw) - PREDICTED_SPLIT)*100:.1f} percentage points")
    n_in_window = np.sum(np.abs(pw - PREDICTED_SPLIT) < 0.03)
    print(f"  Within ±3% of prediction: {n_in_window}/{len(pw)}")

    print(f"\nMethod 2 — Maximum Curvature (N={len(cv)}):")
    print(f"  Mean:   {np.mean(cv)*100:.1f}%")
    print(f"  Median: {np.median(cv)*100:.1f}%")
    print(f"  Std:    {np.std(cv)*100:.1f}%")
    print(f"  |mean - 42%| = {abs(np.mean(cv) - PREDICTED_SPLIT)*100:.1f} percentage points")
    n_in_window_cv = np.sum(np.abs(cv - PREDICTED_SPLIT) < 0.03)
    print(f"  Within ±3% of prediction: {n_in_window_cv}/{len(cv)}")

    # Combined assessment
    combined_mean = np.mean([np.mean(pw), np.mean(cv)])
    print(f"\nCombined mean: {combined_mean*100:.1f}%")
    print(f"Prediction: {PREDICTED_SPLIT*100:.1f}%")
    print(f"Deviation: {abs(combined_mean - PREDICTED_SPLIT)*100:.1f} percentage points")

    if abs(combined_mean - PREDICTED_SPLIT) < 0.05:
        print("\nVERDICT: CONSISTENT with 42%/58% prediction")
    elif abs(combined_mean - PREDICTED_SPLIT) < 0.10:
        print("\nVERDICT: MARGINAL — within 10 percentage points")
    else:
        print(f"\nVERDICT: NOT CONSISTENT — transition at {combined_mean*100:.0f}%, not 42%")

    if all_elm_periods:
        periods = np.array(all_elm_periods) * 1e3  # ms
        print(f"\nInter-ELM periods: {len(periods)}")
        print(f"  Mean: {np.mean(periods):.2f} ms")
        print(f"  Range: [{periods.min():.2f}, {periods.max():.2f}] ms")

    # ============================================================
    # PLOT
    # ============================================================
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # Panel 1: Ensemble average profile with transition
    ax = axes[0, 0]
    ax.plot(t_ensemble * 100, mean_profile, 'b-', lw=2, label='Ensemble mean')
    ax.fill_between(t_ensemble * 100, mean_profile - std_profile,
                     mean_profile + std_profile, alpha=0.2, color='blue')
    ax.axvline(PREDICTED_SPLIT * 100, color='red', lw=2, ls='--',
               label=f'Prediction: {PREDICTED_SPLIT*100:.0f}%')
    ax.axvline(t_break_ensemble * 100, color='green', lw=2, ls=':',
               label=f'Piecewise: {t_break_ensemble*100:.0f}%')
    ax.axvline(t_curv_ensemble * 100, color='orange', lw=2, ls='-.',
               label=f'Curvature: {t_curv_ensemble*100:.0f}%')
    ax.set_xlabel('Normalized inter-ELM time (%)', fontsize=12)
    ax.set_ylabel('Normalized stored energy', fontsize=12)
    ax.set_title('Ensemble Average Recovery Profile', fontsize=13, fontweight='bold')
    ax.legend(fontsize=9)
    ax.set_xlim(0, 100)

    # Panel 2: All individual profiles overlaid
    ax = axes[0, 1]
    for prof in all_normalized_profiles:
        ax.plot(t_ensemble * 100, prof, 'b-', alpha=0.3, lw=0.8)
    ax.plot(t_ensemble * 100, mean_profile, 'k-', lw=2, label='Mean')
    ax.axvline(PREDICTED_SPLIT * 100, color='red', lw=2, ls='--', label='42%')
    ax.set_xlabel('Normalized inter-ELM time (%)', fontsize=12)
    ax.set_ylabel('Normalized stored energy', fontsize=12)
    ax.set_title(f'All {len(all_normalized_profiles)} Inter-ELM Profiles', fontsize=13, fontweight='bold')
    ax.legend(fontsize=10)
    ax.set_xlim(0, 100)

    # Panel 3: Histogram of transition points
    ax = axes[1, 0]
    bins = np.linspace(0, 100, 20)
    ax.hist(pw * 100, bins=bins, alpha=0.6, color='#2E75B6', label='Piecewise linear', edgecolor='white')
    ax.hist(cv * 100, bins=bins, alpha=0.6, color='#E87D2F', label='Max curvature', edgecolor='white')
    ax.axvline(PREDICTED_SPLIT * 100, color='red', lw=2, ls='--',
               label=f'Prediction: {PREDICTED_SPLIT*100:.0f}%')
    ax.set_xlabel('Transition point (% of T_ELM)', fontsize=12)
    ax.set_ylabel('Count', fontsize=12)
    ax.set_title('Distribution of Transition Points', fontsize=13, fontweight='bold')
    ax.legend(fontsize=9)

    # Panel 4: Slope ratio at transition
    ax = axes[1, 1]
    # Show the derivative of ensemble average
    deriv = np.gradient(mean_profile, t_ensemble)
    ax.plot(t_ensemble * 100, deriv, 'b-', lw=2)
    ax.axvline(PREDICTED_SPLIT * 100, color='red', lw=2, ls='--',
               label=f'Prediction: {PREDICTED_SPLIT*100:.0f}%')
    ax.axvline(t_break_ensemble * 100, color='green', lw=2, ls=':',
               label=f'Piecewise break: {t_break_ensemble*100:.0f}%')
    ax.set_xlabel('Normalized inter-ELM time (%)', fontsize=12)
    ax.set_ylabel('d(W_stored)/dt (normalized)', fontsize=12)
    ax.set_title('Recovery Rate (Ensemble Derivative)', fontsize=13, fontweight='bold')
    ax.legend(fontsize=10)
    ax.set_xlim(0, 100)

    plt.suptitle('42%/58% Transport/Stability Split Test — Pegasus DS2016-1\n'
                 f'Prediction: W26/Z62 = 26/62 = {PREDICTED_SPLIT*100:.1f}%  |  '
                 f'N = {len(all_normalized_profiles)} inter-ELM periods',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(f'{outdir}/elm_42_58_split_test.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved: {outdir}/elm_42_58_split_test.png")
else:
    print("No valid inter-ELM periods found!")
