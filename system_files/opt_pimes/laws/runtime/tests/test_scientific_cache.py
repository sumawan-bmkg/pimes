from core.scientific_cache import ScientificCache, CachePolicy, CacheEntry

# 1: CachePolicy
p = CachePolicy(max_items=500, max_memory_mb=128, ttl_seconds=600, checksum_validation=True)
assert p.max_items == 500 and p.max_memory_mb == 128 and p.ttl_seconds == 600
print('1: CachePolicy OK')

# 2: ScientificCache with policy
cache = ScientificCache(policy=p, pipeline_version='1.0')
key = ScientificCache.compute_key('ALR', 'tensor', '1.0', 'abc')
cache.put(key, {'data': [1,2]}, 'tensor')
assert cache.get(key) == {'data': [1,2]}
print('2: Cache basic OK')

# 3: scientific_hash on entry
key2 = ScientificCache.compute_key('ALR', 'signal', '1.0', 'def')
cache.put(key2, 'data', 'signal', created_by_stage='SignalStage')
entry = cache._entries.get(key2)
assert entry is not None and entry.created_by_stage == 'SignalStage'
print('3: CacheEntry provenance OK')

# 4: scientific_hash computation
sh = ScientificCache.compute_scientific_hash(
    processor_chain=('RawReader', 'PC3'),
    wavelet='cmor',
    sampling_rate=100.0,
    window_seconds=60.0,
    normalization='minmax',
    model_version='V9.5',
)
assert len(sh) == 16
print('4: scientific_hash OK:', sh)

# 5: Cache invalidation
count = cache.invalidate('ALR:')
assert count >= 2
print('5: Invalidation OK')

print()
print('ALL CACHE V2 TESTS PASSED')
