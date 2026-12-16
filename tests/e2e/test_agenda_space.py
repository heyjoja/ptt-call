"""The space bar is push-to-talk, but never inside a field that takes words: an agenda topic may have several words (ADR 0123)."""

from playwright.sync_api import Browser


def test_a_space_typed_in_the_agenda_is_a_space(
    base_url: str, browser: Browser
) -> None:
    page = browser.new_context().new_page()
    page.goto(base_url)
    page.click("#create-open")
    page.fill("#new-agenda", "")
    page.click("#new-agenda")
    page.keyboard.type("Revisar presupuesto\nTercer tema largo")
    assert page.input_value("#new-agenda") == "Revisar presupuesto\nTercer tema largo"
