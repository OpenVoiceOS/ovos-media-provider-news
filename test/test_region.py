"""The region of the user and the first news feed, with the bundled catalog."""
import pytest
from mediavocab import ProgrammeFormat, Signals

from ovos_media_provider_news import NewsMediaProvider

# (language, region, title of the first feed, what decides)
FIRST_FEED = [
    # the default location of ovos-config is in the US
    ("en-GB", "US", "BBC", "the language variant"),
    ("en-AU", "US", "ABC", "the language variant"),
    ("en-US", "US", "NPR", "the language variant"),
    ("en-US", "GB", "NPR", "the language variant"),
    ("en-GB", None, "BBC", "the language variant"),
    ("en-US", None, "NPR", "the language variant"),
    # no feed has these variants
    ("en-IE", "GB", "BBC", "the region"),
    ("en-NZ", "AU", "ABC", "the region"),
    ("en-NZ", "au", "ABC", "the region"),
    ("en-IE", "US", "NPR", "the region"),
    ("en-IE", "IE", "NPR", "the order of the catalog"),
    ("en-IE", None, "NPR", "the order of the catalog"),
]


def _titles(provider):
    """feed name -> the title that a result shows"""
    return {feed: cfg.get("title") or feed
            for feeds in provider.archive.values() for feed, cfg in feeds.items()}


@pytest.mark.parametrize("title", ["news", ""])
@pytest.mark.parametrize("lang, region, feed, decides", FIRST_FEED)
def test_first_feed(lang, region, feed, decides, title):
    provider = NewsMediaProvider()
    signals = Signals(title=title, programme_format=ProgrammeFormat.NEWS)
    first = provider.search(signals, lang=lang, region=region)[0]
    assert first.work.title == _titles(provider)[feed], decides


@pytest.fixture
def main_lang(monkeypatch):
    """Set the main language of the device."""
    def set_lang(lang):
        monkeypatch.setattr("ovos_media_provider_news.Configuration",
                            lambda: {"lang": lang}, raising=False)
    return set_lang


@pytest.mark.parametrize("has_title", [True, False])
@pytest.mark.parametrize("main, lang, region, chosen, feed", [
    # the request is in the main language
    ("en-US", "en-US", "US", "BBC", "BBC"),
    ("en-US", "en-GB", "US", "BBC", "BBC"),
    ("en-US", "en-US", None, "FOX", "FOX"),
    ("en-GB", "en-GB", "US", "NPR", "NPR"),
    ("en-IE", "en-IE", "GB", "ABC", "ABC"),
    ("en-IE", "en-IE", "GB", "RTP", "RTP"),
    ("pt-PT", "pt-PT", "PT", "BBC", "BBC"),
    ("pl-PL", "pl-PL", "PL", "BBC", "BBC"),
    # the request is in another language
    ("en-US", "es-ES", "US", "BBC", "RNE"),
    ("en-US", "es-ES", "ES", "SER", "SER"),
    ("en-US", "pt-PT", "US", "BBC", "RTP"),
    ("en-US", "pl-PL", "US", "BBC", None),
    ("pt-PT", "en-US", "PT", "BBC", "BBC"),
])
def test_the_default_feed_of_the_user(main_lang, main, lang, region, chosen, feed, has_title):
    main_lang(main)
    provider = NewsMediaProvider({"default_feed": chosen})
    news = {"en": "news", "pt": "notícias", "es": "noticias", "pl": "news"}[lang[:2]]
    signals = Signals(title=news if has_title else "", programme_format=ProgrammeFormat.NEWS)
    titles = [r.work.title for r in provider.search(signals, lang=lang, region=region)]
    assert titles[:1] == ([_titles(provider)[feed]] if feed else [])


@pytest.mark.parametrize("lang, title, chosen, feed", [
    ("en-US", "NPR", "BBC", "NPR"),
    ("en-US", "news in spanish", "BBC", "RNE"),
    ("es-ES", "noticias en español", "BBC", "RNE"),
    ("en-US", "british news", "NPR", "BBC"),
    ("en-US", "american news", "BBC", "NPR"),
    ("en-US", "news in english", "BBC", "NPR"),
    ("es-ES", "noticias en inglés", "BBC", "NPR"),
    ("en-US", "american news", "FOX", "FOX"),
])
def test_a_request_goes_before_the_default_feed(main_lang, lang, title, chosen, feed):
    main_lang(lang)
    provider = NewsMediaProvider({"default_feed": chosen})
    first = provider.search(Signals(title=title), lang=lang)[0]
    assert first.work.title == _titles(provider)[feed]
