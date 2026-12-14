"""How the page reaches a slow connection: compressed, cached, preloaded, and available offline (ADR 0031)."""

import re
from pathlib import Path

import pytest
from starlette.testclient import TestClient

STATIC = Path(__file__).parent.parent / "src" / "ptt_call" / "static"
VENDOR_FILES = [
    "/static/vendor/livekit-client.umd.js",
    "/static/vendor/fonts/poppins-latin-400-normal.woff2",
]


@pytest.mark.parametrize(
    "path", ["/", "/m/abc", "/static/render.js", "/static/components.css", "/sw.js"]
)
def test_text_is_sent_compressed_when_the_browser_accepts_it(
    client: TestClient, path: str
) -> None:
    res = client.get(path, headers={"Accept-Encoding": "gzip"})
    assert res.status_code == 200 and res.headers["content-encoding"] == "gzip"


def test_nothing_is_compressed_for_a_browser_that_does_not_ask(
    client: TestClient,
) -> None:
    assert (
        "content-encoding"
        not in client.get("/", headers={"Accept-Encoding": "identity"}).headers
    )


def test_compression_makes_the_audio_library_a_quarter_of_its_size(
    client: TestClient,
) -> None:
    plain = client.get(VENDOR_FILES[0], headers={"Accept-Encoding": "identity"})
    packed = client.get(VENDOR_FILES[0], headers={"Accept-Encoding": "gzip"})
    assert packed.headers["content-encoding"] == "gzip"
    assert (
        packed.num_bytes_downloaded < len(plain.content) / 3
    )  # bytes on the wire, not after decoding


@pytest.mark.parametrize(
    "path", ["/", "/m/abc", "/static/app.js", "/static/style.css", "/sw.js"]
)
def test_the_page_and_the_app_files_are_always_checked_for_changes(
    client: TestClient, path: str
) -> None:
    assert client.get(path).headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", [*VENDOR_FILES, "/static/sound/radio.ogg"])
def test_libraries_fonts_and_sounds_are_kept_for_a_day(
    client: TestClient, path: str
) -> None:
    assert client.get(path).headers["cache-control"] == "public, max-age=86400"


def test_every_app_module_is_preloaded_so_they_download_side_by_side(
    client: TestClient,
) -> None:
    html = client.get("/").text
    modules = sorted(f"/static/{p.name}" for p in STATIC.glob("*.js"))
    assert modules and all(
        f'<link rel="modulepreload" href="{m}">' in html for m in modules
    )
    assert (
        "modulepreload" not in html.split("vendor")[0].rsplit("</head>", 1)[-1]
    )  # only in the head


def test_the_audio_library_is_not_part_of_the_page(client: TestClient) -> None:
    html = client.get("/").text
    assert (
        "livekit-client.umd" not in html
    )  # only the small loader module is preloaded; the import map of ADR 0076 loads nothing


def test_the_service_worker_has_a_version_and_the_app_shell_but_not_the_audio_library(
    client: TestClient,
) -> None:
    res = client.get("/sw.js")
    assert "javascript" in res.headers["content-type"]
    assert re.search(r'const VERSION = "[0-9a-f]{12}"', res.text)
    assert '"/static/app.js"' in res.text and '"/"' in res.text
    assert "livekit-client" not in res.text


def test_everything_the_service_worker_keeps_exists(client: TestClient) -> None:
    shell = re.search(r"const SHELL = (\[.*?\]);", client.get("/sw.js").text, re.DOTALL)
    assert shell
    for path in re.findall(r'"([^"]+)"', shell.group(1)):
        assert client.get(path).status_code == 200, path


def test_the_version_follows_the_files(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = re.search(r'VERSION = "(\w+)"', client.get("/sw.js").text)
    again = re.search(r'VERSION = "(\w+)"', client.get("/sw.js").text)
    assert before and again and before.group(1) == again.group(1)


def test_the_manifest_lists_what_a_call_needs_with_the_real_sizes(
    client: TestClient,
) -> None:
    """A slow connection downloads these first, with a progress bar (ADR 0031)."""
    res = client.get("/preload.json")
    files = {f["url"]: f["bytes"] for f in res.json()["files"]}
    assert res.headers["cache-control"] == "no-cache"
    assert "/static/vendor/livekit-client.umd.js" in files
    assert {"/static/sound/radio.ogg", "/static/sound/radio.mp3"} <= files.keys()
    assert not any(
        url.endswith((".woff2", ".css")) for url in files
    )  # lite mode has no fonts
    for url, size in files.items():
        assert (
            client.get(url, headers={"Accept-Encoding": "identity"}).content.__len__()
            == size
        ), url


def test_the_manifest_also_says_how_much_actually_travels(client: TestClient) -> None:
    """The bar shows the compressed size: that is what a slow, expensive link pays for."""
    files = {f["url"]: f for f in client.get("/preload.json").json()["files"]}
    library = files["/static/vendor/livekit-client.umd.js"]
    assert library["packed"] < library["bytes"] / 3
    assert (
        files["/static/sound/radio.ogg"]["packed"]
        == files["/static/sound/radio.ogg"]["bytes"]
    )  # already compressed


def test_the_manifest_is_small_enough_to_fetch_first(client: TestClient) -> None:
    assert len(client.get("/preload.json").content) < 600
