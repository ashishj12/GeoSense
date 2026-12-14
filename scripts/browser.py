from pathlib import Path

from playwright.sync_api import expect, sync_playwright

folder = Path(".local/screens")
folder.mkdir(exist_ok=True, parents=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith("http://127.0.0.1:8000/")
            else route.abort()
        ),
    )

    def capture(name):
        page.wait_for_timeout(450)
        page.screenshot(path=folder / (name + ".png"), full_page=True)
        if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
            raise ValueError("Page overflow")

    page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
    for width, height in [(1440, 900), (1024, 768), (390, 844)]:
        page.set_viewport_size({"width": width, "height": height})
        capture(str(width))
    page.set_viewport_size({"width": 1024, "height": 768})
    page.get_by_text("Help", exact=True).click()
    page.keyboard.press("Escape")
    page.get_by_label("Location or site ID").fill("not_a_site")
    page.get_by_text("Preview area").click()
    page.get_by_role("alert").wait_for()
    capture("error")
    page.get_by_text("Load water example").click()
    page.get_by_text("Preview area").click()
    page.get_by_text("Fit area").wait_for()
    page.context.set_offline(True)
    page.get_by_text("Fit area").click()
    capture("offline")
    page.context.set_offline(False)
    page.get_by_text("Run analysis").click()
    capture("running")
    page.locator("article").wait_for(timeout=185000)
    page.set_viewport_size({"width": 390, "height": 844})
    capture("mobile-answer")
    page.set_viewport_size({"width": 1024, "height": 768})
    if not page.locator("figure img").count():
        print(
            "Live request returned no chips. Verifying saved observation controls.", flush=True
        )
        page.get_by_text("Saved development runs").click()
        page.locator(".report").last.click()
        page.get_by_text("Saved development runs").click()
    page.locator("article details").last.locator("summary").click()
    capture("answer")
    display = page.get_by_role("combobox", name="Display")
    expect(display).to_be_visible()
    page.locator("figure img").first.evaluate("img=>img.decode()")
    signal = page.locator("figure img").first.get_attribute("src")
    display.select_option("analysis")
    page.locator("figure img").first.evaluate("img=>img.decode()")
    if signal == page.locator("figure img").first.get_attribute("src"):
        raise ValueError("Signal and mask control did not change the layer")
    capture("mask")
    print(page.locator("article").inner_text()[:400], flush=True)
    for link in page.locator("article a").all():
        if page.request.get("http://127.0.0.1:8000" + link.get_attribute("href")).status != 200:
            raise ValueError("Broken artifact")
    page.get_by_label("Location or site ID").fill("13.37, 8.11")
    page.get_by_role("textbox", name="Question").fill(
        "Was this 2 m wide dam removed since 2020?"
    )
    page.get_by_text("Run analysis").click()
    page.get_by_text("Barrier · Uncertain").wait_for()
    capture("uncertain")
    page.get_by_text("Saved development runs").click()
    page.locator(".report").last.click()
    page.locator(".saved").wait_for()
    page.locator("figure img").first.wait_for()
    capture("saved")
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(".report").first.click()
    expect(page.get_by_role("heading", name="Analysis result")).to_be_in_viewport()
    page.screenshot(path=folder / "mobile-focus.png")
    page.get_by_text("Comparison periods", exact=True).click()
    page.get_by_label("Before", exact=True).fill("2018")
    page.locator("article").wait_for(state="detached")
    page.locator(".saved").wait_for(state="detached")
    if errors:
        raise ValueError(errors)
    print("Browser checks finished")
    browser.close()
