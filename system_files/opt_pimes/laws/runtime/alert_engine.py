from datetime import datetime

import service_config as cfg


class AlertEngine:

    def should_alert(self, prediction):

        if not cfg.ALERT_ENABLED:
            return False

        if prediction is None:
            return False

        pred = prediction.get("prediction")

        if pred is None:
            return False

        probability = pred.get(
            "detection_prob",
            0.0,
        )

        return probability >= cfg.ALERT_THRESHOLD

    def build_alert(
        self,
        station,
        prediction,
    ):

        pred = prediction["prediction"]

        return {

            "time": datetime.utcnow().isoformat(),

            "station": station,

            "probability": pred["detection_prob"],

            "azimuth": pred["azimuth_deg"],

            "gate": pred["gate_value"],

            "status": "ALERT",
        }

