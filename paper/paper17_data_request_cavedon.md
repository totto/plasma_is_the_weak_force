# Data Request Email — Draft

**To:** M. Cavedon (IPP Garching)
**Subject:** Data request: raw I_div from shot #34430 — testing an exact prediction for ELM pedestal ratio

---

Dear Dr. Cavedon,

I am writing regarding your 2019 paper on the ELM cycle in ASDEX Upgrade (shot #34430). We have been studying the inter-ELM transport recovery dynamics and have found something that requires raw data to test properly.

**What we found:**

We digitised the I_div trace from Figure 2 of your paper and performed a KWW (stretched exponential) fit to the transport tail. The transport recovery phase (starting ~1 ms after the I_div peak, after the MHD transient subsides) gives a stretching exponent α = 1.30 ± 0.08 with R² = 0.95. This is consistent with α = 4/3 — a value we have observed in cooperative relaxation across several other physical systems.

More recently, we computed the ratio of I_div at the start of the transport recovery phase to I_div at the end of recovery:

**I_div(transport start) / I_div(recovery end) = 3.15**

This ratio of approximately 3 appears to be a prediction from a group-theoretic framework we are developing, where the number 3 arises as the ratio (B₃₁ + Z₆₂)/B₃₁ = 93/31 = 3 in the three-stratum decomposition of PSL(2,7). The physical interpretation is that the pedestal pressure at the ELM trigger should be exactly 3× the pedestal pressure at the post-ELM reset.

However, this result comes from a single ELM event digitised from a published figure. To test the prediction properly, we need:

**What we are requesting:**

1. The raw I_div time trace from shot #34430 at full acquisition rate (we used 0.1 ms binning from the figure; the raw data presumably has much higher resolution)

2. If available, 2-3 additional repeat shots with similar conditions (same shape, B_T, I_p, density) that show regular Type-I ELMs — so we can compute the ratio pe_max/pe_min across 50-100+ ELM cycles and report a proper mean ± standard deviation

3. If available, edge Thomson scattering pe_ped profiles from the same shots — this would allow a direct test of the pedestal pressure ratio without the I_div-to-pe_ped mapping uncertainty

**What we would do with it:**

- Compute pe_ped(pre-ELM) / pe_ped(post-ELM) for each ELM cycle and report the distribution
- Test whether the mean ratio is 3.0 ± 0.3 (prediction confirmed) or significantly different (prediction refuted)
- Perform coherent averaging of 100+ inter-ELM recovery cycles to search for sub-ELM periodic structure at f = 12/T_ELM
- Report all results honestly regardless of outcome

We would of course acknowledge your data contribution fully and offer co-authorship if the results are significant enough for a joint publication.

The prediction is specific and falsifiable: if the mean ratio is 2.0 or 4.0 with small scatter, the prediction is wrong. We want to know the answer either way.

Thank you for considering this request. I am happy to provide more detail on the theoretical framework or the analysis we have performed so far.

Best regards,

[Your name]
[Your affiliation]
[Your email]

---

## Notes for customisation before sending

- Add your real name, affiliation, and contact details
- Consider attaching a 1-page summary of the ratio prediction with the derivation chain
- If you have a preprint or paper draft, link it
- Adjust tone if you have any prior contact with Cavedon or IPP Garching
- The same letter can be adapted for P.B. Snyder (General Atomics / DIII-D) or T. Osborne — just change the shot reference and machine name
- For DIII-D, the formal data request process is at https://fusion.gat.com — you may need to go through that channel rather than direct email
