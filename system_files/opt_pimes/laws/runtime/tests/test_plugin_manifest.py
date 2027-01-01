from core.plugin_manifest import PluginManifestLoader, PluginManifestError
from core.plugin_registry import PluginRegistry
from core.plugin import Plugin, PluginType

CONFIG_PATH = r"d:\opt\pimes\laws\runtime\config\plugin_manifest.yaml"

# 1: Load manifest
loader = PluginManifestLoader(runtime_version='1.0')
manifest = loader.load_manifest(CONFIG_PATH)
assert 'plugins' in manifest
assert 'features' in manifest
print('1: Load OK, plugins:', len(manifest['plugins']))

# 2: Extract plugins
plugins = loader._extract_plugins(manifest)
assert len(plugins) >= 8
print('2: Extract OK:', len(plugins))

# 3: Environment override
env_applied = loader._apply_environments(plugins, 'default')
assert len(env_applied) == len(plugins)
print('3: Environment OK')

# 4: Validate (should succeed)
errors = loader._validate(plugins)
assert len(errors) == 0
print('4: Validate OK')

# 5: Build graph
graph = loader._build_graph(plugins)
assert not graph.has_cycle()
ordered = graph.ordered()
assert len(ordered) == len(plugins)
print('5: Graph OK, ordered:', len(ordered))

# 6: Load into registry
reg = PluginRegistry()
result = loader.load_into_registry(CONFIG_PATH, reg, env='default')
assert 'registered' in result and 'features' in result
print('6: Load into registry OK, registered:', len(result['registered']))

# 7: Check features
features = result['features']
assert 'enable_cache' in features
print('7: Features OK:', features)

# 8: Version check
assert PluginManifestLoader._check_version('1.0', '>=0.9')
assert PluginManifestLoader._check_version('2.0', '>=1.0')
assert not PluginManifestLoader._check_version('0.5', '>=1.0')
assert PluginManifestLoader._check_version('1.5', '<=2.0')
print('8: Version check OK')

# 9: Version compare edge cases
assert PluginManifestLoader._check_version('1.0', '1.0')
assert not PluginManifestLoader._check_version('0.9', '1.0')
assert PluginManifestLoader._check_version('2.5', '>=2.0')
print('9: Version edge OK')

# 10: Missing manifest
try:
    loader.load_manifest('nonexistent.yaml')
    assert False
except (FileNotFoundError, PluginManifestError):
    print('10: Missing file OK')

print()
print('ALL PLUGIN MANIFEST TESTS PASSED')
