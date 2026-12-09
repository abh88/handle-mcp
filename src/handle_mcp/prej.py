"""Optional chain-level price source using the documented Prej REST API."""

from __future__ import annotations

import os
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from handle_mcp.stores import StoreError

BASE_URL = "https://api.prej.app"
CHAINS = {"netto": "Netto", "lidl": "Lidl", "minkobmand": "Min Købmand"}
KEY_ENV = "HANDLE_PREJ_API_KEY"
DK = ZoneInfo("Europe/Copenhagen")


def _money(value: Any) -> str | None:
    if type(value) is not int or value < 0:
        return None
    return f"{Decimal(value) / 100:.2f}"


def _day(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _count(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _row(product: dict, price: dict, today: str, as_of: str | None) -> dict:
    seen = _day(price.get("last_seen_date"))
    starts = _day(price.get("offer_starts"))
    ends = _day(price.get("offer_ends"))
    deal = price.get("multi_buy")
    multi = None
    if isinstance(deal, dict):
        quantity = _count(deal.get("quantity"))
        total = _money(deal.get("price"))
        if quantity is not None and quantity >= 2 and total is not None:
            multi = {"quantity": quantity, "total_dkk": total}
    chain_gtins = price.get("chain_gtins")
    return {
        "product_id": product.get("id") if type(product.get("id")) is int else None,
        "name": _text(product.get("name")),
        "brand": _text(product.get("brand")),
        "chain": price["chain_slug"],
        "chain_name": CHAINS[price["chain_slug"]],
        "pack": _text(price.get("quantity_label")),
        "quantity": price.get("quantity") if type(price.get("quantity")) in (int, float) else None,
        "unit": _text(price.get("unit")),
        "price_dkk": _money(price.get("price")),
        "unit_price_dkk": _money(price.get("unit_price")),
        "unit_price_label": _text(price.get("unit_price_label")),
        "chain_gtins": [x for x in chain_gtins if isinstance(x, str) and x.isdigit()]
        if isinstance(chain_gtins, list)
        else [],
        "chain_gtins_source": _text(price.get("chain_gtins_source")),
        "ai_matched": price.get("ai_matched") if type(price.get("ai_matched")) is bool else None,
        "price_source": _text(price.get("source")),
        "last_seen_date": seen,
        "fresh_today": seen == today and as_of == today,
        "is_offer": price.get("is_offer") if type(price.get("is_offer")) is bool else None,
        "offer_starts": starts,
        "offer_ends": ends,
        "offer_outside_window": bool((starts and starts > today) or (ends and ends < today)),
        "offer_dates_complete": bool(starts and ends),
        "multi_buy": multi,
        "local_availability": None,
        "membership_conditions": None,
    }


async def search(
    query: str = "",
    *,
    chain: str | None = None,
    offers_only: bool = False,
    page: int = 1,
    limit: int = 20,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict:
    """One bounded request; no automatic pagination, retries, or dataset mirroring."""
    query = query.strip()
    if len(query) > 200 or (not query and not chain):
        raise StoreError("Angiv en søgning på højst 200 tegn eller en butik.")
    if chain is not None and chain not in CHAINS:
        raise StoreError("Vælg netto, lidl eller minkobmand.")
    if not 1 <= page <= 1000 or not 1 <= limit <= 50:
        raise StoreError("Side skal være 1-1000 og antal 1-50.")
    key = os.environ.get(KEY_ENV, "").strip()
    if not key.startswith("prej_") or not key.isascii() or not key.isprintable():
        raise StoreError(f"Prej kræver en personlig API-nøgle i {KEY_ENV}.")

    params: dict[str, Any] = {
        "page": page,
        "limit": limit,
        "exclude_border_trade": 1,
        "grocery": 1,
    }
    if query:
        params["q"] = query
    if chain:
        params["chain"] = chain
    if offers_only:
        params["on_offer"] = 1

    try:
        async with httpx.AsyncClient(
            base_url=BASE_URL,
            headers={"Authorization": f"Bearer {key}"},
            timeout=10,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            response = await client.get("/v1/products", params=params)
    except httpx.HTTPError:
        raise StoreError("Prej kunne ikke kontaktes.") from None

    status = response.status_code
    if status in (401, 403):
        raise StoreError("Prej afviste API-adgangen. Kontrollér din personlige nøgle.")
    if status == 429:
        raise StoreError("Prejs kvote eller minutgrænse er nået. Ingen automatisk gentagelse.")
    if status != 200:
        raise StoreError(f"Prej svarede med HTTP {status}.")
    try:
        data = response.json()
    except ValueError:
        raise StoreError("Prej returnerede ugyldige data.") from None
    if not isinstance(data, dict) or not isinstance(data.get("products"), list):
        raise StoreError("Prej returnerede et ukendt dataformat.")

    as_of = _day(data.get("as_of"))
    # Use Danish calendar dates even when the host runs in another time zone.
    today = datetime.now(DK).date().isoformat()
    rows = []
    dropped = 0
    for product in data["products"]:
        if not isinstance(product, dict) or not isinstance(product.get("prices"), list):
            dropped += 1
            continue
        for price in product["prices"]:
            if not isinstance(price, dict) or not isinstance(price.get("chain_slug"), str):
                dropped += 1
                continue
            slug = price["chain_slug"]
            if slug not in CHAINS or (chain is not None and slug != chain):
                continue
            if offers_only and price.get("is_offer") is not True:
                continue
            rows.append(_row(product, price, today, as_of))
    remaining = response.headers.get("X-RateLimit-Remaining-Day", "")
    return {
        "source": "Data fra Prej",
        "source_url": "https://prej.dk",
        "as_of": as_of,
        "checked_on": today,
        "page": page,
        "provider_total": _count(data.get("total")),
        "provider_page_size": len(data["products"]),
        "remaining_daily_calls": (
            int(remaining) if remaining.isascii() and remaining.isdigit() else None
        ),
        "rows": rows,
        "malformed_entries": dropped,
        "complete_basket": False,
        "note": (
            "Kædepriser, ikke lokal lagerstatus. Resultatet er kun en side af søgningen. "
            "Tjek pakning, dato og eventuelle medlemsvilkår; manglende pris er ikke gratis."
        ),
    }
