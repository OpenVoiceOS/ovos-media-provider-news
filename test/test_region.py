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


@pytest.mark.parametrize("title", ["news", ""])
@pytest.mark.parametrize("lang, region, chosen", [
    ("en-US", "US", "BBC"),
    ("en-US", None, "FOX"),
    ("en-GB", "US", "NPR"),
    ("en-IE", "GB", "ABC"),
    ("en-US", "US", "RTP"),  # a feed in another language
])
def test_the_default_feed_of_the_user_goes_first(lang, region, chosen, title):
    provider = NewsMediaProvider({"default_feed": chosen})
    signals = Signals(title=title, programme_format=ProgrammeFormat.NEWS)
    first = provider.search(signals, lang=lang, region=region)[0]
    assert first.work.title == _titles(provider)[chosen]


@pytest.mark.parametrize("title, chosen, feed", [
    ("NPR", "BBC", "NPR"),
    ("news in spanish", "BBC", "RNE"),
    ("british news", "NPR", "BBC"),
])
def test_a_request_goes_before_the_default_feed(title, chosen, feed):
    provider = NewsMediaProvider({"default_feed": chosen})
    first = provider.search(Signals(title=title), lang="en-US")[0]
    assert first.work.title == _titles(provider)[feed]
