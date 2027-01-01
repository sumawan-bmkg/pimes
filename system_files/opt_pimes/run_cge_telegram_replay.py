#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — CANONICAL CGE TELEGRAM HISTORICAL REPLAY ENGINE (ROOT WRAPPER)
Fetches canonical network dates from PostgreSQL pimes_cge.daily_network_evidence.
Executes sequential delivery with idempotency, rate limiting, and receipt tracking.
"""
import argparse
import json
import os
import sys
from pathlib import Path

# Ensure project modules are importable
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from pimes_cge.run_cge_telegram_replay import main

if __name__ == "__main__":
    main()
