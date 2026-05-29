from clawsearch.cache import infer_ttl_seconds

def test_ttl_rules():
    assert infer_ttl_seconds('latest ai news') == 3600
    assert infer_ttl_seconds('best ai agents') == 4 * 3600
    assert infer_ttl_seconds('site:github.com scrapling') == 3 * 24 * 3600
    assert infer_ttl_seconds('hello world') == 24 * 3600
    assert infer_ttl_seconds('x', status='blocked') == 10 * 60
