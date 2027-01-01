from core.plugin import Plugin, PluginType
from core.plugin_registry import PluginRegistry

# 1
assert PluginType.VALIDATOR.value != PluginType.DECISION_RULE.value
assert PluginType.PREDICTION_VALIDATOR.name == 'PREDICTION_VALIDATOR'
print('1: PluginType enum OK')

# 2
try:
    Plugin()
    assert False
except TypeError:
    print('2: ABC not instantiable OK')

# 3
class MyRule(Plugin):
    @property
    def plugin_type(self):
        return PluginType.DECISION_RULE
    @property
    def plugin_name(self):
        return 'test_rule'
    @property
    def plugin_version(self):
        return '1.0'
    @property
    def priority(self):
        return 10

rule = MyRule()
assert rule.plugin_type == PluginType.DECISION_RULE
assert rule.plugin_name == 'test_rule'
print('3: Custom subclass OK')

# 4
reg = PluginRegistry()
reg.register(rule)
assert reg.count == 1
assert reg.get(PluginType.DECISION_RULE, 'test_rule') is rule
print('4: register OK')

# 5
reg.unregister(PluginType.DECISION_RULE, 'test_rule')
assert reg.count == 0
assert reg.get(PluginType.DECISION_RULE, 'test_rule') is None
print('5: unregister OK')

# 6
class LowPri(Plugin):
    @property
    def plugin_type(self): return PluginType.DECISION_RULE
    @property
    def plugin_name(self): return 'low'
    @property
    def plugin_version(self): return '1'
    @property
    def priority(self): return 100

class HighPri(Plugin):
    @property
    def plugin_type(self): return PluginType.DECISION_RULE
    @property
    def plugin_name(self): return 'high'
    @property
    def plugin_version(self): return '1'
    @property
    def priority(self): return 10

reg.register(HighPri())
reg.register(LowPri())
lst = reg.list(PluginType.DECISION_RULE)
assert lst[0].plugin_name == 'high'
assert lst[1].plugin_name == 'low'
print('6: Priority sort OK')

# 7
assert len(reg.validate()) == 0
print('7: validate OK')

# 8
try:
    reg.register(object())
    assert False
except TypeError:
    print('8: TypeError OK')

# 9
reg.clear(PluginType.DECISION_RULE)
assert reg.count == 0
print('9: clear by type OK')

# 10
reg.register(HighPri())
reg.clear()
assert reg.count == 0
print('10: clear all OK')

print()
print('ALL PLUGIN TESTS PASSED')
