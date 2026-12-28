
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

APP_URL = "https://rq-cbm.streamlit.app/"
MAX_WAIT_SECONDS = 480
CHECK_INTERVAL = 10

SLEEP_TEXT = "Yes, get this app back up!"


def inspect_page(page):
    """Return the current page text and title."""
    try:
        return page.locator("body").inner_text(timeout=10000)
    except Exception:
        return ""


def app_is_running(page):
    """Check whether the Streamlit application has loaded."""
    text = inspect_page(page).lower()

    if not text:
        return False

    # Sleeping page is not a running application.
    if SLEEP_TEXT.lower() in text:
        return False

    # Streamlit's application shell.
    app_shell = page.locator(
        '[data-testid="stAppViewContainer"]'
    )

    try:
        if app_shell.count() > 0:
            return True
    except Exception:
        pass

    # Fallback: Streamlit main content.
    try:
        main = page.locator('[data-testid="stMain"]')
        if main.count() > 0 and main.is_visible():
            return True
    except Exception:
        pass

    return False


def save_diagnostics(page):
    """Save screenshot and page text if something goes wrong."""
    try:
        page.screenshot(
            path="wake_failure.png",
            full_page=True
        )
        print("Saved screenshot: wake_failure.png")
    except Exception as e:
        print(f"Screenshot failed: {e}")

    try:
        Path("wake_failure.txt").write_text(
            inspect_page(page),
            encoding="utf-8"
        )
        print("Saved page text: wake_failure.txt")
    except Exception as e:
        print(f"Text capture failed: {e}")


def main():
    print(f"Checking Streamlit app: {APP_URL}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page()
        page.set_default_timeout(15000)

        try:
            response = page.goto(
                APP_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if response:
                print(f"HTTP status: {response.status}")

            page.wait_for_timeout(5000)

            # Case 1: The app is already running.
            if app_is_running(page):
                print("SUCCESS: App is already running.")
                return

            # Case 2: App is sleeping.
            text = inspect_page(page)

            if SLEEP_TEXT.lower() in text.lower():
                print("Sleeping page detected.")

                button = page.get_by_role(
                    "button",
                    name=SLEEP_TEXT
                )

                if button.count() == 0:
                    print("ERROR: Wake-up button not found.")
                    save_diagnostics(page)
                    raise RuntimeError("Wake-up button not found.")

                print("Clicking wake-up button...")
                button.first.click()

            else:
                print("App is not clearly running or sleeping.")
                print("Waiting for application...")

            # Case 3: Wait for the app to become available.
            start = time.time()

            while time.time() - start < MAX_WAIT_SECONDS:
                elapsed = int(time.time() - start)

                if app_is_running(page):
                    print(
                        f"SUCCESS: App is running after "
                        f"{elapsed} seconds."
                    )
                    return

                text = inspect_page(page)

                # Sometimes the sleeping page reappears.
                if SLEEP_TEXT.lower() in text.lower():
                    print("Sleeping page still visible.")

                print(
                    f"Waiting... {elapsed}/{MAX_WAIT_SECONDS} seconds"
                )

                page.wait_for_timeout(CHECK_INTERVAL * 1000)

            print("ERROR: App did not become available.")
            save_diagnostics(page)

            raise TimeoutError(
                "Streamlit app did not wake within the time limit."
            )

        except Exception as e:
            print(f"FAILED: {type(e).__name__}: {e}")
            save_diagnostics(page)
            raise

        finally:
            browser.close()


if __name__ == "__main__":
    main()
