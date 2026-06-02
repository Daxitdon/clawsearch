from clawsearch.quality import canonicalize_url, classify_source_type, score_result_quality
from clawsearch.models import SearchResult


def test_canonicalize_url_removes_tracking_and_normalizes_host():
    raw = "HTTPS://X.COM/OpenAI/status/12345?utm_source=newsletter&ref=abc&s=20#fragment"

    assert canonicalize_url(raw) == "https://x.com/OpenAI/status/12345"


def test_classify_source_type_for_common_agent_sources():
    assert classify_source_type("https://x.com/OpenAI/status/12345") == "x_status"
    assert classify_source_type("https://old.reddit.com/r/programming/comments/abc/my_post/") == "reddit_post"
    assert classify_source_type("https://github.com/user/repo") == "github_repo"
    assert classify_source_type("https://news.ycombinator.com/item?id=123") == "hn_item"
    assert classify_source_type("https://www.producthunt.com/posts/example") == "producthunt_post"
    assert classify_source_type("https://www.producthunt.com/products/example") == "producthunt_post"
    assert classify_source_type("https://www.youtube.com/watch?v=abc") == "youtube_video"


def test_quality_score_penalizes_seo_listicle_noise():
    good = SearchResult(
        title="OpenAI launches new agent SDK pricing controls",
        url="https://openai.com/index/agent-sdk-pricing-controls/",
        snippet="New usage controls for agents and developer workflows.",
        rank=1,
        source="searxng",
    )
    noisy = SearchResult(
        title="Top 100 Best AI Tools You Must Try in 2026",
        url="https://example-affiliate.com/best-ai-tools",
        snippet="A generic list of top tools with affiliate links.",
        rank=1,
        source="searxng",
    )

    good_quality = score_result_quality(good)
    noisy_quality = score_result_quality(noisy)

    assert good_quality.score > noisy_quality.score
    assert good_quality.reject_reason is None
    assert noisy_quality.reject_reason == "seo_listicle_noise"
