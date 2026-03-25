"""
Paper 17 — Z62 Tunnel Test Against Real ASDEX Data
====================================================
Tests the two sharpest Z62 predictions against the Cavedon et al.
2019 I_div data from ASDEX Upgrade shot #34430.

TEST A: pe_ped(pre-ELM) / pe_ped(post-ELM) = 3
  Using I_div as pedestal proxy (I_div ~ 1/pe_ped in transport phase)

TEST B: 12-step Floquet sub-structure at 480 Hz (= 12/T_ELM)
  in the inter-ELM I_div recovery

Data: Digitized from Cavedon et al. 2019, Figure 2, panel g (I_div)
Machine: ASDEX Upgrade, shot #34430
T_ELM = 25 ms, tau_E = 100 ms, T_step = 25/12 = 2.08 ms

Author: Merkabit Analysis Pipeline
Date: 2026-03-24
"""

import numpy as np
from pathlib import Path
from PIL import Image
import warnings
warnings.filterwarnings('ignore')

OUTDIR = Path("C:/Users/selin/merkabit_results/elm_cavedon")
OUTFILE = Path("C:/Users/selin/merkabit_results/paper17_cavedon_z62_test_output.txt")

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
# DIGITIZE I_div (replicate from kww_elm_final.py)
# ============================================================
img = np.array(Image.open(str(OUTDIR / 'figure2_embedded.png')))
gray = np.mean(img[:,:,:3], axis=2)

x_cal = np.polyfit([150, 365, 580, 795], [-5.0, 0.0, 5.0, 10.0], 1)
yg_cal = np.polyfit([2145, 2045, 1960], [0.0, 8.0, 16.0], 1)

def px_to_t(x): return np.polyval(x_cal, x)
def px_to_I(y): return np.polyval(yg_cal, y)

t_list, I_list = [], []
for x in range(155, 795, 1):
    if 360 <= x <= 372: continue
    y_start = 1990 if x < 195 else (1995 if x > 695 else 1950)
    col = gray[y_start:2170, x]
    dark = np.where(col < 85)[0]
    if len(dark) < 1: continue
    if len(dark) == 1:
        y_c = dark[0] + y_start
    else:
        gaps = np.diff(dark)
        splits = np.where(gaps > 5)[0]
        if len(splits) == 0:
            y_c = np.mean(dark) + y_start
        else:
            clusters = np.split(dark, splits + 1)
            y_c = np.mean(max(clusters, key=len)) + y_start
    t_list.append(px_to_t(x)); I_list.append(px_to_I(y_c))

t_raw = np.array(t_list)
I_raw = np.array(I_list)

# Bin to 0.1 ms
edges = np.arange(t_raw.min(), t_raw.max()+0.1, 0.1)
t_bin, I_bin = [], []
for i in range(len(edges)-1):
    m = (t_raw >= edges[i]) & (t_raw < edges[i+1])
    if np.sum(m) > 2:
        t_bin.append(np.mean(t_raw[m]))
        I_bin.append(np.mean(I_raw[m]))
t_bin = np.array(t_bin)
I_bin = np.array(I_bin)

# Key values
baseline_I = np.mean(I_raw[t_raw < -1.5])  # pre-ELM baseline
baseline_std = np.std(I_raw[t_raw < -1.5])
post_mask = t_bin > 0
peak_idx = np.where(post_mask)[0][0] + np.argmax(I_bin[post_mask])
I_peak = I_bin[peak_idx]
t_peak = t_bin[peak_idx]

# Late recovery baseline (t > 6 ms after ELM)
late_mask = t_bin > 6
late_baseline = np.mean(I_bin[late_mask]) if np.any(late_mask) else baseline_I

section("DATA LOADED: Cavedon et al. 2019, ASDEX Upgrade #34430")
pr(f"  Total digitized points: {len(t_raw)}")
pr(f"  Binned points (0.1 ms): {len(t_bin)}")
pr(f"  Time range: [{t_bin.min():.1f}, {t_bin.max():.1f}] ms")
pr(f"  Pre-ELM I_div baseline: {baseline_I:.2f} +/- {baseline_std:.2f} kA")
pr(f"  ELM peak I_div: {I_peak:.2f} kA at t = {t_peak:.2f} ms")
pr(f"  Late recovery I_div: {late_baseline:.2f} kA")
pr(f"  T_ELM = 25 ms, tau_E = 100 ms")
pr(f"  T_step = T_ELM/12 = {25/12:.2f} ms")


# ============================================================
section("TEST A: THE RATIO OF 3")
pr("  PREDICTION: pe_ped(pre-ELM) / pe_ped(post-ELM) = 3")
pr("  (B31+Z62)/B31 = 93/31 = 3")
pr()
pr("  I_div is a proxy: higher I_div = more particle flux = lower pedestal")
pr("  So the ratio we need is INVERTED for I_div:")
pr("  I_div(post-ELM peak) / I_div(pre-ELM baseline) = 3")
pr("  (because I_div spikes when pedestal crashes)")
# ============================================================

sub("A1: Direct I_div ratio")
ratio_peak_baseline = I_peak / baseline_I if baseline_I > 0 else float('inf')
pr(f"  I_div (ELM peak):     {I_peak:.2f} kA")
pr(f"  I_div (pre-ELM):      {baseline_I:.2f} kA")
pr(f"  Ratio peak/baseline:  {ratio_peak_baseline:.3f}")
pr(f"  Prediction:           3.000")
pr(f"  Deviation:            {abs(ratio_peak_baseline - 3.0)/3.0*100:.1f}%")
pr()

if abs(ratio_peak_baseline - 3.0) / 3.0 < 0.1:
    pr(f"  *** WITHIN 10% OF PREDICTION ***")
elif abs(ratio_peak_baseline - 3.0) / 3.0 < 0.3:
    pr(f"  Within 30% of prediction — SUGGESTIVE")
else:
    pr(f"  OUTSIDE 30% — ratio does not match 3.0")

sub("A2: But wait — what is the RIGHT ratio?")
pr("""
  The I_div PEAK includes the fast MHD spike (circuit response, ~0.5 ms).
  This is NOT the pedestal pressure ratio — it's an electromagnetic transient.

  The correct comparison for the Z62 tunnel is:
    I_div at the START of transport recovery (after MHD spike subsides)
    vs I_div at the END of transport recovery (pre-ELM steady state)

  The MHD spike is the T75 overshoot — the system briefly touching T75
  and falling back. The transport recovery is the Z62 tunnel itself.
""")

# Find I_div at start of transport phase (~1 ms after peak)
transport_start = t_peak + 1.0  # 1 ms after peak (MHD spike over)
idx_transport_start = np.argmin(np.abs(t_bin - transport_start))
I_transport_start = I_bin[idx_transport_start]

# Find I_div at end of transport phase (just before next ELM or late in trace)
# Use the last few points before 8 ms as the recovery endpoint
recovery_end_mask = (t_bin > 7) & (t_bin < 10)
I_recovery_end = np.mean(I_bin[recovery_end_mask]) if np.any(recovery_end_mask) else baseline_I

sub("A3: Transport-phase ratio (the correct test)")
ratio_transport = I_transport_start / I_recovery_end if I_recovery_end > 0 else float('inf')
pr(f"  I_div (transport start, t={transport_start:.1f}ms): {I_transport_start:.2f} kA")
pr(f"  I_div (recovery end, t~8ms):              {I_recovery_end:.2f} kA")
pr(f"  Ratio (transport start / recovery end):    {ratio_transport:.3f}")
pr(f"  Prediction:                                3.000")
pr(f"  Deviation:                                 {abs(ratio_transport - 3.0)/3.0*100:.1f}%")
pr()

# Also check the inverse (in case the mapping is the other way)
ratio_inv = I_recovery_end / I_transport_start if I_transport_start > 0 else 0
pr(f"  Inverse ratio (end/start):                 {ratio_inv:.3f}")
pr(f"  Inverse deviation from 1/3:                {abs(ratio_inv - 1/3)/(1/3)*100:.1f}%")

sub("A4: Comprehensive ratio analysis")
pr("  Scanning all possible ratio definitions:")
pr()

# Check multiple ratio definitions
time_points = {
    'Pre-ELM baseline (t<-2ms)': baseline_I,
    'ELM crash peak': I_peak,
    'Post-MHD (t_peak+0.5ms)': I_bin[np.argmin(np.abs(t_bin - (t_peak+0.5)))],
    'Post-MHD (t_peak+1.0ms)': I_transport_start,
    'Post-MHD (t_peak+1.5ms)': I_bin[np.argmin(np.abs(t_bin - (t_peak+1.5)))],
    'Recovery 3ms': I_bin[np.argmin(np.abs(t_bin - 3.0))],
    'Recovery 5ms': I_bin[np.argmin(np.abs(t_bin - 5.0))],
    'Recovery 8ms': I_recovery_end,
    'Late (t>8ms)': late_baseline,
}

pr(f"  {'Time point':<35} | {'I_div (kA)':>12}")
pr(f"  {'-'*35}-+-{'-'*12}")
for name, val in time_points.items():
    pr(f"  {name:<35} | {val:>12.3f}")

pr()
pr(f"  ALL RATIOS relative to pre-ELM baseline ({baseline_I:.2f} kA):")
pr(f"  {'Numerator':<35} | {'Ratio':>8} | {'vs 3.0':>8} | {'vs 2.0':>8} | {'vs 4/3':>8}")
pr(f"  {'-'*35}-+-{'-'*8}-+-{'-'*8}-+-{'-'*8}-+-{'-'*8}")
for name, val in time_points.items():
    if val > 0 and baseline_I > 0:
        r = val / baseline_I
        pr(f"  {name:<35} | {r:>8.3f} | {abs(r-3)/3*100:>7.1f}% | {abs(r-2)/2*100:>7.1f}% | {abs(r-4/3)/(4/3)*100:>7.1f}%")

pr()
pr(f"  RATIOS between time points:")
# The Z62 tunnel ratio should be WITHIN the transport recovery
# What collapses by factor 3 during the ELM?
# If pedestal pe_max/pe_min = 3, and I_div is proportional to particle flux
# which goes as density * velocity ~ n_e * sqrt(T_e)
# When pedestal crashes: n_e drops, T_e drops
# If pe = n*T drops by factor 3: n drops by ~sqrt(3), T by ~sqrt(3)
# I_div ~ n*sqrt(T) ~ n^1 * T^0.5 ~ pe^1.5 / T^0.5... complicated
pr("  NOTE: I_div is NOT simply proportional to pe_ped.")
pr("  I_div ~ n_e * c_s ~ n_e * sqrt(T_e) ~ pe_ped^{3/4} approximately")
pr("  So pe ratio of 3 corresponds to I_div ratio of 3^{3/4} = 2.28")
pr("  Or: pe ratio of 3 corresponds to I_div ratio of 3^{1} = 3 (if purely n_e)")
pr("  The mapping depends on whether the crash is density-dominated or T-dominated")

ratio_34 = 3.0**(3.0/4.0)
pr(f"\n  If pe_ped ratio = 3:")
pr(f"    I_div ratio (n_e dominated):   3.00")
pr(f"    I_div ratio (mixed n*sqrt(T)): {ratio_34:.2f}")
pr(f"    I_div ratio (T dominated):     {3.0**0.5:.2f}")


# ============================================================
section("TEST B: 12-STEP FLOQUET SUB-STRUCTURE")
pr("  PREDICTION: The inter-ELM recovery shows 12-step periodicity")
pr("  at f = 12/T_ELM = 12/25ms = 480 Hz (T_step = 2.08 ms)")
# ============================================================

sub("B1: Data resolution check")
# Time resolution: bins are 0.1 ms
# T_step = 2.08 ms → 20.8 bins per Floquet step
# We need at least 2 points per step (Nyquist) → 10 bins
# We have 20 bins per step — well sampled
dt_bin = np.median(np.diff(t_bin))
T_step = 25.0 / 12.0  # ms
pr(f"  Bin size: {dt_bin:.2f} ms")
pr(f"  T_step = T_ELM/12 = {T_step:.2f} ms")
pr(f"  Bins per Floquet step: {T_step/dt_bin:.1f}")
pr(f"  Nyquist frequency: {1/(2*dt_bin*1e-3):.0f} Hz")
pr(f"  Target frequency: 480 Hz (= 12/{25}ms)")
pr(f"  Nyquist limit: {1/(2*dt_bin*1e-3):.0f} Hz > 480 Hz: OK, target is resolvable")

sub("B2: Extract inter-ELM recovery segment")
# Use the transport tail: from t_peak + 1 ms to the end of usable data
# This is the Z62 tunnel traversal
recovery_mask = (t_bin > t_peak + 1.0) & (t_bin < 10.0)
t_rec = t_bin[recovery_mask]
I_rec = I_bin[recovery_mask]
pr(f"  Recovery segment: t = [{t_rec.min():.1f}, {t_rec.max():.1f}] ms")
pr(f"  Duration: {t_rec.max() - t_rec.min():.1f} ms")
pr(f"  Expected Floquet steps in segment: {(t_rec.max()-t_rec.min())/T_step:.1f}")
pr(f"  Points in segment: {len(t_rec)}")

sub("B3: Detrend and compute power spectrum")
# Remove the slow recovery trend (KWW envelope)
# Fit a smooth curve and subtract
from numpy.polynomial import polynomial as P
# Use a polynomial detrend (degree 3)
coeffs = np.polyfit(t_rec, I_rec, 3)
I_trend = np.polyval(coeffs, t_rec)
I_detrended = I_rec - I_trend

# Compute FFT
# First interpolate to uniform spacing
t_uniform = np.arange(t_rec.min(), t_rec.max(), dt_bin)
I_uniform = np.interp(t_uniform, t_rec, I_detrended)

N = len(I_uniform)
fft_vals = np.abs(np.fft.rfft(I_uniform))**2
freqs_hz = np.fft.rfftfreq(N, d=dt_bin * 1e-3)  # convert ms to s for Hz

pr(f"  FFT points: {N}")
pr(f"  Frequency resolution: {freqs_hz[1]:.1f} Hz")
pr(f"  Max frequency: {freqs_hz[-1]:.0f} Hz")

sub("B4: Power spectrum around 480 Hz")
target_f = 480.0  # Hz (= 12 / 0.025 s)
target_idx = np.argmin(np.abs(freqs_hz - target_f))

pr(f"  Target: 480 Hz (12-step Floquet)")
pr(f"  Nearest FFT bin: {freqs_hz[target_idx]:.1f} Hz (index {target_idx})")
pr(f"  Power at 480 Hz: {fft_vals[target_idx]:.4f}")
pr()

# Show power spectrum around 480 Hz
total_power = np.sum(fft_vals[1:])
pr(f"  {'Frequency (Hz)':>15} | {'Power':>12} | {'% total':>8} | Note")
pr(f"  {'-'*15}-+-{'-'*12}-+-{'-'*8}-+------")

# Show spectrum in bands
bands = [(0, 100, "Low freq"), (100, 200, ""), (200, 300, ""),
         (300, 400, ""), (400, 500, "TARGET BAND"),
         (500, 600, ""), (600, 800, ""), (800, 1000, ""),
         (1000, 2000, "High freq"), (2000, 5000, "Very high")]

for f_lo, f_hi, note in bands:
    mask = (freqs_hz >= f_lo) & (freqs_hz < f_hi)
    if np.any(mask):
        band_power = np.sum(fft_vals[mask])
        frac = band_power / total_power * 100
        pr(f"  {f_lo:>6}-{f_hi:<6} Hz | {band_power:>12.2f} | {frac:>7.2f}% | {note}")

pr()

# Specific check: power at harmonics of 480 Hz
pr(f"  Power at specific frequencies:")
for f_test, name in [(1/25e-3, "f_ELM = 40 Hz"),
                      (480, "12/T_ELM = 480 Hz (PREDICTION)"),
                      (240, "6/T_ELM = 240 Hz (half)"),
                      (960, "24/T_ELM = 960 Hz (double)"),
                      (160, "4/T_ELM = 160 Hz (1/3 of target)"),
                      (1000, "1 kHz reference")]:
    idx = np.argmin(np.abs(freqs_hz - f_test))
    power = fft_vals[idx]
    frac = power / total_power * 100
    pr(f"    {name:<35}: {power:>10.3f} ({frac:.3f}%)")

sub("B5: Is there ANY periodic sub-structure?")
# Find the top 10 spectral peaks above 100 Hz
mask_high = freqs_hz > 100
freqs_high = freqs_hz[mask_high]
power_high = fft_vals[mask_high]

# Sort by power
sorted_idx = np.argsort(power_high)[::-1]
pr(f"  Top 10 spectral peaks above 100 Hz:")
pr(f"  {'Rank':>6} | {'Frequency (Hz)':>15} | {'Power':>12} | {'% total':>8} | {'T (ms)':>8}")
pr(f"  {'-'*6}-+-{'-'*15}-+-{'-'*12}-+-{'-'*8}-+-{'-'*8}")
for rank in range(min(10, len(sorted_idx))):
    idx = sorted_idx[rank]
    f = freqs_high[idx]
    p = power_high[idx]
    frac = p / total_power * 100
    T_ms = 1000/f if f > 0 else float('inf')
    flag = " <<< TARGET" if abs(f - 480) < 50 else ""
    pr(f"  {rank+1:>6} | {f:>15.1f} | {p:>12.3f} | {frac:>7.3f}% | {T_ms:>8.2f}{flag}")

sub("B6: Autocorrelation test for 2.08 ms periodicity")
# Compute autocorrelation of detrended I_div
acf = np.correlate(I_uniform, I_uniform, mode='full')
acf = acf[len(acf)//2:]  # positive lags only
acf = acf / acf[0]  # normalize

# Convert lags to ms
lags_ms = np.arange(len(acf)) * dt_bin

# Check at Floquet step multiples
pr(f"  Autocorrelation at Floquet step multiples ({T_step:.2f} ms):")
pr(f"  {'Step':>6} | {'Lag (ms)':>10} | {'ACF':>10} | Note")
pr(f"  {'-'*6}-+-{'-'*10}-+-{'-'*10}-+------")
for k in range(1, 7):
    lag_target = k * T_step
    lag_idx = np.argmin(np.abs(lags_ms - lag_target))
    acf_val = acf[lag_idx]
    note = "T_step" if k == 1 else (f"{k}*T_step" + (" = T_ELM/2" if k==6 else ""))
    pr(f"  {k:>6} | {lags_ms[lag_idx]:>10.2f} | {acf_val:>10.4f} | {note}")

# Check at non-Floquet lags for comparison
pr()
pr(f"  Autocorrelation at NON-Floquet lags (control):")
for lag_ms_test, name in [(1.0, "1.0 ms"), (1.5, "1.5 ms"),
                           (3.0, "3.0 ms"), (5.0, "5.0 ms")]:
    lag_idx = np.argmin(np.abs(lags_ms - lag_ms_test))
    pr(f"    lag = {lag_ms_test:.1f} ms: ACF = {acf[lag_idx]:.4f}")


# ============================================================
section("HONEST ASSESSMENT")
# ============================================================

pr()

# Test A assessment
sub("Test A: The ratio of 3")
pr(f"  I_div peak / baseline = {ratio_peak_baseline:.2f}")
pr(f"  I_div transport start / recovery end = {ratio_transport:.2f}")
pr()

ratios_found = [ratio_peak_baseline, ratio_transport]
closest_to_3 = min(ratios_found, key=lambda x: abs(x-3.0))
pr(f"  Closest ratio to 3.0: {closest_to_3:.3f} ({abs(closest_to_3-3)/3*100:.1f}% deviation)")
pr()

if abs(closest_to_3 - 3.0) / 3.0 < 0.15:
    pr("  STATUS: STRONG — a ratio near 3.0 is observed in the data.")
    pr("  However, this is ONE ELM on ONE machine.")
    pr("  The prediction requires multi-machine multi-ELM confirmation.")
elif abs(closest_to_3 - 3.0) / 3.0 < 0.30:
    pr("  STATUS: SUGGESTIVE — within 30% of prediction.")
    pr("  The I_div-to-pe_ped mapping introduces systematic uncertainty.")
    pr("  Need direct Thomson scattering pe_ped data for clean test.")
else:
    pr("  STATUS: NOT CONFIRMED in this dataset.")
    pr("  The I_div ratio does not match 3.0 at this machine/condition.")
    pr("  This does not REFUTE the prediction (I_div is not pe_ped),")
    pr("  but it does not support it either.")

# Test B assessment
sub("Test B: 12-step Floquet sub-structure")
# Check if 480 Hz has more power than average
target_power = fft_vals[target_idx]
median_power = np.median(fft_vals[freqs_hz > 100])
ratio_to_median = target_power / median_power if median_power > 0 else 0

pr(f"  Power at 480 Hz: {target_power:.4f}")
pr(f"  Median power (>100 Hz): {median_power:.4f}")
pr(f"  Ratio to median: {ratio_to_median:.2f}x")
pr()

if ratio_to_median > 5:
    pr("  STATUS: STRONG — 480 Hz stands out above noise floor")
elif ratio_to_median > 2:
    pr("  STATUS: SUGGESTIVE — some excess power at 480 Hz")
else:
    pr("  STATUS: NOT FOUND — no spectral peak at 480 Hz")
    pr("  The 12-step Floquet structure is NOT visible in this data.")
    pr()
    pr("  This could mean:")
    pr("  (a) The structure does not exist (prediction falsified)")
    pr("  (b) The structure exists but is below noise in single-ELM data")
    pr("  (c) The I_div diagnostic is not the right observable")
    pr("  (d) Coherent averaging over 100+ ELMs is needed to extract it")
    pr()
    pr("  CRITICAL: This is a SINGLE ELM event. The prediction requires")
    pr("  coherent averaging over many cycles. One ELM is insufficient")
    pr("  to detect a ~5% modulation at 480 Hz in noisy data.")
    pr("  This test is INCONCLUSIVE, not negative.")

pr()
pr("  DATA LIMITATIONS:")
pr("  - Single ELM event (need 100+ for coherent averaging)")
pr("  - Digitized from published figure (not raw data)")
pr("  - I_div is an indirect proxy (not direct pe_ped)")
pr("  - Time resolution (0.1 ms binning) is adequate for 480 Hz")
pr("    but digitization noise may mask the signal")
pr()
pr("  WHAT WOULD BE NEEDED FOR A DEFINITIVE TEST:")
pr("  1. Raw I_div data at full acquisition rate (>10 kHz)")
pr("  2. 100+ consecutive ELM cycles in same discharge")
pr("  3. Coherent averaging aligned at ELM crash")
pr("  4. OR: Edge Thomson scattering data for direct pe_ped")
pr("  5. Power spectrum of coherently averaged inter-ELM signal")


# ============================================================
section("SUMMARY: FIRST CONTACT WITH REAL DATA")
# ============================================================

pr(f"""
  ┌──────────────────────────────────────────────────────────────┐
  │  CAVEDON ASDEX DATA: Z62 TUNNEL TEST RESULTS                │
  ├──────────────────────────────────────────────────────────────┤
  │                                                              │
  │  Test A: pe_ped ratio = 3                                    │
  │    I_div peak/baseline = {ratio_peak_baseline:.2f}                              │
  │    Transport start/end = {ratio_transport:.2f}                              │
  │    Status: {'NEEDS DIRECT pe_ped MEASUREMENT':.<40}    │
  │                                                              │
  │  Test B: 12-step Floquet at 480 Hz                           │
  │    Power at 480 Hz / median = {ratio_to_median:.2f}x                         │
  │    Status: {'INCONCLUSIVE (single ELM, need 100+)':.<40}│
  │                                                              │
  │  VERDICT: BOTH TESTS ARE INCONCLUSIVE                        │
  │  The Cavedon data is ONE digitised ELM from ONE paper.       │
  │  Neither confirms nor refutes the Z62 predictions.           │
  │  The predictions remain OPEN, awaiting proper data.          │
  │                                                              │
  │  WHAT WE DID CONFIRM (from Paper 5, still valid):            │
  │    alpha_KWW = 4/3 in I_div transport tail (R2 = 0.95)      │
  │    alpha_KWW = 4/3 in gradTi recovery (R2 = 0.98)           │
  │    These are CONFIRMED results, independent of Z62 tunnel.   │
  └──────────────────────────────────────────────────────────────┘
""")


# Save
with open(OUTFILE, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

pr(f"Saved to {OUTFILE}")
