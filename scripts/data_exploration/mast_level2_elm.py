"""
MAST Level 2: D-alpha + Wmhd ELM ratio analysis.
Uses the calibrated Level 2 data that DisruptionPy confirmed is available.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import zarr
import s3fs
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

s3_fs = s3fs.S3FileSystem(
    anon=True,
    client_kwargs={'endpoint_url': 'https://s3.echo.stfc.ac.uk'}
)

outdir = 'C:/Users/selin/merkabit_results/data_exploration'

def safe_load(group, key):
    arr = group[key]
    if arr.shape == ():
        return arr[()]
    return arr[:]

def analyze_mast_l2(shot_id):
    """Pull Level 2 D-alpha + Wmhd + Ip for ELM ratio analysis."""
    print(f"\n{'='*60}")
    print(f"MAST Shot {shot_id} — Level 2")
    print(f"{'='*60}")

    try:
        store = s3fs.S3Map(root=f'mast/level2/shots/{shot_id}.zarr', s3=s3_fs)
        root = zarr.open_group(store, mode='r')
        groups = list(root.keys())
    except Exception as e:
        print(f"  Cannot open: {e}")
        return None

    print(f"  Groups: {sorted(groups)}")

    result = {'shot': shot_id}

    # --- Equilibrium (Wmhd, q95, beta, Ip) ---
    if 'equilibrium' in root:
        eq = root['equilibrium']
        eq_keys = list(eq.keys())
        print(f"\n  equilibrium: {len(eq_keys)} arrays")

        for sig in ['wmhd', 'q95', 'beta_p', 'beta_t', 'li', 'magnetic_axis_r',
                     'magnetic_axis_z', 'time']:
            if sig in eq:
                data = safe_load(eq, sig)
                if hasattr(data, '__len__') and len(data) > 1:
                    valid = data[~np.isnan(data)] if np.issubdtype(data.dtype, np.floating) else data
                    if len(valid) > 0:
                        print(f"    {sig}: N={len(data)}, range=[{np.nanmin(data):.4g}, {np.nanmax(data):.4g}]")
                        result[sig] = data

    # --- D-alpha ---
    if 'spectrometer_visible' in root:
        sv = root['spectrometer_visible']
        sv_keys = list(sv.keys())
        print(f"\n  spectrometer_visible: {sv_keys}")

        for k in sv_keys:
            if 'dalpha' in k.lower() or 'alpha' in k.lower() or 'filter' in k.lower():
                try:
                    data = safe_load(sv, k)
                    if hasattr(data, '__len__') and len(data) > 10:
                        print(f"    {k}: N={len(data)}, range=[{np.nanmin(data):.4g}, {np.nanmax(data):.4g}]")
                        result['dalpha'] = data
                        result['dalpha_key'] = k
                except:
                    pass

        # Time for spectrometer
        if 'time' in sv:
            t = safe_load(sv, 'time')
            if hasattr(t, '__len__'):
                print(f"    time: N={len(t)}, range=[{t[0]:.4g}, {t[-1]:.4g}] s")
                result['dalpha_time'] = t

    # --- Summary (Ip, ne, etc.) ---
    if 'summary' in root:
        sm = root['summary']
        sm_keys = list(sm.keys())
        print(f"\n  summary: {sm_keys[:20]}")

        for sig in ['ip', 'power_nbi', 'power_radiated', 'line_average_n_e', 'time']:
            if sig in sm:
                try:
                    data = safe_load(sm, sig)
                    if hasattr(data, '__len__') and len(data) > 1:
                        print(f"    {sig}: N={len(data)}, range=[{np.nanmin(data):.4g}, {np.nanmax(data):.4g}]")
                        result[f'summary_{sig}'] = data
                except:
                    pass

    # --- Thomson scattering ---
    if 'thomson_scattering' in root:
        ts = root['thomson_scattering']
        ts_keys = list(ts.keys())
        print(f"\n  thomson_scattering: {ts_keys[:15]}")
        for sig in ['t_e_core', 'n_e_core', 'time']:
            if sig in ts:
                try:
                    data = safe_load(ts, sig)
                    if hasattr(data, '__len__') and len(data) > 1:
                        print(f"    {sig}: N={len(data)}, range=[{np.nanmin(data):.4g}, {np.nanmax(data):.4g}]")
                except:
                    pass

    # ============================================================
    # ELM Detection + Ratio Analysis
    # ============================================================
    has_wmhd = 'wmhd' in result and 'time' in result
    has_dalpha = 'dalpha' in result and 'dalpha_time' in result
    has_ip = 'summary_ip' in result

    if not has_wmhd:
        print("\n  No Wmhd data — skipping ELM analysis")
        return result

    t_eq = result['time']
    wmhd = result['wmhd']

    # Identify H-mode phase from Wmhd
    valid_mask = ~np.isnan(wmhd)
    t_valid = t_eq[valid_mask]
    w_valid = wmhd[valid_mask]

    if len(w_valid) < 10:
        print(f"\n  Too few valid Wmhd points ({len(w_valid)})")
        return result

    w_max = np.max(w_valid)
    w_median = np.median(w_valid)

    print(f"\n  Wmhd: max={w_max:.0f} J, median={w_median:.0f} J")

    # H-mode: Wmhd > 50% of max and t > 0.1s
    hmode_mask = (w_valid > 0.4 * w_max) & (t_valid > 0.1)
    if not hmode_mask.any():
        print("  No H-mode phase detected")
        return result

    t_hm = t_valid[hmode_mask]
    w_hm = w_valid[hmode_mask]
    print(f"  H-mode phase: t=[{t_hm[0]:.4f}, {t_hm[-1]:.4f}] s, {len(t_hm)} points")

    # Detect ELM crashes as drops in Wmhd
    # Wmhd drops during ELMs then recovers
    dt_eq = np.median(np.diff(t_hm))
    print(f"  dt_eq = {dt_eq*1e3:.2f} ms")

    # Compute W drops: look for points where W drops by > 5% of local value
    elm_ratios = []
    elm_times = []

    for i in range(2, len(w_hm) - 2):
        w_before = w_hm[i-1]
        w_at = w_hm[i]
        w_after = w_hm[i+1]

        # ELM crash: w_before > w_at (drop) and w_at < w_after (recovery starts)
        # OR: w_before significantly > w_after (net energy loss)
        if w_before > 0 and w_at > 0:
            drop_frac = (w_before - w_at) / w_before
            if drop_frac > 0.03:  # > 3% drop
                # Ratio: W before ELM / W at minimum
                ratio = w_before / w_at
                if 1.01 < ratio < 20:
                    elm_ratios.append(ratio)
                    elm_times.append(t_hm[i])

    result['elm_ratios'] = np.array(elm_ratios)
    result['elm_times'] = np.array(elm_times)

    if len(elm_ratios) > 0:
        r = np.array(elm_ratios)
        print(f"\n  ELM crashes detected: {len(r)}")
        print(f"    Mean ratio W_pre/W_min:  {np.mean(r):.4f}")
        print(f"    Median:                  {np.median(r):.4f}")
        print(f"    Std:                     {np.std(r):.4f}")
        print(f"    |median - 3| / 3 =       {abs(np.median(r)-3)/3*100:.1f}%")
        print(f"    All: {r}")
    else:
        print("  No ELM crashes detected in Wmhd")

    # Also try D-alpha if available
    if has_dalpha:
        t_da = result['dalpha_time']
        da = result['dalpha']

        # Handle multi-dimensional D-alpha (channels x time or time x channels)
        if len(da.shape) > 1:
            # Sum or take max across channels
            da = np.nanmax(da, axis=0) if da.shape[0] < da.shape[1] else np.nanmax(da, axis=1)
            print(f"  D-alpha was multi-channel, reduced to shape {da.shape}")

        # Match time length
        if len(t_da) != len(da):
            min_len = min(len(t_da), len(da))
            t_da = t_da[:min_len]
            da = da[:min_len]

        valid_da = ~np.isnan(da)
        t_da_v = t_da[valid_da]
        da_v = da[valid_da]

        # Restrict to H-mode time window
        da_hm_mask = (t_da_v > t_hm[0]) & (t_da_v < t_hm[-1])
        if da_hm_mask.any():
            t_da_hm = t_da_v[da_hm_mask]
            da_hm = da_v[da_hm_mask]

            da_med = np.median(da_hm)
            da_std = np.std(da_hm)
            dt_da = np.median(np.diff(t_da_hm))

            print(f"\n  D-alpha in H-mode: N={len(da_hm)}, dt={dt_da*1e3:.3f}ms")
            print(f"    median={da_med:.4g}, std={da_std:.4g}")

            # Find D-alpha spikes = ELMs
            peaks, props = find_peaks(da_hm, height=da_med + 2*da_std,
                                       distance=max(int(0.002/dt_da), 2) if dt_da > 0 else 5)
            print(f"    D-alpha ELM peaks: {len(peaks)}")

            result['dalpha_peaks'] = len(peaks)

    return result


# ============================================================
# Scan shots — known ELMy H-mode shots on MAST
# ============================================================
# MAST H-mode shots typically in range 20000-30000
# Test shots from DisruptionPy: 30113, 30014, 30421, 29659, 28864, 29666
# Our earlier exploration confirmed data in: 30420, 30421, 29976, 29210, 28819

test_shots = [30420, 30421, 29976, 29210, 28819, 27035, 26500,
              30113, 30014, 29659, 28864, 29666,
              24000, 25000, 23000, 22000, 21000, 20000]

all_results = {}
for shot in test_shots:
    r = analyze_mast_l2(shot)
    if r is not None and len(r.get('elm_ratios', [])) > 0:
        all_results[shot] = r

# ============================================================
# Combined Results
# ============================================================
print("\n" + "=" * 60)
print("COMBINED MAST LEVEL 2 RESULTS")
print("=" * 60)

all_ratios = []
for shot, r in sorted(all_results.items()):
    ratios = r['elm_ratios']
    all_ratios.extend(ratios.tolist())
    q95_vals = r.get('q95', np.array([]))
    q95_str = ""
    if hasattr(q95_vals, '__len__') and len(q95_vals) > 0:
        q95_valid = q95_vals[~np.isnan(q95_vals)]
        if len(q95_valid) > 0:
            q95_str = f", q95=[{np.min(q95_valid):.1f}-{np.max(q95_valid):.1f}]"
    print(f"  Shot {shot}: {len(ratios)} ELMs, "
          f"mean={np.mean(ratios):.3f}, median={np.median(ratios):.3f}{q95_str}")

if all_ratios:
    all_ratios = np.array(all_ratios)
    print(f"\n  ALL MAST SHOTS ({len(all_ratios)} ELMs):")
    print(f"    Mean:   {np.mean(all_ratios):.4f}")
    print(f"    Median: {np.median(all_ratios):.4f}")
    print(f"    Std:    {np.std(all_ratios):.4f}")
    print(f"    |mean-3|/3 = {abs(np.mean(all_ratios)-3)/3*100:.1f}%")
    print(f"    |median-3|/3 = {abs(np.median(all_ratios)-3)/3*100:.1f}%")

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    ax = axes[0]
    ax.hist(all_ratios, bins=min(25, len(all_ratios)), color='steelblue',
            alpha=0.7, edgecolor='black', linewidth=0.5)
    ax.axvline(x=3.0, color='red', linestyle='--', linewidth=2, label='Prediction = 3.0')
    ax.axvline(x=np.median(all_ratios), color='blue', linewidth=2,
               label=f'Median = {np.median(all_ratios):.3f}')
    ax.set_xlabel('W_pre / W_min')
    ax.set_ylabel('Count')
    ax.set_title(f'MAST L2 ELM Energy Ratio (N={len(all_ratios)})')
    ax.legend()
    ax.grid(True, alpha=0.3)

    ax = axes[1]
    for shot, r in sorted(all_results.items()):
        ax.scatter(r['elm_times']*1e3, r['elm_ratios'], s=15, alpha=0.6, label=f'{shot}')
    ax.axhline(y=3.0, color='red', linestyle='--', linewidth=2)
    ax.set_xlabel('Time (ms)')
    ax.set_ylabel('W_pre/W_min')
    ax.set_title('ELM Ratio vs Time')
    ax.legend(fontsize=7, ncol=2)
    ax.grid(True, alpha=0.3)

    ax = axes[2]
    shots_list = sorted(all_results.keys())
    means = [np.mean(all_results[s]['elm_ratios']) for s in shots_list]
    stds = [np.std(all_results[s]['elm_ratios']) for s in shots_list]
    x = np.arange(len(shots_list))
    ax.bar(x, means, yerr=stds, color='steelblue', alpha=0.7, capsize=5)
    ax.axhline(y=3.0, color='red', linestyle='--', linewidth=2, label='Prediction = 3.0')
    ax.set_xticks(x)
    ax.set_xticklabels([str(s) for s in shots_list], rotation=45, fontsize=8)
    ax.set_ylabel('Mean W_pre/W_min')
    ax.set_title('Per-Shot Mean')
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    plt.suptitle('MAST Level 2 — ELM Stored Energy Ratio Test', fontsize=14, y=1.02)
    plt.tight_layout()
    outpath = f'{outdir}/mast_level2_elm_ratio.png'
    plt.savefig(outpath, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved: {outpath}")

print("\n" + "=" * 60)
print("DONE")
print("=" * 60)
