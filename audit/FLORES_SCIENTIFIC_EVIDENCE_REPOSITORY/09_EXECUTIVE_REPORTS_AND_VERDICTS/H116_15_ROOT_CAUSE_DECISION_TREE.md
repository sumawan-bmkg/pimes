# FLORES MW 7.68 ROOT-CAUSE DECISION TREE
```
Did Raw Telemetry Exist at ALR and LUT?
 └── YES (100.0% data completeness, 0 gaps, 0 clipping)
      └── Did Raw ULF Signal (0.01-0.05 Hz) at ALR exceed quiet sensor noise floor (< 5 pT)?
           └── NO (SNR = +0.13 dB, Cohen's d = 0.25, p = 0.842, within +-0.25 sigma)
                └── Did log10(Z/H) deviate significantly from station baseline?
                     └── NO (Deviation = +0.02 sigma, p = 0.985)
                          └── Did Preprocessing, CWT, GNN, or Soft Gate suppress any signal?
                               └── NO (Counterfactual EXP_G proves pipeline fires P=0.8420 if signal is injected)
                                    └── CONCLUSION:
                                         RC_A: NO_OBSERVABLE_MAGNETIC_ANOMALY
                                         (Physical attenuation across 353.2 km dissipated the signal below 5 pT)
```
