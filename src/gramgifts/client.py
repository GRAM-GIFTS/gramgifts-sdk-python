from __future__ import annotations

from asyncio import sleep as async_sleep
from collections.abc import AsyncIterator, Iterator, Sequence
from time import sleep
from types import TracebackType
from typing import Literal, TypedDict, Unpack, cast

import httpx

from ._controls import AsyncFlights, Flights, PageBudget, RateLimiter
from ._gift import GiftInput, normalize_gift_slug
from ._http import QueryValue, append_chunk, config, parse_response, query_params, segment
from ._response import ApiError, ApiResponse, TransportError
from ._retry import RetryOptions, retry_delay, retry_policy
from ._version import __version__
from .models import (
    BatchGiftsData,
    CollectionSalesData,
    CollectionsData,
    CollectionsDataItemsItem as CollectionsItemsItem,
    FloorHistoryData,
    FloorsData,
    GiftData,
    GiftSalesData,
    LiquidityData,
    ListingsData,
    PopulationData,
    SimilarSalesData,
    TickerData,
    TickersData,
    TraitsData,
    TransactionData,
    ValuationData,
    WalletData,
)


class ListingFilters(TypedDict, total=False):
    collection: str
    markets: str | Sequence[str]
    models: str | Sequence[str]
    backdrops: str | Sequence[str]
    symbols: str | Sequence[str]
    min_price: str
    max_price: str
    number: int
    sort: Literal["price_asc", "price_desc", "number_asc", "number_desc", "discount"]


def _collection_page(
    data: CollectionsData, offset: int
) -> tuple[list[CollectionsItemsItem], int | None]:
    items = data.get("items")
    if (
        not isinstance(items, list)
        or not all(isinstance(item, dict) for item in items)
        or "nextOffset" not in data
    ):
        raise TransportError("invalid_response", "The API returned an invalid collections page.")
    next_offset = data["nextOffset"]
    if next_offset is not None and (type(next_offset) is not int or next_offset <= offset):
        raise TransportError(
            "invalid_response", "The API returned a non-advancing collection offset."
        )
    return items, next_offset


class Client:
    """Synchronous client for the GramGifts API v1.

    API key and API root default to GRAMGIFTS_API_KEY and GRAMGIFTS_BASE_URL.
    timeout is in seconds per HTTPX phase. Set retry=True or pass RetryOptions
    to enable bounded retries. Use as a context manager to close connections.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
        retry: bool | RetryOptions = False,
        rate_limiter: RateLimiter | None = None,
        coalesce_requests: bool = False,
    ) -> None:
        self._key, self._base_url, timeout = config(api_key, base_url, timeout)
        self._retry = retry_policy(retry)
        self._limiter = rate_limiter
        self._flights = Flights() if coalesce_requests else None
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
            trust_env=False,
            headers={
                "Accept": "application/json, application/problem+json",
                "Authorization": f"Bearer {self._key}",
                "User-Agent": f"gramgifts-python/{__version__}",
            },
        )

    @property
    def base_url(self) -> str:
        return self._base_url

    def __enter__(self) -> Client:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _get(self, path: str, **query: QueryValue) -> ApiResponse[object]:
        parameters = query_params(query)
        if self._flights is None:
            return self._send(path, parameters)
        key = (path, tuple(sorted(parameters.items())))
        return self._flights.run(key, lambda: self._send(path, parameters))

    def _send(self, path: str, parameters: dict[str, str]) -> ApiResponse[object]:
        attempt = 0
        while True:
            if self._limiter is not None:
                self._limiter.wait()
            try:
                return self._request(path, parameters)
            except ApiError as error:
                delay = retry_delay(error, attempt, self._retry)
                if delay is None:
                    raise
            if delay:
                sleep(delay)
            attempt += 1

    def _request(self, path: str, parameters: dict[str, str]) -> ApiResponse[object]:
        try:
            with self._client.stream("GET", self.base_url + path, params=parameters) as response:
                body = bytearray()
                for chunk in response.iter_bytes():
                    append_chunk(body, chunk)
                return parse_response(response, body, self._key)
        except httpx.TimeoutException:
            raise TransportError("timeout", "The GramGifts API request timed out.") from None
        except httpx.RequestError:
            raise TransportError("network", "The GramGifts API request failed.") from None

    def get_gift(
        self,
        slug: GiftInput,
        *,
        include: Literal["listing"] | None = None,
    ) -> ApiResponse[GiftData]:
        """Get a gift’s attributes, images, and floor comparisons. Set include to listing to add active listings."""
        return cast(
            ApiResponse[GiftData],
            self._get(f"/gifts/{normalize_gift_slug(slug)}", include=include),
        )

    def get_gifts(
        self,
        gifts: Sequence[GiftInput],
        *,
        include: Literal["listing"] | None = None,
        max_credits: int | None = None,
    ) -> ApiResponse[BatchGiftsData]:
        """Fetch up to ten unique gifts in one API call, in first-input order."""
        if isinstance(gifts, str) or not 1 <= len(gifts) <= 10:
            raise ValueError("Provide one to ten gift references.")
        slugs = list(dict.fromkeys(normalize_gift_slug(gift) for gift in gifts))
        return cast(
            ApiResponse[BatchGiftsData],
            self._get("/gifts/batch", slugs=slugs, include=include, max_credits=max_credits),
        )

    def list_collections(
        self,
        *,
        q: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> ApiResponse[CollectionsData]:
        """List gift collections. Filter by name and use limit and offset to page through results."""
        return cast(
            ApiResponse[CollectionsData],
            self._get("/collections", q=q, limit=limit, offset=offset),
        )

    def get_collection_traits(
        self,
        collection: str,
    ) -> ApiResponse[TraitsData]:
        """List the models, backdrops, and symbols in a collection, with available rarity and asset metadata."""
        return cast(
            ApiResponse[TraitsData],
            self._get(f"/collections/{segment(collection)}/traits"),
        )

    def get_collection_floors(
        self,
        collection: str,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        model: str | None = None,
        backdrop: str | None = None,
        symbol: str | None = None,
    ) -> ApiResponse[FloorsData]:
        """Get floor prices for a collection or selected traits. Pass a market to scope the results."""
        return cast(
            ApiResponse[FloorsData],
            self._get(
                f"/collections/{segment(collection)}/floors",
                market=market,
                model=model,
                backdrop=backdrop,
                symbol=symbol,
            ),
        )

    def get_floor_history(
        self,
        collection: str,
        *,
        range: Literal["24h", "7d", "30d"] | None = None,
    ) -> ApiResponse[FloorHistoryData]:
        """Get recorded floor-price points for a collection over the requested time range."""
        return cast(
            ApiResponse[FloorHistoryData],
            self._get(f"/collections/{segment(collection)}/floor-history", range=range),
        )

    def get_gift_sales(
        self,
        slug: GiftInput,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        limit: int | None = None,
    ) -> ApiResponse[GiftSalesData]:
        """Get recorded sales of this exact numbered gift, optionally scoped to a marketplace."""
        return cast(
            ApiResponse[GiftSalesData],
            self._get(f"/gifts/{normalize_gift_slug(slug)}/sales", market=market, limit=limit),
        )

    def get_similar_sales(
        self,
        slug: GiftInput,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        limit: int | None = None,
    ) -> ApiResponse[SimilarSalesData]:
        """Get sales of comparable gifts. The response includes the matching criteria used by the API."""
        return cast(
            ApiResponse[SimilarSalesData],
            self._get(
                f"/gifts/{normalize_gift_slug(slug)}/similar-sales", market=market, limit=limit
            ),
        )

    def get_collection_sales(
        self,
        collection: str,
        *,
        models: str | Sequence[str] | None = None,
        backdrops: str | Sequence[str] | None = None,
        symbols: str | Sequence[str] | None = None,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        number: int | None = None,
        sort: Literal["date", "price"] | None = None,
        limit: int | None = None,
    ) -> ApiResponse[CollectionSalesData]:
        """Find recorded sales in a collection with optional trait, market, number, sort, and limit filters."""
        return cast(
            ApiResponse[CollectionSalesData],
            self._get(
                f"/collections/{segment(collection)}/sales",
                models=models,
                backdrops=backdrops,
                symbols=symbols,
                market=market,
                number=number,
                sort=sort,
                limit=limit,
            ),
        )

    def list_listings(
        self,
        *,
        collection: str | None = None,
        markets: str | Sequence[str] | None = None,
        models: str | Sequence[str] | None = None,
        backdrops: str | Sequence[str] | None = None,
        symbols: str | Sequence[str] | None = None,
        min_price: str | None = None,
        max_price: str | None = None,
        number: int | None = None,
        page: int | None = None,
        sort: Literal["price_asc", "price_desc", "number_asc", "number_desc", "discount"]
        | None = None,
    ) -> ApiResponse[ListingsData]:
        """List active offers by collection, traits, markets, and price bounds. Pass prices as decimal strings."""
        return cast(
            ApiResponse[ListingsData],
            self._get(
                "/listings",
                collection=collection,
                markets=markets,
                models=models,
                backdrops=backdrops,
                symbols=symbols,
                min_price=min_price,
                max_price=max_price,
                number=number,
                page=page,
                sort=sort,
            ),
        )

    def get_valuation(
        self,
        slug: GiftInput,
    ) -> ApiResponse[ValuationData]:
        """Get the estimated value range and confidence for a gift using available comparable sales."""
        return cast(
            ApiResponse[ValuationData],
            self._get(f"/gifts/{normalize_gift_slug(slug)}/valuation"),
        )

    def get_liquidity(
        self,
        slug: GiftInput,
    ) -> ApiResponse[LiquidityData]:
        """Get observed sales activity, active supply, and liquidity metrics for a gift."""
        return cast(
            ApiResponse[LiquidityData],
            self._get(f"/gifts/{normalize_gift_slug(slug)}/liquidity"),
        )

    def get_population(
        self,
        slug: GiftInput,
    ) -> ApiResponse[PopulationData]:
        """Get the observed population of gifts matching the requested gift’s traits."""
        return cast(
            ApiResponse[PopulationData],
            self._get(f"/gifts/{normalize_gift_slug(slug)}/population"),
        )

    def get_wallet(
        self,
        address: str,
        *,
        limit: int | None = None,
        offset: int | None = None,
    ) -> ApiResponse[WalletData]:
        """Read a TON wallet’s balances and available transaction and asset sections."""
        return cast(
            ApiResponse[WalletData],
            self._get(f"/ton/wallets/{segment(address)}", limit=limit, offset=offset),
        )

    def get_transaction(
        self,
        hash: str,
    ) -> ApiResponse[TransactionData]:
        """Get TON transaction details, including status, fees, and inbound and outbound messages."""
        return cast(
            ApiResponse[TransactionData],
            self._get(f"/ton/transactions/{segment(hash)}"),
        )

    def list_tickers(
        self,
        *,
        symbols: str | Sequence[str] | None = None,
    ) -> ApiResponse[TickersData]:
        """List current ticker summaries. Optionally select the symbols to return."""
        return cast(
            ApiResponse[TickersData],
            self._get("/tickers", symbols=symbols),
        )

    def get_ticker(
        self,
        symbol: str,
        *,
        unit: Literal["USD", "IRT", "RUB", "TRY"] | None = None,
    ) -> ApiResponse[TickerData]:
        """Get price and market details for a single ticker in the selected quote currency."""
        return cast(
            ApiResponse[TickerData],
            self._get(f"/tickers/{segment(symbol)}", unit=unit),
        )

    def iter_listings(
        self,
        *,
        page: int = 1,
        max_pages: int = 10,
        max_credits: int | None = None,
        **filters: Unpack[ListingFilters],
    ) -> Iterator[ApiResponse[ListingsData]]:
        """Yield listing pages and their metadata, honoring the optional credit budget."""
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and page <= 100:
            result = cast(
                ApiResponse[ListingsData] | None,
                self._page("/listings", budget, page=page, **filters),
            )
            if result is None:
                return
            if result.data.get("page") != page or not isinstance(result.data.get("items"), list):
                raise TransportError(
                    "invalid_response", "The API returned an invalid listings page."
                )
            yield result
            if result.data.get("deeper") is not True or not result.data["items"]:
                return
            page += 1

    def iter_wallet(
        self,
        address: str,
        *,
        limit: int = 10,
        offset: int = 0,
        max_pages: int = 10,
        max_credits: int | None = None,
    ) -> Iterator[ApiResponse[WalletData]]:
        """Yield wallet pages until the available sections are shorter than the page size."""
        if not 1 <= limit <= 50:
            raise ValueError("Wallet limit must be from 1 to 50.")
        path = "/ton/wallets/" + segment(address)
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and offset <= 10_000:
            result = cast(
                ApiResponse[WalletData] | None,
                self._page(path, budget, limit=limit, offset=offset),
            )
            if result is None:
                return
            data = result.data
            if data.get("offset") != offset or data.get("limit") != limit:
                raise TransportError("invalid_response", "The API returned an invalid wallet page.")
            yield result
            if not any(
                isinstance(section, list) and len(section) >= limit
                for section in (data.get("transactions"), data.get("nfts"), data.get("jettons"))
            ):
                return
            offset += limit

    def _page(
        self, path: str, budget: PageBudget, **query: QueryValue
    ) -> ApiResponse[object] | None:
        try:
            result = self._get(path, max_credits=budget.remaining, **query)
        except ApiError as error:
            if budget.rejects(error):
                return None
            raise
        budget.accept(result.headers)
        return result

    def iter_collections(
        self,
        *,
        q: str | None = None,
        limit: int | None = None,
        offset: int = 0,
        max_pages: int | None = None,
        max_credits: int | None = None,
    ) -> Iterator[CollectionsItemsItem]:
        """Yield collections lazily within the optional page and credit limits."""
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and offset <= 20_000:
            result = cast(
                ApiResponse[CollectionsData] | None,
                self._page("/collections", budget, q=q, limit=limit, offset=offset),
            )
            if result is None:
                return
            items, next_offset = _collection_page(result.data, offset)
            for item in items:
                yield item
            if next_offset is None:
                return
            offset = next_offset


class AsyncClient:
    """Asynchronous client for the GramGifts API v1.

    API key and API root default to GRAMGIFTS_API_KEY and GRAMGIFTS_BASE_URL.
    timeout is in seconds per HTTPX phase. Set retry=True or pass RetryOptions
    to enable bounded retries. Use as an async context manager to close connections.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
        retry: bool | RetryOptions = False,
        rate_limiter: RateLimiter | None = None,
        coalesce_requests: bool = False,
    ) -> None:
        self._key, self._base_url, timeout = config(api_key, base_url, timeout)
        self._retry = retry_policy(retry)
        self._limiter = rate_limiter
        self._flights = AsyncFlights() if coalesce_requests else None
        self._client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
            trust_env=False,
            headers={
                "Accept": "application/json, application/problem+json",
                "Authorization": f"Bearer {self._key}",
                "User-Agent": f"gramgifts-python/{__version__}",
            },
        )

    @property
    def base_url(self) -> str:
        return self._base_url

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str, **query: QueryValue) -> ApiResponse[object]:
        parameters = query_params(query)
        if self._flights is None:
            return await self._send(path, parameters)
        key = (path, tuple(sorted(parameters.items())))
        return await self._flights.run(key, lambda: self._send(path, parameters))

    async def _send(self, path: str, parameters: dict[str, str]) -> ApiResponse[object]:
        attempt = 0
        while True:
            if self._limiter is not None:
                await self._limiter.wait_async()
            try:
                return await self._request(path, parameters)
            except ApiError as error:
                delay = retry_delay(error, attempt, self._retry)
                if delay is None:
                    raise
            await async_sleep(delay)
            attempt += 1

    async def _request(self, path: str, parameters: dict[str, str]) -> ApiResponse[object]:
        try:
            async with self._client.stream(
                "GET", self.base_url + path, params=parameters
            ) as response:
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    append_chunk(body, chunk)
                return parse_response(response, body, self._key)
        except httpx.TimeoutException:
            raise TransportError("timeout", "The GramGifts API request timed out.") from None
        except httpx.RequestError:
            raise TransportError("network", "The GramGifts API request failed.") from None

    async def get_gift(
        self,
        slug: GiftInput,
        *,
        include: Literal["listing"] | None = None,
    ) -> ApiResponse[GiftData]:
        """Get a gift’s attributes, images, and floor comparisons. Set include to listing to add active listings."""
        return cast(
            ApiResponse[GiftData],
            await self._get(f"/gifts/{normalize_gift_slug(slug)}", include=include),
        )

    async def get_gifts(
        self,
        gifts: Sequence[GiftInput],
        *,
        include: Literal["listing"] | None = None,
        max_credits: int | None = None,
    ) -> ApiResponse[BatchGiftsData]:
        """Fetch up to ten unique gifts in one API call, in first-input order."""
        if isinstance(gifts, str) or not 1 <= len(gifts) <= 10:
            raise ValueError("Provide one to ten gift references.")
        slugs = list(dict.fromkeys(normalize_gift_slug(gift) for gift in gifts))
        return cast(
            ApiResponse[BatchGiftsData],
            await self._get("/gifts/batch", slugs=slugs, include=include, max_credits=max_credits),
        )

    async def list_collections(
        self,
        *,
        q: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> ApiResponse[CollectionsData]:
        """List gift collections. Filter by name and use limit and offset to page through results."""
        return cast(
            ApiResponse[CollectionsData],
            await self._get("/collections", q=q, limit=limit, offset=offset),
        )

    async def get_collection_traits(
        self,
        collection: str,
    ) -> ApiResponse[TraitsData]:
        """List the models, backdrops, and symbols in a collection, with available rarity and asset metadata."""
        return cast(
            ApiResponse[TraitsData],
            await self._get(f"/collections/{segment(collection)}/traits"),
        )

    async def get_collection_floors(
        self,
        collection: str,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        model: str | None = None,
        backdrop: str | None = None,
        symbol: str | None = None,
    ) -> ApiResponse[FloorsData]:
        """Get floor prices for a collection or selected traits. Pass a market to scope the results."""
        return cast(
            ApiResponse[FloorsData],
            await self._get(
                f"/collections/{segment(collection)}/floors",
                market=market,
                model=model,
                backdrop=backdrop,
                symbol=symbol,
            ),
        )

    async def get_floor_history(
        self,
        collection: str,
        *,
        range: Literal["24h", "7d", "30d"] | None = None,
    ) -> ApiResponse[FloorHistoryData]:
        """Get recorded floor-price points for a collection over the requested time range."""
        return cast(
            ApiResponse[FloorHistoryData],
            await self._get(f"/collections/{segment(collection)}/floor-history", range=range),
        )

    async def get_gift_sales(
        self,
        slug: GiftInput,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        limit: int | None = None,
    ) -> ApiResponse[GiftSalesData]:
        """Get recorded sales of this exact numbered gift, optionally scoped to a marketplace."""
        return cast(
            ApiResponse[GiftSalesData],
            await self._get(
                f"/gifts/{normalize_gift_slug(slug)}/sales", market=market, limit=limit
            ),
        )

    async def get_similar_sales(
        self,
        slug: GiftInput,
        *,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        limit: int | None = None,
    ) -> ApiResponse[SimilarSalesData]:
        """Get sales of comparable gifts. The response includes the matching criteria used by the API."""
        return cast(
            ApiResponse[SimilarSalesData],
            await self._get(
                f"/gifts/{normalize_gift_slug(slug)}/similar-sales", market=market, limit=limit
            ),
        )

    async def get_collection_sales(
        self,
        collection: str,
        *,
        models: str | Sequence[str] | None = None,
        backdrops: str | Sequence[str] | None = None,
        symbols: str | Sequence[str] | None = None,
        market: Literal["telegram", "portals", "mrkt", "tonnel", "getgems", "fragment", "marketapp"]
        | None = None,
        number: int | None = None,
        sort: Literal["date", "price"] | None = None,
        limit: int | None = None,
    ) -> ApiResponse[CollectionSalesData]:
        """Find recorded sales in a collection with optional trait, market, number, sort, and limit filters."""
        return cast(
            ApiResponse[CollectionSalesData],
            await self._get(
                f"/collections/{segment(collection)}/sales",
                models=models,
                backdrops=backdrops,
                symbols=symbols,
                market=market,
                number=number,
                sort=sort,
                limit=limit,
            ),
        )

    async def list_listings(
        self,
        *,
        collection: str | None = None,
        markets: str | Sequence[str] | None = None,
        models: str | Sequence[str] | None = None,
        backdrops: str | Sequence[str] | None = None,
        symbols: str | Sequence[str] | None = None,
        min_price: str | None = None,
        max_price: str | None = None,
        number: int | None = None,
        page: int | None = None,
        sort: Literal["price_asc", "price_desc", "number_asc", "number_desc", "discount"]
        | None = None,
    ) -> ApiResponse[ListingsData]:
        """List active offers by collection, traits, markets, and price bounds. Pass prices as decimal strings."""
        return cast(
            ApiResponse[ListingsData],
            await self._get(
                "/listings",
                collection=collection,
                markets=markets,
                models=models,
                backdrops=backdrops,
                symbols=symbols,
                min_price=min_price,
                max_price=max_price,
                number=number,
                page=page,
                sort=sort,
            ),
        )

    async def get_valuation(
        self,
        slug: GiftInput,
    ) -> ApiResponse[ValuationData]:
        """Get the estimated value range and confidence for a gift using available comparable sales."""
        return cast(
            ApiResponse[ValuationData],
            await self._get(f"/gifts/{normalize_gift_slug(slug)}/valuation"),
        )

    async def get_liquidity(
        self,
        slug: GiftInput,
    ) -> ApiResponse[LiquidityData]:
        """Get observed sales activity, active supply, and liquidity metrics for a gift."""
        return cast(
            ApiResponse[LiquidityData],
            await self._get(f"/gifts/{normalize_gift_slug(slug)}/liquidity"),
        )

    async def get_population(
        self,
        slug: GiftInput,
    ) -> ApiResponse[PopulationData]:
        """Get the observed population of gifts matching the requested gift’s traits."""
        return cast(
            ApiResponse[PopulationData],
            await self._get(f"/gifts/{normalize_gift_slug(slug)}/population"),
        )

    async def get_wallet(
        self,
        address: str,
        *,
        limit: int | None = None,
        offset: int | None = None,
    ) -> ApiResponse[WalletData]:
        """Read a TON wallet’s balances and available transaction and asset sections."""
        return cast(
            ApiResponse[WalletData],
            await self._get(f"/ton/wallets/{segment(address)}", limit=limit, offset=offset),
        )

    async def get_transaction(
        self,
        hash: str,
    ) -> ApiResponse[TransactionData]:
        """Get TON transaction details, including status, fees, and inbound and outbound messages."""
        return cast(
            ApiResponse[TransactionData],
            await self._get(f"/ton/transactions/{segment(hash)}"),
        )

    async def list_tickers(
        self,
        *,
        symbols: str | Sequence[str] | None = None,
    ) -> ApiResponse[TickersData]:
        """List current ticker summaries. Optionally select the symbols to return."""
        return cast(
            ApiResponse[TickersData],
            await self._get("/tickers", symbols=symbols),
        )

    async def get_ticker(
        self,
        symbol: str,
        *,
        unit: Literal["USD", "IRT", "RUB", "TRY"] | None = None,
    ) -> ApiResponse[TickerData]:
        """Get price and market details for a single ticker in the selected quote currency."""
        return cast(
            ApiResponse[TickerData],
            await self._get(f"/tickers/{segment(symbol)}", unit=unit),
        )

    async def iter_listings(
        self,
        *,
        page: int = 1,
        max_pages: int = 10,
        max_credits: int | None = None,
        **filters: Unpack[ListingFilters],
    ) -> AsyncIterator[ApiResponse[ListingsData]]:
        """Yield listing pages and their metadata, honoring the optional credit budget."""
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and page <= 100:
            result = cast(
                ApiResponse[ListingsData] | None,
                await self._page("/listings", budget, page=page, **filters),
            )
            if result is None:
                return
            if result.data.get("page") != page or not isinstance(result.data.get("items"), list):
                raise TransportError(
                    "invalid_response", "The API returned an invalid listings page."
                )
            yield result
            if result.data.get("deeper") is not True or not result.data["items"]:
                return
            page += 1

    async def iter_wallet(
        self,
        address: str,
        *,
        limit: int = 10,
        offset: int = 0,
        max_pages: int = 10,
        max_credits: int | None = None,
    ) -> AsyncIterator[ApiResponse[WalletData]]:
        """Yield wallet pages until the available sections are shorter than the page size."""
        if not 1 <= limit <= 50:
            raise ValueError("Wallet limit must be from 1 to 50.")
        path = "/ton/wallets/" + segment(address)
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and offset <= 10_000:
            result = cast(
                ApiResponse[WalletData] | None,
                await self._page(path, budget, limit=limit, offset=offset),
            )
            if result is None:
                return
            data = result.data
            if data.get("offset") != offset or data.get("limit") != limit:
                raise TransportError("invalid_response", "The API returned an invalid wallet page.")
            yield result
            if not any(
                isinstance(section, list) and len(section) >= limit
                for section in (data.get("transactions"), data.get("nfts"), data.get("jettons"))
            ):
                return
            offset += limit

    async def _page(
        self, path: str, budget: PageBudget, **query: QueryValue
    ) -> ApiResponse[object] | None:
        try:
            result = await self._get(path, max_credits=budget.remaining, **query)
        except ApiError as error:
            if budget.rejects(error):
                return None
            raise
        budget.accept(result.headers)
        return result

    async def iter_collections(
        self,
        *,
        q: str | None = None,
        limit: int | None = None,
        offset: int = 0,
        max_pages: int | None = None,
        max_credits: int | None = None,
    ) -> AsyncIterator[CollectionsItemsItem]:
        """Yield collections lazily within the optional page and credit limits."""
        budget = PageBudget(max_pages, max_credits)
        while budget.has_next and offset <= 20_000:
            result = cast(
                ApiResponse[CollectionsData] | None,
                await self._page("/collections", budget, q=q, limit=limit, offset=offset),
            )
            if result is None:
                return
            items, next_offset = _collection_page(result.data, offset)
            for item in items:
                yield item
            if next_offset is None:
                return
            offset = next_offset
