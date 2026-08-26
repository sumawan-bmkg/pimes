"""
tests/test_pvv_scheduler.py — Unit tests for scheduler.py integration hook.

PIMES V9.5 / PVV Phase 4

Tests:
  - persist_inference_result success flow
  - persist_inference_result handles validation failure cleanly
  - persist_inference_result isolates DB failures
  - reload_contract loads from DB
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch

from verification.scheduler import persist_inference_result, reload_contract
from verification.contract import PredictionContract


class TestSchedulerHook:
    @patch("verification.scheduler.PredictionContractRepository")
    @patch("verification.scheduler.get_config")
    def test_persist_inference_result_success(self, mock_get_config, mock_repo_cls):
        # Setup mocks
        mock_cfg = MagicMock()
        mock_cfg.pvv.prediction_window_hours = 24
        mock_get_config.return_value = mock_cfg

        mock_repo = MagicMock()
        mock_repo.save.return_value = True
        mock_repo_cls.return_value = mock_repo

        issued_at = datetime.now(timezone.utc)
        contract = persist_inference_result(
            station_count=24,
            positive_count=2,
            mean_probability=0.15,
            max_probability=0.45,
            outcome="NO_WATCH",
            issued_at=issued_at,
        )

        assert contract is not None
        assert contract.station_count == 24
        assert contract.mean_probability == pytest.approx(0.15)
        assert contract.outcome == "NO_WATCH"
        mock_repo.save.assert_called_once_with(contract)

    @patch("verification.scheduler.PredictionContractRepository")
    @patch("verification.scheduler.get_config")
    def test_persist_inference_result_validation_failure(self, mock_get_config, mock_repo_cls):
        mock_cfg = MagicMock()
        mock_cfg.pvv.prediction_window_hours = 24
        mock_get_config.return_value = mock_cfg

        # Invalid probability (> 1.0)
        contract = persist_inference_result(
            station_count=24,
            positive_count=2,
            mean_probability=1.5,
            max_probability=0.45,
            outcome="NO_WATCH",
        )

        assert contract is None
        mock_repo_cls.assert_not_called()

    @patch("verification.scheduler.PredictionContractRepository")
    @patch("verification.scheduler.get_config")
    def test_persist_inference_result_db_failure_isolated(self, mock_get_config, mock_repo_cls):
        mock_cfg = MagicMock()
        mock_cfg.pvv.prediction_window_hours = 24
        mock_get_config.return_value = mock_cfg

        # DB save returns False, signaling failure
        mock_repo = MagicMock()
        mock_repo.save.return_value = False
        mock_repo_cls.return_value = mock_repo

        contract = persist_inference_result(
            station_count=24,
            positive_count=2,
            mean_probability=0.15,
            max_probability=0.45,
            outcome="NO_WATCH",
        )

        # Contract object is still returned and valid
        assert contract is not None
        assert contract.station_count == 24
        mock_repo.save.assert_called_once_with(contract)

    @patch("verification.scheduler.PredictionContractRepository")
    @patch("verification.scheduler.get_config")
    def test_reload_contract(self, mock_get_config, mock_repo_cls):
        mock_repo = MagicMock()
        mock_contract = MagicMock(spec=PredictionContract)
        mock_contract.outcome = "NO_WATCH"
        mock_repo.load.return_value = mock_contract
        mock_repo_cls.return_value = mock_repo

        result = reload_contract("PVV-TEST-RUN")

        assert result == mock_contract
        mock_repo.load.assert_called_once_with("PVV-TEST-RUN")
