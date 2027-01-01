from core.stage_registry import StageRegistry, StageInfo, StageCapability


class Dummy:
    pass


# 1: StageCapability
cap = StageCapability(
    input_types=('PreprocessedSignal',),
    output_types=('TensorData',),
    parallelizable=True,
    deterministic=True,
)
assert cap.output_types[0] == 'TensorData' and cap.parallelizable is True
print('1: StageCapability OK')

# 2: StageInfo
info = StageInfo(
    name='TensorStage', stage_class=Dummy, priority=10,
    capabilities=cap, depends_on=('SignalStage',),
)
assert info.name == 'TensorStage' and info.priority == 10
assert info.capabilities.parallelizable is True
print('2: StageInfo OK')

# 3: Registry register
sr = StageRegistry()
sr.register(info)
sr.register(StageInfo(name='SignalStage', stage_class=Dummy, priority=20))
assert sr.count == 2
print('3: Register OK')

# 4: Topo sort
ordered = sr.ordered()
assert ordered[0].name == 'SignalStage'
assert ordered[1].name == 'TensorStage'
print('4: Topo sort OK')

# 5: Priority sort no deps
sr2 = StageRegistry()
sr2.register(StageInfo(name='B', stage_class=Dummy, priority=20))
sr2.register(StageInfo(name='A', stage_class=Dummy, priority=10))
assert sr2.ordered()[0].name == 'A'
assert sr2.ordered()[1].name == 'B'
print('5: Priority OK')

# 6: Build pipeline
stages = sr.build_pipeline()
assert len(stages) == 2
print('6: Build OK')

# 7: Unregister
sr.unregister('SignalStage')
assert sr.count == 1
print('7: Unregister OK')

# 8: Clear
sr.clear()
assert sr.count == 0
print('8: Clear OK')

# 9: Defaults
d = StageCapability()
assert d.gpu_required is False and d.deterministic is True and d.cacheable is False
print('9: Defaults OK')

print()
print('ALL STAGE REGISTRY TESTS PASSED')
