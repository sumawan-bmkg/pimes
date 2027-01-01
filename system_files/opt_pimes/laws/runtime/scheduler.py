"""
Scheduler — production cycle orchestrator.

Calls only:
    kernel = RuntimeKernel()
    kernel.run()

Zero knowledge of individual stages.
Zero dependency on batch_runner.
"""
from __future__ import annotations

import time

from runtime_logger import get_logger

from core.runtime_kernel import RuntimeKernel

import service_config as cfg


logger = get_logger()


def run_scheduler() -> None:
    """Main scheduler loop."""
    print()
    logger.info("Scheduler started")
    print("Scheduler started")
    print()

    kernel = RuntimeKernel()
    kernel.configuration = cfg.get_config()
    kernel.event_bus = kernel.services.event_bus
    kernel.initialize()

    while True:
        started = time.time()

        try:
            snapshot = kernel.run()
            results = snapshot.batch_results or []
            alerts = snapshot.alerts or []
            logger.info("Pipeline: %d results, %d alerts", len(results), len(alerts))
            print()
            print(f"Pipeline: {len(results)} results, {len(alerts)} alerts")
            print(f"Pipeline UUID: {snapshot.pipeline_manifest.get('pipeline_uuid', '') if snapshot.pipeline_manifest else ''}")

        except Exception as exc:
            logger.exception("Scheduler crashed")
            print()
            print("=" * 60)
            print("Scheduler Error")
            print(exc)
            print("=" * 60)

        elapsed = time.time() - started
        sleep_time = max(0, cfg.INTERVAL_SECONDS - elapsed)

        print()
        print(f"Sleeping {sleep_time:.1f} seconds")
        print()

        time.sleep(sleep_time)


if __name__ == "__main__":
    run_scheduler()
