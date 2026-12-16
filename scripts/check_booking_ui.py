"""Check a fresh local TFM demo on loopback. Never point this at a real business."""
from base64 import b64encode
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8002/"
OUTPUT = Path("evidence")
OUTPUT.mkdir(exist_ok=True)
tomorrow = datetime.now(ZoneInfo("America/Costa_Rica")).date() + timedelta(days=1)


def capture(page, name):
    width = page.viewport_size["width"]
    page.screenshot(path=OUTPUT / f"{width}-{name}.png", full_page=True)
    excess = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    print(width, name, "horizontal overflow", excess, flush=True)
    if name in {"turno", "confirmacion", "admin", "alfa", "inicio"}:
        preview = page.context.browser.new_page()
        png = (OUTPUT / f"{width}-{name}.png").read_bytes()
        preview.set_content('<img style="width:300px" src="data:image/png;base64,' + b64encode(png).decode() + '">')
        data = preview.locator("img").screenshot(type="jpeg", quality=58)
        print(f"Preview {width}-{name} " + b64encode(data).decode(), flush=True)
        preview.close()
    assert excess <= 1, (name, excess)


def booking(page, index):
    business, notice, other = ("alfa", "24 horas", "48 horas") if not index else ("beta", "48 horas", "24 horas")
    page.goto(BASE + "#reservar/" + business)
    chat = page.locator(".booking-chat")
    chat.locator("summary").click()
    chat.locator("select").first.select_option("knowledge")
    chat.locator("input").fill("¿Con cuánta anticipación puedo cancelar?")
    chat.locator("button[type=submit]").click()
    expect(chat.locator("blockquote").first).to_contain_text(notice)
    expect(chat.locator("[role=log]")).not_to_contain_text(other)
    capture(page, "politica")
    chat.locator("summary").click()
    form = page.locator(".booking-public > form")
    form.locator("input[type=date]").fill(tomorrow.isoformat())
    slots = form.locator("select").last
    expect(slots.locator("option").nth(1)).to_be_attached()
    slots.select_option(index=1)
    form.locator("input[maxlength='100']").fill("Persona Demo")
    form.locator("#contact-help").wait_for()
    form.locator("input[maxlength='254']").fill("demo@example.com")
    capture(page, "turno")
    form.locator("button[type=submit]").click()
    result = page.locator(".booking-public > [role=status]")
    expect(result).to_contain_text("Tu cita está confirmada")
    expect(result).to_contain_text("Corte demo")
    expect(result).to_contain_text(tomorrow.isoformat())
    expect(result).to_contain_text("Luis" if index else "Ana")
    capture(page, "confirmacion")


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for i, (width, height) in enumerate([(1440, 900), (390, 844)]):
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
        page.set_default_timeout(10000)
        page.goto(BASE)
        page.locator("main").wait_for()
        capture(page, "inicio")
        booking(page, i)
        page.close()
        for account in ("admin", "alfa"):
            from prepare_tfm_demo import PASSWORD
            panel = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            panel.goto(BASE + "#access")
            panel.locator("#login-email").fill(account + "@example.com")
            panel.locator("#login-password").fill(PASSWORD)
            panel.locator("form:has(#login-password) button[type=submit]").click()
            panel.locator(".panel-shell").wait_for(timeout=10000)
            panel.wait_for_load_state("networkidle")
            capture(panel, account)
            panel.close()
    browser.close()
