import os
from pathlib import Path
from typing import Dict, Any, List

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
stores: List[Dict[str, Any]] = [
    {
        "key": "1",
        "name": "acrossb-stage-bogo-tago-us",
        "token_env": "TOKEN1",
        "variants": [
            {"gid": "gid://shopify/ProductVariant/42384490135588", "label": "valen-au-ttest"},
            {"gid": "gid://shopify/ProductVariant/42388661174308", "label": "valen-zero-usd"},
        ],
        "addresses": [
            {
                "firstName": "Cynthia",
                "lastName": "Torres",
                "address1": "334 John St Apt 4",
                "city": "East Newark",
                "province": "New Jersey",
                "provinceCode": "NJ",
                "country": "United States",
                "countryCode": "US",
                "zip": "07029",
                "phone": "(+1)2017053555",
            },
            {
                "firstName": "valen",
                "lastName": "choi",
                "address1": "182 Pitt Street",
                "city": "Sydney",
                "province": "New South Wales",
                "provinceCode": "NSW",
                "country": "Australia",
                "countryCode": "AU",
                "zip": "2000",
                "phone": "+6112345678",
            },
        ],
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
            {"gid": "gid://shopify/ProductVariant/46359909728433", "label": "set-item-test-2"},
            {"gid": "gid://shopify/ProductVariant/46361282216113", "label": "set-item-test5"},
        ],
        "addresses": [
            {
                "firstName": "Cynthia",
                "lastName": "Torres",
                "address1": "334 John St Apt 4",
                "city": "East Newark",
                "province": "New Jersey",
                "provinceCode": "NJ",
                "country": "United States",
                "countryCode": "US",
                "zip": "07029",
                "phone": "(+1)2017053555",
            },
            {
                "firstName": "タロウ",
                "lastName": "ラクテン",
                "address1": "西小岩4-5-3",
                "city": "江戸川区",
                "province": "東京都",
                "provinceCode": "JP-13",
                "country": "Japan",
                "countryCode": "JP",
                "zip": "133-0057",
                "phone": "090-9800-0502",
            },
            {
                "firstName": "valen",
                "lastName": "choi",
                "address1": "123 Jalan Bukit Bintang",
                "city": "Kuala Lumpur",
                "province": "Kuala Lumpur",
                "provinceCode": "KUL",
                "country": "Malaysia",
                "countryCode": "MY",
                "zip": "50200",
                "phone": "+60 12-345 678",
            },
            {
                "firstName": "valen",
                "lastName": "choi",
                "address1": "Flat 5, 21 King's Road",
                "city": "London",
                "province": "England",
                "provinceCode": "ENG",
                "country": "United Kingdom",
                "countryCode": "GB",
                "zip": "SE25 4EN",
                "phone": "+4412345678",
            },
            {
                "firstName": "Cynthia",
                "lastName": "Torres",
                "address1": "123 Maple Ave Apt 5",
                "city": "Toronto",
                "province": "Ontario",
                "provinceCode": "ON",
                "country": "Canada",
                "countryCode": "CA",
                "zip": "M5H 2N2",
                "phone": "(+1)4165550123",
            },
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
                "phone": "(+886)912345678",
            },
        ],
    },
]

API_VERSION = "2025-07"


def make_client(shop: str, token: str) -> Client:
    """Shopify GraphQL 클라이언트 생성."""
    url = f"https://{shop}.myshopify.com/admin/api/{API_VERSION}/graphql.json"
    transport = RequestsHTTPTransport(
        url=url,
        headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
        verify=True,
        retries=3,
    )
    return Client(transport=transport, fetch_schema_from_transport=False)


def create_and_complete_draft_order(
    client: Client,
    variant_gid: str,
    shipping_address: Dict[str, Any],
) -> str:
    """DraftOrder 생성 후 결제 완료(complete)까지 수행하고 주문 ID를 반환한다."""
    enum_fields = {"countryCode"}

    addr_fields = "\n".join(
        f"{k}: {v}" if k in enum_fields else f'{k}: "{v}"'
        for k, v in shipping_address.items()
    )

    mutation_create = gql(
        f"""
        mutation {{
          draftOrderCreate(input: {{
            email: "valen@acrossb.net",
            lineItems: [{{ variantId: "{variant_gid}", quantity: 1 }}],
            shippingAddress: {{ {addr_fields} }}
          }}) {{
            draftOrder {{ id }}
            userErrors {{ field message }}
          }}
        }}"""
    )

    res1: Dict[str, Any] = client.execute(mutation_create)
    errs1 = res1.get("draftOrderCreate", {}).get("userErrors", [])
    if errs1:
        raise Exception(f"draftOrderCreate error: {errs1}")

    draft_id = res1["draftOrderCreate"]["draftOrder"]["id"]

    mutation_complete = gql(
        f"""
        mutation {{
          draftOrderComplete(id: "{draft_id}", paymentPending: false) {{
            draftOrder {{
              order {{ id name }}
            }}
            userErrors {{ field message }}
          }}
        }}"""
    )

    res2: Dict[str, Any] = client.execute(mutation_complete)
    errs2 = res2.get("draftOrderComplete", {}).get("userErrors", [])
    if errs2:
        raise Exception(f"draftOrderComplete error: {errs2}")

    return res2["draftOrderComplete"]["draftOrder"]["order"]["id"]


def find_address_by_country_code(
    cfg: Dict[str, Any],
    country_code: str,
) -> Dict[str, Any]:
    """스토어 설정에서 countryCode가 일치하는 첫 번째 주소를 찾는다."""
    for addr in cfg["addresses"]:
        if addr.get("countryCode") == country_code:
            return addr
    raise ValueError(f"주소(countryCode={country_code})를 찾을 수 없습니다.")


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def main() -> None:
    # 항상 key == "2" (axb-stage) 스토어 사용
    cfg = next(s for s in stores if s["key"] == "2")
    token = get_required_env(cfg["token_env"])
    client = make_client(cfg["name"], token)

    # 사용할 3개 Variant + 배송 국가 매핑
    target_variants = [
        {
            "gid": "gid://shopify/ProductVariant/46275356688561",
            "label": "set-item-test",
            "countryCode": "US",  # 미국
        },
        {
            "gid": "gid://shopify/ProductVariant/46359909728433",
            "label": "set-item-test-2",
            "countryCode": "CA",  # 캐나다
        },
        {
            "gid": "gid://shopify/ProductVariant/46361282216113",
            "label": "set-item-test5",
            "countryCode": "US",  # 미국
        },
    ]

    total_count = len(target_variants)
    print(f"=== {cfg['name']}에서 총 {total_count}건 주문 생성 시작 ===")

    created_ids: List[str] = []

    for idx, var in enumerate(target_variants, start=1):
        country_code = var["countryCode"]
        addr = find_address_by_country_code(cfg, country_code)
        addr_desc = f"{addr['country']} ({addr['firstName']} {addr['lastName']})"

        try:
            oid = create_and_complete_draft_order(client, var["gid"], addr)
            created_ids.append(oid)
            print(
                f"{idx}/{total_count} - {addr_desc} | "
                f"{var['label']} ({var['gid']}) -> Order ID: {oid}"
            )
        except Exception as exc:  # noqa: BLE001
            print(f"{idx}/{total_count} - Error: {exc}")

    print(f"--- 완료: {len(created_ids)}/{total_count} 주문 생성됨 ---")


if __name__ == "__main__":
    main()
