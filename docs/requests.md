# Requests
<!-- agent-hint
covers: which requests get feeds, the scores, the language support and the limits
source: ovos_media_provider_news/__init__.py, ovos_media_provider_news/locale/, ovos_media_provider_news/News.json, test/test_spoken_requests.py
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

Any other request gets a feed only when the title is the name of that feed, or almost the name, such as "NPR" or "sky news".

**A request without a title** gets all the feeds of the request language when the programme format is `NEWS` or the media type is `RADIO`. Otherwise it gets nothing. The OCP pipeline sends no title when a request names only the kind of media.

## Scores

Each feed gets a `match_confidence` from 0.0 to 1.0. The results come in order of this score. Feeds with an equal score keep the order of the catalog.

| Case | Score |
| :--- | :--- |
| The title is the name of the feed (match 0.9 or more) | 0.95 |
| News request that names a language or the world, or is only the news word | 0.75 |
| Other news request | 0.60 |
| No title | 0.50 |

A feed gets 0.05 more when it is the default feed. In a news request with a title, a feed also gets 0.05 more when its language tag is exactly the tag that the request asks for. A name match stays at 0.95. A `RADIO` request with no title and no `NEWS` format gives each feed 0.50, and the default feeds still come first.

## The default feed

Some languages have a built-in default feed. [Feeds](feeds.md) lists them. The `default_feed` key replaces the built-in default of every language with one feed name.

- A default feed of another language has an effect only when the request reads that language.
- A default feed of another variant can tie with the feeds of your variant. With `"default_feed": "BBC"`, an en-US "news in English" request gives Georgia Today (`GT`) first, not the BBC.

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

"Feeds" counts the catalog feeds that a request in this language reads. The last column shows the first feed when the title is only the news word. A dash shows that the language has no news word. For a request without a title, read [Limits](#limits).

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

A language with feeds and no news word (ast-ES, fi-FI, ro-RO, ru-RU, sv-SE) gets its feeds when the pipeline sets the `NEWS` programme format. A language with no feeds gets results only when the request names a language that has feeds. In da-DK and eu-ES, that is possible. In kab, hi-IN, bn-IN and mwr, it is not.

## Limits

- A feed name counts only when the title is almost the name itself. "bbc world news" gives no BBC feed. With the `NEWS` programme format, a de-DE "nachrichten auf englisch" gets German feeds. See issue [#15](https://github.com/OpenVoiceOS/ovos-media-provider-news/issues/15).
- A feed name matches only the feeds of the request language and of the languages that the title names.
- In English, "world" alone makes a news request. An untyped request for "what a wonderful world" gets world news feeds.
- A request without a title gives the same bonus to each English default feed. An en-GB or en-AU request gets NPR first. The OCP pipeline sends such a request when the user names only the kind of media.
- The `region` argument does not change a score.

---
[Home](index.md) · [Feeds →](feeds.md)
