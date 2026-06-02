from datetime import datetime, timedelta, timezone

from clawsearch.providers.github_provider import filter_items_by_freshness, github_search_url, parse_repo_items


def test_github_search_url_uses_repo_search_with_freshness():
    url = github_search_url("agent sdk", limit=5, freshness="7d")

    assert "https://api.github.com/search/repositories" in url
    assert "q=agent+sdk" in url
    assert "pushed%3A%3E" in url
    assert "sort=updated" in url
    assert "per_page=5" in url


def test_github_search_url_uses_day_query_for_one_hour_then_filters_locally():
    url = github_search_url("agent sdk", limit=5, freshness="1h")

    assert "pushed%3A%3E" in url


def test_filter_items_by_freshness_filters_github_one_hour_window():
    now = datetime.now(timezone.utc)
    items = [
        {"full_name": "old/repo", "pushed_at": (now - timedelta(hours=3)).isoformat().replace("+00:00", "Z")},
        {"full_name": "new/repo", "pushed_at": (now - timedelta(minutes=20)).isoformat().replace("+00:00", "Z")},
    ]

    filtered = filter_items_by_freshness(items, "1h")

    assert [item["full_name"] for item in filtered] == ["new/repo"]


def test_parse_repo_items_maps_to_search_results():
    payload = {
        "items": [
            {
                "full_name": "acme/agent-search",
                "html_url": "https://github.com/acme/agent-search",
                "description": "Agent search infrastructure",
                "stargazers_count": 123,
                "forks_count": 9,
                "updated_at": "2026-06-02T10:00:00Z",
                "language": "Python",
            }
        ]
    }

    results = parse_repo_items(payload)

    assert results[0].title == "acme/agent-search"
    assert results[0].url == "https://github.com/acme/agent-search"
    assert results[0].source == "github"
    assert results[0].source_type == "github_repo"
    assert "123 stars" in results[0].snippet
    assert "Python" in results[0].snippet
