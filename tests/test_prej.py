"""Synthetic API contract examples; no captured provider data or live calls."""

import httpx
import pytest

from handle_mcp import prej
from handle_mcp.stores import StoreError


def fixture():
    return {
        "as_of": "2026-09-11",
        "total": 1,
        "products": [
            {
                "id": 1,
                "name": "Testprodukt",
                "quantity_label": "1 kg",
                "gtins": ["1111111111111"],
                "prices": [
                    {
                        "chain_slug": "netto",
                        "price": 1295,
                        "unit_price": 2590,
                        "quantity_label": "500 g",
                        "chain_gtins": ["2222222222222"],
                        "chain_gtins_source": "chain",
                        "last_seen_date": "2026-09-11",
                        "is_offer": True,
                        "offer_ends": "2026-09-11",
                        "multi_buy": {"quantity": 2, "price": 2000, "price_each": 1000},
                    },
                    {"chain_slug": "lidl", "price": None, "is_offer": False},
                    {"chain_slug": "minkobmand", "price": 1495, "is_offer": False},
                    {"chain_slug": "bilka", "price": 100},
                ],
            }
        ],
    }


async def test_search_filters_and_preserves_chain_specific_prices(monkeypatch):
    monkeypatch.setenv(prej.KEY_ENV, "prej_test_only")
    requests = []

    def handler(request):
        requests.append(request)
        assert request.url.host == "api.prej.app"
        assert request.url.path == "/v1/products"
        assert request.headers["Authorization"] == "Bearer prej_test_only"
        assert request.url.params["q"] == "mælk"
        return httpx.Response(200, json=fixture(), headers={"X-RateLimit-Remaining-Day": "24"})

    result = await prej.search("mælk", transport=httpx.MockTransport(handler))
    assert len(requests) == 1
    assert result["as_of"] == "2026-09-11"
    assert result["remaining_daily_calls"] == 24
    assert not result["complete_basket"]
    rows = result["rows"]
    assert [row["chain"] for row in rows] == ["netto", "lidl", "minkobmand"]
    assert rows[0]["price_dkk"] == "12.95"
    assert rows[0]["unit_price_dkk"] == "25.90"
    assert rows[0]["pack"] == "500 g"
    assert rows[0]["chain_gtins"] == ["2222222222222"]
    assert rows[0]["multi_buy"] == {"quantity": 2, "total_dkk": "20.00"}
    assert rows[0]["offer_dates_complete"] is False
    assert rows[1]["price_dkk"] is None
    assert all(row["local_availability"] is None for row in rows)


async def test_offer_filter_is_chain_specific(monkeypatch):
    monkeypatch.setenv(prej.KEY_ENV, "prej_test_only")

    def handler(request):
        assert request.url.params["chain"] == "netto"
        assert request.url.params["on_offer"] == "1"
        return httpx.Response(200, json=fixture())

    result = await prej.search(
        chain="netto", offers_only=True, transport=httpx.MockTransport(handler)
    )
    assert [row["chain"] for row in result["rows"]] == ["netto"]


@pytest.mark.parametrize("status", [302, 401, 403, 429, 500])
async def test_errors_never_retry_or_echo_provider_body(monkeypatch, status):
    monkeypatch.setenv(prej.KEY_ENV, "prej_test_only")
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status, json={"error": "secret-provider-body"}, headers={"Location": "https://evil.test"}
        )

    with pytest.raises(StoreError) as err:
        await prej.search("mælk", transport=httpx.MockTransport(handler))
    assert len(calls) == 1
    assert "secret-provider-body" not in str(err.value)
    assert "prej_test_only" not in str(err.value)


async def test_missing_key_fails_before_network(monkeypatch):
    monkeypatch.delenv(prej.KEY_ENV, raising=False)

    def handler(request):
        pytest.fail("No network request without a key")

    with pytest.raises(StoreError, match=prej.KEY_ENV):
        await prej.search("mælk", transport=httpx.MockTransport(handler))


async def test_malformed_data_fails_closed(monkeypatch):
    monkeypatch.setenv(prej.KEY_ENV, "prej_test_only")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"products": None}))
    with pytest.raises(StoreError, match="dataformat"):
        await prej.search("mælk", transport=transport)


@pytest.mark.parametrize("value", [None, -1, True, 12.5, "1295"])
def test_invalid_money_is_unknown(value):
    assert prej._money(value) is None
