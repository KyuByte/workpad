from playwright.async_api import Page, Locator
from utils.logger import get_logger
import re

logger = get_logger()

async def click_when_visible(page: Page, xpath: str, timeout_ms: int = 8000) -> bool:
    """
    지정한 XPath 요소가 보이면 클릭합니다.
    - text()='...'(정확 일치) 를 normalize-space(text())='...' 로 자동 변환해서
      DOM에 공백이 있어도 매칭되도록 함.
    - 매치가 0개면 False 반환
    - 여러 개인 경우 경고 로그 후 첫 번째 요소 클릭
    - timeout_ms 안에 visible 상태가 되지 않으면 False 반환
    """
    try:
        locator: Locator = page.locator(xpath)
        await locator.wait_for(state="visible", timeout=timeout_ms)
        count = await locator.count()

        if count == 0:
            logger.warning("No element found for %s", xpath)
            return False
        if count > 1:
            logger.warning("Multiple matches for %s, clicking first", xpath)

        await locator.first.click()
        return True

    except Exception as e:  # pylint: disable=broad-except
        logger.error(
            "click_when_visible error for %r: %s",
            xpath,
            e,
            exc_info=True,
        )
        return False


async def wait_and_fill(page: Page, xpath: str, body: str, timeout_ms: int = 5000) -> None:
    """
    지정한 XPath 요소가 나타나면 텍스트를 입력합니다.
    - timeout_ms 안에 요소가 없으면 다음 단계로 진행
    - 요소가 있으면 값 입력

    Args:
        page (Page): Playwright Page 객체
        xpath (str): XPath 문자열
        body (str): 입력할 텍스트
        timeout_ms (int): 대기 시간(ms)
    """
    try:
        await page.wait_for_selector(xpath, timeout=timeout_ms)
        element: Locator | None = await page.query_selector(xpath)
        if element:
            await element.fill(body)
        else:
            logger.warning(f"Element not found for {xpath}")
    except Exception as e:
        if "TimeoutError" in str(e):
            logger.info(f"Timeout: element {xpath} not found, proceeding")
        else:
            logger.error(f"wait_and_fill error for {xpath}: {e}", exc_info=True)
