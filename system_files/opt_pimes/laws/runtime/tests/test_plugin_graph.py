from core.plugin_graph import PluginGraph

# 1: Basic graph
g = PluginGraph()
g.add_node('a', {'name': 'A'})
g.add_node('b', {'name': 'B'})
g.add_node('c', {'name': 'C'})
g.add_edge('c', 'b')  # c depends on b
g.add_edge('b', 'a')  # b depends on a
ordered = g.ordered()
assert ordered[:3] == ['a', 'b', 'c']
assert not g.has_cycle()
print('1: Topo sort OK:', ordered)

# 2: Cycle detection
g2 = PluginGraph()
g2.add_node('x', {})
g2.add_node('y', {})
g2.add_node('z', {})
g2.add_edge('x', 'y')
g2.add_edge('y', 'z')
g2.add_edge('z', 'x')
assert g2.has_cycle()
print('2: Cycle OK:', g2.detect_cycles())

# 3: No cycle
g3 = PluginGraph()
g3.add_node('p', {})
g3.add_node('q', {})
g3.add_edge('p', 'q')
assert not g3.has_cycle()
print('3: No cycle OK')

print()
print('ALL PLUGIN GRAPH TESTS PASSED')
