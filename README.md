<p align="center">
  <img src="https://i.ibb.co/yFxrqPnR/py-banner.png" alt="GramGifts SDK for Python" width="840">
</p>

<h1 align="center">GramGifts SDK for Python</h1>

<p align="center">
  <img alt="SDK version 1.0.1" src="https://img.shields.io/badge/SDK-1.0.1-3776AB">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <a href="https://pypi.org/project/gramgifts/"><img alt="gramgifts" src="https://img.shields.io/badge/PyPI-gramgifts-006DAD?logo=pypi"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-2D8A59"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#api-methods">API methods</a> ·
  <a href="https://gramgifts.org/api-reference">API reference</a>
</p>

The official GramGifts API v1 SDK. Typed sync and async clients backed by pooled HTTPX connections.

## Quick start

Requires Python 3.11+. Install `gramgifts` from its package registry.

```sh
python -m pip install gramgifts
```

Create an application key in **Developer Hub → Developer API** and store it on your server as `GRAMGIFTS_API_KEY`.

```python
from gramgifts import Client

with Client() as api:
    gift = api.get_gift("https://t.me/nft/PlushPepe-1")
    print(gift.data["model"], gift.data["floors"])
```

### Filters and options

Gift methods accept Telegram links, compact IDs, and a collection name plus gift number. Paste the link directly or pass the name and number as shown below. The client validates the input locally and sends the request to your configured API root.

```python
import asyncio

from gramgifts import AsyncClient, GiftReference, RetryOptions


async def main() -> None:
    gift = GiftReference(collection="Plush Pepe", number=1)

    async with AsyncClient(
        timeout=8.0,
        retry=RetryOptions(max_retries=2, base_delay=0.25, max_delay=5.0),
    ) as api:
        result = await api.get_gift(gift, include="listing")
        sales = await api.get_similar_sales(gift, market="telegram", limit=5)
        print(result.meta.freshness, result.headers.credits_remaining, sales.data["items"])


asyncio.run(main())
```

## Configuration

| Setting | Option |
| --- | --- |
| API key | `GRAMGIFTS_API_KEY` or `api_key=` |
| API root | `GRAMGIFTS_BASE_URL` or `base_url=`. Defaults to `https://gramgifts.org/v1` |
| Timeout | `timeout=` in seconds per HTTPX phase |
| Transport | `transport=`, an HTTPX transport |
| Retries | `retry` defaults to false |

### Retries

`retry=True` enables the defaults. Pass a `RetryOptions` instance to set the attempt limit and delays in seconds. The default retry policy allows two additional attempts, starts with a 250 ms delay where the server gives no delay, and skips any `Retry-After` longer than five seconds.

Retries cover HTTP 429 with a valid `Retry-After` and HTTP 502, 503, or 504 when the response explicitly reports zero credits charged. Exhausted credits, charged responses, timeouts, and transport failures are surfaced to the caller.

## Response and errors

Read the result from `data`, use `meta.freshness` to check how current it is, and check `headers.`credits_remaining`` for the remaining credit balance. Decimal prices and raw nano amounts stay as strings to preserve precision.

`ApiError` / `TransportError` distinguish HTTP errors from transport failures. Open any method in your IDE for its purpose and available filters. Use `iter_collections` for lazy collection pagination.

## Bulk gift lookup

Use `get_gifts` to fetch up to ten gifts in one call. Duplicate references count once. Results stay in first-appearance order and include the API error for any gift the server couldn’t return. Each unique gift uses the current gift-details credit rate.

```python
from gramgifts import Client, GiftReference

with Client() as api:
    result = api.get_gifts([
        "https://t.me/nft/PlushPepe-1",
        GiftReference("Resistance Dog", 275),
    ])
    for item in result.data["items"]:
        if item["ok"]:
            print(item["data"]["model"])
        else:
            print(item["slug"], item["error"]["code"])
```

## Control request usage

`iter_listings` and `iter_wallet` yield complete page responses. `iter_collections` yields individual collections. `AsyncClient` offers the same interfaces with `await` and `async for`. Set a page limit to stop before the next request, or set a credit budget to have the API check the remaining allowance before charging each page. The iterator ends when the next page would exceed that budget.

Set the limiter to your account’s requests-per-second allowance and reuse it across clients in the same process. Set `coalesce_requests=True` to share overlapping identical requests on the same client. Cancellation of one async caller does not cancel the shared request for other callers.

```python
from gramgifts import Client, RateLimiter

limiter = RateLimiter(2)
with Client(rate_limiter=limiter, coalesce_requests=True) as api:
    for page in api.iter_listings(collection="Plush Pepe", max_pages=3, max_credits=18):
        print(page.data["items"])
```

## Test your integration

Use `MockTransport`, `mock_success`, and `mock_problem` from `gramgifts.testing` to simulate fresh or stale results, rate limits, and exhausted credits. Use a test key and a mock transport to run your tests locally without using API credits.

```python
from gramgifts import Client
from gramgifts.testing import MockTransport, mock_success

mock = MockTransport(mock_success({"items": []}, stale=True))

with Client("test-key", transport=mock) as api:
    result = api.list_collections()
    print(result.meta.freshness, len(mock.requests))
```

## API methods

| Area | Methods |
| --- | --- |
| Gifts | `get_gift`, `get_gifts`, `get_gift_sales`, `get_similar_sales`, `get_valuation`, `get_liquidity`, `get_population` |
| Collections | `list_collections`, `get_collection_traits`, `get_collection_floors`, `get_floor_history`, `get_collection_sales` |
| Listings | `list_listings` |
| TON | `get_wallet`, `get_transaction` |
| Tickers | `list_tickers`, `get_ticker` |

See the API reference for response schemas, filter values, and plan-dependent credit costs. [GramGifts API reference](https://gramgifts.org/api-reference)

## License

[MIT](LICENSE)
