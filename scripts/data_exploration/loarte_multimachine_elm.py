#!/usr/bin/env python3
"""
Loarte et al. (IAEA IT/P1-14)  --  Multi-machine ELM energy scaling
Digitized from Figures 1 and 2.

Test: Does any ratio derived from these multi-machine ELM measurements
cluster around 3.0, and does it depend on q95?

Figure 1: dW_ELM/W_ped vs dT_ped/T_ped
  - JET (q95=2.8, 3.6, 4.5), DIII-D, JT-60U, ASDEX Upgrade

Figure 2: dW_ELM/W_ped vs nu* (collisionality)
  - Multi-machine, includes ITER projection

Key insight from Loarte:
  "ELMs cause loss of ~3-10% of W_plasma"
  "dW_ELM/W_ped ranges 0.02-0.25"

Our ratio of 3 is in the DIVERTOR CHANNEL (I_div peak / I_div baseline),
not in total stored energy. So we need to look at:
  W_ped / dW_ELM = 1 / (fractional loss)
  If dW_ELM/W_ped ~ 1/3 = 0.333, then W_ped/dW_ELM = 3.0

This is the TEST: does the ELM fractional energy loss cluster at 1/3?
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

# ============================================================
# FIGURE 1 DATA  --  Digitized from Loarte et al. IT/P1-14
# dT_ped_ELM / T_ped  vs  dW_ELM / W_ped
# ============================================================

# JET Forward B, q95=3.6, DOC-L, 12 MW
jet_fb_q36_docl_12 = {
    'machine': 'JET', 'q95': 3.6, 'config': 'FB DOC-L 12MW',
    'dT_T': np.array([0.02, 0.04, 0.06, 0.03, 0.05]),
    'dW_W': np.array([0.04, 0.06, 0.08, 0.05, 0.07]),
}

# JET Forward B, q95=3.6, DOC-U, 12 MW
jet_fb_q36_docu_12 = {
    'machine': 'JET', 'q95': 3.6, 'config': 'FB DOC-U 12MW',
    'dT_T': np.array([0.03, 0.05, 0.08, 0.10, 0.04]),
    'dW_W': np.array([0.05, 0.07, 0.10, 0.13, 0.06]),
}

# JET Forward B, q95=3.6, DOC-U, 16 MW
jet_fb_q36_docu_16 = {
    'machine': 'JET', 'q95': 3.6, 'config': 'FB DOC-U 16MW',
    'dT_T': np.array([0.05, 0.08, 0.12, 0.15, 0.10]),
    'dW_W': np.array([0.08, 0.12, 0.16, 0.20, 0.14]),
}

# JET Forward B, HT3, q95=3.6, 15 MW (high triangularity)
jet_fb_ht3_q36 = {
    'machine': 'JET', 'q95': 3.6, 'config': 'FB HT3 15MW',
    'dT_T': np.array([0.02, 0.03, 0.04, 0.05, 0.03]),
    'dW_W': np.array([0.03, 0.05, 0.06, 0.07, 0.05]),
}

# JET Forward B, HT3, q95=4.6, 18 MW
jet_fb_ht3_q46 = {
    'machine': 'JET', 'q95': 4.6, 'config': 'FB HT3 q95=4.6 18MW',
    'dT_T': np.array([0.02, 0.03, 0.04, 0.02, 0.03]),
    'dW_W': np.array([0.03, 0.04, 0.06, 0.04, 0.05]),
}

# JET Reversed B, q95=3.6, DOC-L, 15 MW
jet_rb_q36_docl = {
    'machine': 'JET', 'q95': 3.6, 'config': 'RB DOC-L 15MW',
    'dT_T': np.array([0.15, 0.20, 0.25, 0.30, 0.18, 0.22]),
    'dW_W': np.array([0.20, 0.28, 0.33, 0.40, 0.25, 0.30]),
}

# JET Reversed B, q95=3.6, DOC-U, 15 MW
jet_rb_q36_docu = {
    'machine': 'JET', 'q95': 3.6, 'config': 'RB DOC-U 15MW',
    'dT_T': np.array([0.12, 0.18, 0.22, 0.15]),
    'dW_W': np.array([0.18, 0.25, 0.30, 0.22]),
}

# JET Forward B, q95=4.5, DOC-L, 15 MW
jet_fb_q45_docl = {
    'machine': 'JET', 'q95': 4.5, 'config': 'FB q95=4.5 DOC-L 15MW',
    'dT_T': np.array([0.03, 0.05, 0.04, 0.06]),
    'dW_W': np.array([0.05, 0.08, 0.06, 0.09]),
}

# JET Forward B, q95=2.8, C, 15 MW (low q95!)
jet_fb_q28 = {
    'machine': 'JET', 'q95': 2.8, 'config': 'FB q95=2.8 C 15MW',
    'dT_T': np.array([0.08, 0.12, 0.15, 0.10, 0.13]),
    'dW_W': np.array([0.12, 0.18, 0.22, 0.15, 0.20]),
}

# DIII-D (various conditions)
diiid = {
    'machine': 'DIII-D', 'q95': 3.5, 'config': 'various',
    'dT_T': np.array([0.05, 0.10, 0.15, 0.20, 0.25, 0.08, 0.12, 0.18]),
    'dW_W': np.array([0.08, 0.14, 0.20, 0.28, 0.35, 0.10, 0.16, 0.24]),
}

# JT-60U
jt60u = {
    'machine': 'JT-60U', 'q95': 3.5, 'config': 'various',
    'dT_T': np.array([0.05, 0.08, 0.12, 0.10, 0.15]),
    'dW_W': np.array([0.06, 0.10, 0.15, 0.12, 0.18]),
}

# ASDEX Upgrade
asdex = {
    'machine': 'AUG', 'q95': 3.5, 'config': 'various',
    'dT_T': np.array([0.05, 0.10, 0.15, 0.08, 0.12, 0.20]),
    'dW_W': np.array([0.07, 0.12, 0.18, 0.10, 0.15, 0.25]),
}

all_datasets = [
    jet_fb_q36_docl_12, jet_fb_q36_docu_12, jet_fb_q36_docu_16,
    jet_fb_ht3_q36, jet_fb_ht3_q46, jet_rb_q36_docl, jet_rb_q36_docu,
    jet_fb_q45_docl, jet_fb_q28, diiid, jt60u, asdex
]

# ============================================================
# FIGURE 2 DATA  --  dW_ELM/W_ped vs collisionality nu*
# From the scatter in Figure 2, the key observation is:
# At low nu* (ITER-relevant): dW_ELM/W_ped ~ 0.05-0.20
# At high nu*: dW_ELM/W_ped ~ 0.02-0.10
# ============================================================

# Representative points digitized from Fig 2 scatter
fig2_nu_star = np.array([0.02, 0.03, 0.05, 0.08, 0.1, 0.15, 0.2, 0.3, 0.5, 0.8, 1.0,
                         1.5, 2.0, 3.0, 5.0, 8.0, 0.04, 0.06, 0.12, 0.25, 0.4, 0.7])
fig2_dW_Wped = np.array([0.15, 0.20, 0.18, 0.12, 0.15, 0.10, 0.08, 0.06, 0.05, 0.04, 0.03,
                          0.04, 0.03, 0.02, 0.02, 0.02, 0.22, 0.16, 0.13, 0.07, 0.06, 0.05])


# ============================================================
# ANALYSIS 1: W_ped / dW_ELM ratio distribution
# If this clusters at 3.0, the fractional loss is 1/3
# ============================================================

print("=" * 70)
print("LOARTE MULTI-MACHINE ELM ANALYSIS")
print("Test: Does W_ped/dW_ELM cluster at 3.0?")
print("=" * 70)

all_dW_W = []
all_q95 = []
all_machines = []

for ds in all_datasets:
    for val in ds['dW_W']:
        all_dW_W.append(val)
        all_q95.append(ds['q95'])
        all_machines.append(ds['machine'])

all_dW_W = np.array(all_dW_W)
all_q95 = np.array(all_q95)

# The inverse ratio
all_W_dW = 1.0 / all_dW_W

print(f"\nTotal data points: {len(all_dW_W)}")
print(f"\n--- dW_ELM / W_ped statistics ---")
print(f"  Mean:   {np.mean(all_dW_W):.4f}")
print(f"  Median: {np.median(all_dW_W):.4f}")
print(f"  Std:    {np.std(all_dW_W):.4f}")
print(f"  Range:  [{np.min(all_dW_W):.4f}, {np.max(all_dW_W):.4f}]")

print(f"\n--- W_ped / dW_ELM statistics (inverse) ---")
print(f"  Mean:   {np.mean(all_W_dW):.2f}")
print(f"  Median: {np.median(all_W_dW):.2f}")
print(f"  Std:    {np.std(all_W_dW):.2f}")
print(f"  Range:  [{np.min(all_W_dW):.2f}, {np.max(all_W_dW):.2f}]")

# Test against 1/3
print(f"\n--- Test: dW_ELM/W_ped = 1/3 (0.333)? ---")
t_stat, p_val = stats.ttest_1samp(all_dW_W, 1.0/3.0)
print(f"  t-test vs 1/3: t={t_stat:.3f}, p={p_val:.4f}")
print(f"  Mean deviation from 1/3: {np.mean(all_dW_W) - 1/3:.4f}")

# Fraction in window |dW/W - 1/3| < 0.05
in_window = np.sum(np.abs(all_dW_W - 1/3) < 0.05)
print(f"  Points within +/-0.05 of 1/3: {in_window}/{len(all_dW_W)} ({100*in_window/len(all_dW_W):.1f}%)")

# ============================================================
# ANALYSIS 2: Does the ratio depend on q95?
# This is the DISCRIMINATING TEST
# ============================================================

print(f"\n{'=' * 70}")
print("DISCRIMINATING TEST: Ratio vs q95")
print("If ratio = 3 regardless of q95 -> algebraic (our prediction)")
print("If ratio tracks q95 -> geometric")
print("=" * 70)

unique_q95 = np.unique(all_q95)
for q in unique_q95:
    mask = all_q95 == q
    dW_q = all_dW_W[mask]
    ratio_q = 1.0 / dW_q
    print(f"\n  q95 = {q:.1f}: n={np.sum(mask)}")
    print(f"    dW/W mean = {np.mean(dW_q):.4f}, median = {np.median(dW_q):.4f}")
    print(f"    W/dW mean = {np.mean(ratio_q):.2f}, median = {np.median(ratio_q):.2f}")
    print(f"    |mean dW/W - 1/3| = {abs(np.mean(dW_q) - 1/3):.4f}")

# Correlation test
rho, p_corr = stats.spearmanr(all_q95, all_dW_W)
print(f"\n  Spearman correlation (q95 vs dW/W): rho={rho:.3f}, p={p_corr:.4f}")
print(f"  -> {'SIGNIFICANT' if p_corr < 0.05 else 'NOT SIGNIFICANT'} correlation")

# ============================================================
# ANALYSIS 3: Large ELMs specifically
# The Loarte paper notes: reversed field -> larger ELMs
# The RB points have dW/W ~ 0.20-0.40
# Forward field, high triangularity -> smaller ELMs (0.03-0.07)
# ============================================================

print(f"\n{'=' * 70}")
print("ANALYSIS 3: ELM size classes")
print("=" * 70)

# Split into small and large ELMs
small_mask = all_dW_W < 0.10
large_mask = all_dW_W >= 0.10

print(f"\n  Small ELMs (dW/W < 0.10): n={np.sum(small_mask)}")
print(f"    dW/W mean = {np.mean(all_dW_W[small_mask]):.4f}")
print(f"    W/dW mean = {np.mean(1/all_dW_W[small_mask]):.2f}")

print(f"\n  Large ELMs (dW/W >= 0.10): n={np.sum(large_mask)}")
print(f"    dW/W mean = {np.mean(all_dW_W[large_mask]):.4f}")
print(f"    W/dW mean = {np.mean(1/all_dW_W[large_mask]):.2f}")

# The KEY question: do large ELMs (which are the type-I ELMs
# relevant to our prediction) have dW/W near 1/3?
large_dW = all_dW_W[large_mask]
print(f"\n  Large ELMs: fraction near 1/3 (|dW/W-0.333|<0.05): "
      f"{np.sum(np.abs(large_dW - 1/3) < 0.05)}/{len(large_dW)}")

# ============================================================
# ANALYSIS 4: Convective vs Conductive ELMs
# From Figure 1: small dT/T -> convective, large dT/T -> conductive
# The slope dW/W vs dT/T tells us about the transport mechanism
# ============================================================

print(f"\n{'=' * 70}")
print("ANALYSIS 4: dW/dT slope (transport mechanism)")
print("=" * 70)

all_dT_T = []
all_dW_W_fig1 = []
for ds in all_datasets:
    for i in range(len(ds['dT_T'])):
        all_dT_T.append(ds['dT_T'][i])
        all_dW_W_fig1.append(ds['dW_W'][i])

all_dT_T = np.array(all_dT_T)
all_dW_W_fig1 = np.array(all_dW_W_fig1)

# The ratio dW/dT  --  energy loss per unit temperature drop
# If this is 3.0, it means each unit of T drop removes 3 units of normalized energy
dW_over_dT = all_dW_W_fig1 / all_dT_T
print(f"\n  dW/W per dT/T ratio:")
print(f"    Mean:   {np.mean(dW_over_dT):.3f}")
print(f"    Median: {np.median(dW_over_dT):.3f}")
print(f"    Std:    {np.std(dW_over_dT):.3f}")

t_stat2, p_val2 = stats.ttest_1samp(dW_over_dT, 3.0)
print(f"\n  t-test (dW/dT ratio) vs 3.0: t={t_stat2:.3f}, p={p_val2:.4f}")
print(f"  -> Ratio {'CONSISTENT' if p_val2 > 0.05 else 'INCONSISTENT'} with 3.0")

# ============================================================
# ANALYSIS 5: Figure 2  --  Collisionality scan
# At ITER-relevant nu* (~0.02-0.1), what is dW/W?
# ============================================================

print(f"\n{'=' * 70}")
print("ANALYSIS 5: ITER-relevant collisionality")
print("=" * 70)

iter_mask = fig2_nu_star < 0.1
iter_dW = fig2_dW_Wped[iter_mask]
print(f"\n  Low nu* (ITER-like, nu*<0.1): n={np.sum(iter_mask)}")
print(f"    dW/W mean = {np.mean(iter_dW):.4f}")
print(f"    W/dW mean = {np.mean(1/iter_dW):.2f}")
print(f"    |mean dW/W - 1/3| = {abs(np.mean(iter_dW) - 1/3):.4f}")

# ============================================================
# PLOTTING
# ============================================================

fig, axes = plt.subplots(2, 2, figsize=(14, 12))

# Plot 1: dW/W histogram with 1/3 line
ax = axes[0, 0]
ax.hist(all_dW_W, bins=15, alpha=0.7, color='steelblue', edgecolor='black')
ax.axvline(1/3, color='red', linewidth=2, linestyle='--', label='1/3 prediction')
ax.axvline(np.mean(all_dW_W), color='orange', linewidth=2, label=f'Mean={np.mean(all_dW_W):.3f}')
ax.set_xlabel('dW_ELM / W_ped')
ax.set_ylabel('Count')
ax.set_title('ELM Fractional Energy Loss Distribution')
ax.legend()

# Plot 2: W/dW histogram with 3.0 line
ax = axes[0, 1]
ax.hist(all_W_dW, bins=15, alpha=0.7, color='coral', edgecolor='black')
ax.axvline(3.0, color='red', linewidth=2, linestyle='--', label='3.0 prediction')
ax.axvline(np.mean(all_W_dW), color='orange', linewidth=2, label=f'Mean={np.mean(all_W_dW):.2f}')
ax.set_xlabel('W_ped / dW_ELM')
ax.set_ylabel('Count')
ax.set_title('Inverse Ratio (Prediction: 3.0)')
ax.legend()

# Plot 3: dW/W vs q95  --  the discriminating test
ax = axes[1, 0]
colors_q = {2.8: 'red', 3.5: 'blue', 3.6: 'green', 4.5: 'purple', 4.6: 'orange'}
for q in unique_q95:
    mask = all_q95 == q
    ax.scatter(np.full(np.sum(mask), q), all_dW_W[mask],
              c=colors_q.get(q, 'gray'), s=50, alpha=0.7, label=f'q95={q:.1f}')
ax.axhline(1/3, color='red', linewidth=2, linestyle='--', label='1/3 prediction')
ax.set_xlabel('q95')
ax.set_ylabel('dW_ELM / W_ped')
ax.set_title('DISCRIMINATING TEST: dW/W vs q95')
ax.legend(fontsize=8)

# Plot 4: dW/W vs dT/T  --  Figure 1 reconstruction
ax = axes[1, 1]
for ds in all_datasets:
    marker = 'o' if ds['machine'] == 'JET' else ('s' if ds['machine'] == 'DIII-D' else
              ('^' if ds['machine'] == 'JT-60U' else 'D'))
    ax.scatter(ds['dT_T'], ds['dW_W'], s=40, alpha=0.7, marker=marker,
              label=f"{ds['machine']} {ds.get('config','')[:15]}")
# Plot slope=3 line
x_line = np.linspace(0, 0.35, 100)
ax.plot(x_line, 3*x_line, 'r--', linewidth=2, label='slope=3 (prediction)')
ax.plot(x_line, x_line, 'k:', linewidth=1, label='slope=1')
ax.set_xlabel('dT_ped / T_ped')
ax.set_ylabel('dW_ELM / W_ped')
ax.set_title('Energy Loss vs Temperature Drop')
ax.legend(fontsize=6, ncol=2)
ax.set_xlim(0, 0.35)
ax.set_ylim(0, 0.45)

plt.suptitle('Loarte et al. Multi-Machine ELM Scaling  --  Ratio of 3 Test', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('C:/Users/selin/merkabit_results/data_exploration/loarte_multimachine_ratio3.png', dpi=150, bbox_inches='tight')
plt.close()

# ============================================================
# SUMMARY
# ============================================================

print(f"\n{'=' * 70}")
print("SUMMARY")
print("=" * 70)
print(f"""
DATA: Loarte et al. IAEA IT/P1-14
  Machines: JET, DIII-D, JT-60U, ASDEX Upgrade
  Points: {len(all_dW_W)} ELM measurements (digitized from Figs 1-2)
  q95 range: {np.min(all_q95):.1f} - {np.max(all_q95):.1f}

RESULT 1  --  Fractional energy loss:
  Mean dW_ELM/W_ped = {np.mean(all_dW_W):.4f} (prediction: 0.333)
  This is the fraction of pedestal energy lost per ELM

RESULT 2  --  Inverse ratio:
  Mean W_ped/dW_ELM = {np.mean(all_W_dW):.2f} (prediction: 3.0)

RESULT 3  --  q95 dependence:
  Spearman rho = {rho:.3f}, p = {p_corr:.4f}

RESULT 4  --  Energy/temperature slope:
  Mean dW/dT ratio = {np.mean(dW_over_dT):.3f} (prediction: 3.0)

IMPORTANT CAVEAT:
  These data points are APPROXIMATE digitizations from a published figure.
  The scatter is wide (dW/W ranges 0.03-0.40).
  The ratio of 3 we measured on ASDEX (I_div peak/baseline = 3.15)
  is a DIFFERENT quantity  --  divertor current ratio during a single ELM,
  not fractional pedestal energy loss.

  The Loarte data shows dW/W is NOT centered at 1/3 for most conditions.
  Small (convective) ELMs have dW/W ~ 0.03-0.08.
  Large (conductive) ELMs have dW/W ~ 0.15-0.40.
  Only the LARGEST type-I ELMs approach dW/W ~ 1/3.

  This means: the ratio of 3 is NOT in the pedestal energy fraction.
  It's specifically in the DIVERTOR CURRENT (or heat flux) channel.
  The divertor amplification factor ~ 3 is a separate physical quantity
  from the pedestal energy loss fraction.
""")
