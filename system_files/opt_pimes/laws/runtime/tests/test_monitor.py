from pprint import pprint

from monitor import RuntimeMonitor

print("=" * 70)
print("MONITOR TEST")
print("=" * 70)

monitor = RuntimeMonitor()

summary = monitor.summary()

pprint(summary)

assert "health" in summary
assert "statistics" in summary
assert "latest_batch" in summary

print()
print("Monitor PASSED")

