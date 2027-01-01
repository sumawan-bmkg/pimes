"""
PIMES Runtime Fusion Engine V2

Fuse all station predictions into one operational decision.
"""

from datetime import datetime


class FusionEngine:

    def __init__(
        self,
        probability_threshold=0.80,
    ):
        self.threshold = probability_threshold

    def evaluate(
        self,
        results,
    ):
        """
        Main public interface.

        Parameters
        ----------
        results : list

        Returns
        -------
        dict
        """

        ok_results = [
            r
            for r in results
            if r.get("status") == "ok"
        ]

        if len(ok_results) == 0:

            return {
                "time": datetime.utcnow().isoformat(),
                "stations": 0,
                "active": 0,
                "max_probability": 0.0,
                "mean_probability": 0.0,
                "best_station": None,
                "best_azimuth": None,
                "decision": "NO_DATA",
            }

        probs = []

        best = None

        for item in ok_results:

            pred = item["prediction"]["prediction"]

            prob = float(
                pred.get(
                    "detection_prob",
                    0.0,
                )
            )

            probs.append(prob)

            if (
                best is None
                or
                prob >
                best["prediction"]["prediction"]["detection_prob"]
            ):
                best = item

        active = sum(
            p >= self.threshold
            for p in probs
        )

        return {
            "time": datetime.utcnow().isoformat(),
            "stations": len(ok_results),
            "active": active,
            "max_probability": max(probs),
            "mean_probability": sum(probs) / len(probs),
            "best_station": best["station"],
            "best_azimuth":
                best["prediction"]["prediction"]["azimuth_deg"],
            "decision":
                "ALERT"
                if active > 0
                else "NORMAL",
        }

    def fuse(
        self,
        results,
    ):
        """
        Backward compatibility.

        Older code calls fuse().
        """

        return self.evaluate(results)
