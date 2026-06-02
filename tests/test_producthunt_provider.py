from clawsearch.providers.producthunt_provider import parse_producthunt_feed, producthunt_feed_url


def test_producthunt_feed_url_uses_public_feed():
    assert producthunt_feed_url() == "https://www.producthunt.com/feed"


def test_parse_producthunt_feed_maps_items_to_results():
    xml = """
    <rss><channel>
      <item>
        <title>ClawSearch - Search infra for agents</title>
        <link>https://www.producthunt.com/posts/clawsearch?utm_source=feed</link>
        <description><![CDATA[Search, fetch and rank web results for agents.]]></description>
        <pubDate>Tue, 02 Jun 2026 10:00:00 GMT</pubDate>
      </item>
    </channel></rss>
    """

    results = parse_producthunt_feed(xml)

    assert results[0].title == "ClawSearch - Search infra for agents"
    assert results[0].url == "https://producthunt.com/posts/clawsearch"
    assert results[0].source == "producthunt"
    assert results[0].source_type == "producthunt_post"
    assert "Search, fetch and rank" in results[0].snippet
    assert "Tue, 02 Jun 2026" in results[0].snippet


def test_parse_producthunt_feed_returns_empty_when_query_has_no_matches():
    xml = """
    <rss><channel>
      <item>
        <title>Completely Different Tool</title>
        <link>https://www.producthunt.com/products/different</link>
        <description>Not a matching launch.</description>
      </item>
    </channel></rss>
    """

    assert parse_producthunt_feed(xml, query="agent") == []


def test_parse_producthunt_feed_supports_atom_entries():
    xml = """
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>AgentLaunch</title>
        <link href="https://www.producthunt.com/posts/agentlaunch?utm_campaign=feed" />
        <summary>Launch agents faster.</summary>
        <published>2026-06-02T00:01:00-07:00</published>
      </entry>
    </feed>
    """

    results = parse_producthunt_feed(xml)

    assert results[0].title == "AgentLaunch"
    assert results[0].url == "https://producthunt.com/posts/agentlaunch"
    assert results[0].source_type == "producthunt_post"
