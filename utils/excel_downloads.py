# utils/downloads.py
from __future__ import annotations

from pathlib import Path
from typing import Final

from playwright.async_api import Page, Download

DEFAULT_DOWNLOAD_DIR: Final[Path] = Path("./download")


async def download_excel_file(
    page: Page,
    download_button_selector: str,
    download_dir: Path | None = None,
) -> Path:
    """Playwright로 엑셀 파일을 다운로드 받아 지정 폴더에 저장한다.

    Args:
        page: Playwright Page 인스턴스.
        download_button_selector: 엑셀 다운로드 버튼의 셀렉터.
        download_dir: 저장할 디렉터리. None이면 DEFAULT_DOWNLOAD_DIR 사용.

    Returns:
        저장된 엑셀 파일의 Path.
    """
    target_dir = download_dir or DEFAULT_DOWNLOAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    async with page.expect_download() as download_info:
        await page.click(download_button_selector)

    download: Download = await download_info.value
    filename: str = download.suggested_filename
    file_path: Path = target_dir / filename

    await download.save_as(file_path)
    return file_path
