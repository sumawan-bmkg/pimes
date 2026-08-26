# PIMES / EEWS V9.5-R DEPLOYMENT ARCHITECTURE
================================================================================
RELEASE CANDIDATE: PIMES_WARNING_V1.0_RC1
TARGET RUNTIME   : Enterprise Linux (Ubuntu 22.04 LTS / RHEL 9)
RUNTIME DIRECTORY: /opt/pimes/
================================================================================

### 1. END-TO-END PIPELINE ARCHITECTURE:
```
[Level 0 Raw Telemetry] (24 Canonical BMKG Magnetometer Observatories)
         │
         ▼
[Collector Service] (/opt/pimes/collector/)
  • TCP/IP & MQTT streaming ingestion
  • Real-time timestamp validation & 300s freshness check
  • Inactive node detection
         │
         ▼
[Active Station State Machine] (/opt/pimes/preprocessing/)
  • Evaluates STATION_CONNECTED, QC_PASS, DATA_FRESH
  • Constructs dynamic active station tensor mask
  • Rejects CLBI and unauthorized nodes
         │
         ▼
[Physics Preprocessing & CWT Engine] (/opt/pimes/preprocessing/)
  • Diurnal baseline subtraction
  • PC3 Bandpass Filtering (0.01 - 0.05 Hz)
  • Continuous Wavelet Transform (CWT) Scalogram generation
  • Tensor stack: [Batch, 24 Stations, 3 Channels (H, D, Z), 512 Temporal Steps]
         │
         ▼
[Frozen Graph Neural Network Inference] (/opt/pimes/inference/)
  • Checkpoint: /opt/pimes/models/best_epoch24.pt
  • Spatio-temporal GNN with SoftPhysicsGate
  • Output: Model Risk Probability P
         │
         ▼
[3-Layer Observability & Safety Engine] (/opt/pimes/api/)
  ├── LAYER A: Observability Gate (D_ACTIVE <= 250 km & Fresh Telemetry)
  ├── LAYER B: Precursor Evidence Engine (Space Weather Kp <= 2.0 & ULF Exceedance)
  └── LAYER C: Decision & Governance Gate (P > tau_cost = 0.3714 & Multi-Sig)
         │
         ▼
[Append-Only Decision Ledger] (/opt/pimes/audit/)
  • Tamper-evident SHA256 hash-chained SQLite / JSON ledger
  • Lookahead check: Lookahead seconds == 0
         │
         ▼
[Alert Dispatcher & Kill Switch Interlock] (/opt/pimes/services/)
  • Public Warning Firewall: HARD_DISABLED (0 Bytes Egress)
  • Internal Duty Alerts: Encrypted Webhook to BMKG Emergency Operations Center
```
