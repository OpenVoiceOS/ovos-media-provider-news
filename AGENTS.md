# ovos-media-provider-news

OVOS media provider plugin for broadcast news feeds. The OCP pipeline loads it from the `opm.media.provider` entry point `news` and calls `search()`.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_media_provider_news/__init__.py` | the whole plugin: `NewsMediaProvider`, the scores and the default feeds |
| `ovos_media_provider_news/News.json` | the feed catalog |
| `ovos_media_provider_news/locale/<lang>/` | `.voc` words for "news", "world news" and the language names |
| `test/` | provider, spoken-request, region and dependency tests, all with no network |
| `docs/` | pages, index in `docs/index.md`, and `docs/check_examples.py` |
| `.github/workflows/` | callers of the shared `OpenVoiceOS/gh-automations` workflows |

## Setup, test and lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest test/ -v
ruff check . --exclude _gh_automations
python3 docs/check_examples.py
```

`build_tests.yml` and `coverage.yml` run `test/`. `lint.yml` runs `ruff check`, and a ruff finding does not block a merge. No workflow runs `docs/check_examples.py`.

## Rules

- Open pull requests against `dev`. Do not edit `version.py`: the release workflow writes it.
- `ovos-ocp-rss-plugin` and `ovos-ocp-news-plugin` stay hard dependencies with a `>=` floor (`test/test_packaging.py`).
- The catalog holds 70 feeds, and only a stream with no end is continuous (`test/test_provider.py`). When you add a feed, update the count. When the feed is a stream with no end and its address does not start with `youtube.channel.live//`, add the address to the test.
- `test/test_region.py` fixes the first feed for a language, a region and a `default_feed`.
- The code reads each `locale/<lang>/` folder without a change. A `.voc` file that names another feed language needs a row in `LANG_VOCS`.
- After a change of the catalog, a locale file, a score or a page, run `docs/check_examples.py`.
