from pprint import pprint

from alert_engine import AlertEngine

engine = AlertEngine()

prediction = {

    "prediction": {

        "detection_prob": 0.91,

        "azimuth_deg": 48.3,

        "gate_value": 0.96,

    }

}

print("="*70)
print("ALERT ENGINE TEST")
print("="*70)

print()

print(engine.should_alert(prediction))

alert = engine.build_alert(
    "ALR",
    prediction,
)

print()

pprint(alert)

assert engine.should_alert(prediction)

print()

print("Alert Engine PASSED")

