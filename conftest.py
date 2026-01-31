import pytest
from playwright.sync_api import sync_playwright
from data.data_zarplata import profile_google


@pytest.fixture(scope="session")
def browser_context():
    with sync_playwright() as p:
        profile_path = profile_google
        context = p.chromium.launch_persistent_context(
            user_data_dir=profile_path,
            headless=False,
            channel="chrome",
            no_viewport=True,
            args=[
                "--start-maximized",
                "--disable-blink-features=AutomationControlled",
                "--exclude-switches=enable-automation",
                "--use-fake-ui-for-media-stream",
            ]
        )

        yield context
        context.close()


@pytest.fixture()
def page(browser_context):
    if len(browser_context.pages) > 0:
        page = browser_context.pages[0]
    else:
        page = browser_context.new_page()

    yield page