import pytest_asyncio
from playwright.async_api import async_playwright, Playwright, Browser, BrowserContext, Page
import os, sys
from datetime import datetime
import pytest
sys.path.append(os.path.dirname(os.path.dirname(__file__)))  # 프로젝트 루트 추가

ARTIFACT_DIR = os.getenv("TEST_ARTIFACT_DIR", "artifacts/screenshots")

@pytest_asyncio.fixture(scope="session")
async def playwright_instance():
    async with async_playwright() as p:
        yield p

@pytest_asyncio.fixture(scope="session")
async def browser(playwright_instance: Playwright):
    browser = await playwright_instance.chromium.launch(
        headless=True, channel= "chromium",args=["--disable-dev-shm-usage"]
    )
    try:
        yield browser
    finally:
        await browser.close()

@pytest_asyncio.fixture(scope="function")
async def context(browser: Browser):
    ctx = await browser.new_context(
        viewport={"width": 1600, "height": 900},
        record_video_dir="artifacts/videos",
        record_video_size={"width": 1280, "height": 720},
    )
    try:
        yield ctx
    finally:
        await ctx.close()


@pytest_asyncio.fixture(scope="function")
async def page(context: BrowserContext) -> Page:
    p = await context.new_page()
    try:
        yield p
    finally:
        if p.video:
            print(f"[ARTIFACT] video saved: {await p.video.path()}")
        await p.close()



@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


@pytest_asyncio.fixture(autouse=True)
async def screenshot_on_failure(request, page: Page):
    yield

    if "test_label_manager1.py" not in request.node.nodeid:
        return

    rep_setup = getattr(request.node, "rep_setup", None)
    rep_call = getattr(request.node, "rep_call", None)
    rep_teardown = getattr(request.node, "rep_teardown", None)

    failed_phases = []
    for phase_name, rep in (
        ("setup", rep_setup),
        ("call", rep_call),
        ("teardown", rep_teardown),
    ):
        if rep and rep.failed:
            failed_phases.append(phase_name)

    if not failed_phases:
        return

    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = request.node.nodeid.replace("/", "_").replace("::", "__")

    for phase in failed_phases:
        path = os.path.join(ARTIFACT_DIR, f"{safe_name}_{phase}_{ts}.png")
        await page.screenshot(path=path, full_page=True)
        print(f"[ARTIFACT] failure screenshot saved: {path}")

def _short_nodeid(nodeid: str) -> str:
    return nodeid.replace("tests/", "")

@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logstart(nodeid, location):
    # dim
    print(f"\033[2m[RUN ] {_short_nodeid(nodeid)}\033[0m")


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logreport(report):
    if report.when != "call":
        return
    nodeid = _short_nodeid(report.nodeid)
    if report.passed:
        print(f"\033[92m[PASS] {nodeid}\033[0m")
    elif report.failed:
        print(f"\033[91m[FAIL] {nodeid}\033[0m")
    else:
        print(f"\033[93m[SKIP] {nodeid}\033[0m")
