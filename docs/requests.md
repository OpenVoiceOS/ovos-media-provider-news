# Requests
<!-- agent-hint
covers: which requests get feeds, the scores, the language support and the limits
source: ovos_media_provider_news/__init__.py, ovos_media_provider_news/locale/, ovos_media_provider_news/News.json, test/test_spoken_requests.py, test/test_region.py
generated: no
verify: python3 docs/check_examples.py
see: feeds.md, python.md
-->

This page tells you which feeds a request gets, and which feed comes first.

## Examples

| Request language | Request | First feed | Feed language |
| :--- | :--- | :--- | :--- |
| en-US | "news in spanish" | RNE | es-ES |
| en-US | "portuguese news" | RTP | pt-PT |
| pt-PT | "notícias em espanhol" | RNE | es-ES |
| es-ES | "noticias en portugués" | RTP | pt-PT |
| fr-FR | "nouvelles espagnoles" | RNE | es-ES |
| de-DE | "die nachrichten aus portugal" | RTP | pt-PT |
| gl-ES | "novas en catalán" | CCMA | ca-ES |
| eu-ES | "katalan berriak" | CCMA | ca-ES |

## Which requests get feeds

The provider looks at the media type first. It answers only when the request has no media type, the generic type or `RADIO`. A request typed as music or a movie gets nothing.

**A request with a title** is a news request when one of these is true:

- `signals.programme_format` is `NEWS`.
- The title has a word for "news" in the request language.
- The title has a word for "world news" in the request language.
- The request language is English, and the title has "world", "global", "international" or "worldwide".

A news request gets every feed of the languages that the title names. When it names none, it gets every feed of the request language. All variants of a language count, so an en-US request also reads the British, Australian and German English feeds.

A world news request gets only the world feeds of the language. When the language has no world feed, it gets all the feeds of that language.

Any other request gets a feed only when the title is one of the `aliases` of that feed in `News.json`, or almost the same, such as "NPR" or "BBC". A feed with an empty list of aliases takes its feed name. The feed name in the [catalog](feeds.md#catalog) is not always an alias. "NOS Nieuws" finds the feed `NOS`, but "NOS" does not.

**A request without a title** gets all the feeds of the request language when the programme format is `NEWS` or the media type is `RADIO`. Otherwise it gets nothing. The OCP pipeline sends no title when a request names only the kind of media.

## Scores

Each feed gets a `match_confidence` from 0.0 to 1.0. The results come in order of this score. Feeds of one language with an equal score keep the order of the catalog.

| Case | Score |
| :--- | :--- |
| The title is an alias of the feed (match 0.9 or more) | 0.95 |
| News request that names a language or the world, or is only the news word | 0.75 |
| Other news request | 0.60 |
| No title | 0.50 |

A feed gets 0.05 more when it is the built-in default feed, or 0.14 more when it is the feed in `default_feed`. When the request names a language, a feed with another language tag gets neither bonus. A feed also gets 0.05 more when its language tag is exactly the tag that the request asks for. A name match stays at 0.95. A `RADIO` request with no title and no `NEWS` format gives each feed 0.50. The feeds keep the order that they have for a news request without a title.

The region of the user counts when the catalog has no feed with the language tag that the request asks for. A feed then gets 0.10 more when the region in its tag is that region. An en-IE request with the region `GB` gets the BBC first.

## The default feed

Some languages have a built-in default feed. [Feeds](feeds.md) lists them. The `default_feed` key sets your own first feed. When your feed is among the feeds of a request, no built-in default gets its bonus.

- In the main language of the device (`lang` in `mycroft.conf`), your feed comes first for a news request. It can be in another language.
- In another language, your feed has an effect only when it is in that language. Otherwise the built-in default of that language stays.
- A request that names a feed or a language goes before `default_feed`. With `"default_feed": "BBC"`, an en-US "news in English" request gives Georgia Today (`GT`) first. See issue [#15](https://github.com/OpenVoiceOS/ovos-media-provider-news/issues/15).
- A world news request reads only world feeds when the language has them, and otherwise all the feeds of that language. Your feed has an effect only when it is one of those feeds.

## Name a language

The words for the languages are in `ovos_media_provider_news/locale/`. This table shows the English words.

| Words (en-US) | Feeds that the request reads |
| :--- | :--- |
| Catalan, Catalonia | ca-ES |
| German | de-DE |
| English | en-US |
| australia, australian | en-AU |
| UK, british, united kingdom | en-GB |
| america, american, united states | en-US |
| Spanish | es-ES |
| finland, finnish | fi-FI |
| French, france | fr-FR |
| Italian, Italy | it-IT |
| Nederlands, Netherlands, dutch | nl-NL |
| Portugal, Portuguese | pt-PT |
| russia, russian | ru-RU |
| sweden, swedish | sv-SE |

A language name alone does not make a news request. The request also needs a news word or the `NEWS` programme format.

## Languages

"Feeds" counts the catalog feeds that a request in this language reads. The last column shows the first feed when the title is only the news word. A dash shows that the language has no news word.

| Request language | Feeds | Word for "news" | Can name a language | First feed |
| :--- | :--- | :--- | :--- | :--- |
| pt-PT | 3 | notícias | yes | RTP |
| pt-BR | 3 | notícias | yes | RTP |
| es-CO | 8 | noticias | yes | RNE |
| fr-FR | 1 | nouvelles | yes | EuroNews |
| it-IT | 2 | Notizie | yes | GR1 |
| de-DE | 18 | die nachrichten | yes | DLF - Die Nachrichten |
| nl-NL | 2 | nieuws | no | NOS |
| da-DK | 0 | nyheder | yes | none |
| kab | 0 | isallen | no | none |
| hi-IN | 0 | not supported | no | - |
| bn-IN | 0 | not supported | no | - |
| mwr | 0 | not supported | no | - |
| ast-ES | 1 | not supported | no | - |
| ca-ES | 5 | notícies | yes | CCMA |
| en-AU | 25 | news | yes | ABC |
| en-GB | 25 | news | yes | BBC |
| en-US | 25 | news | yes | NPR |
| es-ES | 8 | noticias | yes | RNE |
| eu-ES | 0 | berriak | yes | none |
| fi-FI | 1 | not supported | no | - |
| gl-ES | 1 | novas, noticias | yes | Radio Galega |
| ro-RO | 1 | not supported | no | - |
| ru-RU | 1 | not supported | no | - |
| sv-SE | 1 | not supported | no | - |

A language with feeds and no news word (ast-ES, fi-FI, ro-RO, ru-RU, sv-SE) gets its feeds when the pipeline sets the `NEWS` programme format. A language with no feeds gets results in two cases:

- The request names a language that has feeds. This is possible in da-DK and eu-ES, and not in kab, hi-IN, bn-IN or mwr.
- The language is the main language of the device and `default_feed` is set. A world news request is the exception.

## Limits

- An alias counts only when the title is almost the alias itself. "bbc world news" gives no BBC feed. With the `NEWS` programme format, a de-DE "nachrichten auf englisch" gets German feeds. See issue [#15](https://github.com/OpenVoiceOS/ovos-media-provider-news/issues/15).
- An alias matches only a feed of the request language or of a language that the title names. See issue [#18](https://github.com/OpenVoiceOS/ovos-media-provider-news/issues/18).
- In English, "world" alone makes a news request. An untyped request for "what a wonderful world" gets world news feeds. See issue [#17](https://github.com/OpenVoiceOS/ovos-media-provider-news/issues/17).

---
[Home](index.md) · [Feeds →](feeds.md)
