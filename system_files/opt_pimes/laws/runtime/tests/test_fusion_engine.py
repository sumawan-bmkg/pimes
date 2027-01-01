from pprint import pprint

from fusion_engine import FusionEngine

print("=" * 70)
print("FUSION ENGINE TEST")
print("=" * 70)

results = [

    {

        "station": "ALR",

        "status": "ok",

        "prediction": {

            "prediction": {

                "detection_prob": 0.91,

                "azimuth_deg": 42.0,

            }

        },

    },

    {

        "station": "CKI",

        "status": "ok",

        "prediction": {

            "prediction": {

                "detection_prob": 0.30,

                "azimuth_deg": 130.0,

            }

        },

    },

]

fusion = FusionEngine()

summary = fusion.fuse(results)

pprint(summary)

assert summary["best_station"] == "ALR"

assert summary["active"] == 1

assert summary["decision"] == "ALERT"

print()

print("Fusion Engine PASSED")

