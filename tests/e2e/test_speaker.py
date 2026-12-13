"""E2E: on a phone the person can move the sound between the loudspeaker and the phone's earpiece (ADR 0036).

Chrome cannot really route sound in these tests, so the browser's output list and `setSinkId` are replaced by
recorders: what is checked is that the page asks for the right output, and tells the person when it cannot.
"""

from typing import Any

import pytest
from playwright.sync_api import Browser, Page, Playwright

from tests.e2e.audio_helpers import connected
from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
OUTPUTS = """
window.__sinks = [];
HTMLMediaElement.prototype.setSinkId = function (id) { window.__sinks.push([this.dataset.speaker || '?', id]); return Promise.resolve(); };
const real = navigator.mediaDevices.enumerateDevices.bind(navigator.mediaDevices);
navigator.mediaDevices.enumerateDevices = async () => [
  { kind: 'audiooutput', deviceId: 'default', label: 'Default' },
  { kind: 'audiooutput', deviceId: 'spk', label: 'Speakerphone' },
  { kind: 'audiooutput', deviceId: 'ear', label: 'Earpiece' },
  { kind: 'audioinput', deviceId: 'mic', label: 'Microphone' },
];
"""
NO_ROUTING = "delete HTMLMediaElement.prototype.setSinkId; delete HTMLMediaElement.prototype.webkitShowPlaybackTargetPicker;"
SAFARI_PICKER = (
    NO_ROUTING
    + "window.__picker = 0; HTMLMediaElement.prototype.webkitShowPlaybackTargetPicker = function () { window.__picker++; };"
)
VOICES = "for (const who of ['ana', 'bob']) { const a = document.createElement('audio'); a.dataset.speaker = who; document.body.append(a); }"


def phone(
    browser: Browser, pw: Playwright, script: str, base_url: str, locale: str = "en-US"
) -> Client:
    options: dict[str, Any] = {**pw.devices["iPhone 13"], "locale": locale}
    context = browser.new_context(**options)
    context.add_init_script(script)
    client = Client(context, "mo")
    client.join(base_url)
    return client


def sinks(page: Page) -> list[list[str]]:
    return page.evaluate("window.__sinks")  # type: ignore[no-any-return]


def test_a_computer_has_no_speaker_button(duo: tuple[Client, Client]) -> None:
    ana, _ = duo
    assert not ana.page.is_visible("#speaker")


def test_a_phone_has_the_button_in_the_control_bar_and_starts_on_the_loudspeaker(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url)
    mo.page.wait_for_selector("#speaker", state="visible")
    assert mo.page.evaluate("!!document.querySelector('.controls #speaker')")
    assert (
        mo.page.get_attribute("#speaker", "data-mode") == "loud"
    )  # a walkie-talkie is heard aloud
    assert (
        mo.page.get_attribute("#speaker", "aria-label") == "Use the phone earpiece"
    )  # what a tap will do
    mo.context.close()


def test_the_voices_that_arrive_are_sent_to_the_chosen_output(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url)
    mo.page.evaluate(VOICES)
    mo.page.evaluate(
        "document.querySelectorAll('audio[data-speaker]').forEach((el) => window.pttSpeaker.route(el))"
    )
    mo.page.wait_for_function("window.__sinks.length === 2")
    assert sinks(mo.page) == [["ana", "spk"], ["bob", "spk"]]
    mo.context.close()


def test_tapping_the_button_moves_the_sound_to_the_earpiece_and_back(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url)
    mo.page.evaluate(VOICES)
    mo.page.click("#speaker")
    mo.page.wait_for_function("window.__sinks.length === 2")
    assert sinks(mo.page) == [["ana", "ear"], ["bob", "ear"]]
    assert mo.page.get_attribute("#speaker", "data-mode") == "ear"
    assert mo.page.get_attribute("#speaker", "aria-label") == "Use the loudspeaker"
    mo.page.click("#speaker")
    mo.page.wait_for_function("window.__sinks.length === 4")
    assert sinks(mo.page)[2:] == [["ana", "spk"], ["bob", "spk"]]
    assert mo.page.get_attribute("#speaker", "data-mode") == "loud"
    mo.context.close()


def test_the_choice_is_remembered(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url)
    mo.page.click("#speaker")
    mo.page.reload()
    mo.page.wait_for_selector("#speaker", state="visible")
    assert mo.page.get_attribute("#speaker", "data-mode") == "ear"
    mo.context.close()


def test_the_labels_follow_the_language(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url, locale="es-MX")
    assert (
        mo.page.get_attribute("#speaker", "aria-label")
        == "Usar el auricular del teléfono"
    )
    mo.page.click("#speaker")
    assert mo.page.get_attribute("#speaker", "aria-label") == "Usar el altavoz"
    mo.context.close()


def test_a_browser_that_cannot_route_sound_says_so_instead_of_doing_nothing(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, NO_ROUTING, base_url)
    mo.page.click("#speaker")
    mo.page.wait_for_function(
        "document.getElementById('status').textContent.includes('volume or speaker control')"
    )
    mo.context.close()


def test_safari_gets_the_system_route_picker(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, SAFARI_PICKER, base_url)
    mo.page.click("#speaker")
    mo.page.wait_for_function("window.__picker === 1")
    assert "volume or speaker control" not in mo.page.inner_text("#status")
    mo.context.close()


@pytest.mark.usefixtures("needs_livekit")
def test_a_phone_that_really_hears_someone_sends_that_voice_to_the_loudspeaker(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    mo = phone(browser, pw, OUTPUTS, base_url)
    other = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    other.join(base_url, mo.code)
    connected(mo, other)  # both are in the audio room before anybody speaks
    other.press()
    mo.page.wait_for_function(
        "window.__sinks.some((s) => s[1] === 'spk')", timeout=20000
    )
    other.context.close()
    mo.context.close()
