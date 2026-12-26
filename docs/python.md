# Python
<!-- agent-hint
covers: the search method of NewsMediaProvider, its arguments and its return values
source: ovos_media_provider_news/__init__.py, test/test_spoken_requests.py, test/test_region.py
generated: no
verify: python3 docs/check_examples.py
see: requests.md, feeds.md
-->

Use this page to call the provider from your own code.

## Example

A request with the `NEWS` programme format and no title gets the news of the request language:

```python
from mediavocab import MediaType, ProgrammeFormat, Signals
from ovos_media_provider_news import NewsMediaProvider

news = Signals(medium=MediaType.GENERIC, programme_format=ProgrammeFormat.NEWS)
print(NewsMediaProvider().search(news, lang="en-US")[0].work.title)
```

```
NPR
```

## Constructor

`NewsMediaProvider(config=None)` takes the configuration of this provider as a dictionary, for example `{"default_feed": "FOX"}`.

## `search`

```
search(signals, lang="en-us", *, supported_playback_types=None,
       blocked_genres=None, region=None, session_id=None) -> list[Release]
```

| Argument | Use |
| :--- | :--- |
| `signals` | The provider reads `medium`, `title` and `programme_format`. |
| `lang` | The language of the request. It selects the words and the feeds. |
| `region` | The country code of the user, such as `GB`. It raises the feeds of that country when no feed has the exact language tag of the request. |
| `supported_playback_types` | Not read. |
| `blocked_genres` | Not read. |
| `session_id` | Not read. |

[Requests](requests.md) tells you which feeds come back. The method returns an empty list for a media type that it does not serve. It also returns an empty list when the search fails, and it writes the error to the log.

## Results

Each result is a [mediavocab](https://github.com/TigreGotico/mediavocab) `Release`.

| Attribute | Value |
| :--- | :--- |
| `work.title` | The feed name in the catalog. |
| `work.media_type` | `MediaType.RADIO` |
| `work.programme_format` | `ProgrammeFormat.NEWS` |
| `uri` | The address from the catalog, with its prefix. |
| `image` | The image from the catalog. |
| `stream_mode` | `StreamMode.CONTINUOUS` or `StreamMode.ON_DEMAND` |
| `match_confidence` | The score, from 0.0 to 1.0. |
| `extra["lang"]` | The language of the catalog entry. |
| `extra["world_news"]` | `True` for a world feed. |

The class declares `name = "news"` and `SERVED_MEDIA = {MediaType.RADIO}`. The OCP pipeline reads `SERVED_MEDIA` to decide which requests it sends to this provider.

---
[← Feeds](feeds.md) · [Home](index.md)
