"""
verification/bmkg/__init__.py — BMKG Acquisition Layer.

PIMES V9.5 / PVV Phase 4

Fetches raw earthquake data from the official BMKG TEWS API.

Official endpoints (confirmed 2026-08-26):
  autogempa.json    — Most recent earthquake (1 event)
  gempaterkini.json — Last 15 M5.0+ earthquakes
  gempadirasakan.json — Last 15 felt earthquakes

This layer is ACQUISITION ONLY:
  - Fetches and preserves raw payloads
  - Computes SHA-256 for audit and deduplication
  - Records every polling attempt in pvv_bmkg_acquisitions
  - Does NOT normalize, parse, or interpret earthquake fields
  - Does NOT create VALID/FAIL/MATCHED/UNMATCHED results
  - Does NOT implement any matching against PredictionContracts
"""
