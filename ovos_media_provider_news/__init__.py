"""News MediaProvider plugin for OVOS.

Exposes a curated catalog of broadcast-news audio feeds to the OCP pipeline as a
:class:`~ovos_plugin_manager.templates.media_provider.MediaProvider`. Replaces
the deprecated OCP search skill ``ovos-skill-news``.

The deprecated skill bundled a ``News.json`` database (feed name → uri / aliases
/ language / world-vs-local flag) and answered ``@ocp_search`` by fuzzy-matching
the spoken phrase against feed aliases, biasing by requested/native language and
user country, and returning ``MediaEntry``/``PluginStream`` objects whose URIs
carry an extractor prefix (``rss//``, ``news//``, ``youtube.channel.live//``).

This provider ports that catalog and matching logic: it ships the same
``News.json``, scores each feed against ``signals.title`` + ``lang`` + ``region``
and returns one :class:`mediavocab.Release` per matching feed, preserving the
original extractor-prefixed URI for the OCP playback layer to resolve.

The words for "news", "world news" and the languages come from ``locale/``.
"""
import json
from os.path import dirname, join
from typing import ClassVar, Dict, List, Optional, Set, Tuple

from linguatag import closest_lang, standardize_lang
from ovos_config import Configuration
from ovos_utils.log import LOG
from ovos_utils.parse import MatchStrategy, match_one

from ovos_spec_tools.resources import LocaleResources

from mediavocab import MediaType, ProgrammeFormat, Release, Signals, StreamMode, Work

from ovos_plugin_manager.templates.media_provider import MediaProvider

from ovos_media_provider_news.version import __version__  # noqa: F401

NEWS_DB = join(dirname(__file__), "News.json")

# the .voc file with the names of a language ("Spanish") -> its feeds
LANG_VOCS = {
    "ca": "ca-ES", "de": "de-DE", "en": "en-US", "en_au": "en-AU",
    "en_gb": "en-GB", "en_us": "en-US", "es": "es-ES", "fi": "fi-FI",
    "fr": "fr-FR", "it": "it-IT", "nl": "nl-NL", "pt_pt": "pt-PT",
    "ru": "ru-RU", "sv": "sv-SE",
}

# how well a feed's name must match a request that does not ask for news
NAMED_FEED = 0.9

# confidence of a feed for a request without a title: the lowest one that the
# OCP pipeline still plays (its min_score of 50)
BROWSE = 0.5

# a news request, and one that names nothing else than news, a language or the world
NEWS_REQUEST = 0.6
CLEAR_NEWS_REQUEST = 0.75

# a feed that the request names; a song with the same title gets 0.9
NAMED = 0.95

# default feed per language (ported from ovos-skill-news)
LANG_DEFAULTS = {
    "pt-PT": "RTP", "es-ES": "RNE", "ca-ES": "CCMA", "en-GB": "BBC",
    "en-US": "NPR", "en-AU": "ABC", "en-CA": "CBC", "it-IT": "GR1",
    "fr-FR": "EuroNews", "de-DE": "DLF - Die Nachrichten",
}


class NewsMediaProvider(MediaProvider):
    """Search the curated news-feed catalog and return playable releases."""

    name: ClassVar[str] = "news"

    # every Release this provider builds carries work.media_type == RADIO
    # (mediavocab has no dedicated NEWS MediaType; news is a ProgrammeFormat
    # layered on top of the RADIO carrier type, see _entry_to_release).
    SERVED_MEDIA: ClassVar[Set[MediaType]] = {MediaType.RADIO}

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.default_feed: Optional[str] = self.config.get("default_feed")
        self._archive: Optional[Dict] = None
        self._locale = LocaleResources(join(dirname(__file__), "locale"))

    @property
    def archive(self) -> Dict:
        if self._archive is None:
            try:
                with open(NEWS_DB) as f:
                    self._archive = json.load(f)
            except Exception:
                LOG.exception("Failed to load bundled News.json")
                self._archive = {}
        return self._archive

    def _read_db(self, target_langs: List[str], world_only: bool = False,
                 local_only: bool = False) -> List[dict]:
        """Yield feed configs filtered by language / world-vs-local flag."""
        entries: List[dict] = []
        for lang, feeds in self.archive.items():
            std_lang = standardize_lang(lang, macro=True)
            if target_langs:
                if closest_lang(std_lang, target_langs) is None:
                    continue
            for feed, cfg in feeds.items():
                if world_only and not cfg.get("world_news", False):
                    continue
                if local_only and cfg.get("world_news"):
                    continue
                cfg = dict(cfg)
                cfg["lang"] = std_lang
                cfg["title"] = cfg.get("title") or feed
                cfg["is_default"] = feed == LANG_DEFAULTS.get(lang)
                cfg["is_chosen"] = feed == self.default_feed
                entries.append(cfg)
        if any(e["is_chosen"] for e in entries):
            for entry in entries:
                entry["is_default"] = False
        return entries

    @staticmethod
    def _name_score(title: str, entry: dict) -> float:
        """How well ``title`` matches a name of the feed, 0.0-1.0, in any letter case."""
        names = entry.get("aliases") or [entry["title"]]
        return match_one(title.lower(), [n.lower() for n in names],
                         strategy=MatchStrategy.TOKEN_SORT_RATIO)[1]

    @staticmethod
    def _score(title: str, entry: dict, target_langs: List[str],
               region: Optional[str], base: float = 0.0) -> float:
        """Relevance 0.0-1.0 for a feed (ported from the skill scorer).

        A bare browse request (no ``title``) has nothing to fuzzy-match
        against, so it is not scored as if it did: it sits at the browse
        convention (``base``, ~0.5) with only the lang/region/default bonuses
        layered on. Only an actual title match earns the fuzzy-scaled score.
        """
        score = base
        if not title:
            entry_lang = standardize_lang(entry["lang"], macro=True)
            entry_langs = {standardize_lang(l, macro=True)
                           for l in entry.get("secondary_langs", [])}
            entry_langs.add(entry_lang)
            if region and any(l.endswith(f"-{region.upper()}") for l in entry_langs):
                score += 0.10
            if entry.get("is_chosen"):
                # more than the region or the language variant, less than NAMED
                score += 0.14
            elif entry.get("is_default"):
                score += 0.05
            if entry_lang in target_langs:
                score += 0.05
            return max(0.0, min(score, 1.0))

        alias_score = NewsMediaProvider._name_score(title, entry)
        score += alias_score * 0.5

        entry_lang = standardize_lang(entry["lang"], macro=True)
        entry_langs = {standardize_lang(l, macro=True)
                       for l in entry.get("secondary_langs", [])}
        entry_langs.add(entry_lang)
        if target_langs:
            if any(l in target_langs for l in entry_langs):
                score += 0.30
            else:
                score -= 0.20
        if region and any(l.endswith(f"-{region.upper()}") for l in entry_langs):
            score += 0.20
        if entry.get("is_chosen") or entry.get("is_default"):
            score += 0.10
        return max(0.0, min(score, 1.0))

    def _deciding_region(self, region: Optional[str], lang: str) -> Optional[str]:
        """``region``, or None when a feed has the language variant ``lang``.

        The variant is the choice of the user, and the region can be the default
        location of the configuration: en-GB gets the BBC also in the US.
        """
        own = any(standardize_lang(feeds, macro=True) == lang for feeds in self.archive)
        return None if own else region

    def _feeds(self, target_langs: List[str]) -> List[dict]:
        """The feeds of the languages.

        In the main language of the device they include the ``default_feed`` of
        the user, also when that feed is in another language.
        """
        feeds = self._read_db(target_langs)
        main = Configuration().get("lang", "en-US").split("-")[0].lower()
        if (self.default_feed and any(l.split("-")[0].lower() == main for l in target_langs)
                and not any(e["is_chosen"] for e in feeds)):
            chosen = [e for e in self._read_db([]) if e["is_chosen"]][:1]
            if chosen:
                for entry in feeds:
                    entry["is_default"] = False
            feeds += chosen
        return feeds

    def _asked_langs(self, title: str, lang: str) -> List[str]:
        """The languages of the feeds that ``title`` asks for: "news in spanish" -> es-ES."""
        return [feeds for voc, feeds in LANG_VOCS.items()
                if self._locale.voc_match(title, voc, lang)]

    def _search_title(self, title: str, lang: str, region: Optional[str],
                      wants_news: bool) -> List[Tuple[dict, float]]:
        """The feeds for a spoken request, scored.

        A news request gets every feed of the language that it asks for, or
        of ``lang``; a feed that it names scores higher. Any other request
        gets only a feed that it names.
        """
        own = standardize_lang(lang, macro=True)
        world = any(self._locale.voc_match(title, voc, lang)
                    for voc in ("world_news", "global"))
        wants_news = wants_news or world or self._locale.voc_match(title, "news", lang)
        asked = self._asked_langs(title, lang)
        only_news = not self._locale.remove_voc(title, "news", lang).strip()
        base = CLEAR_NEWS_REQUEST if world or asked or only_news else NEWS_REQUEST

        found: Dict[str, Tuple[dict, float]] = {}
        for target in asked or [own]:
            if world or asked:
                feeds = self._read_db([target], world_only=world) or self._read_db([target])
            else:
                feeds = self._feeds([target])
            deciding = self._deciding_region(region, target)
            for entry in feeds if wants_news else []:
                if asked and standardize_lang(entry["lang"], macro=True) != target:
                    # "british news" is no request for the default feed in the US
                    entry["is_default"] = entry["is_chosen"] = False
                score = self._score("", entry, [target], deciding, base=base)
                found[entry["uri"]] = (entry, score)
        for entry in self._read_db([own, *asked]):
            if self._name_score(title, entry) >= NAMED_FEED:
                found[entry["uri"]] = (entry, NAMED)
        return list(found.values())

    @staticmethod
    def _entry_to_release(entry: dict, score: float) -> Release:
        """Bridge a news-feed config to a :class:`mediavocab.Release`.

        The extractor-prefixed URI (``rss//…``, ``news//…``,
        ``youtube.channel.live//…``) is preserved verbatim for the OCP playback
        layer to resolve.
        """
        # News is a structural programme format (mediavocab 1.0 moved it out of
        # the genre axis); the carrier media type stays RADIO.
        work = Work(title=entry.get("title") or "", media_type=MediaType.RADIO,
                    programme_format=ProgrammeFormat.NEWS)
        return Release(
            work=work,
            uri=entry.get("uri") or "",
            image=entry.get("image") or "",
            stream_mode=(StreamMode.CONTINUOUS if entry.get("continuous")
                         else StreamMode.ON_DEMAND),
            match_confidence=score,
            extra={k: v for k, v in {
                "world_news": entry.get("world_news", False),
                "lang": entry.get("lang"),
            }.items() if v is not None},
        )

    def search(self, signals: Signals, lang: str = "en-us", *,
               supported_playback_types: Optional[Set[str]] = None,
               blocked_genres: Optional[Set[str]] = None,
               region: Optional[str] = None,
               session_id: Optional[str] = None) -> List[Release]:
        """Score the curated news catalog against ``signals.title`` / ``lang`` /
        ``region`` and return one :class:`Release` per matching feed, ranked by
        confidence.

        A request without a title browses the catalog (default feeds
        float to the top, at the browse-convention confidence, ~0.5). A
        request with one is served by :meth:`_search_title`.
        A query naming a concrete media type outside ``SERVED_MEDIA`` (e.g.
        MUSIC) cannot be served by this provider and returns ``[]`` — a
        query with no type (GENERIC/unset) may still legitimately get news,
        when it has a title or the news format.
        Returns ``[]`` on failure.
        """
        medium = signals.medium
        if medium is not None and medium not in (MediaType.GENERIC,) \
                and medium not in self.SERVED_MEDIA:
            return []
        try:
            title = (signals.title or "").strip()
            target_langs = [standardize_lang(lang, macro=True)] if lang else []
            wants_news = signals.programme_format == ProgrammeFormat.NEWS
            if not title and not wants_news and medium in (None, MediaType.GENERIC):
                return []  # "play a movie": nothing in it asks for news or radio
            if title:
                scored = self._search_title(title, lang, region, wants_news)
            else:
                if target_langs:
                    region = self._deciding_region(region, target_langs[0])
                scored = [(entry, self._score("", entry, target_langs, region, base=BROWSE))
                          for entry in self._feeds(target_langs)]

            scored.sort(key=lambda s: s[1], reverse=True)
            if not title and not wants_news:
                # can be "play the radio": any station of a radio provider wins
                scored = [(entry, BROWSE) for entry, _ in scored]
            return [self._entry_to_release(entry, score) for entry, score in scored]
        except Exception:
            LOG.exception("News search failed")
            return []
