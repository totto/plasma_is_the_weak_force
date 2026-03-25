"""
MAST ELM Halo Current Analysis
Pull halo_elm signals + Dalpha from shot 30420, identify ELM events,
measure peak/baseline current ratio to test the ratio-of-3 prediction.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import zarr
import s3fs
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import find_peaks, medfilt

# ============================================================
# Step 1: Load all relevant data from MAST shot 30420
# ============================================================
print("=" * 70)
print("MAST Shot 30420 — ELM Halo Current Analysis")
print("=" * 70)

s3_fs = s3fs.S3FileSystem(
    anon=True,
    client_kwargs={'endpoint_url': 'https://s3.echo.stfc.ac.uk'}
)

shot = 30420
results = {}

for level in ['level1', 'level2']:
    store = s3fs.S3Map(root=f'mast/{level}/shots/{shot}.zarr', s3=s3_fs)
    root = zarr.open_group(store, mode='r')
    results[level] = root

    print(f"\n--- Loading {level} data ---")

    if level == 'level1':
        # ---- XMB: Halo/ELM currents ----
        if 'xmb' in root:
            xmb = root['xmb']
            keys = list(xmb.keys())
            elm_keys = [k for k in keys if 'halo_elm' in k]
            print(f"  xmb: {len(keys)} arrays, {len(elm_keys)} halo_elm channels")
            print(f"  ELM channels: {elm_keys}")

            # Load all halo_elm channels
            elm_data = {}
            for k in elm_keys:
                arr = xmb[k]
                data = arr[:]
                elm_data[k] = data
                print(f"    {k}: shape={data.shape}, range=[{data.min():.4g}, {data.max():.4g}], "
                      f"mean={data.mean():.4g}, std={data.std():.4g}")

            # Look for time array
            xmb_time = None
            for tk in ['time', 'time0', 'time1', 'dim_0']:
                if tk in xmb:
                    xmb_time = xmb[tk][:]
                    print(f"    time ({tk}): [{xmb_time[0]:.6f}, {xmb_time[-1]:.6f}] s, {len(xmb_time)} pts")
                    break

            if xmb_time is None:
                # Check all keys for time-like arrays
                for k in keys:
                    arr = xmb[k]
                    if hasattr(arr, 'shape') and len(arr.shape) == 1:
                        attrs = dict(arr.attrs)
                        if 'time' in k.lower() or attrs.get('units', '') == 's':
                            print(f"    potential time: {k} shape={arr.shape} attrs={attrs}")

        # ---- AMH: Halo currents (different system) ----
        if 'amh' in root:
            amh = root['amh']
            amh_keys = list(amh.keys())
            print(f"\n  amh: {len(amh_keys)} arrays")

            amh_time = None
            for tk in ['time', 'dim_0', 'time0']:
                if tk in amh:
                    amh_time = amh[tk][:]
                    print(f"    time ({tk}): [{amh_time[0]:.6f}, {amh_time[-1]:.6f}] s, {len(amh_time)} pts")
                    break

            # Load a few halo channels
            halo_keys = [k for k in amh_keys if 'halo' in k]
            print(f"    Halo channels: {halo_keys[:10]}")
            for k in halo_keys[:4]:
                data = amh[k][:]
                print(f"    {k}: range=[{data.min():.4g}, {data.max():.4g}], std={data.std():.4g}")

        # ---- ADA: Dalpha (ELM marker) ----
        if 'ada' in root:
            ada = root['ada']
            ada_time = ada['time'][:]
            dalpha = ada['dalpha_integrated'][:]
            print(f"\n  ada/dalpha_integrated: {dalpha.shape}, range=[{dalpha.min():.3e}, {dalpha.max():.3e}]")
            print(f"    time: [{ada_time[0]:.6f}, {ada_time[-1]:.6f}] s, {len(ada_time)} pts")

        # ---- AIT: IR thermography with ELM resolution ----
        if 'ait' in root:
            ait = root['ait']
            ait_keys = list(ait.keys())
            elm_ir_keys = [k for k in ait_keys if 'elm' in k.lower()]
            print(f"\n  ait: {len(ait_keys)} arrays, ELM-related: {elm_ir_keys[:10]}")

            ait_time = None
            for tk in ['time', 'time0', 'dim_0']:
                if tk in ait:
                    t = ait[tk][:]
                    if len(t) > 100:
                        ait_time = t
                        print(f"    time ({tk}): [{t[0]:.6f}, {t[-1]:.6f}] s, {len(t)} pts")
                        break

            for k in elm_ir_keys[:4]:
                data = ait[k][:]
                print(f"    {k}: shape={data.shape}, range=[{data.min():.4g}, {data.max():.4g}]")

        # ---- AIR: More IR data ----
        if 'air' in root:
            air = root['air']
            air_keys = list(air.keys())
            elm_air_keys = [k for k in air_keys if 'elm' in k.lower()]
            print(f"\n  air: {len(air_keys)} arrays, ELM-related: {elm_air_keys[:10]}")

    elif level == 'level2':
        # Summary data
        if 'summary' in root:
            summary = root['summary']
            s_keys = list(summary.keys())
            print(f"  summary: {s_keys[:20]}")
            for k in ['ip', 'plasma_current', 'time']:
                if k in summary:
                    data = summary[k][:]
                    print(f"    {k}: shape={data.shape}, range=[{np.nanmin(data):.4g}, {np.nanmax(data):.4g}]")

print("\n" + "=" * 70)
print("Step 2: Reconstruct time axes and identify ELMs")
print("=" * 70)

# Re-access level1
store1 = s3fs.S3Map(root=f'mast/level1/shots/{shot}.zarr', s3=s3_fs)
root1 = zarr.open_group(store1, mode='r')

# Get xmb time
xmb = root1['xmb']
xmb_keys = list(xmb.keys())

# Check all xmb arrays for time
print("\nAll xmb arrays:")
for k in sorted(xmb_keys):
    arr = xmb[k]
    if hasattr(arr, 'shape'):
        attrs = dict(arr.attrs)
        label = attrs.get('label', attrs.get('description', attrs.get('units', '')))
        if len(arr.shape) == 1 and arr.shape[0] != 82500:
            print(f"  {k}: shape={arr.shape} dtype={arr.dtype} {label}")

# The halo_elm arrays are 82500 points. We need to figure out the time base.
# Check if there's a time array of the same length
for k in sorted(xmb_keys):
    arr = xmb[k]
    if hasattr(arr, 'shape') and len(arr.shape) == 1:
        if arr.shape[0] == 82500:
            if 'time' in k.lower() or k.startswith('t_'):
                print(f"  TIME MATCH: {k}: shape={arr.shape}")

# If no explicit time, construct from sampling rate
# MAST typical sampling: 500 kHz or 1 MHz for fast signals
# 82500 samples at 500 kHz = 0.165 s, at 1 MHz = 0.0825 s
# MAST shot duration ~0.3-0.5 s typically

# Check AMH for comparison (2200 points)
amh = root1['amh']
amh_keys = list(amh.keys())
print("\nAll amh arrays:")
for k in sorted(amh_keys):
    arr = amh[k]
    if hasattr(arr, 'shape'):
        attrs = dict(arr.attrs)
        label = attrs.get('label', attrs.get('description', attrs.get('units', '')))
        if len(arr.shape) == 1 and arr.shape[0] != 2200:
            print(f"  {k}: shape={arr.shape} dtype={arr.dtype} {label}")

# Load Dalpha for ELM identification
ada = root1['ada']
ada_time = ada['time'][:]
dalpha = ada['dalpha_integrated'][:]

# Load all halo_elm channels
elm_channels = {}
for k in sorted(xmb_keys):
    if 'halo_elm' in k:
        elm_channels[k] = xmb[k][:]

# Load amh halo data too
amh_halo = {}
amh_time_arr = None
for k in sorted(amh_keys):
    arr = amh[k]
    if hasattr(arr, 'shape') and len(arr.shape) == 1:
        if arr.shape[0] == 2200:
            if 'time' in k.lower():
                amh_time_arr = arr[:]
                print(f"\n  AMH time: {k}, range=[{amh_time_arr[0]:.6f}, {amh_time_arr[-1]:.6f}]")
            elif 'halo' in k:
                amh_halo[k] = arr[:]

# Also check for time in the xmb attrs
print("\nxmb root attrs:", dict(xmb.attrs))

# ============================================================
# Step 3: ELM detection from Dalpha
# ============================================================
print("\n" + "=" * 70)
print("Step 3: ELM Detection from Dalpha")
print("=" * 70)

# Filter to positive time (plasma phase)
mask = ada_time > 0
t_da = ada_time[mask]
da = dalpha[mask]

# Dalpha spikes = ELMs
# Normalize
da_med = np.median(da)
da_std = np.std(da)
da_norm = (da - da_med) / da_std

print(f"Dalpha: {len(t_da)} points, t=[{t_da[0]:.4f}, {t_da[-1]:.4f}] s")
print(f"  median={da_med:.3e}, std={da_std:.3e}")
print(f"  normalized range: [{da_norm.min():.2f}, {da_norm.max():.2f}]")

# Find peaks (ELMs)
# Dalpha sampling ~ (t_da[-1]-t_da[0])/len(t_da) = dt
dt_da = (t_da[-1] - t_da[0]) / (len(t_da) - 1)
print(f"  dt = {dt_da*1e3:.3f} ms ({1/dt_da:.0f} Hz)")

# ELMs are sharp spikes in Dalpha
peaks, properties = find_peaks(da_norm, height=2.0, distance=int(0.005/dt_da), prominence=1.5)
print(f"\nFound {len(peaks)} ELM candidates (threshold=2 sigma, min separation=5ms)")
for i, p in enumerate(peaks):
    print(f"  ELM {i}: t={t_da[p]:.4f} s, Dalpha={da[p]:.3e}, normalized={da_norm[p]:.2f}")

# Also try lower threshold
peaks_low, _ = find_peaks(da_norm, height=1.5, distance=int(0.003/dt_da), prominence=1.0)
print(f"\nWith lower threshold (1.5 sigma): {len(peaks_low)} candidates")

# ============================================================
# Step 4: Analyze halo_elm current ratios
# ============================================================
print("\n" + "=" * 70)
print("Step 4: Halo ELM Current Ratio Analysis")
print("=" * 70)

# We have 82500 points in halo_elm channels but no explicit time axis
# Let's infer the time axis from the data characteristics

# First, look at the raw data structure
for ch_name, ch_data in elm_channels.items():
    # Check for signal dynamics
    print(f"\n{ch_name}:")
    print(f"  N={len(ch_data)}, range=[{ch_data.min():.6f}, {ch_data.max():.6f}]")
    print(f"  mean={ch_data.mean():.6f}, std={ch_data.std():.6f}")

    # Look at distribution of values
    pcts = np.percentile(ch_data, [1, 5, 25, 50, 75, 95, 99])
    print(f"  percentiles [1,5,25,50,75,95,99]: {pcts}")

    # Does it have spiky structure (ELMs)?
    if ch_data.std() > 0.001:
        # Find peaks in this channel
        ch_norm = (ch_data - np.median(ch_data)) / ch_data.std()
        ch_peaks, _ = find_peaks(np.abs(ch_norm), height=3.0, distance=100)
        print(f"  Peaks (>3 sigma): {len(ch_peaks)} found")
        if len(ch_peaks) > 0:
            for pp in ch_peaks[:5]:
                print(f"    idx={pp}, value={ch_data[pp]:.6f}, normalized={ch_norm[pp]:.2f}")

# Now try AMH halo data (which might have a time axis)
print("\n--- AMH Halo Current Analysis ---")
if amh_time_arr is not None:
    print(f"AMH time: [{amh_time_arr[0]:.4f}, {amh_time_arr[-1]:.4f}] s, {len(amh_time_arr)} pts")
    dt_amh = (amh_time_arr[-1] - amh_time_arr[0]) / (len(amh_time_arr) - 1)
    print(f"  dt = {dt_amh*1e3:.3f} ms ({1/dt_amh:.0f} Hz)")
else:
    print("No AMH time axis found, checking attrs...")
    # Try to find time in amh
    for k in sorted(amh_keys):
        arr = amh[k]
        if hasattr(arr, 'shape'):
            attrs = dict(arr.attrs)
            if 'time' in str(attrs).lower() or 's' == attrs.get('units', ''):
                print(f"  {k}: attrs={attrs}")

for ch_name, ch_data in sorted(amh_halo.items())[:8]:
    print(f"\n  {ch_name}: N={len(ch_data)}, range=[{ch_data.min():.4g}, {ch_data.max():.4g}], "
          f"std={ch_data.std():.4g}")

    if ch_data.std() > 0.01 * np.abs(ch_data.mean() + 1e-10):
        # This channel has signal
        baseline = np.median(ch_data)
        peak = np.max(np.abs(ch_data))
        if baseline != 0:
            ratio = peak / np.abs(baseline)
            print(f"    baseline(median)={baseline:.4g}, peak={peak:.4g}, ratio={ratio:.3f}")

# ============================================================
# Step 5: Plot overview
# ============================================================
print("\n" + "=" * 70)
print("Step 5: Creating plots")
print("=" * 70)

fig, axes = plt.subplots(4, 1, figsize=(14, 16), sharex=False)

# Plot 1: Dalpha with ELM markers
ax = axes[0]
ax.plot(t_da * 1000, da, 'b-', linewidth=0.5, label='Dalpha integrated')
if len(peaks) > 0:
    ax.plot(t_da[peaks] * 1000, da[peaks], 'rv', markersize=8, label=f'{len(peaks)} ELMs detected')
ax.set_xlabel('Time (ms)')
ax.set_ylabel('Dalpha (ph/s)')
ax.set_title(f'MAST Shot {shot} — Dalpha (ELM Marker)')
ax.legend()
ax.grid(True, alpha=0.3)

# Plot 2: All halo_elm channels
ax = axes[1]
for ch_name, ch_data in elm_channels.items():
    ax.plot(ch_data, linewidth=0.5, label=ch_name.replace('halo_elm_', ''))
ax.set_xlabel('Sample index')
ax.set_ylabel('Current (V)')
ax.set_title(f'XMB Halo ELM Currents (6 channels)')
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Plot 3: AMH halo currents (with time axis if available)
ax = axes[2]
if amh_time_arr is not None:
    t_plot = amh_time_arr * 1000
else:
    t_plot = np.arange(2200)
for ch_name, ch_data in sorted(amh_halo.items())[:6]:
    ax.plot(t_plot, ch_data, linewidth=0.5, label=ch_name.replace('halo_', ''))
ax.set_xlabel('Time (ms)' if amh_time_arr is not None else 'Sample index')
ax.set_ylabel('Current (A)')
ax.set_title('AMH Halo Currents')
ax.legend(fontsize=7, ncol=2)
ax.grid(True, alpha=0.3)

# Plot 4: Summary — peak/baseline ratios for all channels with signal
ax = axes[3]
ratios = []
labels = []

# From xmb halo_elm
for ch_name, ch_data in elm_channels.items():
    if ch_data.std() > 0.001:
        baseline = np.median(ch_data)
        if abs(baseline) > 1e-6:
            peak = np.max(np.abs(ch_data))
            ratio = peak / np.abs(baseline)
            ratios.append(ratio)
            labels.append(ch_name.replace('halo_elm_', 'xmb_'))

# From amh halo
for ch_name, ch_data in amh_halo.items():
    if ch_data.std() > 0.01 * (np.abs(ch_data.mean()) + 1e-6):
        baseline = np.median(ch_data)
        if abs(baseline) > 1e-6:
            peak = np.max(np.abs(ch_data))
            ratio = peak / np.abs(baseline)
            if ratio < 100:  # exclude outliers
                ratios.append(ratio)
                labels.append(ch_name.replace('halo_', 'amh_'))

if ratios:
    x = np.arange(len(ratios))
    ax.bar(x, ratios, color='steelblue', alpha=0.7)
    ax.axhline(y=3.0, color='red', linestyle='--', linewidth=2, label='Prediction = 3.0')
    ax.axhline(y=3.15, color='orange', linestyle=':', linewidth=2, label='ASDEX result = 3.15')
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=7)
    ax.set_ylabel('Peak / Baseline Ratio')
    ax.set_title('Halo Current Peak/Baseline Ratios vs Prediction')
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    print(f"\nRatio summary:")
    for l, r in zip(labels, ratios):
        print(f"  {l}: {r:.3f}")
    print(f"\n  Mean ratio: {np.mean(ratios):.3f}")
    print(f"  Median ratio: {np.median(ratios):.3f}")
    print(f"  Std: {np.std(ratios):.3f}")
else:
    ax.text(0.5, 0.5, 'No channels with sufficient signal', transform=ax.transAxes,
            ha='center', va='center', fontsize=14)
    print("No channels had sufficient signal for ratio calculation")

plt.tight_layout()
outpath = 'C:/Users/selin/merkabit_results/data_exploration/mast_elm_overview.png'
plt.savefig(outpath, dpi=150)
print(f"\nPlot saved: {outpath}")

# ============================================================
# Step 6: Try more shots
# ============================================================
print("\n" + "=" * 70)
print("Step 6: Quick scan of other shots")
print("=" * 70)

for test_shot in [30421, 29976, 29210, 28819, 27035]:
    try:
        store_t = s3fs.S3Map(root=f'mast/level1/shots/{test_shot}.zarr', s3=s3_fs)
        root_t = zarr.open_group(store_t, mode='r')
        groups = list(root_t.keys())
        has_xmb = 'xmb' in groups
        has_ada = 'ada' in groups
        has_amh = 'amh' in groups

        # Quick check for ELM activity via Dalpha
        if has_ada:
            ada_t = root_t['ada']
            if 'dalpha_integrated' in ada_t:
                da_data = ada_t['dalpha_integrated'][:]
                da_max = np.nanmax(da_data)
                da_med = np.nanmedian(da_data)
                da_ratio = da_max / da_med if da_med > 0 else 0
                elm_like = da_ratio > 3  # strong spikes suggest ELMs
            else:
                da_ratio = 0
                elm_like = False
        else:
            da_ratio = 0
            elm_like = False

        print(f"  Shot {test_shot}: groups={len(groups)}, xmb={has_xmb}, amh={has_amh}, "
              f"ada={has_ada}, Da_max/med={da_ratio:.1f}, ELMy={'YES' if elm_like else 'no'}")

        # If it has xmb halo_elm, check signal levels
        if has_xmb:
            xmb_t = root_t['xmb']
            xmb_keys_t = list(xmb_t.keys())
            elm_keys_t = [k for k in xmb_keys_t if 'halo_elm' in k]
            if elm_keys_t:
                ch0 = xmb_t[elm_keys_t[0]][:]
                print(f"    halo_elm[0]: std={ch0.std():.4g}, range=[{ch0.min():.4g}, {ch0.max():.4g}]")
    except Exception as e:
        print(f"  Shot {test_shot}: Error - {e}")

print("\n" + "=" * 70)
print("DONE")
print("=" * 70)
