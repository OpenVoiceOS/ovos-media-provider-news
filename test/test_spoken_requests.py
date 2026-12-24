"""Spoken requests against the bundled catalog (no network)."""
import pytest
from mediavocab import MediaType, ProgrammeFormat, Signals

from ovos_media_provider_news import NewsMediaProvider


def ask(title, lang, news=True):
    signals = Signals(title=title, medium=MediaType.RADIO,
                      programme_format=ProgrammeFormat.NEWS if news else None)
    return [(r.extra["lang"], r.work.title)
            for r in NewsMediaProvider().search(signals, lang=lang)]


@pytest.mark.parametrize("lang,title,feed_lang,feed", [
    ("en-US", "news in spanish", "es-ES", "RNE"),
    ("en-US", "portuguese news", "pt-PT", "RTP"),
    ("en-US", "portuguese", "pt-PT", "RTP"),
    ("en-US", "catalan news", "ca-ES", "CCMA"),
    ("en-US", "news", "en-US", "NPR"),
    ("en-GB", "news", "en-GB", "BBC"),
    ("pt-PT", "notícias em espanhol", "es-ES", "RNE"),
    ("es-ES", "noticias en portugués", "pt-PT", "RTP"),
    ("fr-FR", "nouvelles espagnoles", "es-ES", "RNE"),
    ("de-DE", "die nachrichten aus portugal", "pt-PT", "RTP"),
    ("de-DE", "nachrichten auf englisch", "en-US", "NPR"),
    ("de-DE", "spanische nachrichten", "es-ES", "RNE"),
    ("de-DE", "nachrichten", "de-DE", "DLF - Die Nachrichten"),
    ("gl-ES", "novas en catalán", "ca-ES", "CCMA"),
    ("eu-ES", "katalan berriak", "ca-ES", "CCMA"),
])
def test_language_of_the_feed(lang, title, feed_lang, feed):
    assert ask(title, lang)[0] == (feed_lang, feed)


@pytest.mark.parametrize("lang,title", [
    ("en-US", "world news"), ("en-US", "international news in spanish"),
    ("pt-PT", "notícias do mundo"), ("es-ES", "noticias internacionales"),
    ("de-DE", "weltnachrichten"), ("fr-FR", "actualités mondiales"),
])
def test_world_news(lang, title):
    provider = NewsMediaProvider()
    found = provider.search(Signals(title=title, medium=MediaType.RADIO), lang=lang)
    assert found and all(r.extra["world_news"] for r in found)


@pytest.mark.parametrize("title,feed", [
    ("npr news", "NPR"), ("bbc news", "BBC"), ("france 24", "France24"), ("sky news", "SN"),
    ("play bbc news", "BBC"), ("bbc world news", "BBC"), ("news from the bbc", "BBC"),
])
def test_named_feed_ranks_first(title, feed):
    for news in (True, False):
        assert ask(title, "en-US", news)[0][1] == feed


def test_a_name_that_is_an_ordinary_word_names_no_feed():
    assert ask("zeit für die nachrichten", "de-DE")[0][1] == "DLF - Die Nachrichten"


@pytest.mark.parametrize("title", [
    "metal detector", "tsf jazz radio", "radio paradise", "bbc radio 4", "soma fm", "bohemian rhapsody"])
def test_other_radio_requests_get_nothing(title):
    assert ask(title, "en-US", news=False) == []


def test_a_bare_radio_request_loses_to_any_radio_provider():
    """Without a news format, "play the radio" and "play the news" look the same."""
    provider = NewsMediaProvider()
    bare = provider.search(Signals(medium=MediaType.RADIO), lang="en-US", region="US")
    assert bare[0].work.title == "NPR"
    assert {r.match_confidence for r in bare} == {0.5}  # the floor of the pipeline
    news = provider.search(Signals(medium=MediaType.RADIO, programme_format=ProgrammeFormat.NEWS),
                           lang="en-US")
    assert news[0].work.title == "NPR" and news[0].match_confidence > 0.5


@pytest.mark.parametrize("medium", [None, MediaType.GENERIC])
def test_a_request_that_names_nothing_gets_nothing(medium):
    """The pipeline sends this for "play a movie" when no provider has movies."""
    assert NewsMediaProvider().search(Signals(medium=medium), lang="en-US") == []
    news = Signals(medium=medium, programme_format=ProgrammeFormat.NEWS)
    assert NewsMediaProvider().search(news, lang="en-US")[0].work.title == "NPR"


@pytest.mark.parametrize("title", ["het nieuws", "het laatste nieuws", "nieuws van de nos"])
def test_dutch_news_without_the_news_format(title):
    assert ask(title, "nl-NL", news=False)[0] == ("nl-NL", "NOS")
