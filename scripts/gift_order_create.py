from __future__ import annotations

import json
import os
import re
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import islice
from typing import (
    Any,
    Dict,
    Iterable,
    List,
    Literal,
    Optional,
    Sequence,
    TypedDict,
)

try:
    # Python 3.11+
    from typing import NotRequired
except ImportError:
    # Python 3.8~3.10 호환
    from typing_extensions import NotRequired  # type: ignore

import boto3
from botocore.client import BaseClient
import botocore
from botocore.config import Config


# =============================
# 공통 유틸
# =============================
def uuid4_str() -> str:
    return str(uuid.uuid4())


# =============================
# 아이템 타입
# =============================
class ItemPayload(TypedDict, total=False):
    allocatedOrderDiscountAmount: NotRequired[float]
    allocatedOtherDiscountAmount: NotRequired[float]
    cost: float
    countryCodeOfOrigin: str
    discountAmount: NotRequired[float]
    fulfillmentId: NotRequired[str]
    hscode: str
    intangible: bool
    itemId: str
    itemName: str
    itemPrice: float
    listingId: NotRequired[str]
    listPrice: float
    masterMatched: bool
    options: list
    orderDiscountReflectedPrice: NotRequired[float]
    parentProductId: NotRequired[str]
    productCategory: str
    sellingPrice: NotRequired[float]
    shippingTitle: str
    shippingTitleByLanguage: dict
    sku: str
    storeUnits: int
    storeItemId: NotRequired[str]
    tags: str
    tax: NotRequired[float]
    units: int
    url: str
    variantId: NotRequired[str]
    weight: float
    unitOfWeight: NotRequired[str]


# =============================
# (참고) 개별 아이템 빌더
# =============================
def build_item_from_sku(*, sku: str, j: int, price: float) -> ItemPayload:
    item_id = f"{sku}-{uuid4_str()}"
    return {
        "allocatedOrderDiscountAmount": 0,
        "allocatedOtherDiscountAmount": 0,
        "cost": max(price, 1.0) if price == 0 else price,
        "countryCodeOfOrigin": "",
        "discountAmount": 0,
        "fulfillmentId": item_id,
        "hscode": "780110",
        "intangible": False,
        "itemId": item_id,
        "itemName": sku,
        "itemPrice": price,
        "listingId": item_id,
        "listPrice": price,
        "masterMatched": True,
        "options": [],
        "orderDiscountReflectedPrice": price,
        "parentProductId": item_id,
        "productCategory": "",
        "sellingPrice": price,
        "shippingTitle": sku,
        "shippingTitleByLanguage": {},
        "sku": sku,
        "storeUnits": 1,
        "tags": "",
        "tax": 0,
        "units": 1,
        "url": "",
        "variantId": item_id,
        "weight": 0,
    }


# =============================
# (참고) 비그룹 방식
# =============================
def build_items_from_skus(
    *,
    skus: Sequence[str],
    price_map: Optional[Dict[str, float]] = None,
) -> List[ItemPayload]:
    if not skus:
        raise ValueError("skus must be a non-empty sequence")
    items: List[ItemPayload] = []
    for j, sku in enumerate(skus):
        if price_map and sku in price_map:
            price = float(price_map[sku])
        else:
            price = 19.88 if j == 0 else 0.0
        items.append(build_item_from_sku(sku=sku, j=j, price=price))
    return items


# =============================
# 그룹 방식: 같은 SKU를 units로 묶기
# =============================
def build_grouped_items_from_skus(
    *,
    skus: Sequence[str],
    price_map: Optional[Dict[str, float]] = None,
    default_unit_price: float = 19.88,
    store_item_id: str = "919815133",
) -> List[ItemPayload]:
    """
    같은 SKU를 묶어 아이템 1개 + units=N 으로 만든다.
    - 합계는 itemPrice * units 이므로, 모든 유닛에 동일 단가 적용.
    - SKU별 단가는 price_map이 우선. 없으면 default_unit_price.
    - store_item_id는 storeItemId 필드에 그대로 들어간다.
    """
    if not skus:
        raise ValueError("skus must be a non-empty sequence")

    counts = Counter(skus)
    items: List[ItemPayload] = []

    for j, (sku, qty) in enumerate(counts.items()):
        if price_map and sku in price_map:
            unit_price = float(price_map[sku])
        else:
            unit_price = default_unit_price

        item_id = f"{sku}-{uuid4_str()}"
        items.append(
            {
                "allocatedOrderDiscountAmount": 0,
                "allocatedOtherDiscountAmount": 0,
                "cost": max(unit_price, 1.0)
                if unit_price == 0
                else unit_price,
                "storeItemId": store_item_id,
                "countryCodeOfOrigin": "",
                "discountAmount": 0,
                "fulfillmentId": item_id,
                "hscode": "780110",
                "intangible": False,
                "itemId": item_id,
                "itemName": sku,
                "itemPrice": unit_price,
                "listingId": item_id,
                "listPrice": unit_price,
                "masterMatched": True,
                "options": [],
                "orderDiscountReflectedPrice": unit_price,
                "parentProductId": item_id,
                "productCategory": "",
                "sellingPrice": unit_price,
                "shippingTitle": sku,
                "shippingTitleByLanguage": {},
                "sku": sku,
                "storeUnits": qty,
                "tags": "",
                "tax": 0,
                "units": qty,
                "url": "",
                "variantId": item_id,
                "weight": 0,
            }
        )
    return items


# =============================
# 국가/주소/통화
# =============================
COUNTRY_ADDRESSES: Dict[str, Dict[str, Any]] = {
    "US": {
        "address1": "184 Porters Lane Rd",
        "address2": "",
        "city": "Rocky Point",
        "country": "United States",
        "countryCode": "US",
        "postalCode": "28457",
        "recipient": {
            "firstName": "Nick",
            "lastName": "Kowalski",
            "phone": "+1-202-555-0100",
            "email": "test@example.com",
        },
        "state": "North Carolina",
        "stateCode": "NC",
    },
    "JP": {
        "address1": "豊平6条3丁目6-30",
        "address2": "",
        "city": "札幌市豊平区",
        "country": "Japan",
        "countryCode": "JP",
        "postalCode": "062-0906",
        "recipient": {
            "firstName": "大井風奈",
            "firstNamePhoneticSymbols": "オオイ　フウナ",
            "phone": "+81-080-1487-6715",
            "email": "test@example.com",
        },
        "state": "北海道",
        "stateCode": "JP-01",
    },
    "CA": {
        "address1": "123 Maple St",
        "address2": "",
        "city": "Toronto",
        "country": "Canada",
        "countryCode": "CA",
        "postalCode": "M4B 1B3",
        "recipient": {
            "firstName": "James",
            "lastName": "Smith",
            "phone": "+1-416-555-9876",
            "email": "ca@example.com",
        },
        "state": "Ontario",
        "stateCode": "ON",
    },
    "UK": {
        "address1": "10 Downing Street",
        "address2": "",
        "city": "London",
        "country": "United Kingdom",
        "countryCode": "GB",
        "postalCode": "SW1A 2AA",
        "recipient": {
            "firstName": "Oliver",
            "lastName": "Brown",
            "phone": "+44-20-7946-0018",
            "email": "uk@example.com",
        },
        "state": "England",
        "stateCode": "ENG",
    },
    "NL": {
        "address1": "Trompetstraat 81",
        "address2": "",
        "city": "Delft",
        "country": "Netherlands",
        "countryCode": "NL",
        "postalCode": "2611 KM",
        "recipient": {
            "firstName": "Anna",
            "lastName": "de Jong",
            "phone": "+31629333809",
            "email": "nl@example.com",
        },
        "state": "",
        "stateCode": "",
    },
    "CR": {
        "address1": (
            "Guanacaste, Carrillo, Sardinal, "
            "sucursal playas del coco"
        ),
        "address2": "",
        "city": "Playas del Coco",
        "country": "Costa Rica",
        "countryCode": "CR",
        "postalCode": "50503",
        "recipient": {
            "firstName": "Ashley Aneidy Ortiz Alanis",
            "lastName": "",
            "phone": "50670031046",
            "email": "cr@example.com",
        },
        "state": "Guanacaste Province",
        "stateCode": "G",
    },
    "DE": {
        "address1": "Obere Bergstrasse 7",
        "address2": "",
        "city": "Dresden",
        "country": "Germany",
        "countryCode": "DE",
        "postalCode": "01156",
        "recipient": {
            "firstName": "Sebastian",
            "lastName": "",
            "phone": "+4916092777294",
            "email": "de@example.com",
        },
        "state": "",
        "stateCode": "",
    },
    "CH": {
        "address1": "4, Avenue de la Gare",
        "address2": "",
        "city": "Echallens",
        "country": "Switzerland",
        "countryCode": "CH",
        "postalCode": "1040",
        "recipient": {
            "firstName": "Oliver",
            "lastName": "Brown",
            "phone": "+44-20-7946-0018",
            "email": "ch@example.com",
        },
        "state": "",
        "stateCode": "",
    },
}

COUNTRY_CURRENCIES: Dict[str, str] = {
    "US": "USD",
    "JP": "JPY",
    "CA": "CAD",
    "UK": "GBP",
    "NL": "EUR",
    "CR": "CRC",
    "DE": "EUR",
    "CH": "USD",
}


def build_address(country_code: str) -> Dict[str, Any]:
    code = country_code.upper()
    if code not in COUNTRY_ADDRESSES:
        raise ValueError(f"지원하지 않는 국가 코드: {code}")
    base = COUNTRY_ADDRESSES[code]
    return {"billing": base, "shipping": base}


def currency_for(country_code: str) -> str:
    code = country_code.upper()
    try:
        return COUNTRY_CURRENCIES[code]
    except KeyError as exc:
        raise ValueError(f"지원하지 않는 국가 코드: {code}") from exc


# =============================
# 주문 페이로드
# =============================
def make_order_enveloped(
    *,
    i: int,
    customer_id: str,
    store_id: str,
    channel: str,
    sku_id: str,
    region: str,
    account: str,
    country_code: Literal["US", "JP", "CA", "UK", "NL", "CR", "DE", "CH"],
    items: Optional[List[Dict[str, Any]]] = None,
    items_count: int = 1,
    item_skus: Optional[Sequence[str]] = None,
    price_map: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    now_ms = int(now_utc.timestamp() * 1000)
    order_id = uuid4_str()
    order_name = now_utc.strftime("%Y%m%d-%H%M%S-%f") + f"-{i:05d}"

    addr = build_address(country_code)
    ccy = currency_for(country_code)

    # 아이템 구성
    if items is not None:
        items_built = items
    elif item_skus:
        items_built = build_items_from_skus(skus=item_skus, price_map=price_map)
    else:
        if items_count < 1:
            raise ValueError("items_count must be >= 1")
        auto_skus = [f"{sku_id}-{j + 1:02d}" for j in range(items_count)]
        items_built = build_items_from_skus(skus=auto_skus, price_map=price_map)

    total_price = sum(
        (it.get("itemPrice", 0) or 0) * int(it.get("units", 1) or 1)
        for it in items_built
    )

    return {
        "version": "0",
        "id": f"c4886aca-2340-954d-4ad2-eec03ff{i:05d}",
        "detail-type": "event-bus-message",
        "source": "event-bus@wellington",
        "account": account,
        "time": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "region": region,
        "resources": [],
        "detail": {
            "type": "acrossb/v1",
            "traceId": f"event-bus/scheduler@test@wellington-{i}",
            "topic": "orders/sync",
            "data": {
                "customerId": customer_id,
                "order": {
                    "orderId": order_id,
                    "orderName": order_name,
                    "orderCreatedAt": now_ms,
                    "orderStatus": "PAID",
                    "channel": channel,
                    "payments": [{"method": "etc", "paidAt": now_ms}],
                    "fulfillmentStatus": "UNFULFILLED",
                    "consumer": {
                        "firstName": f"Valen {i + 1}",
                        "phone": "81-08011450935",
                        "email": f"test{i + 1}@example.com",
                    },
                    "price": {"totalPrice": total_price, "currency": ccy},
                    "items": items_built,
                    "customFields": {},
                    "address": addr,
                    "rawData": [
                        f"dfcc9466-cf7c-41f6-a97f-7218bf6bb9b{i}",
                    ],
                    "customerId": customer_id,
                    "storeId": store_id,
                    "storeUpdatedAt": now_ms - 10_000_000,
                    "syncedAt": now_ms,
                    "hash": (
                        f"3db2e66f386aece456a15539fcbb748bf2d6894{i}"
                    ),
                },
            },
        },
    }


# =============================
# SQS 유틸
# =============================
@dataclass(frozen=True)
class SqsEndpoint:
    region: str
    queue_url: str


def make_session(region: str, profile: Optional[str]) -> boto3.Session:
    return boto3.Session(profile_name=profile, region_name=region)


def sqs_client(session: boto3.Session) -> BaseClient:
    return session.client(
        "sqs",
        config=Config(retries={"max_attempts": 5, "mode": "standard"}),
    )


def whoami(session: boto3.Session) -> str:
    sts = session.client("sts")
    ident = sts.get_caller_identity()
    return f"arn={ident.get('Arn')} account={ident.get('Account')}"


def get_queue_attrs(client: BaseClient, queue_url: str) -> Dict[str, Any]:
    return client.get_queue_attributes(
        QueueUrl=queue_url,
        AttributeNames=["All"],
    )["Attributes"]


def print_queue_state(client: BaseClient, queue_url: str, *, label: str) -> None:
    attrs = get_queue_attrs(client, queue_url)
    print(
        f"[{label}] Visible={attrs.get('ApproximateNumberOfMessages')} | "
        f"Inflight={attrs.get('ApproximateNumberOfMessagesNotVisible')} | "
        f"VisTimeout={attrs.get('VisibilityTimeout')}s"
    )


# =============================
# SKU:수량 파서 (CLI 입력용)
# =============================
def parse_sku_qty_map(raw: str) -> Dict[str, int]:
    """
    예:
        "SKU_A:2"
        "SKU_A:2, SKU_B:3"
    """
    result: Dict[str, int] = {}

    if not raw.strip():
        return result

    parts = [p.strip() for p in raw.split(",") if p.strip()]

    for part in parts:
        if ":" not in part:
            raise ValueError(
                f"':'가 없는 항목입니다: '{part}' (예: sku1:2, sku2:3)"
            )
        sku_part, qty_part = part.split(":", 1)
        sku = sku_part.strip()
        if not sku:
            raise ValueError(f"빈 SKU 입니다: '{part}'")
        try:
            qty = int(qty_part.strip())
        except ValueError as exc:
            raise ValueError(f"수량이 숫자가 아닙니다: '{part}'") from exc
        if qty < 1:
            raise ValueError(f"수량은 1 이상이어야 합니다: '{part}'")
        result[sku] = qty

    return result


# =============================
# 전송 엔진: Batch + ThreadPool + Retry
# =============================
def _chunked(
    iterable: Iterable[Dict[str, Any]],
    size: int,
) -> Iterable[List[Dict[str, Any]]]:
    it = iter(iterable)
    while True:
        chunk = list(islice(it, size))
        if not chunk:
            break
        yield chunk


def _send_batch_once(
    client: BaseClient,
    queue_url: str,
    entries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return client.send_message_batch(QueueUrl=queue_url, Entries=entries)


def _send_batch_with_retry(
    client: BaseClient,
    queue_url: str,
    entries: List[Dict[str, Any]],
    *,
    max_attempts: int = 5,
    base_backoff: float = 0.2,
) -> None:
    attempt = 1
    pending = entries
    while True:
        resp = _send_batch_once(client, queue_url, pending)
        failed = resp.get("Failed", [])
        if not failed:
            return

        for f in failed:
            print(
                "⚠️ Batch item failed: "
                f"Id={f.get('Id')} Code={f.get('Code')} "
                f"SenderFault={f.get('SenderFault')} "
                f"Msg={f.get('Message')}"
            )

        if attempt >= max_attempts:
            raise RuntimeError(
                "send_message_batch failed after "
                f"{max_attempts} attempts; remaining={len(failed)}"
            )

        failed_ids = {f["Id"] for f in failed}
        pending = [e for e in pending if e["Id"] in failed_ids]
        time.sleep(base_backoff * (2 ** (attempt - 1)))
        attempt += 1


def send_many_fast(
    client: BaseClient,
    queue_url: str,
    *,
    total_count: int,
    batch_size: int = 10,
    concurrency: int = 64,
    country_code: Literal[
        "US",
        "JP",
        "CA",
        "UK",
        "NL",
        "CR",
        "DE",
        "CH",
    ] = "US",
    store_item_id: str = "919815133",
    item_qty_map: Optional[Dict[str, int]] = None,
) -> None:
    """많은 메시지를 빠르게 보낸다 (배치+동시성)."""
    if not (1 <= batch_size <= 10):
        raise ValueError("batch_size must be 1~10 (SQS 제한)")
    if not item_qty_map:
        raise ValueError(
            "item_qty_map 이 비어 있습니다. SKU:수량 을 한 개 이상 입력해주세요."
        )

    start = time.time()

    combine = True
    price_map_env: Optional[Dict[str, float]] = None

    print(
        "SKU/수량 설정:",
        ", ".join(f"{sku}×{qty}" for sku, qty in item_qty_map.items()),
        f"(combine={combine}, storeItemId={store_item_id})",
    )

    expanded_skus: List[str] = []
    for sku_key, qty in item_qty_map.items():
        if qty < 1:
            continue
        expanded_skus.extend([sku_key] * qty)

    if combine:
        items_for_order = build_grouped_items_from_skus(
            skus=expanded_skus,
            price_map=price_map_env,
            default_unit_price=2790,
            store_item_id=store_item_id,
        )
    else:
        items_for_order = build_items_from_skus(
            skus=expanded_skus,
            price_map=price_map_env,
        )

    def iter_entries() -> Iterable[Dict[str, Any]]:
        for i in range(total_count):
            body = make_order_enveloped(
                i=i,
                customer_id="bogo",
                store_id="qoo10-jp",
                channel="",
                sku_id="",
                region="ap-northeast-2",
                account="402132443968",
                country_code=country_code,
                items=items_for_order,
            )
            yield {
                "Id": str(i % batch_size),
                "MessageBody": json.dumps(
                    body,
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                "MessageAttributes": {
                    "contentType": {
                        "DataType": "String",
                        "StringValue": "application/json",
                    },
                },
            }

    batches = list(_chunked(iter_entries(), batch_size))

    sent_batches = 0
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [
            pool.submit(
                _send_batch_with_retry,
                client,
                queue_url,
                batch,
            )
            for batch in batches
        ]
        for fut in as_completed(futures):
            fut.result()
            sent_batches += 1
            if sent_batches % 100 == 0 or sent_batches == len(batches):
                print(
                    f"Progress: {sent_batches}/{len(batches)} "
                    f"batches (~{sent_batches * batch_size} msgs)"
                )

    elapsed = time.time() - start
    print(
        "Done: "
        f"{total_count} messages in {elapsed:.2f}s "
        f"(batch={batch_size}, concurrency={concurrency}, "
        f"country={country_code})"
    )

def run_all_orders():
    """
    외부에서 호출할 때 사용되는 API.
    실행 즉시 7개의 주문 세트를 자동으로 생성한다.
    """
    REGION = os.getenv("AWS_REGION", "ap-northeast-2")
    AWS_PROFILE = os.getenv("AWS_PROFILE", "axb-stage-general")

    endpoint = SqsEndpoint(
        region=REGION,
        queue_url="https://sqs.ap-northeast-2.amazonaws.com/402132443968/StoreOrder",
    )

    session = make_session(endpoint.region, AWS_PROFILE)
    client = sqs_client(session)

    print("===== run_all_orders() 호출됨 — 7개 주문 자동 생성 시작 =====")
    print("현재 프로파일:", AWS_PROFILE)
    print("→", whoami(session))
    print_queue_state(client, endpoint.queue_url, label="before send")

    ORDER_TASKS = [
        {
            "store_item_id": "919815133",
            "item_qty_map": {"18660032_19422071_mini03": 2},
            "total": 150,
        },
        {
            "store_item_id": "919815133",
            "item_qty_map": {
                "18660032_19422071_mini03": 2,
                "valen-sku": 2,
            },
            "total": 150,
        },
        {
            "store_item_id": "919815133",
            "item_qty_map": {"18660032_19422071_mini03": 2},
            "total": 200,
        },
        {
            "store_item_id": "992932285",
            "item_qty_map": {"18660032_19422081_mini03": 1},
            "total": 300,
        },
        {
            "store_item_id": "992932285",
            "item_qty_map": {
                "18660032_19422081_mini03": 1,
                "valen-sku": 1,
            },
            "total": 300,
        },
        {
            "store_item_id": "992932285",
            "item_qty_map": {"18660032_19422081_mini03": 1},
            "total": 400,
        },
        {
            "store_item_id": "992932285",
            "item_qty_map": {"18660032_19422091_mini03": 1},
            "total": 300,
        },
    ]

    for idx, task in enumerate(ORDER_TASKS, start=1):
        print(f"\n===== [{idx}/7] 주문 생성 시작 =====")
        print(
            f"storeItemId={task['store_item_id']}, "
            f"items={task['item_qty_map']}, "
            f"total={task['total']}"
        )

        send_many_fast(
            client=client,
            queue_url=endpoint.queue_url,
            total_count=task["total"],
            batch_size=10,
            concurrency=64,
            country_code="JP",
            store_item_id=task["store_item_id"],
            item_qty_map=task["item_qty_map"],
        )

        print(f"===== [{idx}/7] 주문 생성 완료 =====\n")

    print_queue_state(client, endpoint.queue_url, label="after send")
    print("\n🎉 run_all_orders() — 모든 7개 주문 생성 완료!")


