# F15 — REMEDIATION STRATEGY & ROADMAP
### Class A: Data & Pipeline (Immediate)
- Maintain automated HDF5 caching for all 22 live stations on disk for auditable persistence.
- Risk: Low | Checkpoint Change: None.

### Class B: Representation & Model Architecture (Next Release Cycle V10)
- Implement **Distance-Weighted Attention Graph Pooling** (replacing global mean pooling) so that a strong local node is not diluted by distant quiet nodes.
- Introduce **Regional Spatial Sub-Graphs** for Nusa Tenggara, Sulawesi, Maluku, and Sumatra.
- Risk: Requires new experimental branch, retraining, and full scientific re-validation.

### Class C: Fundamental Observability & Infrastructure (BMKG Network Strategy)
- Deploy supplementary geomagnetic monitoring stations in Flores, Sumbawa, and Timor to bring maximum inter-station distance below $100	ext{ km}$.
- Define explicit operational disclaimer: "Public warning sensitivity is calibrated for regions within $\le 100	ext{ km}$ of high-density sensor clusters."
