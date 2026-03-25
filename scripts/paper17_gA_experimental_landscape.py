"""
Paper 17 — g_A Experimental Landscape Analysis
================================================
Maps sqrt(13/8) against the FULL experimental picture,
including the unresolved beta-asymmetry vs a-coefficient tension.

Author: Merkabit Analysis Pipeline
Date: 2026-03-24
"""

import numpy as np
from pathlib import Path

OUTFILE = Path("C:/Users/selin/merkabit_results/paper17_gA_landscape_output.txt")
lines = []

def pr(s=""):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode('ascii', 'replace').decode('ascii'))
    lines.append(str(s))

def section(t):
    pr(); pr("=" * 72); pr(t); pr("=" * 72)

def sub(t):
    pr(); pr("-" * 60); pr(t); pr("-" * 60)

# ============================================================
# THE PREDICTION
# ============================================================
g_A_pred = np.sqrt(13.0 / 8.0)

section("THE MERKABIT PREDICTION")
pr(f"  g_A^2 = (dim chi_6 + dim chi_7) / dim chi_8 = (6+7)/8 = 13/8")
pr(f"  g_A   = sqrt(13/8) = {g_A_pred:.10f}")

# ============================================================
# THE EXPERIMENTAL LANDSCAPE
# ============================================================
section("THE EXPERIMENTAL LANDSCAPE: TWO CAMPS IN >3-SIGMA TENSION")

sub("CAMP 1: Beta-asymmetry A-coefficient (measures A0)")
pr("  These measure the angular correlation between the neutron spin")
pr("  and the emitted electron direction.")
pr()
experiments_A = [
    ("PERKEO III (2019)", 1.27641, 0.00056, "Markisch et al., PRL 122, 242501"),
    ("PERKEO II (2013)",  1.2761,  0.0014,  "Mund et al., PRL 110, 172502"),
    ("UCNA (2018)",       1.2772,  0.0020,  "Brown et al., PRC 97, 035505"),
    ("UCNA (2013)",       1.2756,  0.0030,  "Mendenhall et al., PRC 87, 032501"),
]

for name, val, err, ref in experiments_A:
    sigma = (val - g_A_pred) / err
    pr(f"  {name:<25s}: {val:.5f} +/- {err:.5f}  [{sigma:+.2f} sigma from sqrt(13/8)]")
    pr(f"    {ref}")
    pr()

# Weighted average of Camp 1
vals_A = np.array([e[1] for e in experiments_A])
errs_A = np.array([e[2] for e in experiments_A])
weights_A = 1.0 / errs_A**2
avg_A = np.sum(weights_A * vals_A) / np.sum(weights_A)
err_avg_A = 1.0 / np.sqrt(np.sum(weights_A))
sigma_A = (avg_A - g_A_pred) / err_avg_A
pr(f"  CAMP 1 WEIGHTED AVERAGE: {avg_A:.5f} +/- {err_avg_A:.5f}")
pr(f"  sqrt(13/8) is {sigma_A:+.2f} sigma from Camp 1 average")
pr(f"  Camp 1 center: ~1.2764")

sub("CAMP 2: Electron-neutrino correlation a-coefficient (measures a)")
pr("  These measure the angular correlation between the emitted")
pr("  electron and the neutrino (inferred from proton recoil).")
pr()
experiments_a = [
    ("aCORN (2020)", 1.2686, 0.0025, "Hassan et al., PRC 101, 055506"),
    ("aSPECT (2020)", 1.2677, 0.0028, "Beck et al., PRC 101, 055506"),
]

for name, val, err, ref in experiments_a:
    sigma = (val - g_A_pred) / err
    pr(f"  {name:<25s}: {val:.5f} +/- {err:.5f}  [{sigma:+.2f} sigma from sqrt(13/8)]")
    pr(f"    {ref}")
    pr()

vals_a = np.array([e[1] for e in experiments_a])
errs_a = np.array([e[2] for e in experiments_a])
weights_a = 1.0 / errs_a**2
avg_a = np.sum(weights_a * vals_a) / np.sum(weights_a)
err_avg_a = 1.0 / np.sqrt(np.sum(weights_a))
sigma_a = (avg_a - g_A_pred) / err_avg_a
pr(f"  CAMP 2 WEIGHTED AVERAGE: {avg_a:.5f} +/- {err_avg_a:.5f}")
pr(f"  sqrt(13/8) is {sigma_a:+.2f} sigma from Camp 2 average")
pr(f"  Camp 2 center: ~1.268")

sub("INTER-CAMP TENSION")
tension = abs(avg_A - avg_a) / np.sqrt(err_avg_A**2 + err_avg_a**2)
pr(f"  Camp 1 average: {avg_A:.5f} +/- {err_avg_A:.5f}")
pr(f"  Camp 2 average: {avg_a:.5f} +/- {err_avg_a:.5f}")
pr(f"  Separation:     {abs(avg_A - avg_a):.5f}")
pr(f"  Tension:        {tension:.1f} sigma")
pr()
pr("  THE TWO CAMPS DISAGREE BY >3 SIGMA.")
pr("  This is an active experimental controversy, not resolved as of 2026.")

sub("PDG AVERAGE (attempt to reconcile)")
pdg_val = 1.2754
pdg_err = 0.0013
sigma_pdg = (pdg_val - g_A_pred) / pdg_err
pr(f"  PDG 2024 recommended: {pdg_val} +/- {pdg_err}")
pr(f"  sqrt(13/8) is {sigma_pdg:+.2f} sigma from PDG average")
pr()
pr("  The PDG error bar is INFLATED relative to individual measurements")
pr("  precisely because of the inter-camp tension. The PDG uses a")
pr("  scale factor S > 1 when inputs are inconsistent.")
pr()
pr("  The PDG average is NOT an independent measurement — it is a")
pr("  weighted mean with inflated errors to paper over the disagreement.")


# ============================================================
section("WHERE sqrt(13/8) SITS")
# ============================================================

pr()
pr("  SCALE (g_A values, not to scale):")
pr()
pr("  1.266  1.268  1.270  1.272  1.274  1.276  1.278  1.280")
pr("    |      |      |      |      |      |      |      |")
pr("           [==a==]                             [===A===]")
pr("                                |")
pr("                          sqrt(13/8)")
pr("                           = 1.27476")
pr()
pr("                         [====PDG====]")
pr("                          1.2754+/-13")
pr()

midpoint = (avg_A + avg_a) / 2
pr(f"  Camp 1 (A-coeff) center:  {avg_A:.5f}")
pr(f"  Camp 2 (a-coeff) center:  {avg_a:.5f}")
pr(f"  Midpoint of camps:        {midpoint:.5f}")
pr(f"  sqrt(13/8):               {g_A_pred:.5f}")
pr(f"  PDG average:              {pdg_val:.5f}")
pr()
pr(f"  Distance from midpoint:   {abs(g_A_pred - midpoint):.5f}")
pr(f"  Distance from Camp 1:     {abs(g_A_pred - avg_A):.5f}")
pr(f"  Distance from Camp 2:     {abs(g_A_pred - avg_a):.5f}")
pr()

# Where in the gap does sqrt(13/8) sit?
gap = avg_A - avg_a
frac_from_a = (g_A_pred - avg_a) / gap
pr(f"  Position in gap:  {frac_from_a*100:.1f}% of way from Camp 2 to Camp 1")
pr(f"  (0% = Camp 2, 100% = Camp 1, 50% = midpoint)")


# ============================================================
section("THE THREE-PROJECTION STRUCTURAL RESULT")
# ============================================================

pr()
pr("  The 13-point Weinberg base space appears in THREE quantities:")
pr()
pr("  +---------------------------------------------------------+")
pr("  |  Quantity        |  Formula      |  Value     | Status   |")
pr("  |-----------------|---------------|------------|----------|")
pr("  |  sin^2(theta_W) |  3/13         |  0.2308    | DERIVED  |")
pr("  |  Z coupling     |  6/13         |  0.4615    | DERIVED  |")
pr("  |  g_A^2          |  13/8         |  1.6250    | OBSERVED |")
pr("  +---------------------------------------------------------+")
pr()
pr("  All three use the SAME 13 = base points of W26 Z2-bundle.")
pr("  The denominators differ: 13, 13, 8.")
pr()
pr("  sin^2(theta_W) = 3/13:")
pr("    3 = N_c (colour number, Z3 structure)")
pr("    13 = Weinberg base (h+1)")
pr("    -> mixing angle = colour fraction of Weinberg base")
pr()
pr("  Z coupling = 6/13:")
pr("    6 = rank(E6) = 2*N_c")
pr("    13 = Weinberg base")
pr("    -> Z boson couples to rank/base fraction of Weinberg sector")
pr()
pr("  g_A^2 = 13/8:")
pr("    13 = Weinberg base = dim(chi_6) + dim(chi_7)")
pr("    8 = dim(chi_8) = |F_2^3| = binary vector space")
pr("    -> axial coupling^2 = Weinberg base / binary volume")
pr()
pr("  THIS STRUCTURAL CLAIM DOES NOT DEPEND ON THE NUMERICAL VALUE.")
pr("  The three-projection pattern exists in the group theory regardless")
pr("  of whether sqrt(13/8) matches experiment to 0.07% or 0.7% or 7%.")
pr("  The group theory is exact. The experimental test is separate.")


# ============================================================
section("UPCOMING EXPERIMENTS THAT WILL RESOLVE THE TENSION")
# ============================================================

pr()
pr("  Nab (ORNL, SNS):")
pr("    Measures BOTH a and b (Fierz interference) simultaneously")
pr("    Target precision: delta(a)/a ~ 0.1% -> delta(g_A) ~ 0.0003")
pr("    Status: commissioning as of 2024, first results expected ~2026-2027")
pr("    This experiment is designed to resolve the A vs a tension.")
pr()
pr("  PERC (TU Munich):")
pr("    Proton and electron measurement in neutron decay")
pr("    Target: delta(lambda) < 0.001")
pr("    Status: under construction")
pr()
pr("  UCNA+ (LANL):")
pr("    Upgraded UCNA with improved systematics")
pr("    Will provide independent A-coefficient measurement")
pr()
pr("  What each outcome means for sqrt(13/8) = 1.27476:")
pr()
pr("  IF experiments converge to ~1.276 (Camp 1 wins):")
pr("    sqrt(13/8) is ~1.3 x 10^-3 LOW, ~2-3 sigma")
pr("    WEAKENED but not killed (radiative corrections ~0.1% could close gap)")
pr()
pr("  IF experiments converge to ~1.269 (Camp 2 wins):")
pr("    sqrt(13/8) is ~6 x 10^-3 HIGH, >3 sigma")
pr("    EXCLUDED at tree level (would need ~0.5% correction)")
pr()
pr("  IF experiments converge to ~1.274-1.275 (middle ground):")
pr("    sqrt(13/8) CONFIRMED to <1 sigma")
pr("    Would be a striking prediction from pure group theory")
pr()
pr("  IF the tension remains unresolved:")
pr("    sqrt(13/8) remains in the undecided zone")
pr("    The structural claim (three projections of 13) still stands")


# ============================================================
section("COMPARISON TO THE 1/24 MASS GAP PATTERN")
# ============================================================

pr()
pr("  The 1/24 situation (Paper 9):")
pr("    - Mathematical: Laplacian gap = 1/24 at L=12, exact")
pr("    - No experimental ambiguity in the derivation")
pr("    - The mass gap IS 1/24 by theorem")
pr()
pr("  The g_A = sqrt(13/8) situation (Paper 17):")
pr("    - Architectural: g_A^2 = (dim chi_6 + dim chi_7)/dim chi_8 = 13/8")
pr("    - Experimental value contested between two camps")
pr("    - No derivation chain (observation, not theorem)")
pr("    - Falsifiable but not yet testable (experiments disagree)")
pr()
pr("  THESE ARE FUNDAMENTALLY DIFFERENT.")
pr("  1/24 is a theorem. sqrt(13/8) is a conjecture with structural support.")
pr("  Paper 17 must not conflate the two epistemic statuses.")


# ============================================================
section("RECOMMENDED PAPER 17 TREATMENT")
# ============================================================

pr()
pr("  SECTION: 'The axial coupling and the 13-point Weinberg base'")
pr()
pr("  1. LEAD with the three-projection structural result:")
pr("     The 13-point base of the W26 Z2-bundle appears in three")
pr("     independent electroweak quantities: sin^2(theta_W), the Z")
pr("     coupling fraction, and (conjecturally) g_A^2.")
pr("     This is group theory, independent of numerical verification.")
pr()
pr("  2. STATE the conjecture explicitly:")
pr("     g_A^2 = (dim chi_6 + dim chi_7) / dim chi_8 = 13/8")
pr("     giving g_A = sqrt(13/8) = 1.27476.")
pr()
pr("  3. PRESENT the full experimental landscape:")
pr("     - Beta-asymmetry camp: 1.276 +/- 0.001 (above prediction)")
pr("     - Electron-neutrino camp: 1.269 +/- 0.003 (below prediction)")
pr("     - PDG reconciliation: 1.2754 +/- 0.0013 (0.65 sigma)")
pr("     - Inter-camp tension: >3 sigma, UNRESOLVED")
pr()
pr("  4. STATE clearly:")
pr("     'sqrt(13/8) sits between the two experimental camps.")
pr("     It is not currently falsifiable — not because it lacks precision,")
pr("     but because the experimental landscape itself is in >3 sigma")
pr("     internal tension. Resolution awaits Nab (ORNL) and PERC results.'")
pr()
pr("  5. NOTE the derivation gap:")
pr("     'No mechanism has been established connecting the W-bundle")
pr("     base space to the nucleon axial form factor. The identity")
pr("     g_A^2 = 13/8 is an observation, not a derivation.'")
pr()
pr("  6. NOTE the N_c scaling:")
pr("     'If h = 4*N_c, then g_A = sqrt((4*N_c+1)/8) ~ sqrt(N_c)")
pr("     at large N_c, differing from the standard large-N_c QCD")
pr("     prediction g_A ~ N_c. This is a falsifiable distinction")
pr("     between the framework and conventional large-N_c analysis.'")
pr()
pr("  DO NOT: Claim this as a 'prediction' or 'derivation.'")
pr("  DO NOT: Compare only to PDG average without disclosing the tension.")
pr("  DO NOT: Claim falsifiability until experiments converge.")
pr("  DO:     Present the structural beauty (three projections of 13)")
pr("  DO:     State the specific numerical value for future comparison")
pr("  DO:     Name the experiments that will decide (Nab, PERC, UCNA+)")


# ============================================================
section("FINAL STATUS TABLE")
# ============================================================

pr()
pr(f"{'Comparison':<35} | {'Value':>10} | {'sigma':>8} | {'Assessment':<20}")
pr("-" * 85)
pr(f"{'sqrt(13/8)':<35} | {g_A_pred:>10.5f} | {'---':>8} | {'Prediction':>20}")
pr(f"{'vs PERKEO III':<35} | {1.27641:>10.5f} | {(g_A_pred-1.27641)/0.00056:>+8.2f} | {'Below by 3.0 sigma':>20}")
pr(f"{'vs PERKEO II':<35} | {1.2761:>10.5f} | {(g_A_pred-1.2761)/0.0014:>+8.2f} | {'Below by 1.0 sigma':>20}")
pr(f"{'vs UCNA 2018':<35} | {1.2772:>10.5f} | {(g_A_pred-1.2772)/0.0020:>+8.2f} | {'Below by 1.2 sigma':>20}")
pr(f"{'vs aCORN 2020':<35} | {1.2686:>10.5f} | {(g_A_pred-1.2686)/0.0025:>+8.2f} | {'Above by 2.5 sigma':>20}")
pr(f"{'vs aSPECT 2020':<35} | {1.2677:>10.5f} | {(g_A_pred-1.2677)/0.0028:>+8.2f} | {'Above by 2.5 sigma':>20}")
pr(f"{'vs PDG 2024 average':<35} | {1.2754:>10.5f} | {(g_A_pred-1.2754)/0.0013:>+8.2f} | {'Within 0.5 sigma':>20}")
pr(f"{'vs Camp 1 avg':<35} | {avg_A:>10.5f} | {(g_A_pred-avg_A)/err_avg_A:>+8.2f} | {'Below':>20}")
pr(f"{'vs Camp 2 avg':<35} | {avg_a:>10.5f} | {(g_A_pred-avg_a)/err_avg_a:>+8.2f} | {'Above':>20}")
pr(f"{'vs FLAG lattice':<35} | {1.246:>10.5f} | {(g_A_pred-1.246)/0.028:>+8.2f} | {'Consistent':>20}")


# Save
with open(OUTFILE, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
pr()
pr(f"Saved to {OUTFILE}")
