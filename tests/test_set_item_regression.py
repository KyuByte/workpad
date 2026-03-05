from __future__ import annotations
from datetime import datetime
from pathlib import Path
import asyncio
import pyautogui
from colorama import Fore, Style, init
import pytest
from playwright.async_api import Page, expect
from pages.login_page import login
from utils.playwright_helpers import wait_and_fill, click_when_visible
from scripts.draft_order_creator import run_auto_orders
from scripts.order_several_create import run_sqs_sender
from utils.excel_downloads import download_excel_file
from utils.excel_reader import read_excel_column_values, read_excel_column_by_index

init(autoreset=True)

today = datetime.now()
formatted_date = today.strftime("%m%d")  # 월일 형식으로 변환 (예: 1212)
formatted_date2 = today.strftime("%y%m%d")

@pytest.mark.asyncio
async def test_case1(): #세트상품 주문 생성
   run_auto_orders()

@pytest.mark.asyncio
async def test_case2(page: Page): #워크패드 로그인
   await login(page)
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

@pytest.mark.asyncio
async def test_case3(page: Page): #작업 시작하기
   await page.wait_for_load_state("networkidle")
   check_count = page.locator("//div[text()=' shopify-jp ']/parent::span/following-sibling::div[text()=' 5 ']")
   group_loading = page.locator("//div[text()='그룹 액션 실행 성공']")
   while True:
      if await check_count.count() == 1:
         break
      else:
         await page.reload()
         await asyncio.sleep(2)

   await click_when_visible(page, "//span[text()='작업 시작하기']")
   await wait_and_fill(page, "//div[contains(@class, 'v-text-field__slot')]/input", ".")
   await click_when_visible(page, "//span[text()=' 그룹 생성 ']")

   # 1) 그룹이 완전히 나눠질때 까지 대기할 수 있는 요소 나타날 때 까지 대기
   await group_loading.wait_for(state="visible", timeout=600000)

   # 2) 그룹이 완전히 나눠지고 나오는 요소 사라질 때 까지 대기
   await group_loading.wait_for(state="hidden", timeout=300000)

@pytest.mark.asyncio
async def test_case4(page: Page):  #set-item-test2 케이스 확인
   check1 = page.locator("//span[text()=' x2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' valen-re-test ']").nth(0)
   check2 = page.locator("//div[contains(@class, 'ellipsis text-body-2 font-primary--text') and text()=' valen-re-test2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//span[text()=' x2 ']")
   cost_check = page.locator("//div[text()=' 신고가 총계 ']/following-sibling::div[contains(@class, 'text-caption mt-3 font-primary--text')]")
   warehouse_check = page.locator("//input[@placeholder='출고 창고 선택']")
   loading_check = page.locator("//div[text()='출고 지시 성공']")

   print("set-item-test2 Case 확인")
   await click_when_visible(page, f"//div[text()='set-item-test2-{formatted_date}']")
   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 1 ']")

   # while True:
   #    if await warehouse_check.is_visible():
   #       print("if문으로 들어옴")
   #       await warehouse_check.click()
   #       await click_when_visible(page, "//div[text()='BeautyOfJoseon_US']")
   #       break
   #    else:
   #       print("else문으로 들어옴")
   #       scroll_area = page.locator("//div[contains(@class, 'pa-6 pb-0 background-light overflow-y-auto elevation-5')]")
   #
   #       for _ in range(10):
   #          await scroll_area.evaluate("el => el.scrollTop += el.clientHeight")
   #          await asyncio.sleep(0.5)

   await page.locator("//i[contains(@class, 'v-icon notranslate mdi mdi-menu-down theme--light')]").nth(1).click()

   print(Fore.GREEN + "사이드패널에서 구성품 수량 확인")

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 2개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 2개 확인")

   print(Fore.GREEN + "상세페이지에서 구성품 수량 및 신고가 총계 확인")
   await click_when_visible(page, "//div[contains(@class, 'text-body-1 pt-1 pr-2 text-decoration-underline')]")

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 2개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 2개 확인")

   cost_check_text = await cost_check.inner_text()

   print(cost_check_text)
   if cost_check_text == "₩ 4,884":
      print(Fore.BLUE + "신고가 ₩ 4,884 확인")
   else:
      print(Fore.RED + "신고가 틀림")

   print(Fore.BLUE + "출고지시서 확인")
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = (
      "//span[text()=' 다운로드 ']"
      # 실제 워크패드의 엑셀 다운로드 버튼 셀렉터로 바꿔줘
   )
   EXCEL_TARGET_COLUMN = "수량"  # 실제 엑셀 헤더명으로 바꿔줘
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test2-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고지시서 다운로드']")

   # 2) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 3) 특정 컬럼 값 읽기
   values = read_excel_column_values(
      file_path=excel_path,
      column_name=EXCEL_TARGET_COLUMN,
   )

   for value in values:
      print(value)

   print(Fore.BLUE + "Commercial Invoice 확인")
   download_ci = page.locator("//h4[text()='파일 생성 완료']")
   await click_when_visible(page, f"//div[text()='set-item-test2-{formatted_date}']")
   tttest_id = page.locator("//td[contains(@class, 'pa-2 text-left')]//div")
   tttest_id_text = await tttest_id.inner_text()

   await page.goto("https://bogo.stage.acrossb.net/order/search-orders")
   await wait_and_fill(page, "//input[@placeholder='검색']", tttest_id_text)
   await page.keyboard.press("Enter")

   await page.locator("//input[@type='checkbox']").nth(1).click()
   await click_when_visible(page, "//i[contains(@class, 'icon-dots-horizontal icon-1.25 css-1xdhyk6')]")
   await click_when_visible(page, "//span[text()='인보이스 다운로드']")

   await expect(download_ci).to_be_visible(timeout=300000)
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()='다운로드']"
   EXCEL_TARGET_COL_INDEX = 13  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 4884.00

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)

   def to_float_safe(x):
      try:
         # 금액에 콤마가 있으면 제거
         return float(str(x).replace(",", "").strip())
      except:
         return None

   if any(to_float_safe(v) == TARGET_VALUE for v in values):
      print(Fore.GREEN + "통과: 4884.00 존재함")
   else:
      print(Fore.RED + "실패: 4884.00 없음")

@pytest.mark.asyncio
async def test_case5(page: Page):  # set-item-test5 케이스 확인
   cancel_product = page.locator("//span[contains(@class, 'material-icons-outlined')]").nth(2)
   add_product = page.locator("//div[text()='단품 담기 ']")
   loading_check = page.locator("//div[text()='출고 지시 성공']")
   print(Fore.BLUE + "마스터 상품 동기화 케이스를 위한 단품 추가")
   await page.goto("https://bogo.stage.acrossb.net/product/bundle/items")
   await wait_and_fill(page, "//input[@placeholder='MSKU, 상품명, HSCODE']", "set-item-test5")
   await click_when_visible(page, "//a[text()='set-item-test5']")

   scroll_area = page.locator("//div[@class='flex justify-content-center gap-8']")


   MAX_SCROLL_ATTEMPTS = 30

   for attempt in range(MAX_SCROLL_ATTEMPTS):
      # 1) 먼저 현재 화면에 add_product 가 보이는지 확인
      if await add_product.is_visible():
         print(f"[FOUND] 단품 담기 발견! (attempt={attempt}) → 클릭")
         await add_product.click()
         break

      # 2) 아직 안 보이면 scroll_area 내부 스크롤
      print(f"[SCROLL] attempt={attempt} → scroll_area 아래로 스크롤 중…")
      await scroll_area.evaluate("el => el.scrollTop += el.clientHeight")
      await asyncio.sleep(0.4)

   else:
      print("[FAIL] 최대 스크롤을 했는데도 '단품 담기' 를 찾지 못함")

   await wait_and_fill(page, "//input[@placeholder='MSKU, 상품명, HSCODE']", "valen-re-test3")
   await page.locator("//i[text()='horizontal_rule']/parent::div[contains(@class, 'sv3-tri-state-checkbox-select-inner')]").nth(3).click()
   await click_when_visible(page, "//div[contains(@class, 'flex align-items-center gap-1') and text()='확인']")
   await click_when_visible(page, "//div[contains(@class, 'flex align-items-center gap-1') and text()='확인']")
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

   print(Fore.BLUE + "set-item-test5 Case 확인")
   await click_when_visible(page, f"//div[text()='set-item-test5-{formatted_date}']")
   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 1 ']")
   await page.locator("//input[@type='checkbox']").nth(2).click()
   await click_when_visible(page, "//i[contains(@class, 'v-icon notranslate mdi mdi-dots-horizontal theme--light')]")
   await click_when_visible(page, "//span[contains(@class, 'v-btn__content') and text()=' 상품 정보 최신화 ']")
   await click_when_visible(page, "//span[text()=' 반영 ']")

   check1 = page.locator("//span[text()=' x2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' valen-re-test ']").nth(0)
   check2 = page.locator("//div[contains(@class, 'ellipsis text-body-2 font-primary--text') and text()=' valen-re-test2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//span[text()=' x3 ']")
   check3 = page.locator("//div[contains(@class, 'ellipsis text-body-2 font-primary--text') and text()=' valen-re-test3 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//span[text()=' x1 ']")
   cost_check = page.locator("//div[text()=' 신고가 총계 ']/following-sibling::div[contains(@class, 'text-caption mt-3 font-primary--text')]")
   print(Fore.BLUE + "사이드패널에서 구성품 수량 확인")
   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 1 ']")
   await page.locator("//i[contains(@class, 'v-icon notranslate mdi mdi-menu-down theme--light')]").nth(1).click()

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 2개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 3개 확인")
   await check3.wait_for(state="visible")
   print("valen-re-test3 수량 1개 확인")

   print(Fore.GREEN + "상세페이지에서 구성품 수량 및 신고가 총계 확인")
   await click_when_visible(page, "//div[contains(@class, 'text-body-1 pt-1 pr-2 text-decoration-underline')]")

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 2개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 3개 확인")
   await check3.wait_for(state="visible")
   print("valen-re-test3 수량 1개 확인")

   cost_check_text = await cost_check.inner_text()

   print(cost_check_text)
   if cost_check_text == "₩ 5,003":
      print(Fore.BLUE + "신고가 ₩ 5,003 확인")
   else:
      print(Fore.RED + "신고가 틀림")

   print(Fore.BLUE + "출고지시서 확인")
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = (
      "//span[text()=' 다운로드 ']"
      # 실제 워크패드의 엑셀 다운로드 버튼 셀렉터로 바꿔줘
   )
   EXCEL_TARGET_COLUMN = "수량"  # 실제 엑셀 헤더명으로 바꿔줘
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test5-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고지시서 다운로드']")

   # 2) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 3) 특정 컬럼 값 읽기
   values = read_excel_column_values(
      file_path=excel_path,
      column_name=EXCEL_TARGET_COLUMN,
   )

   for value in values:
      print(value)

   print(Fore.BLUE + "Commercial Invoice 확인")
   download_ci = page.locator("//h4[text()='파일 생성 완료']")
   await click_when_visible(page, f"//div[text()='set-item-test5-{formatted_date}']")
   tttest_id = page.locator("//td[contains(@class, 'pa-2 text-left')]//div")
   tttest_id_text = await tttest_id.inner_text()

   await page.goto("https://bogo.stage.acrossb.net/order/search-orders")
   await wait_and_fill(page, "//input[@placeholder='검색']", tttest_id_text)
   await page.keyboard.press("Enter")

   await page.locator("//input[@type='checkbox']").nth(1).click()
   await click_when_visible(page, "//i[contains(@class, 'icon-dots-horizontal icon-1.25 css-1xdhyk6')]")
   await click_when_visible(page, "//span[text()='인보이스 다운로드']")

   await expect(download_ci).to_be_visible(timeout=300000)
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()='다운로드']"
   EXCEL_TARGET_COL_INDEX = 13  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 5003.00

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   def to_float_safe(x):
      try:
         # 금액에 콤마가 있으면 제거
         return float(str(x).replace(",", "").strip())
      except:
         return None

   if any(to_float_safe(v) == TARGET_VALUE for v in values):
      print(Fore.GREEN + "통과: 5003.00 존재함")
   else:
      print(Fore.RED + "실패: 5003.00 없음")

   print("set-item-test5 상품 초기화")
   await page.goto("https://bogo.stage.acrossb.net/product/bundle/items")
   await wait_and_fill(page, "//input[@placeholder='MSKU, 상품명, HSCODE']", "set-item-test5")
   await click_when_visible(page, "//a[text()='set-item-test5']")

   MAX_SCROLL_ATTEMPTS = 30

   for attempt in range(MAX_SCROLL_ATTEMPTS):
      # 1) 먼저 현재 화면에 add_product 가 보이는지 확인
      if await cancel_product.is_visible():
         print(f"[FOUND] 단품 담기 발견! (attempt={attempt}) → 클릭")
         await cancel_product.click()
         await click_when_visible(page, "//div[contains(@class, 'flex align-items-center gap-1') and text()='확인']")
         break

      # 2) 아직 안 보이면 scroll_area 내부 스크롤
      print(f"[SCROLL] attempt={attempt} → scroll_area 아래로 스크롤 중…")
      await scroll_area.evaluate("el => el.scrollTop += el.clientHeight")
      await asyncio.sleep(0.4)

   else:
      print("[FAIL] 최대 스크롤을 했는데도 '단품 담기' 를 찾지 못함")
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

@pytest.mark.asyncio
async def test_case6(page: Page):  # set-item-test 케이스 확인
   check1 = page.locator("//span[text()=' x1 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' valen-re-test ']").first
   check2 = page.locator("//span[text()=' x1 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' valen-re-test2 ']").first
   check3 = page.locator("//span[text()=' x2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' HINCE COVER MASTER PINK CUSHION 21 PURE IVORY (Mini) ']").first
   check4 = page.locator("//span[text()=' x2 ']//ancestor::div[contains(@class, 'd-flex align-start justify-space-between pl-3 py-1')]//div[text()=' (ROSE PRESSO) HINCE RAW GLOW DEWY BALL MINI 16 BARE DEW ']").first
   check5 = page.locator("//span[text()=' x2 ']//ancestor::div[contains(@class, 'd-flex align-start text-body-2 justify-space-between py-4 px-6')]//div[text()=' valen-sku2 ']").first
   cost_check = page.locator("//div[text()=' 신고가 총계 ']/following-sibling::div[contains(@class, 'text-caption mt-3 font-primary--text')]")
   loading_check = page.locator("//div[text()='출고 지시 성공']")

   await click_when_visible(page, f"//div[text()='set-item-test-{formatted_date}']", timeout_ms=300000)
   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 1 ']")
   await page.locator("//div[text()=' 주문내역 ']//following-sibling::button").click()
   await click_when_visible(page, "//span[contains(@class, 'v-btn__content') and text()=' 아이템 추가하기 ']")
   await wait_and_fill(page, "//input[@placeholder='아이템 검색 (SKU, 아이템명)']", "set-item-test6")
   await page.locator("//div[contains(@class, 'ellipsis text-body-2 font-primary--text') and text()=' set-item-test6 ']").click()
   await click_when_visible(page, "//span[contains(@class, 'v-btn__content') and text()=' 아이템 추가하기 ']")
   await wait_and_fill(page, "//input[@placeholder='아이템 검색 (SKU, 아이템명)']", "valen-sku2")
   await page.locator("//div[contains(@class, 'ellipsis text-body-2 font-primary--text') and text()=' valen-sku2 ']").click()
   await page.locator("//div[contains(@class, 'v-text-field__slot')]/input").nth(2).fill("2")
   await page.locator("//div[contains(@class, 'v-text-field__slot')]/input").nth(11).fill("2")
   await wait_and_fill(page, "//label[text()='신고가']/parent::div[contains(@class, 'v-text-field__slot')]//input", "2443")
   await page.locator("//label[text()='신고가']/parent::div[contains(@class, 'v-text-field__slot')]//input").nth(1).fill("2442")
   await click_when_visible(page, "//span[text()=' 저장 ']")

   print(Fore.GREEN + "사이드패널에서 구성품 수량 확인")
   await page.locator("//i[contains(@class, 'v-icon notranslate mdi mdi-menu-down theme--light')]").nth(1).click()
   await page.locator("//i[contains(@class, 'v-icon notranslate mdi mdi-menu-down theme--light')]").nth(1).click()

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 1개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 1개 확인")
   await check3.wait_for(state="visible")
   print("HINCE COVER MASTER PINK CUSHION 21 PURE IVORY (Mini) 수량 2개 확인")
   await check4.wait_for(state="visible")
   print("(ROSE PRESSO) HINCE RAW GLOW DEWY BALL MINI 16 BARE DEW 수량 2개 확인")
   await check5.wait_for(state="visible")
   print("valen-sku2 수량 2개 확인")

   print(Fore.GREEN + "상세페이지에서 구성품 수량 및 신고가 총계 확인")
   await click_when_visible(page, "//div[contains(@class, 'text-body-1 pt-1 pr-2 text-decoration-underline')]")

   await check1.wait_for(state="visible")
   print("valen-re-test 수량 1개 확인")
   await check2.wait_for(state="visible")
   print("valen-re-test2 수량 1개 확인")
   await check3.wait_for(state="visible")
   print("HINCE COVER MASTER PINK CUSHION 21 PURE IVORY (Mini) 수량 2개 확인")
   await check4.wait_for(state="visible")
   print("(ROSE PRESSO) HINCE RAW GLOW DEWY BALL MINI 16 BARE DEW 수량 2개 확인")
   await check5.wait_for(state="visible")
   print("valen-sku2 수량 2개 확인")

   cost_check_text = await cost_check.inner_text()

   print(cost_check_text)
   if cost_check_text == "₩ 17,787":
      print(Fore.BLUE + "신고가 ₩ 17,787 확인")
   else:
      print(Fore.RED + "신고가 틀림")

   print(Fore.BLUE + "출고지시서 확인")
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = (
      "//span[text()=' 다운로드 ']"
      # 실제 워크패드의 엑셀 다운로드 버튼 셀렉터로 바꿔줘
   )
   EXCEL_TARGET_COLUMN = "수량"  # 실제 엑셀 헤더명으로 바꿔줘
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='set-item-test-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고지시서 다운로드']")

   # 2) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 3) 특정 컬럼 값 읽기
   values = read_excel_column_values(
      file_path=excel_path,
      column_name=EXCEL_TARGET_COLUMN,
   )

   for value in values:
      print(value)

   print(Fore.BLUE + "Commercial Invoice 확인")
   download_ci = page.locator("//h4[text()='파일 생성 완료']")
   await click_when_visible(page, f"//div[text()='set-item-test-{formatted_date}']")
   tttest_id = page.locator("//td[contains(@class, 'pa-2 text-left')]//div")
   tttest_id_text = await tttest_id.inner_text()

   await page.goto("https://bogo.stage.acrossb.net/order/search-orders")
   await wait_and_fill(page, "//input[@placeholder='검색']", tttest_id_text)
   await page.keyboard.press("Enter")

   await page.locator("//input[@type='checkbox']").nth(1).click()
   await click_when_visible(page, "//i[contains(@class, 'icon-dots-horizontal icon-1.25 css-1xdhyk6')]")
   await click_when_visible(page, "//span[text()='인보이스 다운로드']")

   await expect(download_ci).to_be_visible(timeout=300000)
   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()='다운로드']"
   EXCEL_TARGET_COL_INDEX = 13  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 17787.00

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)

   def to_float_safe(x):
      try:
         # 금액에 콤마가 있으면 제거
         return float(str(x).replace(",", "").strip())
      except:
         return None

   if any(to_float_safe(v) == TARGET_VALUE for v in values):
      print(Fore.GREEN + "통과: 17787.00 존재함")
   else:
      print(Fore.RED + "실패: 17787.00 없음")

@pytest.mark.asyncio
async def test_case7(page: Page):  # GPS 주문그룹 분리 케이스 확인을 위한 주문 생성
   run_sqs_sender(total_count=5, batch_size=10, concurrency=64, country_code="US")
   await page.goto("https://valen-sync.stage.acrossb.net/workpad/")

   await page.wait_for_load_state("networkidle")
   check_count = page.locator("//div[text()=' AXB_DEFAULT ']/parent::span/following-sibling::div[text()=' 5 ']")
   group_loading = page.locator("//div[text()='그룹 액션 실행 성공']")
   while True:
      if await check_count.count() == 1:
         break
      else:
         await page.reload()
         await asyncio.sleep(2)

   await click_when_visible(page, "//span[text()='작업 시작하기']")
   await wait_and_fill(page, "//div[contains(@class, 'v-text-field__slot')]/input", ".")
   await click_when_visible(page, "//span[text()=' 그룹 생성 ']")

   # 1) 그룹이 완전히 나눠질때 까지 대기할 수 있는 요소 나타날 때 까지 대기
   await group_loading.wait_for(state="visible", timeout=600000)

   # 2) 그룹이 완전히 나눠지고 나오는 요소 사라질 때 까지 대기
   await group_loading.wait_for(state="hidden", timeout=300000)

@pytest.mark.asyncio
async def test_case8(page: Page):  # GPS 주문그룹 분리 케이스 확인을 위한 주문 생성
   product_unit = page.locator("//div[contains(@class, 'pr-2')]/div[text()=' valen-re-test ']//ancestor::div[contains(@class, 'd-flex align-center')]//input")
   await click_when_visible(page, f"//div[text()='MXCB605-{formatted_date}']")
   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 1 ']")
   await page.locator("//div[text()=' 주문내역 ']//following-sibling::button").click()
   await page.locator("//div[contains(@class, 'pr-2')]/div[text()=' MXCB605 ']//ancestor::div[contains(@class, 'd-flex align-center')]//input").fill("0")
   await click_when_visible(page, "//span[text()=' 저장 ']")

   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 2 ']")
   await page.locator("//div[text()=' 주문내역 ']//following-sibling::button").click()
   await page.locator("//div[contains(@class, 'pr-2')]/div[text()=' MXCB605 ']//ancestor::div[contains(@class, 'd-flex align-center')]//input").fill("0")
   await asyncio.sleep(2)
   await product_unit.fill("0")
   await click_when_visible(page, "//span[text()=' 저장 ']")

   await click_when_visible(page, "//div[contains(@class, 'font-primary-light--text pl-2') and text()=' 3 ']")
   await page.locator("//div[text()=' 주문내역 ']//following-sibling::button").click()
   await page.locator("//div[contains(@class, 'pr-2')]/div[text()=' MXCB605 ']//ancestor::div[contains(@class, 'd-flex align-center')]//input").fill("0")
   await asyncio.sleep(2)
   await page.locator("//div[contains(@class, 'pr-2')]/div[text()=' valen-re-test ']//ancestor::div[contains(@class, 'd-flex align-center')]//input").fill("0")
   await asyncio.sleep(2)
   await page.locator("//div[contains(@class, 'pr-2')]/div[text()=' valen-sku ']//ancestor::div[contains(@class, 'd-flex align-center')]//input").fill("2")
   await click_when_visible(page, "//span[text()=' 저장 ']")

@pytest.mark.asyncio
async def test_case9(page: Page):  # GPS 주문그룹
   case1 = page.locator("//div[normalize-space(.)='GLMX066 × 1 GLMX088 × 1 GLMX090 × 1 MX00037 × 1 MX00072 × 1 valen-re-test × 1 valen-sku × 1']")
   case2 = page.locator("//div[normalize-space(.)='valen-sku × 2']")
   case3 = page.locator("//div[normalize-space(.)='valen-sku × 1']")
   case4 = page.locator("//div[normalize-space(.)='valen-re-test × 1 valen-sku × 1']")
   group_create = page.locator("//div[text()= '주문 그룹 생성 완료']")

   await page.goto("https://valen-sync.stage.acrossb.net/workpad/")
   await page.locator(f"//div[text()='MXCB605-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='MXCB605-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()
   await click_when_visible(page, "//span[text()='주문그룹 분할']")

   await case1.wait_for(state="visible")
   print(Fore.GREEN + "\nGLMX066 × 1 GLMX088 × 1 GLMX090 × 1 MX00037 × 1 MX00072 × 1 valen-re-test × 1 valen-sku × 1 존재 확인")
   await case2.wait_for(state="visible")
   print(Fore.GREEN + "valen-sku x 2 존재 확인")
   await case3.wait_for(state="visible")
   print(Fore.GREEN + "valen-sku x 1 존재 확인")
   await case4.wait_for(state="visible")
   print(Fore.GREEN + "valen-re-test × 1 valen-sku x 1 존재 확인")

   await page.locator("//div[contains(@class, 'v-input--selection-controls__ripple')]").nth(0).click()
   await click_when_visible(page, "//span[text()=' 생성 ']")
   await page.locator("//span[text()=' 생성 ']").nth(1).click()

   await expect(group_create).to_be_visible(timeout=300000)
   await expect(group_create).to_be_hidden(timeout=300000)

@pytest.mark.asyncio
async def test_case10(page: Page):  # GPS 주문그룹 작업지시서 확인
   loading_check = page.locator("//div[text()='출고 지시 성공']")
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_001']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_001']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_001']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_001']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await click_when_visible(page, "//i[contains(@class, 'v-icon notranslate mdi mdi-dots-horizontal theme--light accent-ongoing--text')]")
   await click_when_visible(page, "//span[text()=' 작업지시서 다운로드 ']")
   await click_when_visible(page, f"//div[contains(@class, 'text-body-2 ml-2') and text()=' {formatted_date2}_AXB_DEFAULT_001 ']")

   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()=' 다운로드 ']"
   EXCEL_TARGET_COL_INDEX = 0  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = "GLMX066 × 1 GLMX088 × 1 GLMX090 × 1 MX00037 × 1 MX00072 × 1 valen-re-test × 1 valen-sku × 1"

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)

@pytest.mark.asyncio
async def test_case11(page: Page):  # GPS 주문그룹 작업지시서 확인
   loading_check = page.locator("//div[text()='출고 지시 성공']")
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_002']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_002']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_002']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_002']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await click_when_visible(page,"//i[contains(@class, 'v-icon notranslate mdi mdi-dots-horizontal theme--light accent-ongoing--text')]")
   await click_when_visible(page, "//span[text()=' 작업지시서 다운로드 ']")
   await click_when_visible(page,f"//div[contains(@class, 'text-body-2 ml-2') and text()=' {formatted_date2}_AXB_DEFAULT_002 ']")

   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()=' 다운로드 ']"
   EXCEL_TARGET_COL_INDEX = 0  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 'valen-re-test × 1 valen-sku × 1'

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)

@pytest.mark.asyncio
async def test_case12(page: Page):  # GPS 주문그룹 작업지시서 확인
   loading_check = page.locator("//div[text()='출고 지시 성공']")
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_003']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_003']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_003']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_003']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await click_when_visible(page,"//i[contains(@class, 'v-icon notranslate mdi mdi-dots-horizontal theme--light accent-ongoing--text')]")
   await click_when_visible(page, "//span[text()=' 작업지시서 다운로드 ']")
   await click_when_visible(page,f"//div[contains(@class, 'text-body-2 ml-2') and text()=' {formatted_date2}_AXB_DEFAULT_003 ']")

   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()=' 다운로드 ']"
   EXCEL_TARGET_COL_INDEX = 0  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 'valen-sku × 1'

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)

@pytest.mark.asyncio
async def test_case13(page: Page):  # GPS 주문그룹 작업지시서 확인
   loading_check = page.locator("//div[text()='출고 지시 성공']")
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_004']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_004']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//span[text()='출고번호 등록']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 다음 ']")
   await click_when_visible(page, "//span[text()=' 등록 ']")

   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_004']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
   await page.locator(f"//div[text()='{formatted_date2}_AXB_DEFAULT_004']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

   await click_when_visible(page, "//div[text()='출고 지시']")
   await click_when_visible(page, "//span[text()=' 출고 지시 ']")

   await expect(loading_check).to_be_visible(timeout=300000)
   await expect(loading_check).to_be_hidden(timeout=300000)

   await click_when_visible(page,"//i[contains(@class, 'v-icon notranslate mdi mdi-dots-horizontal theme--light accent-ongoing--text')]")
   await click_when_visible(page, "//span[text()=' 작업지시서 다운로드 ']")
   await click_when_visible(page,f"//div[contains(@class, 'text-body-2 ml-2') and text()=' {formatted_date2}_AXB_DEFAULT_004 ']")

   EXCEL_DOWNLOAD_BUTTON_SELECTOR = "//span[text()=' 다운로드 ']"
   EXCEL_TARGET_COL_INDEX = 0  # N번째 열, 0부터 시작하는 index
   TARGET_VALUE = 'valen-sku × 2'

   # 1) 엑셀 다운로드 (download 폴더에 저장)
   excel_path: Path = await download_excel_file(
      page=page,
      download_button_selector=EXCEL_DOWNLOAD_BUTTON_SELECTOR,
      download_dir=Path("./download"),
   )

   # 2) 특정 "열 index" 값 읽기
   values = read_excel_column_by_index(
      file_path=excel_path,
      col_index=EXCEL_TARGET_COL_INDEX,
   )

   for value in values:
      print(value)
   input()
