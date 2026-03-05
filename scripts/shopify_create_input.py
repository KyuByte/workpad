import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from gql import gql, Client
from gql.transport.requests import RequestsHTTPTransport

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_CANDIDATES = [ROOT_DIR / ".env", ROOT_DIR / "config" / ".env"]
for env_path in ENV_CANDIDATES:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        break

# 사전 정의된 스토어 설정
stores = [
    {
        "key": "1",
        "name": "acrossb-stage-bogo-tago-us",
        "token_env": "TOKEN1",
        "variants": [
            {"gid": "gid://shopify/ProductVariant/42384490135588", "label": "valen-au-ttest"},
            {"gid": "gid://shopify/ProductVariant/42388661174308", "label": "valen-zero-usd"}
        ],
        "addresses": [
            {"firstName": "Cynthia", "lastName": "Torres", "address1": "334 John St Apt 4", "city": "East Newark", "province": "New Jersey", "provinceCode": "NJ", "country": "United States", "countryCode": "US", "zip": "07029", "phone": "(+1)2017053555"},
            {"firstName": "valen",   "lastName": "choi", "address1": "182 Pitt Street", "city": "Sydney", "province": "New South Wales", "provinceCode": "NSW", "country": "Australia",    "countryCode": "AU", "zip": "2000",   "phone": "+6112345678"}
        ]
    },
    {
        "key": "2",
        "name": "axb-stage",
        "token_env": "TOKEN2",
        "variants": [
            {"gid": "gid://shopify/ProductVariant/45370177093809", "label": "new valen test"},
            {"gid": "gid://shopify/ProductVariant/45437169172657", "label": "valen-qwe123-test"},
            {"gid": "gid://shopify/ProductVariant/45370177093809", "label": "new valen test"},
            {"gid": "gid://shopify/ProductVariant/45503898714289", "label": "valen-us"},
            {"gid": "gid://shopify/ProductVariant/46275356688561", "label": "set-item-test"},
            {"gid": "gid://shopify/ProductVariant/46072448745649", "label": "beautyofjoseon-sku-test"},
            {"gid": "gid://shopify/ProductVariant/46359909728433", "label": "set-item-test-2"}, # 캐나다
            {"gid": "gid://shopify/ProductVariant/46361282216113", "label": "set-item-test5"}
        ],
        "addresses": [
            {"firstName": "Cynthia", "lastName": "Torres", "address1": "334 John St Apt 4",  "city": "East Newark", "province": "New Jersey",      "provinceCode": "NJ",  "country": "United States",  "countryCode": "US", "zip": "07029",      "phone": "(+1)2017053555"},
            {"firstName": "タロウ",   "lastName": "ラクテン", "address1": "西小岩4-5-3",       "city": "江戸川区",       "province": "東京都",      "provinceCode": "JP-13","country": "Japan",        "countryCode": "JP", "zip": "133-0057",   "phone": "090-9800-0502"},
            {"firstName": "valen",   "lastName": "choi",     "address1": "123 Jalan Bukit Bintang","city": "Kuala Lumpur","province":"Kuala Lumpur","provinceCode":"KUL","country":"Malaysia","countryCode":"MY","zip":"50200","phone":"+60 12-345 678"},
            {"firstName": "valen",   "lastName": "choi",     "address1": "Flat 5, 21 King's Road","city": "London",      "province": "England",      "provinceCode": "ENG","country":"United Kingdom","countryCode":"GB","zip":"SE25 4EN","phone":"+4412345678"},
            {"firstName": "Cynthia", "lastName": "Torres", "address1": "123 Maple Ave Apt 5", "city": "Toronto", "province": "Ontario", "provinceCode": "ON", "country": "Canada", "countryCode": "CA", "zip": "M5H 2N2", "phone": "(+1)4165550123"},
{
  "firstName": "Cynthia",
  "lastName": "Torres",
  "address1": "4F., No. 334, Zhongshan Rd.",
  "city": "East District",
  "province": "Hsinchu City",
  "provinceCode": "HSZ",
  "country": "Taiwan",
  "countryCode": "TW",
  "zip": "300",
  "phone": "(+886)912345678"
}


        ]
    }
]

# GraphQL 클라이언트 생성 함수
API_VERSION = "2025-07"
def make_client(shop: str, token: str) -> Client:
    url = f"https://{shop}.myshopify.com/admin/api/{API_VERSION}/graphql.json"
    transport = RequestsHTTPTransport(
        url=url,
        headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
        verify=True,
        retries=3
    )
    return Client(transport=transport, fetch_schema_from_transport=False)

# 주문 생성 및 확정 함수
def create_and_complete_draft_order(client: Client, variant_gid: str, shipping_address: dict) -> str:
    enum_fields = {"countryCode"}
    addr_fields = "\n".join(
        f'{k}: {v}' if k in enum_fields else f'{k}: "{v}"'
        for k, v in shipping_address.items()
    )
    mutation_create = gql(f"""
    mutation {{
      draftOrderCreate(input: {{
        email: "valen@acrossb.net",
        lineItems: [{{ variantId: \"{variant_gid}\", quantity: 1 }}],
        shippingAddress: {{ {addr_fields} }}
      }}) {{ draftOrder {{ id }} userErrors {{ field message }} }}
    }}""")
    res1 = client.execute(mutation_create)
    errs1 = res1.get("draftOrderCreate", {}).get("userErrors", [])
    if errs1:
        raise Exception(f"draftOrderCreate error: {errs1}")
    draft_id = res1["draftOrderCreate"]["draftOrder"]["id"]
    mutation_complete = gql(f"""
    mutation {{
      draftOrderComplete(id: \"{draft_id}\", paymentPending: false) {{ draftOrder {{ order {{ id name }} }} userErrors {{ field message }} }}
    }}""")
    res2 = client.execute(mutation_complete)
    errs2 = res2.get("draftOrderComplete", {}).get("userErrors", [])
    if errs2:
        raise Exception(f"draftOrderComplete error: {errs2}")
    return res2["draftOrderComplete"]["draftOrder"]["order"]["id"]


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value

# 터미널 I/O
if __name__ == "__main__":
    # 1) 스토어 선택
    print("== 스토어 선택 ==")
    for s in stores:
        print(f"{s['key']} -> {s['name']}")
    choice = input("스토어 번호를 입력하세요: ")
    cfg = next((s for s in stores if s['key'] == choice), None)
    if not cfg:
        print("잘못된 선택입니다.")
        sys.exit(1)
    token = get_required_env(cfg["token_env"])
    client = make_client(cfg["name"], token)
    # 2) 국가(주소) 선택
    print("\n== 국가(주소) 목록 ==")
    for idx, addr in enumerate(cfg['addresses'], start=1):
        print(f"{idx} -> {addr['country']} ({addr['firstName']} {addr['lastName']})")
    selections = input("사용할 국가 번호들 (쉼표로 구분): ")
    indices = [int(x.strip())-1 for x in selections.split(',') if x.strip().isdigit()]
    selected_addrs = [cfg['addresses'][i] for i in indices if 0 <= i < len(cfg['addresses'])]
    if not selected_addrs:
        print("유효한 국가를 선택하세요.")
        sys.exit(1)
    # 3) Variants 선택
    print("\n== Variant 목록 ==")
    for vidx, var in enumerate(cfg['variants'], start=1):
        print(f"{vidx} -> {var['gid']} ({var['label']})")
    vsel = input("사용할 Variant 번호들 (쉼표로 구분): ")
    vindices = [int(x.strip())-1 for x in vsel.split(',') if x.strip().isdigit()]
    selected_vars = [cfg['variants'][i] for i in vindices if 0 <= i < len(cfg['variants'])]
    if not selected_vars:
        print("유효한 Variant를 선택하세요.")
        sys.exit(1)
    # 4) 총 생성 주문 개수 입력
    total_count = input("총 생성할 주문 개수: ")
    if not total_count.isdigit() or int(total_count) < 1:
        print("유효한 숫자를 입력하세요.")
        sys.exit(1)
    total_count = int(total_count)
    # 5) 주문 생성
    pool = [(addr, var) for addr in selected_addrs for var in selected_vars]
    print(f"\n=== {cfg['name']}에서 총 {total_count}건 주문 생성 시작 ===")
    created_ids = []
    for idx in range(total_count):
        addr, var = pool[idx % len(pool)]
        addr_name = f"{addr['country']} ({addr['firstName']} {addr['lastName']})"
        try:
            oid = create_and_complete_draft_order(client, var['gid'], addr)
            created_ids.append(oid)
            print(f"{idx+1}/{total_count} - {addr_name} | {var['label']} ({var['gid']}) -> Order ID: {oid}")
        except Exception as e:
            print(f"{idx+1}/{total_count} - Error: {e}")
    print(f"--- 완료: {len(created_ids)}/{total_count} 주문 생성됨 ---")
