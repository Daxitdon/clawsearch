from clawsearch.providers.youtube_provider import parse_youtube_html, parse_ytdlp_entries, parse_youtube_feed, youtube_results_url


def test_youtube_results_url_uses_public_search_page():
    url = youtube_results_url("agent tools")

    assert url.startswith("https://www.youtube.com/results?")
    assert "search_query=agent+tools" in url


def test_parse_youtube_feed_maps_atom_entries_to_results():
    xml = """
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">
      <entry>
        <yt:videoId>abc123</yt:videoId>
        <title>New AI Agent Tool Demo</title>
        <author><name>Example Channel</name></author>
        <published>2026-06-02T10:00:00+00:00</published>
        <media:group>
          <media:description>Launch demo for a new agent platform.</media:description>
          <media:statistics views="42" />
        </media:group>
      </entry>
    </feed>
    """

    results = parse_youtube_feed(xml)

    assert results[0].title == "New AI Agent Tool Demo"
    assert results[0].url == "https://www.youtube.com/watch?v=abc123"
    assert results[0].source == "youtube"
    assert results[0].source_type == "youtube_video"
    assert "Example Channel" in results[0].snippet
    assert "42 views" in results[0].snippet


def test_parse_ytdlp_entries_maps_search_json_to_results():
    entries = [
        {
            "id": "vid789",
            "title": "Agent Tool Walkthrough",
            "channel": "Builder Lab",
            "view_count": 123,
            "upload_date": "20260602",
            "description": "A useful agent tool.",
            "webpage_url": "https://www.youtube.com/watch?v=vid789",
        }
    ]

    results = parse_ytdlp_entries(entries)

    assert results[0].title == "Agent Tool Walkthrough"
    assert results[0].url == "https://www.youtube.com/watch?v=vid789"
    assert results[0].source == "youtube"
    assert results[0].source_type == "youtube_video"
    assert "Builder Lab" in results[0].snippet
    assert "123 views" in results[0].snippet


def test_parse_youtube_html_maps_video_renderers_to_results():
    html = '''
    {"videoRenderer":{"videoId":"html123","title":{"runs":[{"text":"HTML Agent Demo"}]},"ownerText":{"runs":[{"text":"HTML Channel"}]},"viewCountText":{"simpleText":"7 views"},"publishedTimeText":{"simpleText":"2 hours ago"},"detailedMetadataSnippets":[{"snippetText":{"runs":[{"text":"Search page snippet."}]}}]}}
    '''

    results = parse_youtube_html(html, freshness="24h")

    assert results[0].title == "HTML Agent Demo"
    assert results[0].url == "https://www.youtube.com/watch?v=html123"
    assert results[0].source == "youtube"
    assert results[0].source_type == "youtube_video"
    assert "HTML Channel" in results[0].snippet
    assert "7 views" in results[0].snippet


def test_parse_youtube_html_filters_relative_freshness():
    html = '''
    {"videoRenderer":{"videoId":"old123","title":{"runs":[{"text":"Old Demo"}]},"publishedTimeText":{"simpleText":"2 years ago"}}}
    {"videoRenderer":{"videoId":"new123","title":{"runs":[{"text":"New Demo"}]},"publishedTimeText":{"simpleText":"3 hours ago"}}}
    '''

    results = parse_youtube_html(html, freshness="24h")

    assert [r.title for r in results] == ["New Demo"]
