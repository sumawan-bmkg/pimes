from core.artifact_registry import ArtifactRegistry, ArtifactInfo, ArtifactLineage, ScientificVersion

# 1: ScientificVersion
v = ScientificVersion(schema_version=2, scientific_version='1.4', software_version='Runtime V9.5')
assert v.schema_version == 2 and v.scientific_version == '1.4' and v.software_version == 'Runtime V9.5'
print('1: ScientificVersion OK')

# 2: ArtifactLineage default version
l = ArtifactLineage(artifact_uuid='u1', station_code='ALR', creator_stage='TensorStage')
assert l.version.schema_version == 1 and l.version.scientific_version == '1.0'
print('2: ArtifactLineage default OK')

# 3: ArtifactLineage with custom version
v2 = ScientificVersion(schema_version=3, scientific_version='2.1')
l2 = ArtifactLineage(artifact_uuid='u2', version=v2, processor_chain=('RawReader', 'PC3Bandpass'))
assert l2.version.schema_version == 3 and len(l2.processor_chain) == 2
print('3: ArtifactLineage custom OK')

# 4: ArtifactRegistry register
ar = ArtifactRegistry()
ar.register(ArtifactInfo(name='TensorData', artifact_type=type(None), tags=('intermediate',), cacheable=True, persistable=False))
assert ar.count == 1
print('4: Register OK')

# 5: ArtifactRegistry get
info = ar.get('TensorData')
assert info is not None and info.name == 'TensorData' and info.cacheable is True
print('5: Get OK')

# 6: ArtifactRegistry list by tag
ar.register(ArtifactInfo(name='FusionResult', artifact_type=type(None), tags=('output',), persistable=True, cacheable=False))
assert len(ar.list()) == 2
assert len(ar.list(tag='output')) == 1
assert ar.list(tag='output')[0].name == 'FusionResult'
print('6: List by tag OK')

# 7: persistable / cacheable
assert len(ar.persistable()) == 1
assert len(ar.cacheable()) == 1
print('7: persistable/cacheable OK')

# 8: lifecycle fields
ar.register(ArtifactInfo(
    name='PreprocessedSignal', artifact_type=type(None),
    creator_stage='SignalPreprocessingStage', consumer_stage='TensorStage',
    immutable=True, deterministic=True))
ps = ar.get('PreprocessedSignal')
assert ps.creator_stage == 'SignalPreprocessingStage' and ps.immutable is True
print('8: Lifecycle fields OK')

print()
print('ALL ARTIFACT REGISTRY TESTS PASSED')
