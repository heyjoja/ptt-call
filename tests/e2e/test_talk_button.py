"""E2E: the talk button teaches itself away, shows the microphone's state, blinks when you talk muted (ADR 0034)."""

import pytest
from playwright.sync_api import Browser, Playwright

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
MASK = "getComputedStyle(document.getElementById('ptt'), '::before').webkitMaskImage"
BG = "getComputedStyle(document.getElementById('ptt')).backgroundColor"
BLUE, GREEN = "rgb(47, 102, 232)", "rgb(38, 162, 105)"


def fresh_client(
    browser: Browser, base_url: str, name: str = "ana", grant: bool = False
) -> Client:
    context = browser.new_context(viewport={"width": 1100, "height": 700})
    if grant:
        context.grant_permissions(["microphone"], origin=base_url)
    client = Client(context, name)
    client.join(base_url)
    return client


def open_conversation(client: Client) -> None:
    client.page.check("#duplex-switch")
    client.page.wait_for_function("document.body.dataset.duplex === 'true'")


def is_blinking(client: Client) -> bool:
    return bool(
        client.page.evaluate(
            "document.getElementById('ptt').classList.contains('blink')"
        )
    )


def test_a_new_person_sees_the_words_and_after_the_first_press_only_the_icon(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url)
    assert (
        ana.page.evaluate("getComputedStyle(document.getElementById('ptt')).fontSize")
        != "0px"
    )
    assert "Hold to talk" in ana.page.inner_text("#ptt")
    ana.press()
    ana.until(lambda v: v["holder"] == "you")
    ana.release()
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )
    assert (
        ana.page.evaluate("getComputedStyle(document.getElementById('ptt')).fontSize")
        == "0px"
    )
    assert (
        "Hold to talk" in ana.view()["ptt"]
    )  # the words are still there for a screen reader
    assert "Hold to talk" in ana.page.get_attribute("#ptt", "aria-label")  # type: ignore[operator]
    ana.context.close()


def test_the_person_is_remembered_the_next_time_they_come(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url)
    ana.press()
    ana.until(lambda v: v["holder"] == "you")
    ana.release()
    ana.page.reload()
    ana.page.wait_for_function("document.body.dataset.view === 'live'")
    assert ana.page.evaluate(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )
    ana.context.close()


def test_a_message_about_what_is_happening_keeps_its_words(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url)
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.join(base_url, ana.code)
    ana.press()
    ana.until(lambda v: v["holder"] == "you")
    ana.release()  # ana has now learned, so her instructions are gone
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )
    bob.press()
    bob.until(lambda v: v["holder"] == "you")
    ana.request()  # ana queues behind bob...
    bob.release()  # ...and is then called: that is news, not an instruction
    view = ana.until(lambda v: "Your turn" in v["ptt"])
    assert "Your turn" in view["ptt"]
    assert not ana.page.evaluate(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )
    ana.context.close()
    bob.context.close()


def test_the_icon_is_a_muted_microphone_on_blue_and_a_live_one_on_green(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url)
    open_conversation(ana)
    muted, blue = ana.page.evaluate(MASK), ana.page.evaluate(BG)
    assert blue == BLUE
    ana.page.click("#ptt")
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('talking')"
    )
    assert ana.page.evaluate(MASK) != muted and ana.page.evaluate(BG) == GREEN
    ana.page.click("#ptt")
    ana.page.wait_for_function(
        "!document.getElementById('ptt').classList.contains('talking')"
    )
    assert ana.page.evaluate(MASK) == muted and ana.page.evaluate(BG) == BLUE
    ana.context.close()


def test_talking_with_the_microphone_off_makes_the_button_blink(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url, grant=True)
    open_conversation(ana)
    ana.page.click(
        "#ptt"
    )  # the first press: the person has learned, and the microphone was already allowed
    ana.page.click("#ptt")  # and now it is off again
    ana.page.wait_for_function("window.pttVoice && window.pttVoice.active()")
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('blink')", timeout=8000
    )
    ana.page.click("#ptt")  # microphone on: nothing to warn about
    ana.page.wait_for_function(
        "!document.getElementById('ptt').classList.contains('blink')", timeout=5000
    )
    ana.page.wait_for_timeout(3000)
    assert not is_blinking(ana)
    ana.page.click("#ptt")  # off again, and the (fake) voice is still going
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('blink')", timeout=8000
    )
    ana.context.close()


def test_it_blinks_in_push_to_talk_too_but_not_while_somebody_else_has_the_floor(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url, grant=True)
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.join(base_url, ana.code)
    ana.press()
    ana.until(lambda v: v["holder"] == "you")
    ana.release()  # learned
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('blink')", timeout=10000
    )  # she talks, floor is free
    bob.press()
    bob.until(
        lambda v: v["holder"] == "you"
    )  # now his voice is coming out of her speakers
    ana.page.wait_for_function(
        "!document.getElementById('ptt').classList.contains('blink')", timeout=5000
    )
    ana.page.wait_for_timeout(3000)
    assert not is_blinking(ana)
    ana.context.close()
    bob.context.close()


def test_without_the_microphone_permission_nothing_listens_and_nothing_blinks(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context(viewport={"width": 1100, "height": 700})
    context.add_init_script(  # a returning person whose browser still answers "prompt": it never asked, so it never listens
        "localStorage.setItem('ptt-learned', '1');"
        "navigator.permissions.query = async () => ({ state: 'prompt', onchange: null });"
    )
    ana = Client(context, "ana")
    ana.join(base_url)
    open_conversation(ana)
    ana.page.wait_for_timeout(4000)
    assert ana.page.evaluate("window.pttVoice.active()") is False and not is_blinking(
        ana
    )
    ana.context.close()


def test_someone_who_has_never_pressed_is_not_listened_to_even_with_permission(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url, grant=True)
    open_conversation(ana)
    ana.page.wait_for_timeout(3000)
    assert ana.page.evaluate("window.pttVoice.active()") is False and not is_blinking(
        ana
    )
    ana.context.close()


def test_the_end_button_is_in_the_left_bar_away_from_the_talk_button(
    browser: Browser, base_url: str
) -> None:
    ana = Client(browser.new_context(viewport={"width": 1400, "height": 800}), "ana")
    ana.join(base_url)
    ana.page.wait_for_selector("#end-meeting", state="visible")
    assert ana.page.evaluate("!!document.querySelector('.rail #end-meeting')")
    assert not ana.page.evaluate("document.querySelector('.controls #end-meeting')")
    end = ana.page.evaluate(
        "(() => { const r = document.getElementById('end-meeting').getBoundingClientRect(); return [r.left, r.right]; })()"
    )
    ptt = ana.page.evaluate(
        "(() => { const r = document.getElementById('ptt').getBoundingClientRect(); return [r.left, r.right]; })()"
    )
    assert (
        end[1] < ptt[0]
    )  # in the side bar, to the left, never next to the talk button
    assert (
        ana.page.get_attribute("#end-meeting", "aria-label")
        == "End meeting for everyone"
    )
    ana.context.close()


def test_only_the_main_moderator_has_the_end_button(duo: tuple[Client, Client]) -> None:
    ana, bob = duo
    assert ana.page.is_visible("#end-meeting") and not bob.page.is_visible(
        "#end-meeting"
    )


def test_on_a_phone_the_end_button_is_in_the_top_bar_far_from_the_thumb(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    phone = Client(browser.new_context(**pw.devices["iPhone 13"]), "mo")
    phone.join(base_url)
    phone.page.wait_for_selector("#end-meeting", state="visible")
    end_top = phone.page.evaluate(
        "document.getElementById('end-meeting').getBoundingClientRect().top"
    )
    ptt_top = phone.page.evaluate(
        "document.getElementById('ptt').getBoundingClientRect().top"
    )
    assert end_top < 90 and ptt_top - end_top > 400
    phone.context.close()


def test_holding_the_button_with_the_mouse_for_the_first_time_does_not_let_go_when_the_words_vanish(
    browser: Browser, base_url: str
) -> None:
    """The button used to shrink under the pointer on the first press, which counted as letting go."""
    ana = fresh_client(browser, base_url)
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.join(base_url, ana.code)
    box = ana.page.locator("#ptt").bounding_box()
    assert box
    ana.page.mouse.move(
        box["x"] + 20, box["y"] + box["height"] / 2
    )  # near the edge: outside the button once it is narrower
    ana.page.mouse.down()
    bob.until(lambda v: v["holder"] == "ana")
    ana.page.wait_for_timeout(2500)  # past the tail, past any re-layout
    assert bob.view()["holder"] == "ana"
    ana.page.mouse.up()
    bob.until(lambda v: v["holder"] == "nobody")
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('icon-only')"
    )  # and now the words go
    ana.context.close()
    bob.context.close()


def test_the_voice_hint_can_be_turned_off_by_the_person(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context(viewport={"width": 1100, "height": 700})
    context.grant_permissions(["microphone"], origin=base_url)
    context.add_init_script(
        "localStorage.setItem('ptt-learned', '1'); localStorage.setItem('ptt-voice-hint', '0')"
    )
    ana = Client(context, "ana")
    ana.join(base_url)
    open_conversation(ana)
    ana.page.wait_for_timeout(3000)
    assert ana.page.evaluate("window.pttVoice.active()") is False and not is_blinking(
        ana
    )
    context.close()


def test_the_muted_hint_pulses_the_icon_in_the_buttons_own_colour_not_in_red(
    browser: Browser, base_url: str
) -> None:
    ana = fresh_client(browser, base_url, grant=True)
    open_conversation(ana)
    ana.page.click("#ptt")
    ana.page.click("#ptt")
    ana.page.wait_for_function(
        "document.getElementById('ptt').classList.contains('blink')", timeout=8000
    )
    style = ana.page.evaluate(
        "(() => { const b = document.getElementById('ptt'); const s = getComputedStyle(b); return { outline: s.outlineStyle, icon: getComputedStyle(b, '::before').animationName, shadow: s.boxShadow, bg: s.backgroundColor }; })()"
    )
    assert style["outline"] == "none"  # the red outline is gone
    assert style["icon"] == "icon-blink"  # the microphone drawing is what blinks
    assert (
        style["bg"] == BLUE
        and "70, 220, 255" in style["shadow"]
        and "255, 255, 255" not in style["shadow"]
    )  # the button stays blue; its halo is the rainbow glow alone, with no white border (ADR 0040)
    ana.context.close()


PRESS_AT_ONCE = """() => {
  const b = document.getElementById('ptt');
  b.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 1, bubbles: true }));
  return [b.classList.contains('aura'), getComputedStyle(b).boxShadow, b.textContent];
}"""


def test_the_aura_shows_the_moment_the_button_is_pressed_even_if_it_says_waiting(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    ana.press()  # the floor is busy: bob will have to wait
    bob.until(lambda v: "ana" in v["holder"], timeout=8)
    aura, shadow, words = bob.page.evaluate(PRESS_AT_ONCE)
    assert aura and "70, 220, 255" in shadow  # no round trip to the server first
    assert (
        "Waiting" not in words
    )  # it does not say anything yet: the glow is the instant answer
    ana.release()
