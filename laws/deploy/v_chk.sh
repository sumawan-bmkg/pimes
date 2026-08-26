#!/bin/bash
sudo -u postgres psql -d phase4_telemetry -c "\d+ v_phase4_effective_telemetry"
sudo -u postgres psql -d phase4_telemetry -c "
SELECT t.id, t.data_class AS raw_class, e.effective_data_class
FROM phase4_inference_telemetry t
LEFT JOIN v_phase4_effective_telemetry e ON t.id = e.id
WHERE t.data_class = 'LIVE_BMKG_PROSPECTIVE';
"
