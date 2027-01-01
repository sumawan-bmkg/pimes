from core.runtime_kernel import RuntimeKernel

# 1: Create kernel
kernel = RuntimeKernel()
assert kernel.plugin_registry is not None
assert kernel.artifact_registry is not None
assert kernel.stage_registry is not None
assert kernel.services is not None
print('1: Kernel created OK')

# 2: Initialize (registers defaults)
kernel.initialize()
assert kernel.artifact_registry.count >= 8
assert kernel.stage_registry.count >= 6
print('2: Initialize OK, artifacts:', kernel.artifact_registry.count, 'stages:', kernel.stage_registry.count)

# 3: Health
h = kernel.health()
assert isinstance(h, dict)
print('3: Health OK')

# 4: Stage pipeline order
stages = kernel.stage_registry.ordered()
names = [s.name for s in stages]
assert 'HealthStage' in names
assert 'FusionStage' in names
# Check order: Health before BMKG Sync before Validation etc.
hi = {n: i for i, n in enumerate(names)}
assert hi['HealthStage'] < hi['BMKGSyncStage']
assert hi['BMKGSyncStage'] < hi['ValidationStage']
assert hi['ValidationStage'] < hi['SignalStage']
assert hi['SignalStage'] < hi['TensorStage']
assert hi['TensorStage'] < hi['InferenceStage']
assert hi['InferenceStage'] < hi['FusionStage']
print('5: Pipeline order OK:', names)

# 6: from_config
k2 = RuntimeKernel.from_config()
assert k2 is not None
print('6: from_config OK')

print()
print('ALL RUNTIME KERNEL TESTS PASSED')
