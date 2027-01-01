from core.monitoring_registry import MonitoringRegistry

# 1: Counter
m = MonitoringRegistry()
m.increment('stations_processed')
m.increment('stations_processed', 4)
assert m.snapshot()['stations_processed'] == 5
print('1: Counter OK')

# 2: Gauge
m.set_gauge('mean_detection_probability', 0.87)
assert m.snapshot()['mean_detection_probability'] == 0.87
print('2: Gauge OK')

# 3: Histogram
m.record_histogram('prediction_latency_ms', 15.0)
m.record_histogram('prediction_latency_ms', 25.0)
snap = m.snapshot()
assert 'prediction_latency_ms_mean' in snap
assert snap['prediction_latency_ms_mean'] == 20.0
print('3: Histogram OK')

# 4: KPI
m.register_kpi('mean_noise_level', lambda: 0.35)
report = m.kpi_report()
assert report['mean_noise_level'] == 0.35
print('4: KPI OK')

# 5: Multiple KPIs
m.register_kpi('cosmic_suppression_rate', lambda: 0.12)
report2 = m.kpi_report()
assert 'cosmic_suppression_rate' in report2 and 'mean_noise_level' in report2
print('5: Multi KPI OK')

print()
print('ALL MONITORING TESTS PASSED')
