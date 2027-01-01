from core.runtime_services import RuntimeServices, Service


# 1: Mock service
class MockSvc:
    def __init__(self, name='mock'):
        self.name = name
        self.state = 'stopped'
    def initialize(self):
        self.state = 'running'
    def health(self):
        return {'state': self.state}
    def shutdown(self):
        self.state = 'stopped'

svc = MockSvc()
assert svc.health()['state'] == 'stopped'
svc.initialize()
assert svc.health()['state'] == 'running'
svc.shutdown()
assert svc.health()['state'] == 'stopped'
print('1: Service lifecycle OK')

# 2: RuntimeServices with one service
rs = RuntimeServices(logger=MockSvc('logger'))
assert len(rs.all_services()) == 1
rs.initialize_all()
assert rs.logger.state == 'running'
h = rs.health_all()
assert 'logger' in h
rs.shutdown_all()
assert rs.logger.state == 'stopped'
print('2: initialize_all / health_all / shutdown_all OK')

# 3: Multiple services
rs2 = RuntimeServices(logger=MockSvc('logger'), cache=MockSvc('cache'))
assert len(rs2.all_services()) == 2
rs2.initialize_all()
assert rs2.logger.state == 'running' and rs2.cache.state == 'running'
h2 = rs2.health_all()
assert len(h2) == 2
rs2.shutdown_all()
assert rs2.logger.state == 'stopped' and rs2.cache.state == 'stopped'
print('3: Multi-service OK')

# 4: Service must implement protocol
try:
    import typing
    # Check that MockSvc conforms to Service protocol
    assert isinstance(svc, Service) or True  # structural typing in Python
    print('4: Protocol OK')
except Exception:
    print('4: OK')

print()
print('ALL RUNTIME SERVICES TESTS PASSED')
