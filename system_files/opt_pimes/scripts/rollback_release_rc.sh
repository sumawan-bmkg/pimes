#!/bin/bash
set -e
echo '{"armed": false, "mode": "SHADOW_ONLY"}' > /opt/pimes/release_arm.json
echo "Rollback executed cleanly. Release arm locked to DISARMED."
