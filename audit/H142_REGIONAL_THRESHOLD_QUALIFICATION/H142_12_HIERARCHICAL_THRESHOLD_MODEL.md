# H142 HIERARCHICAL THRESHOLD MODEL WITH BAYESIAN PARTIAL POOLING
================================================================================
Model Formulasi:
tau_region = w_region * tau_local_opt + (1 - w_region) * tau_global
di mana bobot w_region sebanding dengan Effective Sample Size N_eff / (N_eff + k_prior).
Untuk wilayah dengan N kecil (Nusa Tenggara dan Papua), w_region < 0.35 sehingga threshold menyusut 100% ke tau_global = 0.3714.
