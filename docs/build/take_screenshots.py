"""Takes the 10 documentation screenshots (1440x900) from a TEMPORARY server with demo data.
Usage: python docs/build/take_screenshots.py http://127.0.0.1:8001
Needs: pip install playwright, and Google Chrome installed (channel="chrome").
The server must be started with a temporary DATA_DIR and filled with docs/build/seed_screenshots.py."""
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
        page.mouse.move(2, 2)
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / name))
        print("saved", name)

    # 6. main page
    shot("06_main_page.png")

    # 1. create graph form (the title holds an example text, nothing is submitted)
    page.locator("input[placeholder^='e.g.']").fill("Databases")
    shot("01_create_graph.png")

    # 2. import form with the example inserted
    page.locator("input[placeholder^='e.g.']").fill("")
    page.get_by_role("button", name="Example").click()
    shot("02_import.png")

    # 3. answer form: open the quiz, choose confidence 4 (not submitted)
    page.locator(".graph-card").get_by_role("button", name="Quiz", exact=True).click()
    page.wait_for_selector(".qtext-big")
    page.wait_for_timeout(1200)
    page.locator(".confidence .scale button").nth(3).click()
    shot("03_answer_form.png")

    # 8. the same question after the answer (picks the first option, or types text, or marks "Missed")
    if page.locator("#tab-quiz .options input").count():
        page.locator("#tab-quiz .options input").first.click()
        page.locator(".confidence .scale button").nth(3).click()
        page.get_by_role("button", name="Answer", exact=True).click()
    elif page.locator("#tab-quiz input[type=text]").count():
        page.locator("#tab-quiz input[type=text]").first.fill("something")
        page.get_by_role("button", name="Answer", exact=True).click()
    else:
        page.get_by_role("button", name="Show answer").click()
        page.wait_for_timeout(400)
        page.get_by_role("button", name="Missed").click()
    page.wait_for_selector(".result")
    shot("08_quiz_result.png")

    # 5. gap report
    page.locator("[data-tab=report]").click()
    page.wait_for_selector(".report-grid")
    shot("05_gap_report.png")

    # 4. concept map with the panel of one node (a report link opens the map with the node selected)
    page.locator(".report-list a", has_text="Hash tables").first.click()
    page.wait_for_selector(".map-layout .qlist")
    page.wait_for_timeout(1500)
    shot("04_concept_map.png")

    # 7. Explain tab for the same concept (button in the node panel)
    page.locator("#tab-map").get_by_role("button", name="Explain", exact=True).click()
    page.wait_for_selector(".next-step")
    shot("07_explain.png")

    # 9. Explain tab for the whole note
    page.get_by_role("button", name="This note").click()
    page.wait_for_selector(".study-order")
    shot("09_explain_note.png")

    # 10. API documentation page (/docs)
    page.goto(BASE + "/docs")
    page.wait_for_selector(".swagger-ui .opblock", timeout=20000)
    shot("10_api_docs.png")
    browser.close()
