from clawsearch.providers.hn_provider import hn_search_url, parse_hn_hits


def test_hn_search_url_uses_algolia_tags_for_story_search():
    url = hn_search_url("ai agents", limit=5, freshness="24h")

    assert "hn.algolia.com/api/v1/search_by_date" in url
    assert "query=ai+agents" in url
    assert "tags=story" in url
    assert "hitsPerPage=5" in url
    assert "numericFilters=created_at_i%3E" in url


def test_parse_hn_hits_maps_to_search_results():
    payload = {
        "hits": [
            {
                "objectID": "123",
                "title": "Show HN: Agent search layer",
                "url": "https://example.com/agent-search",
                "points": 42,
                "num_comments": 7,
                "created_at": "2026-06-02T10:00:00Z",
            },
            {
                "objectID": "124",
                "story_title": "Ask HN: How do you monitor search competitors?",
                "url": None,
                "points": 5,
                "num_comments": 3,
            },
        ]
    }

    results = parse_hn_hits(payload)

    assert results[0].title == "Show HN: Agent search layer"
    assert results[0].url == "https://example.com/agent-search"
    assert results[0].source == "hn"
    assert results[0].source_type == "web"
    assert "42 points" in results[0].snippet
    assert results[1].url == "https://news.ycombinator.com/item?id=124"
    assert results[1].source_type == "hn_item"
