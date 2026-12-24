# ovos-media-provider-news

This is an OVOS **MediaProvider** plugin for broadcast news feeds. It replaces the
deprecated OCP search skill [`ovos-skill-news`](https://github.com/OpenVoiceOS/ovos-skill-news).

The deprecated skill broadcast `ovos.common_play.query` over the bus and waited for
skills to answer. The OCP pipeline now loads MediaProvider plugins in-process, gates
them by routing, and calls `search()` directly.

This plugin ships a curated `News.json` catalog (feed name, uri, aliases, language,
and world-vs-local flag). It scores each feed against the query title, request
language, and region, and returns
[`mediavocab.Release`](https://github.com/TigreGotico/mediavocab) objects.

The feeds of the user's own language variant come first: en-GB gets the BBC. The region
decides only when no feed has that variant: en-IE gets the BBC in the UK.

Feed URIs keep their original extractor prefix (`rss//…`, `news//…`,
`youtube.channel.live//…`), so the OCP playback layer resolves them exactly as the
deprecated skill did.

## Install

```bash
pip install ovos-media-provider-news
```

## Usage

The OCP pipeline discovers the plugin through its entry point and calls `search()`
with the parsed query signals:

```python
from ovos_media_provider_news import NewsMediaProvider
from mediavocab import Signals

provider = NewsMediaProvider()
results = provider.search(Signals(title="play the news"), lang="en-us")
```

A bare NEWS request with no title browses the catalog, and each language's default
feed floats to the top. The call returns an empty list on failure.

A request that asks for news gets the feeds of the language that it names, or of the
request language: "news in spanish" and "noticias" both find RNE. "World news" gets
only the world feeds of that language. A request that does not ask for news gets a feed
only when it names one, such as "NPR". The words for "news", "world news" and the
languages are in `locale/`, in 11 languages.

A request asks for news when `signals.programme_format` is `NEWS` or when its title has
one of those words.

## Routing

| Axis | Value |
|------|-------|
| `media` | `NEWS` |
| `playback_type` | `AUDIO` |
| `genre_filter` | *(none)* |

## Entry point

```toml
[project.entry-points."opm.media.provider"]
news = "ovos_media_provider_news:NewsMediaProvider"
```

## Configuration

| Key | Default | Description |
|-----|---------|-------------|
| `default_feed` | *(per-language default)* | Feed for a news request in the main language of the device (`lang` in the OVOS configuration), also when the feed is in another language. A request in another language uses it only when the feed is in that language. A request that names a feed or a language goes before it. |

## Related projects

- [OpenVoiceOS/ovos-plugin-manager](https://github.com/OpenVoiceOS/ovos-plugin-manager) loads and routes MediaProvider plugins for the OCP pipeline.
- [OpenVoiceOS/ovos-skill-news](https://github.com/OpenVoiceOS/ovos-skill-news) is the deprecated skill this plugin replaces.
- [TigreGotico/mediavocab](https://github.com/TigreGotico/mediavocab) defines the `Release` and `Signals` objects this plugin returns and consumes.

## License

Apache-2.0
