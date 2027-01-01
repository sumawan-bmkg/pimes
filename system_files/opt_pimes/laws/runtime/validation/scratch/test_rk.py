"""
Full RK pipeline with max_age_days and all bugfixes.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(r'd:\opt\pimes\laws\runtime')))

import service_config as cfg
from core.runtime_kernel import RuntimeKernel

k = RuntimeKernel()
k.configuration = cfg.get_config()
k.configuration['year'] = 2026
k.configuration['month'] = 6
k.configuration['day'] = 11
k.configuration['validation'] = {'max_age_days': 366}
k.initialize()

snapshot = k.run()
print('SNAPSHOT OK')
print('stations:', snapshot.total_stations)
print('successful:', snapshot.successful_stations)
print('alerts:', snapshot.total_alerts)
print('elapsed:', snapshot.elapsed_seconds)
