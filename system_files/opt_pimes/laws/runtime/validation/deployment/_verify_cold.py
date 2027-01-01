from validation.operational.cold_start import ColdStartProbe
p = ColdStartProbe()
for i in range(3):
    r = p.measure_run()
    print(f"Boot {i+1}: pred={r['prediction_hash']}, tensor={r['tensor_hash']}")
a = p.analyze()
print(f"Pred match: {a['all_predictions_match']}")
print(f"Tensor match: {a['all_tensors_match']}")
print(f"Verdict: {a['verdict']}")
