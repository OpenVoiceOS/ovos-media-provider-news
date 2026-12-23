"""Unit tests for NewsMediaProvider (bundled catalog, no network)."""
import json
from pathlib import Path
from unittest.mock import patch

from mediavocab import MediaType, Release, Signals, StreamMode

from ovos_media_provider_news import NEWS_DB, NewsMediaProvider

_FAKE_DB = {
    "en-US": {
        "NPR": {
            "aliases": ["NPR", "NPR News", "National Public Radio"],
            "uri": "news//https://www.npr.org/podcasts/500005/npr-news-now",
            "image": "./res/images/NPR.png",
            "secondary_langs": ["en"],
        },
        "FOX": {
            "aliases": ["FOX", "FOX News"],
            "uri": "rss//http://feeds.foxnewsradio.com/FoxNewsRadio",
            "secondary_langs": ["en"],
        },
    },
    "pt-PT": {
        "RTP": {
            "aliases": ["RTP", "Antena 1"],
            "uri": "rss//http://www.rtp.pt/play/itunes/7496",
            "secondary_langs": ["pt"],
        },
        "EuroNews": {
            "aliases": ["EuroNews"],
            "uri": "youtube.channel.live//https://www.youtube.com/@euronewspt/live",
            "secondary_langs": ["pt"],
            "world_news": True,
        },
    },
}


def _prov(config=None):
    prov = NewsMediaProvider(config)
    prov._archive = {k: {kk: dict(vv) for kk, vv in v.items()}
                     for k, v in _FAKE_DB.items()}
    return prov


def test_instantiation():
    prov = NewsMediaProvider()
    assert prov.name == "news"


def test_bundled_db_loads():
    """The shipped News.json parses and is non-empty."""
    prov = NewsMediaProvider()
    assert isinstance(prov.archive, dict)
    assert len(prov.archive) > 0


def test_search_accepts_context_kwargs():
    """The provider accepts the pipeline's request-context kwargs."""
    prov = _prov()
    results = prov.search(
        Signals(medium=MediaType.RADIO, title="NPR"),
        lang="en-us",
        supported_playback_types={"audio"},
        blocked_genres={"adult"},
        region="US",
        session_id="sess-1",
    )
    assert all(isinstance(r, Release) for r in results)
    assert results


def test_search_by_name_returns_release_with_extractor_uri():
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO, title="NPR"),
                          lang="en-us", region="US")
    assert results
    top = results[0]
    assert isinstance(top, Release)
    assert top.work.title == "NPR"
    assert top.work.media_type == MediaType.RADIO
    assert top.uri.startswith("news//")
    assert top.stream_mode == StreamMode.ON_DEMAND
    assert 0.0 <= top.match_confidence <= 1.0


def test_only_a_stream_without_an_end_is_continuous():
    # a server that sends a length or a feed of episodes has an end
    continuous = {
        "https://crtvg-radiogalega-hls.flumotion.cloud/playlist.m3u8",
        "https://icecast-rian.cdnvideo.ru/voicespa",
        "https://rfienespagnol64k.ice.infomaniak.ch/rfienespagnol-64.mp3",
        "https://rtva-live-radio.flumotion.com/rtva/rai.mp3",
        "https://shoutcast.ccma.cat/ccma/catalunyainformacio.mp3",
        "https://tunein.cdnstream1.com/3517_96.aac/playlist.m3u8",
    }
    feeds = [feed for feeds in json.loads(Path(NEWS_DB).read_text()).values()
             for feed in feeds.values()]
    assert len(feeds) == 70
    for feed in feeds:
        uri = feed["uri"]
        expected = (StreamMode.CONTINUOUS
                    if uri in continuous or uri.startswith("youtube.channel.live//")
                    else StreamMode.ON_DEMAND)
        assert NewsMediaProvider._entry_to_release(feed, 0.9).stream_mode == expected, uri


def test_releases_tagged_as_news_programme_format():
    """News is a mediavocab ProgrammeFormat (1.0 moved it off the genre axis)."""
    from mediavocab import ProgrammeFormat
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO, title="news"),
                          lang="en-us")
    assert results
    assert all(r.work.programme_format == ProgrammeFormat.NEWS for r in results)


def test_search_filters_foreign_language():
    """en-us request should not surface pt-PT feeds."""
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO, title="news"),
                          lang="en-us")
    titles = {r.work.title for r in results}
    assert "RTP" not in titles


def test_search_matches_requested_language():
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO, title="RTP"),
                          lang="pt-pt")
    assert any(r.work.title == "RTP" for r in results)


def test_search_results_sorted_by_confidence():
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO, title="NPR"),
                          lang="en-us", region="US")
    confs = [r.match_confidence for r in results]
    assert confs == sorted(confs, reverse=True)


def test_search_swallows_errors():
    prov = _prov()
    with patch.object(prov, "_read_db", side_effect=RuntimeError("boom")):
        assert prov.search(Signals(medium=MediaType.RADIO, title="x")) == []


def test_music_typed_query_returns_nothing():
    """A MUSIC browse/search request is outside SERVED_MEDIA -> []."""
    prov = _prov()
    assert prov.search(Signals(medium=MediaType.MUSIC)) == []
    assert prov.search(Signals(medium=MediaType.MUSIC, title="play some music")) == []


def test_radio_typed_query_returns_results():
    prov = _prov()
    results = prov.search(Signals(medium=MediaType.RADIO), lang="en-us")
    assert results


def test_untyped_browse_returns_nothing():
    """No title, no type and no news format: nothing in the request asks for news."""
    for medium in (None, MediaType.GENERIC):
        assert _prov().search(Signals(medium=medium), lang="en-us") == []


def test_bare_portuguese_reads_the_portuguese_feeds():
    names = {cfg["uri"] for cfg in _prov()._read_db(["pt"])}
    assert names == {cfg["uri"] for cfg in _FAKE_DB["pt-PT"].values()}
