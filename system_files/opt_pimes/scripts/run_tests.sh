#!/usr/bin/env bash
set -e
# Expect REMOTE_SSH_PASSWORD env var already set
pytest -q > /opt/pimes/test_results.txt 2>&1
