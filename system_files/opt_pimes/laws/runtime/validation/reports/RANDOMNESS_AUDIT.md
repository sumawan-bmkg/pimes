# RANDOMNESS AUDIT

**Verdict:** PASS

- Total sources checked: 11
- Deterministic: 10
- Acceptable: 1
- Critical: 0

## Sources

| Source | Status | Detail |
|--------|--------|--------|
| Python random.seed(0) | deterministic | Seeded to 0 before pipeline execution |
| NumPy random.seed(0) | deterministic | Seeded to 0 before pipeline |
| torch.manual_seed(0) | deterministic | Seeded to 0 before pipeline |
| torch.use_deterministic_algorithms(True) | deterministic | Set before pipeline |
| cudnn.benchmark = False | deterministic | Ensures deterministic convolution |
| cudnn.deterministic = True | deterministic | Ensures deterministic cuDNN |
| Dictionary iteration order | deterministic | Python 3.7+ guarantees insertion order |
| Station ordering | deterministic | RuntimeKernel processes stations in sorted order |
| Stage ordering | deterministic | PipelineRunner executes stages in registered order |
| CUBLAS_WORKSPACE_CONFIG | deterministic | :4096:8 |
| PYTHONHASHSEED | acceptable | (not set) |
