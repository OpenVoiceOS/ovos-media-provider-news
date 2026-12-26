# ovos-media-provider-news
<!-- agent-hint
covers: what the news media provider does, how to install and configure it, and one search from Python
source: ovos_media_provider_news/__init__.py, ovos_media_provider_news/News.json, pyproject.toml, test/test_spoken_requests.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) media provider plugin finds news feeds for a spoken request. The [OCP pipeline](https://github.com/OpenVoiceOS/ovos-ocp-pipeline-plugin) loads it and searches its catalog of 70 feeds. It replaces the [ovos-skill-news](https://github.com/OpenVoiceOS/ovos-skill-news) skill.

A request can name the language of the news: "news in spanish" (en-US), "notícias em espanhol" (pt-PT), "nouvelles espagnoles" (fr-FR). [Requests](docs/requests.md) lists the languages and the rules.

## Install

```bash
uv pip install --prerelease=allow ovos-media-provider-news
```

This package needs `ovos-plugin-manager` 2.8.0a1 or later, which is a prerelease, so `--prerelease=allow` is necessary. Run the command in the environment that runs OpenVoiceOS, then restart OpenVoiceOS. The feeds need an internet connection.

The pipeline must be `ovos-ocp-pipeline-plugin` 1.3.0a1 or later. The stable release 1.1.18 does not load media providers.

The catalog has 11 YouTube live streams. To play them, install the YouTube stream extractor, which this package does not install:

```bash
uv pip install --prerelease=allow ovos-ocp-youtube-plugin
```

The stable release 0.0.6 does not accept `ovos-plugin-manager` 3, so the command allows prereleases.

The French, Romanian and Russian catalogs each hold only one such stream.

## Configuration

The plugin needs no configuration. It has the entry point `news` in the group `opm.media.provider`, and the pipeline loads it when it is installed. To set a key, add this to `mycroft.conf`:

```json
{
  "intents": {
    "ovos-ocp-pipeline-plugin": {
      "media_providers": {
        "news": {
          "default_feed": "FOX"
        }
      }
    }
  }
}
```

| Key | Default | Effect |
| :--- | :--- | :--- |
| `default_feed` | not set | The name of a catalog feed, in the same letter case. That feed comes first for a news request in the main language of the device (`lang` in `mycroft.conf`), also when the feed is in another language. |
| `enabled` | `true` | `false` stops the pipeline from loading this provider. |

A top-level `media_providers` block also works, but only when the pipeline block has no `media_providers` key. In another language, `default_feed` has an effect only when the feed is in that language. A request that names a feed or a language goes before it. A world news request reads only world feeds when the language has them, and it does not add your feed from another language. Read [the default feed](docs/requests.md#the-default-feed) for the details.

## Example

```python
from mediavocab import MediaType, ProgrammeFormat, Signals
from ovos_media_provider_news import NewsMediaProvider

signals = Signals(title="news in spanish", medium=MediaType.RADIO,
                  programme_format=ProgrammeFormat.NEWS)
best = NewsMediaProvider().search(signals, lang="en-US")[0]
print(best.extra["lang"], best.work.title)
```

```
es-ES RNE
```

The search reads only the bundled catalog, so this example needs no network.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Requests](docs/requests.md) | which feeds a request gets, the scores, the languages and the limits |
| [Feeds](docs/feeds.md) | the catalog by language, the stream types and the fields of a feed |
| [Python](docs/python.md) | the `search` method, its arguments and the objects that it returns |
| [OVOS technical manual: Music and Radio](https://openvoiceos.github.io/beta-technical-manual/skill-examples-media/) | the media providers that OpenVoiceOS uses for music, radio and news |

## Credits

The feed catalog and the matching logic come from [ovos-skill-news](https://github.com/OpenVoiceOS/ovos-skill-news). The results are [mediavocab](https://github.com/TigreGotico/mediavocab) `Release` objects.

## License

Apache-2.0. See [LICENSE](LICENSE).
