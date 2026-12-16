"""Validate the offline presentation at 1280 x 720."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    deck = browser.new_page(viewport={"width": 1280, "height": 720})
    deck.goto(Path("docs/ORQENTIVA-TFM.html").resolve().as_uri())
    for index in range(9):
        expect(deck.locator("#counter")).to_have_text(f"{index+1} / 9")
        assert deck.locator("section:visible").evaluate("""s => {
            const box = s.getBoundingClientRect();
            return s.scrollWidth <= s.clientWidth + 1 && box.bottom <= document.querySelector("nav").getBoundingClientRect().top + 1
                && [...s.children].filter(e=>!e.hidden).every(e=>e.getBoundingClientRect().top>=0 && e.getBoundingClientRect().bottom<=box.bottom+1)
        }"""), index
        deck.keyboard.press("n")
        expect(deck.locator("aside:visible")).to_have_count(1)
        deck.keyboard.press("Escape")
        deck.keyboard.press("ArrowRight")
    print("OK: 9 slides and speaker notes")
    deck.close()
    browser.close()
