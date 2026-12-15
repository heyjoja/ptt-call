"""The two languages stay in step with each other and with the code that uses them (ADR 0035)."""

import re
from pathlib import Path

STATIC = Path(__file__).parent.parent / "src" / "ptt_call" / "static"
ENTRY = re.compile(r'^\s*"([A-Za-z0-9_.]+)":\s*"((?:[^"\\]|\\.)*)",?\s*$', re.MULTILINE)
SAME_IN_BOTH = {
    "top.title",  # the brand name
    "notice.ok",
    "create.unit",
    "lang.es",
    "lang.en",
    "audio.line",
    "agenda.title",  # the word is the same in Spanish
    "side.agenda",
}  # words that really are the same


def words(language: str) -> dict[str, str]:
    return dict(ENTRY.findall((STATIC / f"lang_{language}.js").read_text()))


def sources() -> str:
    skip = {"lang_en.js", "lang_es.js"}
    files = [p for p in STATIC.glob("*.js") if p.name not in skip] + [
        STATIC / "index.html"
    ]
    return "\n".join(p.read_text() for p in files)


def used_keys() -> set[str]:
    text = sources()
    calls = set(re.findall(r"\bt\(\s*[\"']([A-Za-z0-9_.]+)[\"']", text))
    attrs = set(re.findall(r'data-i18n="([A-Za-z0-9_.]+)"', text))
    pairs = {
        pair.split(":")[1]
        for group in re.findall(r'data-i18n-attr="([^"]+)"', text)
        for pair in group.split(",")
    }
    return calls | attrs | pairs


def test_both_languages_have_exactly_the_same_messages() -> None:
    en, es = words("en"), words("es")
    assert en and set(en) == set(es), set(en) ^ set(es)


def test_the_same_placeholders_appear_in_both_languages() -> None:
    en, es = words("en"), words("es")
    for key in en:
        assert sorted(re.findall(r"\{\w+\}", en[key])) == sorted(
            re.findall(r"\{\w+\}", es[key])
        ), key


def test_nothing_is_left_untranslated() -> None:
    en, es = words("en"), words("es")
    copied = {key for key in en if en[key] == es[key]} - SAME_IN_BOTH
    assert copied == set(), copied
    assert all(text.strip() for text in [*en.values(), *es.values()])


def test_every_message_the_code_asks_for_exists() -> None:
    missing = used_keys() - set(words("en"))
    assert missing == set(), missing


def test_no_message_is_kept_that_nothing_asks_for() -> None:
    literals = (
        set(re.findall(r"[\"']([a-z]+(?:\.[A-Za-z0-9]+)+)[\"']", sources()))
        | used_keys()
    )
    unused = set(words("en")) - literals
    assert unused == set(), unused


def test_the_page_has_no_untranslatable_english_left_in_its_markup() -> None:
    """Visible text in the page must come from a message key, or it would stay English in Spanish."""
    html = (STATIC / "index.html").read_text()
    body = html.split("<body", 1)[1]
    body = re.sub(r"<script.*?</script>|<svg.*?</svg>", "", body, flags=re.DOTALL)
    stray = []
    for tag in re.finditer(r"<(\w+)([^>]*)>([^<]+)</\1>", body):
        name, attrs, text = tag.groups()
        if (
            text.strip()
            and "data-i18n" not in attrs
            and not re.fullmatch(r"[\s\d·—.,:]*", text)
        ):
            stray.append((name, text.strip()))
    assert stray == [], stray
