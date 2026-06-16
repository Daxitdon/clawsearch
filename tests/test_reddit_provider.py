from clawsearch.providers.reddit_provider import parse_pullpush_posts, parse_reddit_posts, pullpush_search_url, reddit_search_url


def test_reddit_search_url_uses_json_search_with_time_window():
    url = reddit_search_url("agent search", limit=5, freshness="24h")

    assert "https://www.reddit.com/search.json" in url
    assert "q=agent+search" in url
    assert "sort=new" in url
    assert "limit=5" in url
    assert "t=day" in url


def test_pullpush_search_url_uses_title_fallback_to_avoid_slow_fulltext_query():
    url = pullpush_search_url("openai", limit=3)

    assert "api.pullpush.io/reddit/search/submission/" in url
    assert "title=openai" in url
    assert "size=3" in url


def test_parse_reddit_posts_maps_listing_children_to_results():
    payload = {
        "data": {
            "children": [
                {
                    "data": {
                        "id": "abc123",
                        "title": "Best agent search infra?",
                        "permalink": "/r/programming/comments/abc123/best_agent_search_infra/",
                        "subreddit": "programming",
                        "author": "builder42",
                        "score": 12,
                        "num_comments": 4,
                        "created_utc": 1780400000,
                        "selftext": "Looking for search infra for agents.",
                    }
                }
            ]
        }
    }

    results = parse_reddit_posts(payload)

    assert results[0].title == "r/programming — Best agent search infra?"
    assert results[0].url == "https://reddit.com/r/programming/comments/abc123/best_agent_search_infra"
    assert results[0].source == "reddit"
    assert results[0].source_type == "reddit_post"
    assert "12 points" in results[0].snippet
    assert "4 comments" in results[0].snippet
    assert "u/builder42" in results[0].snippet


def test_parse_pullpush_posts_maps_fallback_payload_to_results():
    payload = {
        "data": [
            {
                "id": "def456",
                "title": "Agent tools for developers",
                "permalink": "/r/programming/comments/def456/agent_tools_for_developers/",
                "subreddit": "programming",
                "author": "builder7",
                "score": 8,
                "num_comments": 2,
                "created_utc": 1780400001,
                "selftext": "What are you using?",
            }
        ]
    }

    results = parse_pullpush_posts(payload)

    assert results[0].title == "r/programming — Agent tools for developers"
    assert results[0].source == "reddit"
    assert results[0].source_type == "reddit_post"
    assert "8 points" in results[0].snippet
