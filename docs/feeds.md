# Feeds
<!-- agent-hint
covers: the feed catalog by language, the stream types and the fields of a feed entry
source: ovos_media_provider_news/News.json, ovos_media_provider_news/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: requests.md, python.md
-->

This page lists the feeds in [`News.json`](../ovos_media_provider_news/News.json) and tells you what each entry needs to play.

## Catalog

| Catalog language | Feeds | World feeds | Built-in default |
| :--- | :--- | :--- | :--- |
| pt-PT | RTP, RDP, EuroNews | EuroNews | RTP |
| fr-FR | EuroNews | EuroNews | EuroNews |
| it-IT | EuroNews, GR1 | EuroNews | GR1 |
| de-DE | EuroNews, DLF - Die Nachrichten, DLF - Der Tag, DLF - Hintergrund, ARD - Tagesschau, ARD - Tagesschau (Kurzfassung), ARD - Tagesschau (vor 20 Jahren), ARD - Tagesthemen, ARD - Nachtmagazin, HRI, NDR, FAZ - Frühdenker, SZ - Auf den Punkt, Die Zeit - Was jetzt, Lage der Nation, Apokalypse und Filterkaffee, The Pioneer Briefing, OE3 | EuroNews | DLF - Die Nachrichten |
| nl-NL | NOS | none | none |
| ast-ES | asturias-al-dia | none | none |
| ca-ES | CCMA, CCMA-migdia, CCMA-al-dia, CCMA-nyt, RAC1 | none | CCMA |
| en-AU | ABC | none | ABC |
| en-DE | DW | none | none |
| en-GB | BBC, SN, EuroNews, France24, Al Jazeera | EuroNews, France24, Al Jazeera | BBC |
| en-US | GT, AP, FOX, NPR, PBS, FT, AN, KBBI, ASPEN, SFN, NHNR, NSPR, WSIU, SDPB, KVCR, KHNS, KGOU_AM, KGOU_PM | none | NPR |
| es-ES | SER, radio-andalucia-informacion, RNE, EuroNews, Sputnik, RFi, CNN, France24 | EuroNews, Sputnik, RFi, CNN, France24 | RNE |
| fi-FI | YLE | none | none |
| gl-ES | Radio Galega | none | none |
| nl-BE | VRT | none | none |
| ro-RO | EuroNews | EuroNews | none |
| ru-RU | EuroNews | EuroNews | none |
| sv-SE | Ekot | none | none |

The feed name is the value of `work.title` in a result, and the value that `default_feed` takes.

## Stream types

A feed address can start with a prefix. A stream extractor plugin turns that address into an audio stream. The OCP pipeline drops a result when the player has no extractor for its prefix.

| Prefix | Feeds | Extractor plugin |
| :--- | :--- | :--- |
| `rss//` | 32 | `ovos-ocp-rss-plugin`, installed with this package |
| `news//` | 17 | `ovos-ocp-news-plugin`, installed with this package |
| `youtube.channel.live//` | 11 | `ovos-ocp-youtube-plugin`, which you install yourself |
| none (`http` or `https`) | 10 | not needed |

When the player runs in another environment, install the extractor plugins there too.

## Fields of a feed

`News.json` holds one object for each catalog language. Each key in it is a feed name.

| Field | Effect |
| :--- | :--- |
| `uri` | The address of the stream, with or without a prefix. |
| `aliases` | The names that a title can match. With an empty list, the feed name is the only one. |
| `image` | Copied to `Release.image`. |
| `continuous` | `true` gives `StreamMode.CONTINUOUS`, for a stream with no end. Without it, the result is `ON_DEMAND`. |
| `world_news` | `true` makes the feed a world feed. |
| `secondary_langs` | No effect on the results. |
| `alt_uris` | The provider does not read it. |

56 feeds have a relative `image` path that starts with `./res/`. The package does not ship that folder, so these paths do not resolve.

---
[← Requests](requests.md) · [Home](index.md) · [Python →](python.md)
