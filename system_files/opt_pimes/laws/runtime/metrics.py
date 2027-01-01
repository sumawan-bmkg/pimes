"""
PIMES Runtime Metrics

Expose runtime metrics for monitoring.
"""

from datetime import datetime

from repository import RuntimeRepository
from monitor import RuntimeMonitor


class RuntimeMetrics:

    def __init__(self):

        self.repo = RuntimeRepository()
        self.monitor = RuntimeMonitor()

    def collect(self):

        latest = self.repo.get_latest_batch()
        stats = self.repo.get_statistics()
        health = self.monitor.summary()

        return {

            "timestamp": datetime.utcnow().isoformat(),

            "latest_batch": latest,

            "statistics": stats,

            "health": health,

        }

    def prometheus(self):

        metrics = self.collect()

        latest = metrics["latest_batch"] or {}
        stats = metrics["statistics"] or {}

        lines = []

        lines.append(
            "# HELP pimes_batches_total Number of runtime batches"
        )
        lines.append(
            "# TYPE pimes_batches_total gauge"
        )
        lines.append(
            f"pimes_batches_total {stats.get('total_batches',0)}"
        )

        lines.append(
            "# HELP pimes_processed_total Processed stations"
        )
        lines.append(
            "# TYPE pimes_processed_total gauge"
        )
        lines.append(
            f"pimes_processed_total {stats.get('processed',0)}"
        )

        lines.append(
            "# HELP pimes_success_total Successful predictions"
        )
        lines.append(
            "# TYPE pimes_success_total gauge"
        )
        lines.append(
            f"pimes_success_total {stats.get('success',0)}"
        )

        lines.append(
            "# HELP pimes_missing_total Missing data"
        )
        lines.append(
            "# TYPE pimes_missing_total gauge"
        )
        lines.append(
            f"pimes_missing_total {stats.get('missing',0)}"
        )

        lines.append(
            "# HELP pimes_failed_total Failed inference"
        )
        lines.append(
            "# TYPE pimes_failed_total gauge"
        )
        lines.append(
            f"pimes_failed_total {stats.get('failed',0)}"
        )

        lines.append(
            "# HELP pimes_last_batch_total"
        )
        lines.append(
            "# TYPE pimes_last_batch_total gauge"
        )
        lines.append(
            f"pimes_last_batch_total {latest.get('total',0)}"
        )

        lines.append(
            "# HELP pimes_last_batch_success"
        )
        lines.append(
            "# TYPE pimes_last_batch_success gauge"
        )
        lines.append(
            f"pimes_last_batch_success {latest.get('success',0)}"
        )

        return "\n".join(lines)
