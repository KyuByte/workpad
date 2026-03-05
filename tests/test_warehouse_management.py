import asyncio
from colorama import Fore, Style, init
import colorama
import pyautogui
import pytest
from playwright.async_api import Page, expect
from pages.login_page import login
from utils.playwright_helpers import wait_and_fill, click_when_visible
from datetime import datetime, timedelta, timezone

init(autoreset=True)

today = datetime.now()
formatted_date = today.strftime("%y%m%d-%H%M%S")  # 월일 형식으로 변환 (예: 1212)
formatted_date2 = today.strftime("%y%m%d")

async def method_test(page : Page):
    cancel_wait = page.locator("//h4[text()='입고 요청 등록에 성공했습니다.']")
    return cancel_wait

@pytest.mark.asyncio
async def test_case1(page: Page): #창고 입고 관리 진입
   await login(page)
   await page.goto("https://acrossb.backoffice.stage.acrossb.io/ims/inbound")

@pytest.mark.asyncio #해상 api 연결
async def test_case2(page: Page, upload_file_path: str = "/Users/choi/창고 입고 관리/파일/수출신고필증_정정_CI-T28-251013-TTS-1.pdf", upload_file_path2: str = "/Users/choi/창고 입고 관리/상품/axb-inbound-product-template_v1 (12).xlsx"):
    registration_loading = page.locator("//div[text()='25개의 상품 정보를 성공적으로 검증했습니다.']")
    await click_when_visible(page, "//span[text()='입고 요청']")
    await page.locator("//label[text()='고객사']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("bogo")
    await click_when_visible(page, "//span[text()='bogo']")
    await page.locator("//div[text()='Reference #']/ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill(f"valen-{formatted_date}")
    await page.locator("//label[text()='출발 국가']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("kr")
    await click_when_visible(page, "//span[text()='South Korea [KR]']")
    await page.locator("//span[text()='도착 국가 *']//ancestor::label[contains(@class, 'text-gray-700 font-medium text-body-sm')]/following-sibling::div//input").fill("us")
    await click_when_visible(page, "//span[text()='United States [US]']")
    await page.locator("//label[text()='입고 창고']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("warehouse_US")
    await click_when_visible(page, "//span[text()='warehouse_US']")
    await page.locator("//div[text()='Master B/L']/ancestor::div[contains(@class, 'input-container css-1i7s70j etnkh1t4')]//input").fill("SMLMSEL5L3910100")
    await click_when_visible(page, "//span[text()='운송 정보 조회']")
    await page.wait_for_load_state("networkidle", timeout=300000)
    await page.locator("//span[text()='파일']/ancestor::div[contains(@class, 'flex justify-between items-center gap-space-300 mb-space-400')]//span[text()='추가']").click()

    async with page.expect_file_chooser() as fc_info:
        await page.click("//p[text()='BL, Commercial Invoice, Packing List 등 관련 파일 업로드 가능합니다.']/parent::div[contains(@class, 'space-y-space-400')]//i")  # 파일 선택창을 여는 버튼 클릭
    file_chooser = await fc_info.value

    await file_chooser.set_files(upload_file_path)

    await click_when_visible(page, "//span[text()='메모']/ancestor::div[contains(@class, 'flex justify-between items-center gap-space-300 mb-space-400')]//span[text()='추가']")
    await wait_and_fill(page, "//textarea[@placeholder='내용을 입력해 주세요']", f"AutoTest-{formatted_date2}")

    async with page.expect_file_chooser() as fc_info:
        await page.click("//div[text()='.xlsx, .csv 파일만 등록할 수 있습니다.']")  # 파일 선택창을 여는 버튼 클릭
    file_chooser = await fc_info.value

    await file_chooser.set_files(upload_file_path2)
    await expect(registration_loading).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[text()='등록']")

    await page.wait_for_load_state("networkidle")

@pytest.mark.asyncio
async def test_case3(page: Page, upload_file_path: str = "/Users/choi/창고 입고 관리/파일/Commercial_Invoice_CI-T28-251013-TTS-1_v2.xlsx", upload_file_path2: str = "/Users/choi/창고 입고 관리/상품/axb-inbound-product-template_v1 (12).xlsx"):  #해상 실시간 트래킹 및 업데이트 확인
    correction_product = page.locator("//div[text()='엑셀 업로드']")
    registration_loading = page.locator("//div[text()='25개의 상품 정보를 성공적으로 검증했습니다.']")
    check_file = page.locator("//div[text()='Commercial_Invoice_CI-T28-251013-TTS-1_v2.xlsx']")
    check_memo = page.locator(f"//textarea[text()='AutoTest2-{formatted_date2}']")
    tracking_check = page.locator("//button[text()='실시간 트래킹 정보']")
    update_check = page.locator("//div[text()='실시간 트래킹 업데이트에 성공했습니다.']")
    ETD = page.locator("//span[text()='출발 예정일 (ETD)']//ancestor::tr//div[text()='2025/12/03 06:10 (UTC+9)']")
    ATD = page.locator("//span[text()='실제 출발일 (ATD)']//ancestor::tr//div[text()='2025/12/03 06:10 (UTC+9)']")
    ETA = page.locator("//span[text()='도착 예정일 (ETA)']//ancestor::tr//div[text()='2025/12/14 14:12 (UTC-8)']")
    reference = page.locator(f"//span[text()='valen-{formatted_date}']")

    await click_when_visible(page, f"//span[text()='valen-{formatted_date}']", timeout_ms=300000)
    await click_when_visible(page, "//span[text()='상품 정보']//ancestor::div[contains(@class, 'flex w-full justify-between items-center')]//span[text()='수정']")
    await expect(correction_product).to_be_visible(timeout=300000)
    await correction_product.click()

    async with page.expect_file_chooser() as fc_info:
        await page.click("//div[text()='.xlsx, .csv 파일만 등록할 수 있습니다.']")  # 파일 선택창을 여는 버튼 클릭
    file_chooser = await fc_info.value

    await file_chooser.set_files(upload_file_path2)
    await expect(registration_loading).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[text()='저장']")
    print(Fore.BLUE + "상품 수정 성공")

    await click_when_visible(page,"//span[text()='파일 정보']//ancestor::div[contains(@class, 'flex w-full justify-between items-center mb-1')]//span[text()='수정']")
    async with page.expect_file_chooser() as fc_info:
        await page.click("//span[text()='파일 선택']")  # 파일 선택창을 여는 버튼 클릭
    file_chooser = await fc_info.value

    await file_chooser.set_files(upload_file_path)
    await expect(check_file).to_be_visible(timeout=300000)
    print(Fore.BLUE + "파일 수정 성공")
    await click_when_visible(page, "//span[text()='저장']")

    await page.locator("//span[text()='메모']//ancestor::div[contains(@class, 'bg-base-white rounded-0.75 shadow-xs border-0.0625 border-gray-200 border-solid p-1.25')]//i[contains(@class, 'icon-edit-05 icon-1 css-1xdhyk6')]").click()
    await page.locator("//textarea[contains(@class, 'font-regular text-body-md')]").fill(f"AutoTest2-{formatted_date2}")
    await expect(check_memo).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[text()='저장']")
    print(Fore.BLUE + "메모 수정 성공")

    if await tracking_check.is_visible():
        print(Fore.BLUE + "실시간 트래킹 제공 확인")
    else:
        print(Fore.RED + "실시간 트래킹 제공 안됨")

    await click_when_visible(page, "//span[text()='업데이트']")
    await expect(update_check).to_be_visible(timeout=300000)
    print("트래킹 업데이트 확인")

    await expect(ETD).to_be_visible(timeout=300000)
    print(Fore.BLUE + "ETD : 2025/12/03 06:10 (UTC+9)")

    await expect(ATD).to_be_visible(timeout=300000)
    print(Fore.BLUE + "ATD : 2025/12/03 06:10 (UTC+9)")

    await expect(ETA).to_be_visible(timeout=300000)
    # print(Fore.BLUE + "ETA : 2025/12/14 15:00 (UTC-8)")
    print(Fore.BLUE + "ETA : 2025/12/14 14:12 (UTC-8)")

    print("테이블에서 ETD/ATD/ETA/ATA 확인...")
    await click_when_visible(page, "//i[contains(@class, 'icon-x-close icon-1.25 css-1xdhyk6')]")

    table_ATD = page.locator(f"//span[text()='valen-{formatted_date}']//ancestor::tr//div[text()='2025/12/03 06:10 (UTC+9)']")
    table_ATA = page.locator(f"//span[text()='valen-{formatted_date}']//ancestor::tr//div[text()='2025/12/14 15:00 (UTC-8)']")

    if await table_ATD.is_visible() and table_ATA.is_visible():
        print(Fore.BLUE + "ATD : 2025/12/03 06:10 (UTC+9)", Fore.BLUE + "\nETA : 2025/12/14 15:00 (UTC-8)")
    else:
        print(Fore.RED + "테이블에서 시간 확인할 수 없음")

@pytest.mark.asyncio #해상 직접입력 후 api 연결
async def test_case4(page: Page):
    formatted_date = datetime.now().strftime("%y%m%d-%H%M%S")
    await click_when_visible(page, "//span[text()='입고 요청']")
    await click_when_visible(page, "//div[text()='직접 입력']")
    await page.locator("//label[text()='고객사']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("bogo")
    await click_when_visible(page, "//span[text()='bogo']")
    await page.locator("//div[text()='Reference #']/ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill(f"valen-{formatted_date}")
    await page.locator("//label[text()='출발 국가']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("kr")
    await click_when_visible(page, "//span[text()='South Korea [KR]']")
    await page.locator("//span[text()='도착 국가 *']//ancestor::label[contains(@class, 'text-gray-700 font-medium text-body-sm')]/following-sibling::div//input").fill("us")
    await click_when_visible(page, "//span[text()='United States [US]']")
    await page.locator("//label[text()='입고 창고']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("warehouse_US")
    await click_when_visible(page, "//span[text()='warehouse_US']")

    await page.locator("//div[text()='Master B/L']//ancestor::div[contains(@class, 'input-container css-1i7s70j etnkh1t4')]//input").fill("SMLMSEL5L3910100")
    await page.locator("//div[text()='선사명 (Shipping Line)']//ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill("SM Line (SML)")
    await page.locator("//div[text()='선박명 (Vessel Name)']//ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill("SM Line (SML)")
    await page.locator("//div[text()='출발항 (POL)']//ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill("BUSAN")
    await page.locator("//div[text()='도착항 (POD)']//ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill("LONG BEACH")
    await page.locator("//div[text()='출발 예정일 (ETD)']//ancestor::div[contains(@class, 'input-container css-1i7s70j etnkh1t4')]//input").fill("20251207")
    await page.locator("//div[text()='도착 예정일 (ETA)']//ancestor::div[contains(@class, 'input-container css-1i7s70j etnkh1t4')]//input").fill("20251225")
    await page.locator("//div[text()='도착 예정일 (ETA)']//ancestor::div[contains(@class, 'flex flex-row gap-1')]//input[@placeholder='타임존 선택']").fill("los")
    await click_when_visible(page, "//span[text()='America/Los_Angeles (GMT-08:00)']")
    await click_when_visible(page, "//span[text()='등록']")

    await click_when_visible(page, f"//span[text()='valen-{formatted_date}']")

@pytest.mark.asyncio  # 해상 직접입력 후 api 연결
async def test_case5(page: Page):
    cancel_wait = await method_test(page)
    tracking_check = page.locator("//button[text()='실시간 트래킹 정보']")
    update_check = page.locator("//button[contains(@class, 'rounded-0.5 css-kiiurp e111d0wo5')]")
    if not await tracking_check.is_visible():
        print(Fore.BLUE + "\n실시간 트래킹탭 미제공 확인")
    else:
        print(Fore.RED + "실시간 트래킹탭 제공됨")

    if await update_check.is_disabled():
        print(Fore.BLUE + "트래킹 업데이트 불가 확인")
    else:
        print(Fore.RED + "트래킹 업데이트 가능함")

    await expect(cancel_wait).to_be_visible(timeout=300000)
    await expect(cancel_wait).to_be_hidden(timeout=300000)
    await click_when_visible(page, "//i[contains(@class, 'icon-x-close icon-1.25 css-1xdhyk6')]")
    # await page.locator("//i[contains(@class, 'icon-x-close icon-1.25 css-1xdhyk6')]").nth(1).click()


@pytest.mark.asyncio  # 항공 api 연결
async def test_case6(page: Page):
    formatted_date = datetime.now().strftime("%y%m%d-%H%M%S")
    air_test = page.locator(f"//span[text()='valen-{formatted_date}']")
    await click_when_visible(page, "//span[text()='입고 요청']")
    await page.locator("//label[text()='고객사']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("bogo")
    await click_when_visible(page, "//span[text()='bogo']")
    await page.locator("//div[text()='Reference #']/ancestor::div[contains(@class, 'input-container css-1ls7442 etnkh1t4')]//input").fill(f"valen-{formatted_date}")
    await page.locator("//label[text()='출발 국가']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("kr")
    await click_when_visible(page, "//span[text()='South Korea [KR]']")
    await page.locator("//span[text()='도착 국가 *']//ancestor::label[contains(@class, 'text-gray-700 font-medium text-body-sm')]/following-sibling::div//input").fill("us")
    await click_when_visible(page, "//span[text()='United States [US]']")
    await page.locator("//label[text()='입고 창고']/parent::div[contains(@class, 'flex flex-col gap-0.375')]//input").fill("warehouse_US")
    await click_when_visible(page, "//span[text()='warehouse_US']")
    await click_when_visible(page, "//span[text()='해상']")
    await click_when_visible(page, "//span[text()='항공']")
    await page.locator("//div[text()='항공운송장 (AWB)']/ancestor::div[contains(@class, 'input-container css-1i7s70j etnkh1t4')]//input").fill("994-31407445")
    await click_when_visible(page, "//span[text()='운송 정보 조회']")
    await page.wait_for_load_state("networkidle", timeout=300000)
    await click_when_visible(page, "//span[text()='등록']")
    await expect(air_test).to_be_visible(timeout=300000)
    await click_when_visible(page, f"//span[text()='valen-{formatted_date}']")

@pytest.mark.asyncio  # 항공 api 연결 트래킹 및 시간 확인
async def test_case7(page: Page):
    cancel_wait = await method_test(page)
    update_check = page.locator("//div[text()='실시간 트래킹 업데이트에 성공했습니다.']")
    # 서울(UTC+9) 기준 현재 시간
    now_kst = datetime.now(timezone(timedelta(hours=9)))

    # UTC-8로 변환
    utc_minus_8 = now_kst.astimezone(timezone(timedelta(hours=-8)))

    # 원하는 형식으로 포맷
    target_text = utc_minus_8.strftime("%Y/%m/%d %H:%M (UTC-8)")
    await click_when_visible(page, "//span[text()='업데이트']")
    await expect(update_check).to_be_visible(timeout=300000)
    print("트래킹 업데이트 확인")

    TEST_XPATH = page.locator(f"//span[text()='통관 완료일']//ancestor::tr//div[text()='{target_text}']")
    if await TEST_XPATH.is_visible():
        print(await TEST_XPATH.text_content())
    else:
        print(Fore.RED + "통관 완료일 시간 오류")
        print(target_text)

    await expect(cancel_wait).to_be_visible(timeout=300000)
    await expect(cancel_wait).to_be_hidden(timeout=300000)
    await click_when_visible(page, "//i[contains(@class, 'icon-x-close icon-1.25 css-1xdhyk6')]")



    input()