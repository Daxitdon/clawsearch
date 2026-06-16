from clawsearch.router import SOURCE_ADAPTERS


def test_source_adapter_registry_contains_all_direct_sources():
    assert set(SOURCE_ADAPTERS) == {"hn", "github", "reddit", "producthunt", "youtube"}


def test_source_adapter_registry_entries_have_search_callables():
    for source, adapter in SOURCE_ADAPTERS.items():
        assert adapter.source == source
        assert callable(adapter.search)
