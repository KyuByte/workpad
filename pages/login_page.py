from pathlib import Path
import pytest
from dotenv import load_dotenv
import os
from playwright.async_api import Page

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT_DIR / "config" / ".env"
load_dotenv(dotenv_path=ENV_PATH)

user_id = os.getenv("USER_ID")
user_password = os.getenv("USER_PW")

coustomer = "bogo"

start_url = "https://auth.stage.acrossb.net/session/login?redirect_uri=https%3A%2F%2Fmilky-way.service.stage.acrossb.net%2Fsession%2Fauthorize"
target_url = f"https://{coustomer}.stage.acrossb.net/workpad/"

@pytest.mark.asyncio
async def login(page: Page):
    await page.goto(start_url)
    await page.locator("//input[contains(@name, 'id')]").fill(user_id)
    await page.locator("//input[contains(@name, 'password')]").fill(user_password)
    await page.locator("//button[contains(@class, 'w-full') and text()='로그인']").click()
    await page.wait_for_timeout(1000)  # time.sleep 대신 사용 (비동기 대기)
    await page.goto(target_url)