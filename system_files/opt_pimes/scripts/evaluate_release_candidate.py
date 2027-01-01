import sys, json
from release_gate import evaluate_all_gates
print(json.dumps(evaluate_all_gates(), indent=2))
