"""Check a fresh local TFM demo on loopback. Never point this at a real business."""
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8002/"
OUTPUT = Path("evidence")
OUTPUT.mkdir(exist_ok=True)
tomorrow = datetime.now(ZoneInfo("America/Costa_Rica")).date() + timedelta(days=1)


issues = set()


def capture(page, name):
    page.add_script_tag(path="node_modules/axe-core/axe.min.js")
    violations = page.evaluate("""async () => (await axe.run(document, {
      runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}
    })).violations.map(v => [v.id, v.nodes.map(n => [n.target,n.failureSummary])])""")
    for rule, nodes in violations:
        for target, reason in nodes:
            finding = (rule, str(target), reason)
            if finding not in issues:
                print("AXE", name, rule, target, reason[:320], flush=True)
                issues.add(finding)
    width = page.viewport_size["width"]
    page.screenshot(path=OUTPUT / f"{width}-{name}.png", full_page=True)
    excess = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    print(width, name, "horizontal overflow", excess, flush=True)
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
    browser = pw.webkit.launch() if os.getenv("ENGINE") == "webkit" else pw.chromium.launch(channel="chrome")
    for i, (width, height) in enumerate([(1440, 900), (390, 844)]):
        page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
        page.set_default_timeout(10000)
        page.goto(BASE)
        page.locator("main").wait_for()
        page.keyboard.press("Tab")
        expect(page.locator(".skip-content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_be_focused()
        if width < 500:
            toggle = page.locator(".mobile-menu-toggle")
            toggle.focus()
            page.keyboard.press("Enter")
            expect(toggle).to_have_attribute("aria-expanded", "true")
            page.keyboard.press("Escape")
            expect(toggle).to_be_focused()
            expect(toggle).to_have_attribute("aria-expanded", "false")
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
    print("AXE unique findings:", len(issues))
    assert not issues, "Correct WCAG violations in tested views"
