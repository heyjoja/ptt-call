"""E2E: the page speaks the browser's language and the person can change it any time from the left bar (ADR 0035)."""

import pytest
from playwright.sync_api import Browser, Page

from tests.e2e.helpers import Client
from tests.e2e.net_helpers import meeting_sockets

pytestmark = pytest.mark.e2e


def person(browser: Browser, locale: str | None, name: str = "ana") -> Client:
    context = browser.new_context(
        viewport={"width": 1300, "height": 800}, locale=locale
    )
    return Client(context, name)


def lang(page: Page) -> str:
    return str(page.evaluate("document.documentElement.lang"))


def choose(page: Page, code: str) -> None:
    page.click("#lang-button")
    page.click(f'#lang-menu [data-lang="{code}"]')


def test_a_spanish_browser_gets_a_spanish_page_selected_in_the_menu(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "es-ES")
    ana.page.goto(base_url)
    assert lang(ana.page) == "es"
    assert ana.page.inner_text("#lobby h2") == "Crea o únete a una reunión"
    assert ana.page.inner_text("#join button") == "Unirme a la reunión"
    assert ana.page.get_attribute("#user", "placeholder") == "p. ej. Juan Pérez"
    assert ana.page.inner_text("#lang-code") == "ES"
    ana.page.click("#lang-button")
    assert (
        ana.page.get_attribute('#lang-menu [data-lang="es"]', "aria-checked") == "true"
    )  # picked for them
    assert (
        ana.page.get_attribute('#lang-menu [data-lang="en"]', "aria-checked") == "false"
    )
    assert ana.page.inner_text('#lang-menu [data-lang="es"]') == "Español"
    assert ana.page.inner_text('#lang-menu [data-lang="en"]') == "English"
    ana.context.close()


@pytest.mark.parametrize("locale", ["en-US", "fr-FR", "de-DE"])
def test_english_and_any_language_we_do_not_have_get_english(
    browser: Browser, base_url: str, locale: str
) -> None:
    ana = person(browser, locale)
    ana.page.goto(base_url)
    assert (
        lang(ana.page) == "en"
        and ana.page.inner_text("#lobby h2") == "Start or join a meeting"
    )
    ana.context.close()


def test_the_first_language_in_the_list_that_we_have_wins(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context(
        locale="fr-FR", extra_http_headers={"Accept-Language": "fr,es;q=0.8,en;q=0.5"}
    )
    context.add_init_script(
        "Object.defineProperty(navigator, 'languages', { get: () => ['fr-FR', 'es-MX', 'en'] })"
    )
    page = context.new_page()
    page.goto(base_url)
    assert lang(page) == "es"  # French is not ours, Spanish is the next one asked for
    context.close()


def test_the_person_can_change_the_language_from_the_left_bar_and_it_is_remembered(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "en-US")
    ana.page.goto(base_url)
    assert ana.page.inner_text("#lang-code") == "EN"
    choose(ana.page, "es")
    assert (
        lang(ana.page) == "es"
        and ana.page.inner_text("#lobby h2") == "Crea o únete a una reunión"
    )
    assert (
        ana.page.get_attribute("#create-open", "aria-label") is None
        and ana.page.inner_text("#create-open") == "Crear una reunión"
    )
    ana.page.reload()
    assert lang(ana.page) == "es"  # the choice outranks the browser's language
    choose(ana.page, "en")
    ana.page.reload()
    assert lang(ana.page) == "en" and ana.page.inner_text("#lang-code") == "EN"
    ana.context.close()


def test_the_menu_opens_and_closes_like_a_menu(browser: Browser, base_url: str) -> None:
    ana = person(browser, "en-US")
    ana.page.goto(base_url)
    assert (
        not ana.page.is_visible("#lang-menu")
        and ana.page.get_attribute("#lang-button", "aria-expanded") == "false"
    )
    ana.page.click("#lang-button")
    assert (
        ana.page.is_visible("#lang-menu")
        and ana.page.get_attribute("#lang-button", "aria-expanded") == "true"
    )
    ana.page.keyboard.press("Escape")
    assert not ana.page.is_visible("#lang-menu")
    ana.page.click("#lang-button")
    ana.page.click("h2")  # anywhere else
    assert not ana.page.is_visible("#lang-menu")
    ana.context.close()


def test_changing_the_language_in_the_middle_of_a_call_translates_everything_without_leaving_it(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "en-US")
    ana.join(base_url)
    sockets = meeting_sockets(ana.page)
    assert (
        ana.view()["ptt"].startswith("Hold to talk")
        and ana.view()["stageTitle"] == "The floor is free"
    )
    choose(ana.page, "es")
    view = ana.until(lambda v: v["stageTitle"] == "La palabra está libre")
    assert view["ptt"] == "Mantén para hablar (o mantén Espacio)"
    assert (
        "moderador principal" in view["members"][0]
        and view["queueBtn"] == "Pedir la palabra"
    )
    assert (
        ana.page.inner_text("#live-chip") == "En vivo"
        and ana.page.inner_text(".tab-queue h2") == "Cola de la palabra"
    )
    assert (
        ana.page.get_attribute("#end-meeting", "aria-label")
        == "Terminar la reunión para todos"
    )
    assert (
        ana.page.evaluate("document.body.dataset.view") == "live"
        and meeting_sockets(ana.page) == sockets
    )  # still in the call
    choose(ana.page, "en")
    assert ana.until(lambda v: v["stageTitle"] == "The floor is free")[
        "ptt"
    ].startswith("Hold to talk")
    ana.context.close()


def test_the_rules_and_the_open_conversation_follow_the_language_too(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "es-ES")
    ana.join(base_url)
    assert "Cada turno dura hasta 60 s." in ana.page.inner_text("#rules-list")
    ana.page.check("#duplex-switch")
    ana.page.wait_for_function("document.body.dataset.duplex === 'true'")
    view = ana.until(lambda v: v["stageTitle"] == "Conversación abierta")
    assert view["ptt"].startswith("Hablar") and view["queueBtn"] == "Levantar la mano"
    ana.context.close()


def test_each_person_in_the_same_call_reads_it_in_their_own_language(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "en-US")
    bob = person(browser, "es-MX", "bob")
    code = ana.join(base_url)
    bob.join(base_url, code)
    ana.until(lambda v: v["count"] == "2")
    assert (
        ana.view()["stageTitle"] == "The floor is free"
        and bob.view()["stageTitle"] == "La palabra está libre"
    )
    bob.press()
    assert (
        ana.until(lambda v: v["stageTitle"] == "bob is speaking")["stageTitle"]
        == "bob is speaking"
    )
    assert (
        bob.until(lambda v: v["stageTitle"] == "Tienes la palabra")["stageTitle"]
        == "Tienes la palabra"
    )
    ana.context.close()
    bob.context.close()


def test_the_address_can_ask_for_a_language(browser: Browser, base_url: str) -> None:
    ana = person(browser, "en-US")
    ana.page.goto(f"{base_url}/?lang=es")
    assert lang(ana.page) == "es"
    ana.page.goto(base_url)
    assert lang(ana.page) == "es"  # and it is remembered like any other choice
    ana.context.close()


def test_the_date_is_written_in_the_chosen_language(
    browser: Browser, base_url: str
) -> None:
    """Only the day and the short month, as in "13 Dic" (ADR 0051)."""
    ana = person(browser, "es-ES")
    ana.join(base_url)
    short = (
        "new Date().toLocaleDateString('%s', { month: 'short' }).replace(/\\.$/, '')"
    )
    month = ana.page.evaluate(short % "es")
    assert month.lower() in ana.page.inner_text("#stage-date").lower()
    choose(ana.page, "en")
    month_en = ana.page.evaluate(short % "en")
    assert month_en.lower() in ana.page.inner_text("#stage-date").lower()
    assert "20" not in ana.page.inner_text("#stage-date")  # no year
    ana.context.close()


def test_the_messages_a_person_sees_when_something_goes_wrong_are_translated(
    browser: Browser, base_url: str
) -> None:
    ana = person(browser, "es-ES")
    ana.page.goto(base_url)
    ana.page.fill("#user", "ana")
    ana.page.fill("#room", "nonexistent")
    ana.page.click("#join button")
    ana.page.wait_for_selector("#notice[open]")
    assert (
        'No se encontró ninguna reunión con el código "nonexistent"'
        in ana.page.inner_text("#notice-text")
    )
    assert ana.page.inner_text("#notice-title") == "Reunión no encontrada"
    ana.context.close()
