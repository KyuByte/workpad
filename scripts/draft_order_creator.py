from __future__ import annotations
import os
import sys
from pathlib import Path
from typing import Any, Dict, List
from dotenv import load_dotenv
from gql import Client, gql
from gql.transport.requests import RequestsHTTPTransport

# ------------------------------------------------------------------------------
# Store Config
# ------------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]
# 1) root/.env 2) config/.env 순서로 탐색
candidate_env_paths = [
    ROOT_DIR / ".env",
    ROOT_DIR / "config" / ".env",
]

loaded = False
for env_path in candidate_env_paths:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        loaded = True
        print(f"[INFO] Loaded env file: {env_path}")
        break

if not loaded:
    print("[WARN] .env file not found in root or config directory")

stores: List[Dict[str, Any]] = [
    {
        "key": "1",
        "name": "acrossb-stage-bogo-tago-us",
        "token_env": "TOKEN1",
        "variants": [
            {
                "gid": "gid://shopify/ProductVariant/42384490135588",
                "label": "valen-au-ttest",
            },
            {
                "gid": "gid://shopify/ProductVariant/42388661174308",
                "label": "valen-zero-usd",
            },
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
            {
                "gid": "gid://shopify/ProductVariant/45370177093809",
                "label": "new valen test",
            },
            {
                "gid": "gid://shopify/ProductVariant/45437169172657",
                "label": "valen-qwe123-test",
            },
            {
                "gid": "gid://shopify/ProductVariant/45370177093809",
                "label": "new valen test",
            },
            {
                "gid": "gid://shopify/ProductVariant/45503898714289",
                "label": "valen-us",
            },
            {
                "gid": "gid://shopify/ProductVariant/46275356688561",
                "label": "set-item-test",
            },
            {
                "gid": "gid://shopify/ProductVariant/46072448745649",
                "label": "beautyofjoseon-sku-test",
            },
            {
                "gid": "gid://shopify/ProductVariant/46359909728433",
                "label": "set-item-test-2",  # 캐나다
            },
            {
                "gid": "gid://shopify/ProductVariant/46361282216113",
                "label": "set-item-test5",
            },
            {
                "gid": "gid://shopify/ProductVariant/46434533671089",
                "label": "valen-excluding-set3",
            },
            {
                "gid": "gid://shopify/ProductVariant/46521239994545",
                "label": "set-item-test7",
            },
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

# ------------------------------------------------------------------------------
# GraphQL Client
# ------------------------------------------------------------------------------

API_VERSION = "2025-07"


def make_client(shop: str, token: str) -> Client:
    """Create a Shopify GraphQL client."""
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
    """Create a draft order and complete it.

    Args:
        client: GraphQL client instance.
        variant_gid: ProductVariant GID.
        shipping_address: Shopify-compatible shipping address dict.

    Returns:
        Created order GID.
    """
    enum_fields = {"countryCode"}
    addr_fields = "\n".join(
        f"{key}: {value}" if key in enum_fields else f'{key}: "{value}"'
        for key, value in shipping_address.items()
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
        }}
        """
    )

    res1 = client.execute(mutation_create)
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
        }}
        """
    )

    res2 = client.execute(mutation_complete)
    errs2 = res2.get("draftOrderComplete", {}).get("userErrors", [])
    if errs2:
        raise Exception(f"draftOrderComplete error: {errs2}")

    return res2["draftOrderComplete"]["draftOrder"]["order"]["id"]


# ------------------------------------------------------------------------------
# Helper Functions
# ------------------------------------------------------------------------------


def get_store_by_name(name: str) -> Dict[str, Any]:
    """Return store config by store name."""
    for store in stores:
        if store["name"] == name:
            return store
    raise ValueError(f"Store not found: {name}")


def get_variant_by_label(
    variants: List[Dict[str, Any]],
    label: str,
) -> Dict[str, Any]:
    """Return variant dict by label."""
    for variant in variants:
        if variant.get("label") == label:
            return variant
    raise ValueError(f"Variant not found: {label}")


def get_address_by_country_code(
    addresses: List[Dict[str, Any]],
    country_code: str,
) -> Dict[str, Any]:
    """Return address dict by country code."""
    for addr in addresses:
        if addr.get("countryCode") == country_code:
            return addr
    raise ValueError(f"Address for country code not found: {country_code}")


# ------------------------------------------------------------------------------
# Main Logic (자동 주문 생성)
# ------------------------------------------------------------------------------

# 생성 플랜:
# 1) set-item-test-2 x1, CA
# 2) set-item-test5   x1, US
# 3) set-item-test    x1, US
# 4) valen-excluding-set3 x1, US
# 5) set-item-test7 x1, valen-sku, US
ORDER_PLAN = [
    {"variant_label": "set-item-test-2", "country_code": "CA"},
    {"variant_label": "set-item-test5", "country_code": "US"},
    {"variant_label": "set-item-test", "country_code": "US"},
    {"variant_label": "valen-excluding-set3", "country_code": "US"},
    {"variant_label": "set-item-test7", "country_code": "US"}
]

def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value

def main() -> None:
    """Automatically create a fixed set of orders in axb-stage."""
    try:
        cfg = get_store_by_name("axb-stage")
        token = get_required_env(cfg["token_env"])
    except ValueError as exc:
        print(f"[FATAL] {exc}")
        sys.exit(1)

    client = make_client(cfg["name"], token)

    print(f"=== {cfg['name']}에서 자동 주문 생성 시작 ===")
    print("플랜:")
    for idx, plan in enumerate(ORDER_PLAN, start=1):
        print(
            f"  {idx}. variant='{plan['variant_label']}', "
            f"countryCode='{plan['country_code']}'",
        )

    created_ids: List[str] = []
    total_count = len(ORDER_PLAN)

    print(f"\n총 {total_count}건 주문 생성 시도...\n")

    for idx, plan in enumerate(ORDER_PLAN, start=1):
        variant_label = plan["variant_label"]
        country_code = plan["country_code"]

        try:
            variant = get_variant_by_label(cfg["variants"], variant_label)
            addr = get_address_by_country_code(cfg["addresses"], country_code)

            addr_name = f"{addr['country']} ({addr['firstName']} {addr['lastName']})"
            order_id = create_and_complete_draft_order(
                client=client,
                variant_gid=variant["gid"],
                shipping_address=addr,
            )
            created_ids.append(order_id)

            print(
                f"[OK] {idx}/{total_count} - {addr_name} | "
                f"{variant_label} ({variant['gid']}) -> Order ID: {order_id}",
            )
        except Exception as exc:
            print(f"[ERROR] {idx}/{total_count} - plan={plan} - {exc}")

    print(f"\n--- 완료: {len(created_ids)}/{total_count} 주문 생성됨 ---")
    if created_ids:
        print("생성된 Order IDs:")
        for oid in created_ids:
            print(f"  - {oid}")

def run_auto_orders() -> list[str]:
    """pytest 등에서 import해서 주문 생성 실행할 때 사용."""
    return main()

if __name__ == "__main__":
    main()
