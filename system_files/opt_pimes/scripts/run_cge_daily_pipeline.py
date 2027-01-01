#!/usr/bin/env python3
import sys
from pathlib import Path
_base = str(Path(__file__).parent.parent)
if _base not in sys.path:
    sys.path.insert(0, _base)
from pimes_cge.daily_pipeline import run_daily_cge_pipeline

if __name__ == "__main__":
    t_date = sys.argv[1] if len(sys.argv) > 1 else None
    run_daily_cge_pipeline(t_date)
