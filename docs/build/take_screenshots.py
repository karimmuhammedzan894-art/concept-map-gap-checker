"""Takes the 6 documentation screenshots (1440x900) from a TEMPORARY server with demo data.
Usage: python docs/build/take_screenshots.py http://127.0.0.1:8001
Needs: pip install playwright, and Google Chrome installed (channel="chrome")."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1]
OUT = Path(__file__).resolve().parent.parent / "screenshots"
OUT.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(BASE)
    page.wait_for_selector(".graph-card")

    def shot(name):
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / name))
        print("saved", name)

    # 6. main page
    shot("06_main_page.png")

    # 1. create graph form (focus the name field)
    page.get_by_role("heading", name="Новый пустой граф").scroll_into_view_if_needed()
    page.locator("input[placeholder^='Например']").fill("Основы баз данных")  # the placeholder example, not submitted
    shot("01_create_graph.png")

    # 2. import form with the example inserted
    page.get_by_role("button", name="Вставить пример").click()
    page.get_by_role("heading", name="Импорт из Markdown").scroll_into_view_if_needed()
    shot("02_import.png")

    # 3. answer form: open the graph in the check tab, choose confidence 4 (not submitted)
    page.locator(".graph-card").get_by_role("button", name="Проверка", exact=True).click()
    page.wait_for_selector(".qtext-big")
    page.wait_for_timeout(1200)
    page.locator(".confidence .scale button").nth(3).click()
    shot("03_answer_form.png")

    # 5. gap report
    page.locator("[data-tab=report]").click()
    page.wait_for_selector(".report-grid")
    shot("05_gap_report.png")

    # 4. concept map with the side panel (graph summary).
    # NOTE: the panel of a single node is not used here: at the time of writing it shows
    # "[object HTMLDivElement]" and "null" (bug in static/js/mapTab.js, see the report to the user).
    page.locator("[data-tab=graphs]").click()
    page.locator(".graph-card .btn.primary").click()
    page.wait_for_selector(".map-layout .stats")
    page.wait_for_timeout(1500)
    shot("04_concept_map.png")
    browser.close()
