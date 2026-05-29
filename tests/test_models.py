from clawsearch.models import FetchResponse

def test_fetch_response_markdown():
    r = FetchResponse(url='https://example.com', provider='crawl4ai', markdown='hello')
    assert r.markdown == 'hello'
