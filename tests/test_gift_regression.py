from __future__ import annotations
from datetime import datetime
import asyncio
from colorama import Fore, Style, init
import pytest
from playwright.async_api import Page, expect
from pages.login_page import login
from utils.playwright_helpers import wait_and_fill, click_when_visible
from scripts.gift_order_create import run_all_orders

init(autoreset=True)

today = datetime.now()
formatted_date = today.strftime("%m%d")  # 월일 형식으로 변환 (예: 1212)
formatted_date2 = today.strftime("%y%m%d")

@pytest.mark.asyncio
async def test_case1(): #상품 주문 생성
    run_all_orders()

@pytest.mark.asyncio
async def test_case2(page: Page): #워크패드 로그인
   await login(page)
   await page.goto("https://bogo.stage.acrossb.net/workpad/")

@pytest.mark.asyncio
async def test_case3(page: Page):  # 작업 시작하기
   await page.wait_for_load_state("networkidle")
   check_count = page.locator("//div[text()=' Qoo10 ']/parent::span//following-sibling::div[text()=' 1,800 ']")
   group_loading = page.locator("//div[text()='그룹 액션 실행 성공']")
   while True:
       if await check_count.count() == 1:
           break
       else:
           await page.reload()
           await page.wait_for_load_state("networkidle")
           await asyncio.sleep(3)

   await click_when_visible(page, "//span[text()='작업 시작하기']")
   await wait_and_fill(page, "//div[contains(@class, 'v-text-field__slot')]/input", ".", timeout_ms=500000)
   await click_when_visible(page, "//span[text()=' 그룹 생성 ']")

   # 1) 그룹이 완전히 나눠질때 까지 대기할 수 있는 요소 나타날 때 까지 대기
   await group_loading.wait_for(state="visible", timeout=600000)

   # 2) 그룹이 완전히 나눠지고 나오는 요소 사라질 때 까지 대기
   await group_loading.wait_for(state="hidden", timeout=300000)

@pytest.mark.asyncio
async def test_case4(page: Page):
    loading = page.locator("//span[text()='주문번호']")
    case2 = page.locator("//div[text()=' 150건 선택 됨 ']")
    case2_group_name = page.locator(f"//div[contains(@class, 'v-list-item__title') and text()='18660032_19422071_mini03-{formatted_date}-2']")
    case3_group_name = page.locator(f"//div[contains(@class, 'v-list-item__title') and text()='18660032_19422071_mini03-{formatted_date}-3']")
    group_move_check = page.locator("//div[text()='주문 확인이 완료되었습니다.']")
    group_name_time = page.locator("//input[@placeholder='신규 그룹명']")
    group_move_finish = page.locator("//div[text()='그룹 이동 완료']")
    await click_when_visible(page, f"//div[text()='18660032_19422071_mini03-{formatted_date}']")
    await loading.wait_for(state="visible", timeout=300000)
    await wait_and_fill(page, "//input[@placeholder='키워드 검색 (주문번호, 송장번호, SKU, 출고번호, 이메일)']", "valen-sku")
    await asyncio.sleep(1)
    await page.locator("//input[@type='checkbox']").nth(1).click()

    if await case2.is_visible():
        print(Fore.BLUE + "150건 선택 확인")
    else:
        print(Fore.RED + "건수 에러")

    await click_when_visible(page, "//span[text()=' 그룹 이동 ']")
    await expect(group_move_check).to_be_visible(timeout=300000)

    await click_when_visible(page, "//input[@placeholder='그룹 선택']")
    await click_when_visible(page, "//div[text()=' 새 그룹 생성 ']")
    await expect(group_name_time).to_be_visible(timeout=300000)

    await wait_and_fill(page, "//input[@placeholder='신규 그룹명']", f"18660032_19422071_mini03-{formatted_date}-2")
    await page.keyboard.press("Enter")

    await expect(case2_group_name).to_be_visible(timeout=300000)
    await case2_group_name.click()
    await page.locator("//span[text()=' 그룹 이동 ']").nth(1).click()

    await group_move_finish.wait_for(state="visible", timeout=300000)
    await group_move_finish.wait_for(state="hidden", timeout=300000)

    await click_when_visible(page, "//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-menu-down theme--light header-checkbox-dropdown-icon')]")
    await page.locator("//input[@type='number']").nth(1).fill("200")
    await click_when_visible(page, "//span[text()='선택']")

    await click_when_visible(page, "//span[text()=' 그룹 이동 ']")
    await expect(group_move_check).to_be_visible(timeout=300000)

    await click_when_visible(page, "//input[@placeholder='그룹 선택']")
    await click_when_visible(page, "//div[text()=' 새 그룹 생성 ']")
    await expect(group_name_time).to_be_visible(timeout=300000)

    await wait_and_fill(page, "//input[@placeholder='신규 그룹명']", f"18660032_19422071_mini03-{formatted_date}-3")
    await page.keyboard.press("Enter")

    await expect(case3_group_name).to_be_visible(timeout=300000)
    await case3_group_name.click()
    await page.locator("//span[text()=' 그룹 이동 ']").nth(1).click()

    await group_move_finish.wait_for(state="visible", timeout=300000)
    await group_move_finish.wait_for(state="hidden", timeout=300000)

@pytest.mark.asyncio
async def test_case5(page: Page): #18660032_19422071_mini03 1번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    group_action_rule_check = page.locator("//div[text()='그룹 액션 실행 성공']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='150']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")
    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page, "//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='클리오 신작세트(앨리스콜라보) 구매시 립치크탭미니 3호 증정']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await expect(group_action_rule_check).to_be_visible(timeout=600000)
    await expect(group_action_rule_check).to_be_hidden(timeout=300000)

    await click_when_visible(page, f"//div[text()='18660032_19422071_mini03-{formatted_date}']")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 성공 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

# 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/hrrb02T6_kqcDfupVnGL")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page, "//div[text()=' 11767022 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input", "100")
    await wait_and_fill(page,"//div[text()=' 11776012 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 11767032 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case6(page: Page):  # 18660032_19422071_mini03 2번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    group_action_rule_check = page.locator("//div[text()='그룹 액션 실행 성공']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='150']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")
    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}-2']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}-2']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page, "//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='클리오 신작세트(앨리스콜라보) 구매시 립치크탭미니 3호 증정']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await expect(group_action_rule_check).to_be_visible(timeout=600000)
    await expect(group_action_rule_check).to_be_hidden(timeout=300000)

    await click_when_visible(page, f"//div[text()='18660032_19422071_mini03-{formatted_date}-2']")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 성공 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

    ## 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/hrrb02T6_kqcDfupVnGL")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page,"//div[text()=' 11767022 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 11776012 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 11767032 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case7(page: Page):  # 18660032_19422071_mini03 3번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='50']")
    gift_units_exhaustion = page.locator("//span[text()='사은품 증정 수량 소진 알림']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")

    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}-3']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422071_mini03-{formatted_date}-3']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page,"//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='클리오 신작세트(앨리스콜라보) 구매시 립치크탭미니 3호 증정']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await gift_units_exhaustion.wait_for(state="visible", timeout=300000)

    await click_when_visible(page, "//span[text()=' 그룹으로 이동 ']")

    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 실패 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

    ## 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/hrrb02T6_kqcDfupVnGL")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page,"//div[text()=' 11767022 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 11776012 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 11767032 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case8(page: Page):  # 18660032_19422081_mini03 그룹 분리
    loading = page.locator("//span[text()='주문번호']")
    case2 = page.locator("//div[text()=' 300건 선택 됨 ']")
    case2_group_name = page.locator(f"//div[contains(@class, 'v-list-item__title') and text()='18660032_19422081_mini03-{formatted_date}-2']")
    case3_group_name = page.locator(f"//div[contains(@class, 'v-list-item__title') and text()='18660032_19422081_mini03-{formatted_date}-3']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")

    group_move_check = page.locator("//div[text()='주문 확인이 완료되었습니다.']")
    group_name_time = page.locator("//input[@placeholder='신규 그룹명']")
    group_move_finish = page.locator("//div[text()='그룹 이동 완료']")
    await click_when_visible(page, f"//div[text()='18660032_19422081_mini03-{formatted_date}']")
    await loading.wait_for(state="visible", timeout=300000)
    await wait_and_fill(page, "//input[@placeholder='키워드 검색 (주문번호, 송장번호, SKU, 출고번호, 이메일)']", "valen-sku")
    await asyncio.sleep(1)
    await page.locator("//input[@type='checkbox']").nth(1).click()

    if await case2.is_visible():
        print(Fore.BLUE + "300건 선택 확인")
    else:
        print(Fore.RED + "건수 에러")

    await click_when_visible(page, "//span[text()=' 그룹 이동 ']")
    await expect(group_move_check).to_be_visible(timeout=300000)

    await click_when_visible(page, "//input[@placeholder='그룹 선택']")
    await click_when_visible(page, "//div[text()=' 새 그룹 생성 ']")
    await expect(group_name_time).to_be_visible(timeout=300000)

    await wait_and_fill(page, "//input[@placeholder='신규 그룹명']", f"18660032_19422081_mini03-{formatted_date}-2")
    await page.keyboard.press("Enter")

    await expect(case2_group_name).to_be_visible(timeout=300000)
    await case2_group_name.click()
    await page.locator("//span[text()=' 그룹 이동 ']").nth(1).click()

    await group_move_finish.wait_for(state="visible", timeout=300000)
    await group_move_finish.wait_for(state="hidden", timeout=300000)

    await click_when_visible(page, "//button[contains(@class, 'v-icon notranslate v-icon--link mdi mdi-menu-down theme--light header-checkbox-dropdown-icon')]")
    await page.locator("//input[@type='number']").nth(1).fill("400")
    await click_when_visible(page, "//span[text()='선택']")

    await click_when_visible(page, "//span[text()=' 그룹 이동 ']")
    await expect(group_move_check).to_be_visible(timeout=300000)

    await click_when_visible(page, "//input[@placeholder='그룹 선택']")
    await click_when_visible(page, "//div[text()=' 새 그룹 생성 ']")
    await expect(group_name_time).to_be_visible(timeout=300000)

    await wait_and_fill(page, "//input[@placeholder='신규 그룹명']", f"18660032_19422081_mini03-{formatted_date}-3")
    await page.keyboard.press("Enter")

    await expect(case3_group_name).to_be_visible(timeout=300000)
    await case3_group_name.click()
    await page.locator("//span[text()=' 그룹 이동 ']").nth(1).click()

    await group_move_finish.wait_for(state="visible", timeout=300000)
    await group_move_finish.wait_for(state="hidden", timeout=300000)

@pytest.mark.asyncio
async def test_case9(page: Page): #18660032_19422081_mini03 1번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    group_action_rule_check = page.locator("//div[text()='그룹 액션 실행 성공']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='300']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")
    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page, "//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='해리포터 세트 구매 시 1:1 증정(랜덤)']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await expect(group_action_rule_check).to_be_visible(timeout=600000)
    await expect(group_action_rule_check).to_be_hidden(timeout=300000)

    await click_when_visible(page, f"//div[text()='18660032_19422081_mini03-{formatted_date}']")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 성공 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

# 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/6-59Ad13Qq1EwrIGWeFR")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page, "//div[text()=' 19993525 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input", "100")
    await wait_and_fill(page,"//div[text()=' 19993535 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 19993515 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case10(page: Page):  # 18660032_19422081_mini03 2번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    group_action_rule_check = page.locator("//div[text()='그룹 액션 실행 성공']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='300']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")
    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}-2']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}-2']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page, "//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='해리포터 세트 구매 시 1:1 증정(랜덤)']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await expect(group_action_rule_check).to_be_visible(timeout=600000)
    await expect(group_action_rule_check).to_be_hidden(timeout=300000)

    await click_when_visible(page, f"//div[text()='18660032_19422081_mini03-{formatted_date}-2']")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 성공 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

    ## 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/6-59Ad13Qq1EwrIGWeFR")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page,"//div[text()=' 19993525 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 19993535 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 19993515 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case11(page: Page):  # 18660032_19422081_mini03 3번 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='100']")
    gift_units_exhaustion = page.locator("//span[text()='사은품 증정 수량 소진 알림']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")

    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}-3']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422081_mini03-{formatted_date}-3']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page,"//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='해리포터 세트 구매 시 1:1 증정(랜덤)']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await gift_units_exhaustion.wait_for(state="visible", timeout=300000)

    await click_when_visible(page, "//span[text()=' 그룹으로 이동 ']")

    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 실패 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

    ## 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/6-59Ad13Qq1EwrIGWeFR")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page,"//div[text()=' 19993525 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 19993535 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' 19993515 ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")

@pytest.mark.asyncio
async def test_case12(page: Page):  # 18660032_19422091_mini03 케이스
    group_action_modal = page.locator("//span[contains(@class, 'text-subtitle-1') and text()='그룹 액션']")
    rule_check = page.locator("//div[contains(@class, 'text-h4 pr-1 primary--text') and text()='50']")
    gift_units_exhaustion = page.locator("//span[text()='사은품 증정 수량 소진 알림']")

    await page.goto("https://bogo.stage.acrossb.net/workpad/")

    await page.locator(f"//div[text()='18660032_19422091_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]/i").hover()
    await page.locator(f"//div[text()='18660032_19422091_mini03-{formatted_date}']/ancestor::div/following-sibling::div[contains(@class, 'action d-flex flex-column justify-space-around align-center')]//button").click()

    await click_when_visible(page, "//span[text()='그룹 액션']")
    await expect(group_action_modal).to_be_visible(timeout=300000)
    await click_when_visible(page, "//span[contains(@class, 'text-caption') and text()='사은품 규칙']")
    await click_when_visible(page,"//span[contains(@class, 'text-caption font-weight-bold d-block') and text()='연예인 포토 카드 증정']")
    await click_when_visible(page, "//span[text()=' 실행 ']")

    await gift_units_exhaustion.wait_for(state="visible", timeout=300000)

    await click_when_visible(page, "//span[text()=' 그룹으로 이동 ']")

    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//span[text()=' 부분 실패 ']")

    if await rule_check.is_visible():
        print(Fore.BLUE + "사은품 적용 확인")
    else:
        print(Fore.RED + "사은품 적용 실패")

    ## 사은품 개수 다시 채워넣기
    await page.goto("https://bogo.stage.acrossb.net/workpad/settings/giveaways/detail/sWbfvFEjQ7yl2-mcI79s")
    await page.wait_for_load_state("networkidle")
    await click_when_visible(page, "//div[text()='사은품 설정']")
    await wait_and_fill(page,"//div[text()=' Karina ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' Winter ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","50")
    await wait_and_fill(page,"//div[text()=' Ian ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")
    await wait_and_fill(page,"//div[text()=' GyuyoungPark ']//ancestor::div[contains(@class, 'pl-2')]//label[text()='사은품 증정 전체 수량']/following-sibling::input","100")

    await click_when_visible(page, "//span[text()=' 저장 ']")
    await click_when_visible(page, "//span[text()=' 사은품 규칙 생성 및 수정 ']")
    input()


