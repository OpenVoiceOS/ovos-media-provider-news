"""Compare the tables and examples of the pages with the source files. Exit 1 on a difference.

    python3 docs/check_examples.py

It uses only the standard library. It reads the source as text and as an AST,
and it does not import or run the package.
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "ovos_media_provider_news"
SOURCE = (PKG / "__init__.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
DB = json.loads((PKG / "News.json").read_text(encoding="utf-8"))
PYPROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

errors = []
compared = 0


def check(where, source, page):
    global compared
    compared += 1
    if source != page:
        errors.append(f"{where}\n  source: {source}\n  page:   {page}")


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def table(name, header):
    """The cells of each row of the table that starts with this header line."""
    body = text(name).split(f"\n{header}\n", 1)[1].split("\n\n")[0]
    return [[cell.strip(' `"') for cell in row.strip("|").split("|")]
            for row in body.strip().splitlines()[1:]]


def constant(name):
    for node in TREE.body:
        target = node.targets[0] if isinstance(node, ast.Assign) else getattr(node, "target", None)
        if isinstance(target, ast.Name) and target.id == name:
            return ast.literal_eval(node.value)
    raise KeyError(name)


def words(lang, voc):
    path = PKG / "locale" / lang / f"{voc}.voc"
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def primary(tag):
    return tag.split("-")[0]


def locale_of(lang):
    """The locale folder for a request language: the exact tag, else the same language."""
    folders = sorted(p.name for p in (PKG / "locale").iterdir() if p.is_dir())
    if lang in folders:
        return lang
    return next((f for f in folders if primary(f) == primary(lang)), "")


def spoken_cases():
    """(lang, title) -> (feed_lang, feed) from test_language_of_the_feed."""
    tree = ast.parse(text("test/test_spoken_requests.py"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "test_language_of_the_feed":
            rows = ast.literal_eval(node.decorator_list[0].args[1])
            return {(lang, title): (feed_lang, feed) for lang, title, feed_lang, feed in rows}
    raise KeyError("test_language_of_the_feed")


DEFAULTS = constant("LANG_DEFAULTS")
LANG_VOCS = constant("LANG_VOCS")
CASES = spoken_cases()
FEEDS = [(lang, name, cfg) for lang, feeds in DB.items() for name, cfg in feeds.items()]

# entry point and configuration keys
name, target = re.search(r'\[project\.entry-points\."opm\.media\.provider"\]\n(\S+) = "([^"]+)"',
                         PYPROJECT).groups()
check("entry point class", target, "ovos_media_provider_news:NewsMediaProvider")
for page in ("README.md", "AGENTS.md"):
    check(f"{page} entry point name", True, f"`{name}`" in text(page))
keys = re.findall(r'self\.config\.get\("(\w+)"', SOURCE)
rows = table("README.md", "| Key | Default | Effect |")
check("README.md configuration keys", sorted(keys + ["enabled"]), sorted(r[0] for r in rows))

# the README example and the examples table against the test cases
example = re.search(r'title="([^"]+)".*?lang="([^"]+)"', text("README.md"), re.S).groups()
output = re.search(r"```\n(\S+) (.+)\n```", text("README.md")).groups()
check("README.md example output", CASES.get((example[1], example[0])), output)
for lang, title, feed, feed_lang in table("docs/requests.md",
                                          "| Request language | Request | First feed | Feed language |"):
    check(f"requests.md example {lang} {title}", CASES.get((lang, title)), (feed_lang, feed))

# scores
scores = {r[0]: float(r[1]) for r in table("docs/requests.md", "| Case | Score |")}
check("requests.md scores",
      sorted(constant(c) for c in ("NAMED", "CLEAR_NEWS_REQUEST", "NEWS_REQUEST", "BROWSE")),
      sorted(scores.values()))
check("requests.md name match", True, f"match {constant('NAMED_FEED')} or more" in text("docs/requests.md"))

# the words that name a language
want = [(", ".join(words("en-US", voc)), feeds) for voc, feeds in LANG_VOCS.items()]
check("requests.md language names", want,
      [tuple(r) for r in table("docs/requests.md", "| Words (en-US) | Feeds that the request reads |")])

# the language table
rows = table("docs/requests.md",
             "| Request language | Feeds | Word for \"news\" | Can name a language | First feed |")
for lang, count, news, can_name, first in rows:
    own = [(k, n) for k, n, _ in FEEDS if primary(k) == primary(lang)]
    check(f"requests.md {lang} feeds", len(own), int(count))
    folder = locale_of(lang)
    news_words = words(folder, "news") if folder else []
    check(f"requests.md {lang} news word", ", ".join(sorted(news_words, key=str.lower)) or "not supported",
          ", ".join(sorted(news.split(", "), key=str.lower)) if news_words else news)
    named = any(words(folder, voc) for voc in LANG_VOCS) if folder else False
    check(f"requests.md {lang} language names", "yes" if named else "no", can_name)
    if news_words:
        if lang in DEFAULTS and any(k == lang for k, _ in own):
            want_first = DEFAULTS[lang]
        else:
            want_first = next((DEFAULTS[k] for k, _ in own if k in DEFAULTS),
                              own[0][1] if own else "none")
        check(f"requests.md {lang} first feed", want_first, first)
    else:
        check(f"requests.md {lang} first feed", "-", first)
locales = {p.name for p in (PKG / "locale").iterdir() if p.is_dir()}
listed = {r[0] for r in rows}
check("requests.md languages of the catalog and the locale folders", set(),
      {tag for tag in set(DB) | locales
       if tag not in listed and not any(primary(tag) == primary(item) for item in listed)})

# the catalog tables
rows = table("docs/feeds.md", "| Catalog language | Feeds | World feeds | Built-in default |")
check("feeds.md catalog languages", sorted(DB), sorted(r[0] for r in rows))
for lang, feeds, world, default in rows:
    entries = DB.get(lang, {})
    check(f"feeds.md {lang} feeds", ", ".join(entries), feeds)
    check(f"feeds.md {lang} world feeds",
          ", ".join(n for n, c in entries.items() if c.get("world_news")) or "none", world)
    check(f"feeds.md {lang} default", DEFAULTS.get(lang, "none"), default)


def prefix(uri):
    return uri.split("//")[0] + "//" if not uri.startswith("http") else "none"


rows = table("docs/feeds.md", "| Prefix | Feeds | Extractor plugin |")
for cell, count, _ in rows:
    cell = "none" if cell.startswith("none") else cell
    check(f"feeds.md prefix {cell}", sum(prefix(c["uri"]) == cell for _, _, c in FEEDS), int(count))
check("feeds.md prefix total", len(FEEDS), sum(int(r[1]) for r in rows))
relative = sum(c.get("image", "").startswith("./res/") for _, _, c in FEEDS)
check("feeds.md relative images", True, f"\n{relative} feeds have a relative `image` path" in text("docs/feeds.md"))
for page in ("README.md", "docs/index.md", "AGENTS.md"):
    check(f"{page} feed count", True, f"{len(FEEDS)} feeds" in text(page))

print(f"compared {compared} values from News.json, __init__.py, locale/, pyproject.toml and the tests")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("no difference")
