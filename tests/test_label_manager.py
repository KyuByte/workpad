import base64, re
import colorama
import pyautogui
import asyncio
import pytest
from playwright.async_api import Page
from pages.login_page import login
from utils.playwright_helpers import wait_and_fill, click_when_visible

#라벨매니저 성공용 : A0073250704000000007 (송장삭제해도 배송서비스 유지되어야 함) / A0073250704000000006 (송장삭제 시 배송서비스 삭제되어야 함)
#라벨매니저 실패용 : A0073250707000000008 (배송서비스 유지되어야 함) / A0073250707000000009 (배송서비스 미노출 되어야 함)

class PdfWatcher:
   def __init__(self):
      self.detected_pdf_data = None

   async def on_response(self, response):
      try:
         # JSON 응답만 처리
         if "application/json" not in response.headers.get("content-type", ""):
            return

         json_data = await response.json()
         label = json_data.get("label", {})
         if label.get("fileExt") == "pdf" and label.get("encoding") == "base64":
            self.detected_pdf_data = label["data"]
            print("✅ PDF(base64) 감지됨")

      except Exception:
         # JSON이 아니거나 파싱 실패 시 무시
         pass

@pytest.mark.asyncio
async def test_case1(page: Page): #워크패드 로그인
   await login(page)
   await page.goto("https://valen-sync.stage.acrossb.net/workpad/tracking-label-printer/")

@pytest.mark.asyncio
async def test_case2(page: Page): #라벨매니저 성공용 : A0073250704000000007 (송장삭제해도 배송서비스 유지되어야 함)
   #코드 실행 순서 자체는 라벨매니저에서 송장 삭제 -> 라벨매니저로 송장 재발급 받는 프로세스
   watcher = PdfWatcher()
   page.on("response", watcher.on_response)  # 이벤트 리스너 등록

   wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
   no_tracking_number = page.locator("//div[text()='박스 바코드를 스캔해주세요']")
   check_delivery_service = page.locator("//div[text()='UPS Ground']")

   await click_when_visible(page, "//span[text()='키보드 입력']")
   await wait_and_fill(page, "//input[@placeholder='출고번호 입력']", "A0073250704000000007")
   await click_when_visible(page,"//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-magnify theme--light')]")
   await asyncio.sleep(1)

   if await no_tracking_number.is_visible():
      await click_when_visible(page, "//span[text()='직접 입력']")
      await click_when_visible(page, "//div[text()='valen-test23']")
      await click_when_visible(page, "//div[text()='1']")
      await click_when_visible(page, "//div[text()='1']")
      await click_when_visible(page, "//div[text()='입력']")
      await wait_loading.wait_for(state="visible")
      if check_delivery_service.is_visible():
         print("UPS Ground 찍혀있음 확인")
      else:
         print(colorama.Fore.RED + "UPS Ground 안찍혀 있음")
      await wait_loading.wait_for(state="hidden")

      # ✅ PDF(base64) 검증
      assert watcher.detected_pdf_data, "❌ PDF(base64) 응답을 감지하지 못했습니다."

      # 디코드 후, 실제 PDF 형식 확인 (파일 저장 없이)
      raw = base64.b64decode(watcher.detected_pdf_data, validate=True)
      assert raw.startswith(b"%PDF-"), "PDF 헤더가 아님"
      print("✅ PDF(base64) 응답 검증 완료")

      await page.wait_for_load_state("networkidle")
      pyautogui.press("Escape")

   else:
      await click_when_visible(page, "//span[text()='송장번호 발급 취소']")
      await click_when_visible(page, "//span[text()=' 발급 취소 ']")
      await no_tracking_number.wait_for(state="visible")

      if await no_tracking_number.is_visible():
         await click_when_visible(page, "//span[text()='직접 입력']")
         await click_when_visible(page, "//div[text()='valen-test23']")
         await click_when_visible(page, "//div[text()='1']")
         await click_when_visible(page, "//div[text()='1']")
         await click_when_visible(page, "//div[text()='입력']")
         await wait_loading.wait_for(state="visible")
         if check_delivery_service.is_visible():
            print("UPS Ground 찍혀있음 확인")
         else:
            print(colorama.Fore.RED + "UPS Ground 안찍혀 있음")
         await wait_loading.wait_for(state="hidden")

         # ✅ PDF(base64) 검증
         assert watcher.detected_pdf_data, "❌ PDF(base64) 응답을 감지하지 못했습니다."

         # 디코드 후, 실제 PDF 형식 확인 (파일 저장 없이)
         raw = base64.b64decode(watcher.detected_pdf_data, validate=True)
         assert raw.startswith(b"%PDF-"), "PDF 헤더가 아님"
         print("✅ PDF(base64) 응답 검증 완료")

         await page.wait_for_load_state("networkidle")
         pyautogui.press("Escape")

         await click_when_visible(page, "//span[text()=' 초기화면 이동 ']")


@pytest.mark.asyncio
async def test_case3(page: Page):  # A0073250704000000006 (송장삭제 시 배송서비스 삭제되어야 함)
   watcher = PdfWatcher()
   page.on("response", watcher.on_response)  # 이벤트 리스너 등록

   wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
   no_tracking_number = page.locator("//div[text()='박스 바코드를 스캔해주세요']")
   check_delivery_service = page.locator("//div[text()='UPS Ground']")

   await click_when_visible(page, "//span[text()='키보드 입력']")
   await wait_and_fill(page, "//input[@placeholder='출고번호 입력']", "A0073250704000000006")
   await click_when_visible(page,"//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-magnify theme--light')]")
   await asyncio.sleep(1)

   if await no_tracking_number.is_visible():
      await click_when_visible(page, "//span[text()='직접 입력']")
      await click_when_visible(page, "//div[text()='valen-test23']")
      await click_when_visible(page, "//div[text()='1']")
      await click_when_visible(page, "//div[text()='1']")
      await click_when_visible(page, "//div[text()='입력']")
      await wait_loading.wait_for(state="visible")
      if check_delivery_service.is_visible():
         print("UPS Ground 안찍혀있음 확인")
      else:
         print(colorama.Fore.RED + "UPS Ground 찍혀 있음")
      await wait_loading.wait_for(state="hidden")

      # ✅ PDF(base64) 검증
      assert watcher.detected_pdf_data, "❌ PDF(base64) 응답을 감지하지 못했습니다."

      # 디코드 후, 실제 PDF 형식 확인 (파일 저장 없이)
      raw = base64.b64decode(watcher.detected_pdf_data, validate=True)
      assert raw.startswith(b"%PDF-"), "PDF 헤더가 아님"
      print("✅ PDF(base64) 응답 검증 완료")

      await page.wait_for_load_state("networkidle")
      pyautogui.press("Escape")

   else:
      await click_when_visible(page, "//span[text()='송장번호 발급 취소']")
      await click_when_visible(page, "//span[text()=' 발급 취소 ']")
      await no_tracking_number.wait_for(state="visible")

      if await no_tracking_number.is_visible():
         await click_when_visible(page, "//span[text()='직접 입력']")
         await click_when_visible(page, "//div[text()='valen-test23']")
         await click_when_visible(page, "//div[text()='1']")
         await click_when_visible(page, "//div[text()='1']")
         await click_when_visible(page, "//div[text()='입력']")
         await wait_loading.wait_for(state="visible")
         if check_delivery_service.is_visible():
            print("UPS Ground 안찍혀있음 확인")
         else:
            print(colorama.Fore.RED + "UPS Ground 찍혀 있음")
         await wait_loading.wait_for(state="hidden")

         # ✅ PDF(base64) 검증
         assert watcher.detected_pdf_data, "❌ PDF(base64) 응답을 감지하지 못했습니다."

         # 디코드 후, 실제 PDF 형식 확인 (파일 저장 없이)
         raw = base64.b64decode(watcher.detected_pdf_data, validate=True)
         assert raw.startswith(b"%PDF-"), "PDF 헤더가 아님"
         print("✅ PDF(base64) 응답 검증 완료")

         await page.wait_for_load_state("networkidle")
         pyautogui.press("Escape")

         await click_when_visible(page, "//span[text()=' 초기화면 이동 ']")

@pytest.mark.asyncio
async def test_case4(page: Page): #라벨매니저 실패용 : A0073250707000000008 (배송서비스 유지되어야 함)
   wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
   error_check = page.locator("//div[text()='송장번호 발급 오류']")
   ckeck_delivery_service = page.locator("//div[text()='UPS Ground']")

   await click_when_visible(page, "//span[text()='키보드 입력']")
   await wait_and_fill(page, "//input[@placeholder='출고번호 입력']", "A0073250707000000008")
   await click_when_visible(page,"//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-magnify theme--light')]")
   await asyncio.sleep(1)

   if await error_check.is_visible():
      if ckeck_delivery_service.is_visible():
         print("UPS Ground 찍혀 있음", "1")
      else:
         print(colorama.Fore.RED + "UPS Ground 안찍혀 있음", "1")
      await click_when_visible(page, "//span[text()='송장번호 발급 및 라벨 출력']")
      await wait_loading.wait_for(state="visible")
      if await wait_loading.is_visible():
         print("UPS Ground 찍혀 있음", "2")
      else:
         print(colorama.Fore.RED + "UPS Ground 안찍혀 있음", "2")
      await wait_loading.wait_for(state="hidden")

   else:
      print(colorama.Fore.RED + "에러화면으로 안감")

   await click_when_visible(page, "//span[text()=' 초기화면 이동 ']")

@pytest.mark.asyncio
async def test_case5(page: Page):  # 라벨매니저 실패용 A0073250707000000009 (배송서비스 미노출 되어야 함)
   wait_loading = page.locator("//div[text()=' 가장 효율적인 배송사를 찾는 중입니다 ']")
   error_check = page.locator("//div[text()='송장번호 발급 오류']")
   ckeck_delivery_service = page.locator("//div[text()='UPS Ground']")

   await click_when_visible(page, "//span[text()='키보드 입력']")
   await wait_and_fill(page, "//input[@placeholder='출고번호 입력']", "A0073250707000000009")
   await click_when_visible(page,"//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-magnify theme--light')]")
   await asyncio.sleep(1)

   if await error_check.is_visible():
      if ckeck_delivery_service.is_visible():
         print("UPS Ground 안찍혀 있음", "1")
      else:
         print(colorama.Fore.RED + "UPS Ground 찍혀 있음", "1")
      await click_when_visible(page, "//span[text()='송장번호 발급 및 라벨 출력']")
      await wait_loading.wait_for(state="visible")
      if await wait_loading.is_visible():
         print("UPS Ground 안찍혀 있음", "2")
      else:
         print(colorama.Fore.RED + "UPS Ground 찍혀 있음", "2")
      await wait_loading.wait_for(state="hidden")

   else:
      print(colorama.Fore.RED + "에러화면으로 안감")

   input()


