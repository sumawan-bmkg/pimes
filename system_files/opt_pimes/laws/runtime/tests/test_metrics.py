from pprint import pprint

from metrics import RuntimeMetrics

print("=" * 70)
print("METRICS TEST")
print("=" * 70)

m = RuntimeMetrics()

pprint(m.collect())

print()

print(m.prometheus())

print()

print("Metrics PASSED")
