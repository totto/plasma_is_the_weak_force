"""
Pegasus Tokamak — Ratio-of-3 Tests
Three independent tests from Thome et al. PRL 2016 data:
  Test 1: pe_hmode / pe_lmode pedestal pressure ratio
  Test 2: ELM W_stored drop ratio (diamagnetic energy before/after ELM crash)
  Test 3: L-H power threshold scaling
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
outdir = 'C:/Users/selin/merkabit_results/data_exploration'

def get_wave(path):
    """Get wave data and construct x-axis."""
    w = waves[path]
    d = w['data']
    sfA = w['sfA']
    sfB = w['sfB']
    n = d.shape[0]
    x = sfB[0] + sfA[0] * np.arange(n)
    return x, d, w

# ============================================================
# TEST 1: Pedestal Pressure Ratio pe_hmode / pe_lmode
# ============================================================
print("=" * 70)
print("TEST 1: Pedestal Electron Pressure Ratio (Figure 11)")
print("=" * 70)

# pe_hmode_set: 26 data points (pe vs radial position)
# pe_lmode_set: 40 data points
# redge_h: radial coordinate for H-mode
# r_low: radial coordinate for L-mode
# fit_pe_hmode_set_width_75: fitted H-mode profile
# fit_pe_lmode_set: fitted L-mode profile

_, pe_hmode, _ = get_wave('Figure11/pe_hmode_set')
_, pe_lmode, _ = get_wave('Figure11/pe_lmode_set')
_, redge_h, _ = get_wave('Figure11/redge_h')
_, r_low, _ = get_wave('Figure11/r_low')

# Fitted profiles (smooth)
x_fit_h, fit_pe_h, _ = get_wave('Figure11/fit_pe_hmode_set_width_75')
x_fit_l, fit_pe_l, _ = get_wave('Figure11/fit_pe_lmode_set')

print(f"\nH-mode pedestal data: {pe_hmode.shape}, radial coord: {redge_h.shape}")
print(f"  pe_hmode range: [{pe_hmode.min():.3f}, {pe_hmode.max():.3f}] kPa")
print(f"  radial range: [{redge_h.min():.3f}, {redge_h.max():.3f}] cm")

print(f"\nL-mode data: {pe_lmode.shape}, radial coord: {r_low.shape}")
print(f"  pe_lmode range: [{pe_lmode.min():.3f}, {pe_lmode.max():.3f}] kPa")
print(f"  radial range: [{r_low.min():.3f}, {r_low.max():.3f}] cm")

print(f"\nFitted H-mode profile: {fit_pe_h.shape}")
print(f"  x range: [{x_fit_h[0]:.3f}, {x_fit_h[-1]:.3f}]")
print(f"  pe range: [{fit_pe_h.min():.3f}, {fit_pe_h.max():.3f}] kPa")

print(f"\nFitted L-mode profile: {fit_pe_l.shape}")
print(f"  x range: [{x_fit_l[0]:.3f}, {x_fit_l[-1]:.3f}]")
print(f"  pe range: [{fit_pe_l.min():.3f}, {fit_pe_l.max():.3f}] kPa")

# The key ratio: peak pedestal pressure H-mode / peak pressure L-mode
pe_ped_h = fit_pe_h.max()  # peak of the fitted H-mode pedestal
pe_ped_l = fit_pe_l.max()  # peak of the fitted L-mode profile

# Also compute from raw data
pe_ped_h_raw = pe_hmode.max()
pe_ped_l_raw = pe_lmode.max()

ratio_fit = pe_ped_h / pe_ped_l
ratio_raw = pe_ped_h_raw / pe_ped_l_raw

print(f"\n{'='*50}")
print(f"PEDESTAL PRESSURE RATIO:")
print(f"  Fitted:  pe_H / pe_L = {pe_ped_h:.3f} / {pe_ped_l:.3f} = {ratio_fit:.4f}")
print(f"  Raw:     pe_H / pe_L = {pe_ped_h_raw:.3f} / {pe_ped_l_raw:.3f} = {ratio_raw:.4f}")
print(f"  |fit_ratio - 3.0| / 3.0 = {abs(ratio_fit - 3.0)/3.0*100:.1f}%")
print(f"  |raw_ratio - 3.0| / 3.0 = {abs(ratio_raw - 3.0)/3.0*100:.1f}%")
print(f"{'='*50}")

# Also compute the ratio at matched radial positions
# The profiles should be compared at the same radial location
# Use the fitted curves which are on continuous x-axes
# Find the pedestal top in H-mode (where gradient is steepest)
grad_h = np.gradient(fit_pe_h, x_fit_h)
ped_top_idx = np.argmin(grad_h)  # steepest negative gradient = pedestal
ped_top_x = x_fit_h[ped_top_idx]
ped_top_pe = fit_pe_h[ped_top_idx]

# Interpolate L-mode to same x position
from scipy.interpolate import interp1d
try:
    f_lmode = interp1d(x_fit_l, fit_pe_l, bounds_error=False, fill_value='extrapolate')
    pe_l_at_pedtop = float(f_lmode(ped_top_x))
    if pe_l_at_pedtop > 0:
        ratio_matched = ped_top_pe / pe_l_at_pedtop
        print(f"\nAt pedestal top (r={ped_top_x:.2f} cm):")
        print(f"  pe_H = {ped_top_pe:.3f}, pe_L = {pe_l_at_pedtop:.3f}")
        print(f"  Ratio = {ratio_matched:.4f}")
except:
    pass

# Compute ratio profile: pe_H(r) / pe_L(r) across the overlap region
# Find common x range
x_common = np.linspace(max(x_fit_h[0], x_fit_l[0]), min(x_fit_h[-1], x_fit_l[-1]), 200)
f_h = interp1d(x_fit_h, fit_pe_h, bounds_error=False, fill_value=np.nan)
f_l = interp1d(x_fit_l, fit_pe_l, bounds_error=False, fill_value=np.nan)
pe_h_interp = f_h(x_common)
pe_l_interp = f_l(x_common)

# Only compute ratio where both are positive and L-mode is not tiny
valid = (pe_h_interp > 0.5) & (pe_l_interp > 0.5)
if valid.any():
    ratio_profile = pe_h_interp[valid] / pe_l_interp[valid]
    x_ratio = x_common[valid]
    print(f"\nRatio profile pe_H/pe_L across pedestal region:")
    print(f"  x range: [{x_ratio[0]:.2f}, {x_ratio[-1]:.2f}] cm")
    print(f"  ratio range: [{ratio_profile.min():.3f}, {ratio_profile.max():.3f}]")
    print(f"  mean ratio: {ratio_profile.mean():.3f}")

# ============================================================
# TEST 2: ELM Stored Energy Drop (Figure 21)
# ============================================================
print("\n" + "=" * 70)
print("TEST 2: ELM Stored Energy Drop Ratio (Figure 21)")
print("=" * 70)

# Multiple shots with H_alpha + diamagnetic energy
elm_shots = {
    'T071136': {
        'halpha': 'Figure21/T071136/H_Alpha2',
        'diamag': 'Figure21/T071136/diamaga_plasma',
        'ip': 'Figure21/T071136/ip_neg',
    },
    'T071139': {
        'halpha': 'Figure21/T071139/H_Alpha2',
        'diamag': 'Figure21/T071139/diamaga_plasma',
        'ip': 'Figure21/T071139/ip_neg',
    },
}

# Also shot from Fig 3 with more signals
fig3_shots = {
    'T065678': {
        'halpha': 'Figure3/T065678/h_alpha2',
        'diamag': 'Figure3/T065678/diamaga_plasma',
        'ip': 'Figure3/T065678/Ip_neg',
    },
    'T065679': {
        'halpha': 'Figure3/T065679/h_alpha2',
        'diamag': 'Figure3/T065679/diamaga_plasma',
        'ip': 'Figure3/T065679/Ip_neg',
    },
}

# Fig 17 shot
fig17_shots = {
    'T067014': {
        'halpha': 'Figure17/T067014/H_Alpha2',
        'ip': 'Figure17/T067014/ip_neg',
        'p_in': 'Figure17/T067014/p_in',
    },
}

all_shot_data = {}
all_shot_data.update(elm_shots)
all_shot_data.update(fig3_shots)
all_shot_data.update(fig17_shots)

all_elm_ratios = []

for shot_name, signals in all_shot_data.items():
    print(f"\n--- Shot {shot_name} ---")

    # Load H-alpha
    t_ha, ha, _ = get_wave(signals['halpha'])
    print(f"  H_alpha: {ha.shape}, t=[{t_ha[0]*1e3:.2f}, {t_ha[-1]*1e3:.2f}] ms")

    # Load diamagnetic energy if available
    has_diamag = 'diamag' in signals
    if has_diamag:
        t_dia, dia, _ = get_wave(signals['diamag'])
        print(f"  diamag: {dia.shape}, t=[{t_dia[0]*1e3:.2f}, {t_dia[-1]*1e3:.2f}] ms")
        print(f"    range: [{dia.min():.6f}, {dia.max():.6f}]")

    # Load Ip
    t_ip, ip, _ = get_wave(signals['ip'])
    print(f"  Ip_neg: {ip.shape}, max={ip.max():.0f} A")

    # Detect ELMs from H-alpha spikes
    # Focus on H-mode phase (Ip > 50% of max, H-alpha has signal)
    ip_thresh = ip.max() * 0.5
    hmode_start = None
    for i in range(len(ip)):
        if ip[i] > ip_thresh:
            hmode_start = t_ip[i]
            break

    if hmode_start is None:
        print("  No H-mode detected (Ip never reaches threshold)")
        continue

    print(f"  H-mode starts at t ~ {hmode_start*1e3:.2f} ms")

    # ELM detection on H-alpha
    # Restrict to H-mode phase
    ha_mask = t_ha > hmode_start
    t_ha_hm = t_ha[ha_mask]
    ha_hm = ha[ha_mask]

    # Find ELM spikes
    ha_med = np.median(ha_hm)
    ha_std = np.std(ha_hm)
    dt_ha = t_ha[1] - t_ha[0]  # 1 us
    min_dist = int(0.0005 / dt_ha)  # 0.5 ms minimum ELM separation

    peaks, props = find_peaks(ha_hm, height=ha_med + 2*ha_std,
                               distance=max(min_dist, 10), prominence=ha_std)

    print(f"  ELM peaks in H-alpha: {len(peaks)}")

    if len(peaks) > 0 and has_diamag:
        # For each ELM, find the diamag value before and after
        for ip_elm, p in enumerate(peaks[:15]):
            t_elm = t_ha_hm[p]
            ha_val = ha_hm[p]

            # Find diamag before ELM (1-3 ms before)
            pre_mask = (t_dia > t_elm - 0.003) & (t_dia < t_elm - 0.0005)
            post_mask = (t_dia > t_elm + 0.0005) & (t_dia < t_elm + 0.003)

            if pre_mask.any() and post_mask.any():
                dia_pre = np.mean(dia[pre_mask])
                dia_post = np.mean(dia[post_mask])

                # The ratio: pre/post (how much energy was there before vs after)
                if dia_post != 0 and dia_pre != 0:
                    if dia_pre > 0 and dia_post > 0:
                        ratio = dia_pre / dia_post
                    elif dia_pre < 0 and dia_post < 0:
                        ratio = dia_post / dia_pre  # both negative, invert
                    else:
                        ratio = np.nan

                    if not np.isnan(ratio) and 0.5 < ratio < 20:
                        all_elm_ratios.append(ratio)
                        if ip_elm < 5:
                            print(f"    ELM {ip_elm}: t={t_elm*1e3:.3f}ms, "
                                  f"Ha={ha_val:.3f}, dia_pre={dia_pre:.6f}, "
                                  f"dia_post={dia_post:.6f}, ratio={ratio:.4f}")

    elif len(peaks) > 0:
        # No diamag, just report ELM timing
        for ip_elm, p in enumerate(peaks[:5]):
            print(f"    ELM {ip_elm}: t={t_ha_hm[p]*1e3:.3f}ms, Ha={ha_hm[p]:.4f}")

    # Store for plotting
    all_shot_data[shot_name]['t_ha'] = t_ha
    all_shot_data[shot_name]['ha'] = ha
    if has_diamag:
        all_shot_data[shot_name]['t_dia'] = t_dia
        all_shot_data[shot_name]['dia'] = dia
    all_shot_data[shot_name]['peaks'] = peaks if len(peaks) > 0 else np.array([])
    all_shot_data[shot_name]['t_ha_hm'] = t_ha_hm
    all_shot_data[shot_name]['ha_hm'] = ha_hm

if all_elm_ratios:
    all_elm_ratios = np.array(all_elm_ratios)
    print(f"\n{'='*50}")
    print(f"ELM STORED ENERGY RATIO (W_pre / W_post):")
    print(f"  N = {len(all_elm_ratios)} ELMs")
    print(f"  Mean:   {np.mean(all_elm_ratios):.4f}")
    print(f"  Median: {np.median(all_elm_ratios):.4f}")
    print(f"  Std:    {np.std(all_elm_ratios):.4f}")
    print(f"  |mean - 3.0| / 3.0 = {abs(np.mean(all_elm_ratios)-3)/3*100:.1f}%")
    print(f"  All values: {all_elm_ratios}")
    print(f"{'='*50}")
else:
    print("\n  No valid ELM ratios computed")

# ============================================================
# TEST 3: L-H Power Threshold (Figure 14 & 17)
# ============================================================
print("\n" + "=" * 70)
print("TEST 3: L-H Power Threshold (Figure 14)")
print("=" * 70)

# Figure 14 has nebar_hfs vs p_oh_hfs (ohmic power at L-H transition)
_, nebar, _ = get_wave('Figure14/nebar_hfs')
_, p_oh, _ = get_wave('Figure14/p_oh_hfs')

# Also the divertor-configuration subset
_, nebar_div, _ = get_wave('Figure14/PowerThresholdScan_div/nebar_hfs')
_, p_oh_div, _ = get_wave('Figure14/PowerThresholdScan_div/p_oh_hfs')

print(f"Full dataset: {len(nebar)} points")
print(f"  nebar: [{nebar.min():.3f}, {nebar.max():.3f}] x10^19 m^-3")
print(f"  P_oh:  [{p_oh.min():.0f}, {p_oh.max():.0f}] W")

print(f"\nDivertor subset: {len(nebar_div)} points")
print(f"  nebar: [{nebar_div.min():.3f}, {nebar_div.max():.3f}]")
print(f"  P_oh:  [{p_oh_div.min():.0f}, {p_oh_div.max():.0f}] W")

# Figure 17 has P_lhexp — the L-H threshold as a function of time
t_plh, plh, _ = get_wave('Figure17/P_lhexp')
print(f"\nP_lhexp: {plh.shape}")
print(f"  t range: [{t_plh[0]*1e3:.3f}, {t_plh[-1]*1e3:.3f}] ms")
print(f"  P range: [{plh.min():.0f}, {plh.max():.0f}] W")

# The power threshold ratio: P_oh at high density / P_oh at low density
# Sort by density and compute ratio of power at quartiles
sorted_idx = np.argsort(nebar)
n_sorted = nebar[sorted_idx]
p_sorted = p_oh[sorted_idx]

q1 = len(nebar) // 4
q3 = 3 * len(nebar) // 4
p_low_n = np.median(p_sorted[:q1])
p_high_n = np.median(p_sorted[q3:])
n_low = np.median(n_sorted[:q1])
n_high = np.median(n_sorted[q3:])

print(f"\nPower at low density (nebar ~ {n_low:.2f}): {p_low_n:.0f} W")
print(f"Power at high density (nebar ~ {n_high:.2f}): {p_high_n:.0f} W")
print(f"P_high / P_low = {p_high_n/p_low_n:.3f}")

# Also: what's the ratio of max P_in to P_LH threshold?
# From Fig 17, shot T067014
t_pin, pin, _ = get_wave('Figure17/T067014/p_in')
t_ha17, ha17, _ = get_wave('Figure17/T067014/H_Alpha2')

# Find P_in at the L-H transition time (from H-alpha jump)
ha17_med = np.median(ha17)
ha17_std = np.std(ha17)
dt17 = t_ha17[1] - t_ha17[0]
peaks17, _ = find_peaks(ha17, height=ha17_med + 3*ha17_std, distance=int(0.001/dt17))
if len(peaks17) > 0:
    t_first_elm = t_ha17[peaks17[0]]
    # P_in just before first ELM
    pin_mask = (t_pin > t_first_elm - 0.002) & (t_pin < t_first_elm)
    if pin_mask.any():
        pin_at_lh = np.mean(pin[pin_mask])
        print(f"\nP_in at L-H transition (t={t_first_elm*1e3:.2f}ms): {pin_at_lh:.0f} W")

        # P_LH from the Martin scaling
        plh_at_t = np.interp(t_first_elm, t_plh, plh)
        print(f"P_LH (Martin scaling) at same time: {plh_at_t:.0f} W")
        print(f"P_in / P_LH = {pin_at_lh/plh_at_t:.3f}")

# ============================================================
# COMPREHENSIVE PLOT
# ============================================================
print("\n" + "=" * 70)
print("Creating plots...")
print("=" * 70)

fig, axes = plt.subplots(2, 3, figsize=(18, 11))

# Panel 1: Pedestal pressure profiles
ax = axes[0, 0]
ax.plot(redge_h, pe_hmode, 'ro', markersize=5, label='H-mode data')
ax.plot(r_low, pe_lmode, 'bs', markersize=4, label='L-mode data')
ax.plot(x_fit_h, fit_pe_h, 'r-', linewidth=2, label=f'H-mode fit (max={pe_ped_h:.1f})')
ax.plot(x_fit_l, fit_pe_l, 'b-', linewidth=2, label=f'L-mode fit (max={pe_ped_l:.1f})')
ax.set_xlabel('Radial position (cm)')
ax.set_ylabel('pe (kPa)')
ax.set_title(f'Test 1: Pedestal Pressure\npe_H/pe_L = {ratio_fit:.3f} (prediction: 3.0)')
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Panel 2: Ratio profile
ax = axes[0, 1]
if valid.any():
    ax.plot(x_ratio, ratio_profile, 'k-', linewidth=2)
    ax.axhline(y=3.0, color='red', linestyle='--', linewidth=2, label='Prediction = 3.0')
    ax.axhline(y=ratio_profile.mean(), color='blue', linestyle=':', linewidth=2,
               label=f'Mean = {ratio_profile.mean():.3f}')
    ax.set_xlabel('Radial position (cm)')
    ax.set_ylabel('pe_H / pe_L')
    ax.set_title('Pressure Ratio Profile')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0, max(5, ratio_profile.max()*1.2))

# Panel 3: H-alpha + diamag for best shot
ax = axes[0, 2]
best_shot = 'T071136'
if best_shot in all_shot_data and 'dia' in all_shot_data[best_shot]:
    sd = all_shot_data[best_shot]
    t_ha_p = sd['t_ha'] * 1e3
    ha_p = sd['ha']
    t_dia_p = sd.get('t_dia', None)
    if t_dia_p is not None:
        t_dia_p = t_dia_p * 1e3
        dia_p = sd['dia']
        ax2 = ax.twinx()
        ax.plot(t_ha_p, ha_p, 'b-', linewidth=0.3, alpha=0.7, label='H-alpha')
        ax2.plot(t_dia_p, dia_p, 'r-', linewidth=0.5, alpha=0.7, label='diamag')
        ax.set_xlabel('Time (ms)')
        ax.set_ylabel('H-alpha (V)', color='blue')
        ax2.set_ylabel('diamag (Wb)', color='red')
        ax.set_title(f'Shot {best_shot}: ELM Events')
        ax.legend(loc='upper left', fontsize=8)
        ax2.legend(loc='upper right', fontsize=8)

# Panel 4: ELM ratio histogram
ax = axes[1, 0]
if len(all_elm_ratios) > 0:
    ax.hist(all_elm_ratios, bins=min(20, len(all_elm_ratios)),
            color='steelblue', alpha=0.7, edgecolor='black')
    ax.axvline(x=3.0, color='red', linestyle='--', linewidth=2, label='Prediction = 3.0')
    ax.axvline(x=np.mean(all_elm_ratios), color='blue', linestyle='-', linewidth=2,
               label=f'Mean = {np.mean(all_elm_ratios):.3f}')
    ax.set_xlabel('W_pre / W_post')
    ax.set_ylabel('Count')
    ax.set_title(f'Test 2: ELM Energy Ratio (N={len(all_elm_ratios)})')
    ax.legend()
    ax.grid(True, alpha=0.3)
else:
    ax.text(0.5, 0.5, 'No ELM ratios\n(diamag too noisy)', transform=ax.transAxes,
            ha='center', va='center', fontsize=12)
    ax.set_title('Test 2: ELM Energy Ratio')

# Panel 5: L-H power threshold scan
ax = axes[1, 1]
ax.scatter(nebar, p_oh/1e3, s=20, alpha=0.5, label='All shots')
ax.scatter(nebar_div, p_oh_div/1e3, s=30, color='red', alpha=0.7, label='Divertor config')
ax.set_xlabel('Line-avg density (10^19 m^-3)')
ax.set_ylabel('P_OH at L-H (kW)')
ax.set_title('Test 3: L-H Power Threshold Scan')
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Panel 6: Summary
ax = axes[1, 2]
ax.axis('off')
summary = f"""PEGASUS TOKAMAK (R/a ~ 1.1-1.2)
Ratio-of-3 Test Results

TEST 1: Pedestal Pressure Ratio
  pe_H / pe_L = {ratio_fit:.3f}
  |ratio - 3| / 3 = {abs(ratio_fit-3)/3*100:.1f}%

TEST 2: ELM Stored Energy Ratio
  W_pre / W_post = {'%.3f +/- %.3f' % (np.mean(all_elm_ratios), np.std(all_elm_ratios)) if len(all_elm_ratios)>0 else 'N/A'}
  N_ELMs = {len(all_elm_ratios)}

TEST 3: L-H Power Threshold
  P_high_n / P_low_n = {p_high_n/p_low_n:.3f}
  N_shots = {len(nebar)}

NOTE: Pegasus is the most extreme
spherical tokamak (lowest aspect ratio)
in the world fleet.
"""
ax.text(0.05, 0.95, summary, transform=ax.transAxes, fontsize=10,
        verticalalignment='top', fontfamily='monospace',
        bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8))

plt.tight_layout()
outpath = f'{outdir}/pegasus_ratio_of_3_test.png'
plt.savefig(outpath, dpi=150)
print(f"\nPlot saved: {outpath}")

print("\n" + "=" * 70)
print("ANALYSIS COMPLETE")
print("=" * 70)
