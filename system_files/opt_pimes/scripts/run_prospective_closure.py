import sys, json
from prospective_truth_closure import evaluate_truth_closure
print(json.dumps(evaluate_truth_closure(), indent=2))
