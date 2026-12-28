import os
import re
import sys
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

APP_URL = os.getenv("APP_URL", "https://rq-cbm.streamlit.app/")
WAKE_TEXT = re.compile(r"yes,\s*get this app back up|wake\s*up", re.I)
SLEEP_TEXT = re.compile(r"this app has gone to sleep|zzzz", re.I)

def main():
    print(f"Checking Streamlit app: {APP_URL}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(APP_URL, wait_until="domcontentloaded", timeout=120_000)
            page.wait_for_timeout(2500)

            body = page.locator("body").inner_text(timeout=15_000)
            if not SLEEP_TEXT.search(body):
                print("Sleep screen not detected; app appears awake or is showing another page.")
                print(body[:1200])
                return 0

            print("Sleep screen detected. Clicking the Streamlit wake-up button...")
            wake_button = page.get_by_role("button", name=WAKE_TEXT)
            try:
                wake_button.first.click(timeout=20_000)
            except PlaywrightTimeoutError:
                # Some Streamlit versions expose the control with a different role.
                page.get_by_text(WAKE_TEXT).first.click(timeout=10_000)

            deadline = time.time() + 240
            while time.time() < deadline:
                page.wait_for_timeout(5000)
                try:
                    body = page.locator("body").inner_text(timeout=5000)
                except PlaywrightTimeoutError:
                    continue

                if SLEEP_TEXT.search(body):
                    continue

                # Wait for the actual Streamlit app shell, not just the wake-up message.
                try:
                    page.locator('[data-testid="stApp"]').wait_for(
                        state="visible", timeout=5000
                    )
                    print("SUCCESS: Streamlit app has started.")
                    return 0
                except PlaywrightTimeoutError:
                    if re.search(r"in the oven|starting|waking", body, re.I):
                        print("Streamlit is starting; waiting...")
                    else:
                        print("Waiting for the app interface...")
            print("ERROR: Wake-up was requested, but the app did not become ready within 4 minutes.")
            print(page.locator("body").inner_text()[:1500])
            return 1
        finally:
            browser.close()

if __name__ == "__main__":
    sys.exit(main())
