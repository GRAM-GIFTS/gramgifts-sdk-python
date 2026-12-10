from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import httpx

from gramgifts import (
    ApiError,
    AsyncClient,
    Client,
    GiftReference,
    RetryOptions,
    TransportError,
    normalize_gift_slug,
)

SPEC = json.loads((Path(__file__).parents[1] / "spec/openapi.json").read_text(encoding="utf-8"))
METHODS = {
    "gift": "get_gift",
    "collections": "list_collections",
    "traits": "get_collection_traits",
    "floors": "get_collection_floors",
    "floorHistory": "get_floor_history",
    "giftSales": "get_gift_sales",
    "similarSales": "get_similar_sales",
    "collectionSales": "get_collection_sales",
    "listings": "list_listings",
    "valuation": "get_valuation",
    "liquidity": "get_liquidity",
    "population": "get_population",
    "wallet": "get_wallet",
    "transaction": "get_transaction",
    "tickers": "list_tickers",
    "ticker": "get_ticker",
}
BASE = "https://example.test/custom/v1"
KEY = "test-key"
META = {
    "requestId": "test-request",
    "checkedAt": 1,
    "sourceTime": None,
    "freshness": "stale",
    "partial": True,
}


def operations():
    for path, path_item in SPEC["paths"].items():
        operation = path_item["get"]
        if operation["operationId"] == "batchGifts":
            continue
        arguments = []
        for parameter in operation["parameters"]:
            if parameter["in"] == "path":
                argument = parameter["schema"]["example"]
                arguments.append(argument)
                value = argument.lower() if parameter["name"] == "slug" else argument
                path = path.replace("{" + parameter["name"] + "}", quote(value, safe=""))
        example = operation["responses"]["200"]["content"]["application/json"]["examples"]
        yield METHODS[operation["operationId"]], arguments, path, example["illustrative"]["value"]


def fixture_transport(expected_path, example):
    def respond(request):
        assert request.method == "GET"
        assert str(request.url) == BASE + expected_path
        assert request.headers["authorization"] == "Bearer " + KEY
        return httpx.Response(
            200,
            json=example,
            headers={
                "X-Request-Id": "test-request",
                "X-RateLimit-Limit": "15",
                "X-API-Credits-Charged": "3",
                "X-API-Credits-Remaining": "0",
            },
        )

    return httpx.MockTransport(respond)


class GiftReferenceTests(unittest.TestCase):
    def test_supported_inputs(self):
        inputs = (
            "ExampleGift-410",
            "examplegift410",
            "  Example Gift #00410  ",
            "Example_Gift_410",
            "T.ME/NFT/Example%20Gift-410",
            "https://t.me/nft/ExampleGift-410/?from=app#details",
            "https://telegram.me/nft/ExampleGift-410",
            GiftReference("Example Gift", 410),
        )
        for value in inputs:
            with self.subTest(value=value):
                self.assertEqual(normalize_gift_slug(value), "examplegift-410")
        self.assertEqual(normalize_gift_slug("Gift2026-12"), "gift2026-12")
        self.assertEqual(normalize_gift_slug("Collector’s Gift #12"), "collectorsgift-12")

    def test_invalid_inputs(self):
        for value in (
            "",
            "410",
            "ExampleGift",
            "ExampleGift-0",
            "ExampleGift--410",
            "ExampleGift-0000000001",
            "ExampleGift-4.1",
            "ExampleGift４１０",
            "https://t.me.example.com/nft/ExampleGift-410",
            "https://t.me@other.test/nft/ExampleGift-410",
            "https://t.me/nft/test%2FExampleGift-410",
            "https://t.me/nft/Example%0AGift-410",
            "https://t.me/nft/ExampleGift-410/more",
            GiftReference("../Example Gift", 410),
            GiftReference("A" * 65, 410),
            GiftReference("Example Gift", 1_000_000_000),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_gift_slug(value)

    def test_every_gift_route(self):
        calls = []

        def respond(request):
            calls.append(request.url.raw_path)
            return httpx.Response(200, json={"data": {"ok": True}, "meta": META})

        slug = "https://t.me/nft/ExampleGift-410?source=test"
        with Client(KEY, base_url=BASE, transport=httpx.MockTransport(respond)) as api:
            api.get_gift(slug, include="listing")
            api.get_gift_sales(GiftReference("Example Gift", 410), limit=3)
            api.get_similar_sales("examplegift410", market="telegram")
            api.get_valuation(slug)
            api.get_liquidity(slug)
            api.get_population(slug)
            with self.assertRaises(ValueError):
                api.get_gift("https://another.test/nft/ExampleGift-410")
        gift = b"/custom/v1/gifts/examplegift-410"
        self.assertEqual(
            calls,
            [
                gift + b"?include=listing",
                gift + b"/sales?limit=3",
                gift + b"/similar-sales?market=telegram",
                gift + b"/valuation",
                gift + b"/liquidity",
                gift + b"/population",
            ],
        )


class ClientTests(unittest.TestCase):
    def test_all_operations(self):
        for method, arguments, path, example in operations():
            with self.subTest(method=method):
                with Client(
                    KEY, base_url=BASE + "/", transport=fixture_transport(path, example)
                ) as api:
                    result = getattr(api, method)(*arguments)
                self.assertEqual(result.data, example["data"])
                self.assertEqual(result.meta.request_id, example["meta"]["requestId"])
                self.assertEqual(result.meta.freshness, example["meta"]["freshness"])
                self.assertEqual(result.headers.credits_remaining, 0)
                self.assertEqual(result.headers.credits_charged, 3)

    def test_configuration_and_encoding(self):
        requests = []

        def respond(request):
            requests.append(request)
            return httpx.Response(200, json={"data": {"ok": True}, "meta": META})

        with patch.dict("os.environ", {"GRAMGIFTS_API_KEY": KEY, "GRAMGIFTS_BASE_URL": BASE}):
            with Client(transport=httpx.MockTransport(respond)) as api:
                api.get_collection_sales("Gift & Gift", models=["Bright Blue", "Red"], limit=3)
                api.get_transaction("a+b/c=")
                with self.assertRaises(ValueError):
                    api.get_gift("..")
        self.assertIn(b"Gift%20%26%20Gift/sales", requests[0].url.raw_path)
        self.assertEqual(requests[0].url.params["models"], "Bright Blue,Red")
        self.assertTrue(requests[1].url.raw_path.endswith(b"/a%2Bb%2Fc%3D"))
        for base in ("http://example.test", "https://user@example.test/v1", BASE + "?a=1"):
            with self.assertRaises(ValueError):
                Client(KEY, base_url=base)
        with self.assertRaises(ValueError):
            Client("invalid\r\n")

    def test_problem_details_and_redirects(self):
        requests = []

        def respond(request):
            requests.append(request)
            if len(requests) == 1:
                return httpx.Response(
                    429,
                    json={"code": "rate_limited", "detail": f"Key {KEY}", "requestId": "trace"},
                    headers={"Retry-After": "9"},
                )
            return httpx.Response(302, headers={"Location": "https://another.test/"})

        with Client(KEY, transport=httpx.MockTransport(respond)) as api:
            with self.assertRaises(ApiError) as error:
                api.list_collections()
            self.assertEqual(error.exception.status, 429)
            self.assertEqual(error.exception.code, "rate_limited")
            self.assertEqual(error.exception.headers.retry_after_seconds, 9)
            self.assertEqual(error.exception.headers.request_id, "trace")
            self.assertNotIn(KEY, str(error.exception))
            self.assertEqual(len(requests), 1)
            with self.assertRaises(ApiError) as redirect:
                api.list_collections()
            self.assertEqual(redirect.exception.status, 302)
            self.assertEqual(len(requests), 2)

    def test_transport_failures(self):
        def timeout(request):
            raise httpx.ReadTimeout("transport error", request=request)

        def response(request):
            return httpx.Response(200, json={"data": [], "meta": META})

        def oversized(request):
            return httpx.Response(200, content=b" " * (8 * 1024 * 1024 + 1))

        for handler, code in (
            (timeout, "timeout"),
            (response, "invalid_response"),
            (oversized, "invalid_response"),
        ):
            with self.subTest(code=code):
                with Client(KEY, transport=httpx.MockTransport(handler)) as api:
                    with self.assertRaises(TransportError) as error:
                        api.list_collections()
                self.assertEqual(error.exception.code, code)

    def test_pagination(self):
        def respond(request):
            offset = int(request.url.params["offset"])
            data = {"items": [{"offset": offset}], "nextOffset": 2 if offset == 0 else None}
            return httpx.Response(200, json={"data": data, "meta": META})

        with Client(KEY, transport=httpx.MockTransport(respond)) as api:
            self.assertEqual(list(api.iter_collections(limit=2)), [{"offset": 0}, {"offset": 2}])


class AsyncClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_gift_reference_with_async_client(self):
        example = {"data": {"ok": True}, "meta": META}
        path = "/gifts/examplegift-410"
        async with AsyncClient(
            KEY, base_url=BASE, transport=fixture_transport(path, example)
        ) as api:
            result = await api.get_gift(GiftReference("Example Gift", 410))
        self.assertEqual(result.data, example["data"])

    async def test_all_operations(self):
        for method, arguments, path, example in operations():
            with self.subTest(method=method):
                async with AsyncClient(
                    KEY, base_url=BASE, transport=fixture_transport(path, example)
                ) as api:
                    result = await getattr(api, method)(*arguments)
                self.assertEqual(result.data, example["data"])
                self.assertEqual(result.meta.partial, example["meta"]["partial"])
                self.assertEqual(result.headers.rate_limit, 15)

    async def test_pagination_rejects_nonadvancing_offset(self):
        def respond(request):
            return httpx.Response(200, json={"data": {"items": [], "nextOffset": 0}, "meta": META})

        async with AsyncClient(KEY, transport=httpx.MockTransport(respond)) as api:
            with self.assertRaises(TransportError) as error:
                async for _ in api.iter_collections():
                    self.fail("Expected no collections.")
        self.assertEqual(error.exception.code, "invalid_response")


class RetryTests(unittest.TestCase):
    def test_retries_are_opt_in_and_respect_limits(self):
        cases = [
            (False, 429, {"Retry-After": "0"}, "rate_limited", 1),
            (True, 429, {"Retry-After": "0"}, "rate_limited", 2),
            (True, 429, {"Retry-After": "0"}, "credits_exhausted", 1),
            (True, 429, {"Retry-After": "120"}, "rate_limited", 1),
            (True, 429, {}, "rate_limited", 1),
            (True, 503, {"Retry-After": "0"}, "temporarily_unavailable", 1),
            (True, 503, {"X-API-Credits-Charged": "1"}, "temporarily_unavailable", 1),
            (
                RetryOptions(base_delay=0),
                503,
                {"X-API-Credits-Charged": "0"},
                "temporarily_unavailable",
                2,
            ),
        ]
        for retry, status, headers, code, expected in cases:
            with self.subTest(retry=retry, status=status, headers=headers, code=code):
                attempts = []

                def respond(request):
                    attempts.append(request)
                    if len(attempts) > 1:
                        return httpx.Response(200, json={"data": {"ok": True}, "meta": META})
                    return httpx.Response(status, headers=headers, json={"code": code})

                with Client(KEY, retry=retry, transport=httpx.MockTransport(respond)) as api:
                    if expected == 1:
                        with self.assertRaises(ApiError):
                            api.list_collections()
                    else:
                        self.assertEqual(api.list_collections().data["ok"], True)
                self.assertEqual(len(attempts), expected)


class AsyncRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_waits_and_stops_at_attempt_limit(self):
        calls = []

        def respond(request):
            calls.append(request)
            return httpx.Response(429, headers={"Retry-After": "1"})

        with patch("gramgifts.client.async_sleep") as wait:
            async with AsyncClient(
                KEY, retry=RetryOptions(max_retries=1), transport=httpx.MockTransport(respond)
            ) as api:
                with self.assertRaises(ApiError):
                    await api.list_collections()
        wait.assert_awaited_once_with(1)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
