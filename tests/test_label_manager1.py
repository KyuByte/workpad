import asyncio
import base64
import os
import pytest
import pytest_asyncio
from playwright.async_api import Page, expect, TimeoutError as PlaywrightTimeoutError
from pages.login_page import login
from utils.playwright_helpers import click_when_visible, wait_and_fill

WORKPAD_URL = os.getenv(
    "WORKPAD_LABEL_MANAGER_URL",
    "https://valen-sync.stage.acrossb.net/workpad/tracking-label-printer/",
)
DIRECT_INPUT_USER = os.getenv("LABEL_MANAGER_DIRECT_INPUT_USER", "valen-test23")
DIRECT_INPUT_BOX_1 = os.getenv("LABEL_MANAGER_DIRECT_INPUT_BOX_1", "1")
DIRECT_INPUT_BOX_2 = os.getenv("LABEL_MANAGER_DIRECT_INPUT_BOX_2", "1")


class PdfWatcher:
    def __init__(self) -> None:
        self.detected_pdf_data: str | None = None
        self._event = asyncio.Event()

    async def on_response(self, response) -> None:
        try:
            if "application/json" not in response.headers.get("content-type", ""):
                return
            data = await response.json()
            label = data.get("label", {})
            if label.get("fileExt") == "pdf" and label.get("encoding") == "base64":
                self.detected_pdf_data = label.get("data")
                self._event.set()
        except Exception:
            # non-JSON responses or parsing errors are ignored
            return

    async def wait_for_pdf(self, timeout_sec: int = 15) -> str:
        await asyncio.wait_for(self._event.wait(), timeout=timeout_sec)
        if not self.detected_pdf_data:
            raise AssertionError("PDF(base64) data is empty.")
        return self.detected_pdf_data


async def _safe_wait_hidden(locator, timeout_ms: int = 15000) -> None:
    # Loading may appear/disappear too quickly, so handle both cases safely.
    try:
        await locator.wait_for(state="visible", timeout=3000)
    except PlaywrightTimeoutError:
        pass
    await locator.wait_for(state="hidden", timeout=timeout_ms)

# async def session_login(page: Page) -> None:
#     await login(page)
#
# @pytest_asyncio.fixture(scope="module", autouse=True)
# async def ensure_login_once(page: Page):
#     await session_login(page)

async def _go_to_label_manager(page: Page) -> None:
    await login(page)
    await page.goto(WORKPAD_URL, wait_until="domcontentloaded")
    await page.wait_for_load_state("networkidle")
    assert "tracking-label-printer" in page.url, f"Unexpected redirect: {page.url}"
    await expect(page.locator("//span[text()='키보드 입력']")).to_be_visible(timeout=10000)


async def _search_shipment(page: Page, shipment_no: str) -> None:
    assert await click_when_visible(page, "//span[text()='키보드 입력']"), "Failed to click keyboard input."
    await wait_and_fill(page, "//input[@placeholder='출고번호 입력']", shipment_no)
    assert await click_when_visible(
        page,
        "//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-magnify theme--light')]",
    ), "Failed to click search button."


async def _wait_until_visible(locator, timeout_ms: int = 3000) -> bool:
    try:
        await locator.wait_for(state="visible", timeout=timeout_ms)
        return True
    except PlaywrightTimeoutError:
        return False


async def _issue_label_with_direct_input(page: Page, watcher: PdfWatcher) -> None:
    assert await click_when_visible(page, "//span[text()='직접 입력']"), "Failed to click direct input."
    assert await click_when_visible(page, f"//div[text()='{DIRECT_INPUT_USER}']"), "Failed to select user."
    assert await click_when_visible(page, f"//div[text()='{DIRECT_INPUT_BOX_1}']"), "Failed to select box 1."
    assert await click_when_visible(page, f"//div[text()='{DIRECT_INPUT_BOX_2}']"), "Failed to select box 2."
    assert await click_when_visible(page, "//div[text()='입력']"), "Failed to click submit input."

    pdf_b64 = await watcher.wait_for_pdf(timeout_sec=15)
    raw = base64.b64decode(pdf_b64, validate=True)
    assert raw.startswith(b"%PDF-"), "PDF header (%PDF-) is invalid."


async def _reset_if_needed(page: Page) -> None:
    # Try to return to init screen if available.
    try:
        await click_when_visible(page, "//span[text()=' 초기화면 이동 ']")
    except Exception:
        pass

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "shipment_no, expected_delivery_visible",
    [
        ("A0073250704000000007", True),  # keep delivery service after reset
        ("A0073250704000000006", False),  # remove delivery service after reset
    ],
    ids=["success_keep_delivery_service", "success_remove_delivery_service"],
)
# Mapping from tests/test_label_manager.py:
# - test_case2 -> success_keep_delivery_service
# - test_case3 -> success_remove_delivery_service
# - test_case1(login + target page open) is absorbed into _go_to_label_manager().
async def test_label_manager_success_cases(page: Page, shipment_no: str, expected_delivery_visible: bool):
    watcher = PdfWatcher()
    page.on("response", watcher.on_response)

    wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
    no_tracking_number = page.locator("//div[text()='박스 바코드를 스캔해주세요']")
    delivery_service = page.locator("//div[text()='UPS Ground']")

    try:
        await _go_to_label_manager(page)
        await _search_shipment(page, shipment_no)

        # If tracking already exists, cancel first and move to direct input flow.
        if not await _wait_until_visible(no_tracking_number, timeout_ms=3000):
            assert await click_when_visible(page, "//span[text()='송장번호 발급 취소']"), "Failed to cancel issue."
            assert await click_when_visible(page, "//span[text()=' 발급 취소 ']"), "Failed to confirm cancel."
            await no_tracking_number.wait_for(state="visible", timeout=10000)

        await _issue_label_with_direct_input(page, watcher)
        await _safe_wait_hidden(wait_loading)

        actual_visible = await delivery_service.is_visible()
        assert actual_visible == expected_delivery_visible, (
            f"Delivery service visibility mismatch. expected={expected_delivery_visible}, actual={actual_visible}"
        )

        await page.keyboard.press("Escape")
        await page.wait_for_load_state("networkidle")
        await _reset_if_needed(page)

    finally:
        page.remove_listener("response", watcher.on_response)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "shipment_no, expected_delivery_visible",
    [
        ("A0073250707000000008", True),  # failure case: keep delivery service
        ("A0073250707000000009", False),  # failure case: hide delivery service
    ],
    ids=["fail_case_keep_delivery_service", "fail_case_hide_delivery_service"],
)
# Mapping from tests/test_label_manager.py:
# - test_case4 -> fail_case_keep_delivery_service
# - test_case5 -> fail_case_hide_delivery_service
# - test_case1(login + target page open) is absorbed into _go_to_label_manager().
async def test_label_manager_fail_cases(page: Page, shipment_no: str, expected_delivery_visible: bool):
    wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
    error_check = page.locator("//div[text()='송장번호 발급 오류']")
    delivery_service = page.locator("//div[text()='UPS Ground']")

    try:
        await _go_to_label_manager(page)
        await _search_shipment(page, shipment_no)

        await expect(error_check).to_be_visible(timeout=10000)

        before_visible = await delivery_service.is_visible()
        assert before_visible == expected_delivery_visible, (
            f"(error screen) delivery service visibility mismatch. "
            f"expected={expected_delivery_visible}, actual={before_visible}"
        )

        assert await click_when_visible(page, "//span[text()='송장번호 발급 및 라벨 출력']"), "Failed to click re-issue."
        await _safe_wait_hidden(wait_loading)

        after_visible = await delivery_service.is_visible()
        assert after_visible == expected_delivery_visible, (
            f"(after retry) delivery service visibility mismatch. "
            f"expected={expected_delivery_visible}, actual={after_visible}"
        )
    finally:
        await _reset_if_needed(page)
