"""Record only the local application and its health endpoint in an isolated browser."""

from pathlib import Path

from playwright.sync_api import TimeoutError as BrowserTimeout
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    size = {"width": 1360, "height": 850}
    ctx = browser.new_context(
        viewport=size, record_video_dir=".local/video", record_video_size=size
    )
    page = ctx.new_page()
    video = page.video
    base = "http://127.0.0.1:8000"

    def pause(seconds=3):
        page.wait_for_timeout(1000 * seconds)

    def click(text):
        page.get_by_text(text, exact=True).click()

    page.goto(base + "/health")
    pause(2)
    page.goto(base, wait_until="networkidle")
    pause()
    click("Help")
    pause(5)
    click("Close")
    click("Load water example")
    pause()
    click("Preview area")
    page.get_by_text("Fit area").wait_for()
    pause()
    click("Run analysis")
    try:
        page.locator("article").wait_for(timeout=30000)
    except BrowserTimeout:
        click("Stop waiting")
        page.get_by_role("alert").wait_for()
    if not page.locator("figure img").count():
        pause(3)
        click("Saved development runs")
        page.locator(".report").last.click()
        click("Saved development runs")
    page.locator("figure img").first.wait_for()
    pause(5)
    page.locator("article").scroll_into_view_if_needed()
    page.locator("article h2").first.evaluate("(el)=>el.scrollIntoView({behavior:'smooth'})")
    pause(5)
    page.get_by_role("combobox", name="Display").select_option("analysis")
    pause(4)
    page.locator("article summary").last.click()
    page.locator("article details").last.evaluate(
        "(el)=>el.scrollIntoView({behavior:'smooth'})"
    )
    pause(6)
    page.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
    pause()
    page.get_by_label("Location or site ID").fill("unknown_site")
    click("Preview area")
    page.get_by_role("alert").wait_for()
    pause(3)
    page.get_by_label("Location or site ID").fill("13.37, 8.11")
    page.locator("textarea").fill("Was this 2 m wide dam removed since 2020?")
    pause()
    click("Run analysis")
    page.get_by_text("Barrier · Uncertain").wait_for()
    pause(5)
    click("Saved development runs")
    page.locator(".report").first.click()
    page.locator(".saved").wait_for()
    pause(6)
    page.locator("article details").first.locator("summary").first.click()
    page.locator("article h2").first.evaluate("(el)=>el.scrollIntoView({behavior:'smooth'})")
    pause(7)
    ctx.close()
    video.save_as(Path("submission/demo.webm"))
    browser.close()
