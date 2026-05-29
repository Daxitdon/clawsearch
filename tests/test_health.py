from clawsearch.health import HealthStore

def test_health_record(tmp_path):
    h = HealthStore(tmp_path / 'health.json')
    h.record('x', ok=True, result_count=3)
    h.record('x', ok=False, blocked=True, error='captcha')
    s = h.summary()['x']
    assert s['successes'] == 1
    assert s['failures'] == 1
    assert s['blocked'] == 1
