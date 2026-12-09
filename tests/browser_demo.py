"""End-to-end browser check and real screenshots of the local demonstration."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path("demo-screenshots")
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
    page.get_by_role("button", name="Charger un exemple").click()
    expect(page.locator("#objective")).to_have_value("3,2")
    page.screenshot(path=str(out / "01-input.png"), full_page=True)
    page.get_by_role("button", name="Résoudre").click()
    expect(page.locator("#objective-value")).to_have_text("10.00")
    expect(page.get_by_role("heading", name="Solution optimale")).to_be_visible()
    page.screenshot(path=str(out / "02-solution.png"), full_page=True)
    page.get_by_role("link", name="Nouveau problème").click()
    expect(page.get_by_role("heading", name="Résoudre un problème linéaire")).to_be_visible()
    browser.close()
