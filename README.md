# Streamlit Wake Agent

A small scheduled browser agent for `https://rq-cbm.streamlit.app/`.
It checks the app every six hours. If the Streamlit Community Cloud
`Zzzz` page appears, it clicks **Yes, get this app back up!** and waits
for the Streamlit app interface to load. If the app is already awake,
it exits without clicking anything.

## Install

1. Create a new GitHub repository (public is simplest for a free scheduled workflow).
2. Upload the contents of this folder to the repository root, preserving
   `.github/workflows/wake-streamlit.yml`.
3. In GitHub, open **Actions** and enable workflows if prompted.
4. Open **Wake Streamlit app** and choose **Run workflow** to test it.

The workflow then runs every six hours automatically. GitHub scheduled
workflows use UTC and can start a little later than the exact cron time.

## Change the app URL

Edit the `APP_URL` value in `.github/workflows/wake-streamlit.yml`, or
set it as a repository variable and update the workflow to read that
variable.

## Local test

```bash
python -m pip install playwright
python -m playwright install chromium
python wake_app.py
```

## Notes

- This uses a real headless Chromium browser because an ordinary HTTP
  ping does not reliably press Streamlit's wake-up control.
- It only acts when it detects the sleep screen; it does not interact
  with the app's tasks or user data.
- Streamlit Community Cloud does not offer a guaranteed always-on
  setting. This is a best-effort workaround, not an uptime guarantee.
- The workflow is intentionally gentle (one check every six hours).
  Streamlit may change its sleep page, in which case the selectors may
  need updating.
