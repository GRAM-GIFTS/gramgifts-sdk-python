"""Wire types for the GramGifts v1 response payloads."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class GiftDataModelColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class GiftDataModel(TypedDict):
    name: NotRequired[str]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[GiftDataModelColors | None]


class GiftDataBackdropColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class GiftDataBackdrop(TypedDict):
    name: NotRequired[str]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[GiftDataBackdropColors | None]


class GiftDataSymbolColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class GiftDataSymbol(TypedDict):
    name: NotRequired[str]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[GiftDataSymbolColors | None]


class GiftDataSupply(TypedDict):
    upgraded: NotRequired[int]
    total: NotRequired[int]


class GiftDataImagesItem(TypedDict):
    size: NotRequired[Literal["small", "medium", "large"]]
    url: NotRequired[str]


class GiftDataCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class GiftDataFloorsItem(TypedDict):
    kind: NotRequired[
        Literal["collection", "model", "backdrop", "symbol", "model_backdrop", "exact"]
    ]
    label: NotRequired[str]
    market: NotRequired[str]
    listed: NotRequired[int | float | None]
    price: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    observedAt: NotRequired[int | float | None]


class GiftDataFloorCoverageItem(TypedDict):
    kind: NotRequired[
        Literal["collection", "model", "backdrop", "symbol", "model_backdrop", "exact"]
    ]
    available: NotRequired[bool]


class GiftDataListingsItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    collection: NotRequired[str]
    number: NotRequired[int]
    market: NotRequired[str]
    price: NotRequired[str]
    priceStars: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    url: NotRequired[str]
    marketLabel: NotRequired[str]
    discountBp: NotRequired[int | float | None]
    modelDiscountBp: NotRequired[int | float | None]
    modelFloor: NotRequired[str | None]
    mono: NotRequired[str | None]


class GiftData(TypedDict):
    slug: str
    number: int
    collection: str
    model: GiftDataModel | None
    backdrop: GiftDataBackdrop | None
    symbol: GiftDataSymbol | None
    quantity: str | None
    supply: GiftDataSupply | None
    telegramUrl: str
    source: NotRequired[Literal["telegram", "recorded_sale"]]
    imageUrl: str | None
    images: list[GiftDataImagesItem]
    currency: str
    craftTier: Literal["legendary", "epic", "rare", "uncommon", None]
    craft: GiftDataCraft | None
    floors: list[GiftDataFloorsItem]
    floorCoverage: list[GiftDataFloorCoverageItem]
    listings: NotRequired[list[GiftDataListingsItem]]
    listingsCheckedAt: NotRequired[int | float | None]


class BatchGiftMeta(TypedDict):
    requestId: str
    checkedAt: int | None
    sourceTime: int | None
    freshness: Literal["fresh", "stale"]
    partial: bool


class BatchGiftError(TypedDict):
    status: int
    code: str
    detail: str


class BatchGiftSuccess(TypedDict):
    slug: str
    ok: Literal[True]
    data: GiftData
    meta: BatchGiftMeta


class BatchGiftFailure(TypedDict):
    slug: str
    ok: Literal[False]
    error: BatchGiftError


class BatchGiftsData(TypedDict):
    items: list[BatchGiftSuccess | BatchGiftFailure]


class CollectionsDataItemsItem(TypedDict):
    name: NotRequired[str]
    giftId: NotRequired[str | None]
    floor: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    floorStarsEstimate: NotRequired[int | None]


class CollectionsData(TypedDict):
    currency: str
    total: int
    nextOffset: int | float | None
    items: list[CollectionsDataItemsItem]


class TraitsDataModelsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class TraitsDataModelsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class TraitsDataModelsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[TraitsDataModelsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[TraitsDataModelsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class TraitsDataBackdropsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class TraitsDataBackdropsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class TraitsDataBackdropsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[TraitsDataBackdropsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[TraitsDataBackdropsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class TraitsDataSymbolsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class TraitsDataSymbolsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class TraitsDataSymbolsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[TraitsDataSymbolsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[TraitsDataSymbolsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class TraitsData(TypedDict):
    currency: str
    collection: str
    models: list[TraitsDataModelsItem]
    backdrops: list[TraitsDataBackdropsItem]
    symbols: list[TraitsDataSymbolsItem]


class FloorsDataMarketsItem(TypedDict):
    market: NotRequired[str]
    marketLabel: NotRequired[str]
    floor: NotRequired[str]
    floorStarsEstimate: NotRequired[int | None]
    listed: NotRequired[int | float | None]
    updatedAt: NotRequired[int]


class FloorsDataMatchingFloor(TypedDict):
    price: NotRequired[str]
    priceStars: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]
    market: NotRequired[str]
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]


class FloorsDataModelsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class FloorsDataModelsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class FloorsDataModelsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[FloorsDataModelsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[FloorsDataModelsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class FloorsDataBackdropsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class FloorsDataBackdropsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class FloorsDataBackdropsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[FloorsDataBackdropsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[FloorsDataBackdropsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class FloorsDataSymbolsItemCraft(TypedDict):
    tier: NotRequired[Literal["legendary", "epic", "rare", "uncommon"]]
    label: NotRequired[Literal["Legendary", "Epic", "Rare", "Uncommon"]]


class FloorsDataSymbolsItemColors(TypedDict):
    center: NotRequired[str]
    edge: NotRequired[str]
    pattern: NotRequired[str]
    text: NotRequired[str]


class FloorsDataSymbolsItem(TypedDict):
    name: NotRequired[str]
    floor: NotRequired[str | None]
    price: NotRequired[str | None]
    listed: NotRequired[int | float | None]
    rarityPermille: NotRequired[int | float | None]
    rarityPercent: NotRequired[int | float | None]
    craftTier: NotRequired[Literal["legendary", "epic", "rare", "uncommon", None]]
    craft: NotRequired[FloorsDataSymbolsItemCraft | None]
    artName: NotRequired[str]
    imageUrl: NotRequired[str | None]
    colors: NotRequired[FloorsDataSymbolsItemColors | None]
    floorStarsEstimate: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]


class FloorsData(TypedDict):
    currency: str
    collection: str
    floor: str | None
    floorStarsEstimate: int | None
    markets: list[FloorsDataMarketsItem]
    matchingFloor: FloorsDataMatchingFloor | None
    traitFloorScope: str | None
    models: list[FloorsDataModelsItem]
    backdrops: list[FloorsDataBackdropsItem]
    symbols: list[FloorsDataSymbolsItem]


class FloorHistoryDataItemsItem(TypedDict):
    at: NotRequired[int]
    floor: NotRequired[str]
    source: NotRequired[str]


class FloorHistoryData(TypedDict):
    currency: str
    collection: str
    range: str
    items: list[FloorHistoryDataItemsItem]


class GiftSalesDataItemsItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    number: NotRequired[int]
    price: NotRequired[str]
    market: NotRequired[str | None]
    at: NotRequired[int]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    offMarket: NotRequired[bool]
    changePct: NotRequired[int | float | None]
    kind: NotRequired[str]


class GiftSalesData(TypedDict):
    slug: str
    currency: str
    items: list[GiftSalesDataItemsItem]
    totalFound: int
    source: NotRequired[str]


class SimilarSalesDataItemsItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    number: NotRequired[int]
    price: NotRequired[str]
    market: NotRequired[str | None]
    at: NotRequired[int]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    offMarket: NotRequired[bool]
    changePct: NotRequired[int | float | None]
    kind: NotRequired[str]


class SimilarSalesData(TypedDict):
    slug: str
    currency: str
    match: str
    items: list[SimilarSalesDataItemsItem]


class CollectionSalesDataItemsItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    number: NotRequired[int]
    price: NotRequired[str]
    market: NotRequired[str | None]
    at: NotRequired[int]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    offMarket: NotRequired[bool]
    changePct: NotRequired[int | float | None]
    kind: NotRequired[str]


class CollectionSalesData(TypedDict):
    collection: str
    currency: str
    items: list[CollectionSalesDataItemsItem]
    totalFound: int
    sources: list[str]


class ListingsDataItemsItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    collection: NotRequired[str]
    number: NotRequired[int]
    market: NotRequired[str]
    price: NotRequired[str]
    priceStars: NotRequired[int | None]
    priceStarsEstimate: NotRequired[int | None]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    url: NotRequired[str]
    marketLabel: NotRequired[str]
    discountBp: NotRequired[int | float | None]
    modelDiscountBp: NotRequired[int | float | None]
    modelFloor: NotRequired[str | None]
    mono: NotRequired[str | None]


class ListingsData(TypedDict):
    currency: str
    page: int
    floor: str | None
    floorStarsEstimate: int | None
    items: list[ListingsDataItemsItem]
    limited: bool
    total: int
    checked: NotRequired[int | float | None]
    deeper: NotRequired[bool]
    missed: NotRequired[list[str]]
    pending: NotRequired[list[str]]
    unavailable: NotRequired[list[str]]
    limitedMarkets: NotRequired[list[str]]


class ValuationDataEstimate(TypedDict):
    low: NotRequired[str]
    typical: NotRequired[str]
    high: NotRequired[str]
    confidence: NotRequired[str]
    basis: NotRequired[str]
    sales: NotRequired[int]
    days: NotRequired[int | float | None]


class ValuationDataSoldItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    number: NotRequired[int]
    price: NotRequired[str]
    market: NotRequired[str | None]
    at: NotRequired[int]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    offMarket: NotRequired[bool]
    changePct: NotRequired[int | float | None]
    kind: NotRequired[str]


class ValuationDataComparableSalesItem(TypedDict):
    slug: NotRequired[str]
    imageUrl: NotRequired[str | None]
    telegramUrl: NotRequired[str]
    priceStarsEstimate: NotRequired[int | None]
    number: NotRequired[int]
    price: NotRequired[str]
    market: NotRequired[str | None]
    at: NotRequired[int]
    model: NotRequired[str | None]
    backdrop: NotRequired[str | None]
    symbol: NotRequired[str | None]
    offMarket: NotRequired[bool]
    changePct: NotRequired[int | float | None]
    kind: NotRequired[str]


class ValuationData(TypedDict):
    slug: str
    currency: str
    estimate: ValuationDataEstimate | None
    sold: list[ValuationDataSoldItem]
    comparableSales: list[ValuationDataComparableSalesItem]


class LiquidityDataMarketsItem(TypedDict):
    market: NotRequired[str]
    sales7D: NotRequired[int]


class LiquidityData(TypedDict):
    slug: str
    scope: str
    sales24H: int
    sales7D: int
    listed: int | float | None
    daysOfSupply: int | float | None
    rating: str | None
    windowDays: int | float | None
    perDay: int | float | None
    markets: list[LiquidityDataMarketsItem]


class PopulationData(TypedDict):
    slug: str
    state: str | None
    look: int | float | None
    exact: int | float | None
    checkedAt: int | float | None


class WalletDataTransactionsItem(TypedDict):
    hash: NotRequired[str | None]
    account: NotRequired[str | None]
    lt: NotRequired[str | None]
    timestamp: NotRequired[int | float | None]
    feesNano: NotRequired[str | None]
    successful: NotRequired[bool | None]
    endStatus: NotRequired[str | None]


class WalletDataNftsItem(TypedDict):
    address: NotRequired[str | None]
    collection: NotRequired[str | None]
    owner: NotRequired[str | None]
    name: NotRequired[str | None]
    giftSlug: NotRequired[str | None]


class WalletDataJettonsItem(TypedDict):
    address: NotRequired[str | None]
    balance: NotRequired[str | None]
    wallet: NotRequired[str | None]
    symbol: NotRequired[str | None]
    name: NotRequired[str | None]
    decimals: NotRequired[str | None]


class WalletData(TypedDict):
    network: str
    currency: str
    address: str
    friendlyAddress: str
    balanceNano: str | None
    state: str | None
    source: str
    offset: int
    limit: int
    unavailableSections: list[str]
    transactions: list[WalletDataTransactionsItem] | None
    nfts: list[WalletDataNftsItem] | None
    jettons: list[WalletDataJettonsItem] | None


TransactionDataInbound = TypedDict(
    "TransactionDataInbound",
    {
        "hash": NotRequired[str | None],
        "from": NotRequired[str | None],
        "to": NotRequired[str | None],
        "valueNano": NotRequired[str | None],
        "bounced": NotRequired[bool],
        "opcode": NotRequired[str | None],
    },
)


TransactionDataOutboundItem = TypedDict(
    "TransactionDataOutboundItem",
    {
        "hash": NotRequired[str | None],
        "from": NotRequired[str | None],
        "to": NotRequired[str | None],
        "valueNano": NotRequired[str | None],
        "bounced": NotRequired[bool],
        "opcode": NotRequired[str | None],
    },
)


class TransactionDataActionsItem(TypedDict):
    id: NotRequired[str | None]
    type: NotRequired[str | None]
    successful: NotRequired[bool | None]
    traceId: NotRequired[str | None]
    timestamp: NotRequired[int | float | None]


class TransactionData(TypedDict):
    network: str
    currency: str
    source: str
    hash: NotRequired[str | None]
    account: NotRequired[str | None]
    lt: str | None
    timestamp: int | float | None
    successful: bool | None
    feesNano: str | None
    endStatus: str | None
    inbound: TransactionDataInbound | None
    outbound: list[TransactionDataOutboundItem]
    actions: list[TransactionDataActionsItem] | None


class TickersDataItemsItem(TypedDict):
    id: NotRequired[str]
    name: NotRequired[str]
    usd: NotRequired[int | float | None]
    volumeUsd: NotRequired[int | float | None]
    changePct: NotRequired[int | float | None]
    irt: NotRequired[int | float | None]
    irtChangePct: NotRequired[int | float | None]
    kind: NotRequired[str]
    region: NotRequired[str | None]
    spark: NotRequired[list[int | float]]
    stale: NotRequired[bool]


class TickersData(TypedDict):
    items: list[TickersDataItemsItem]
    missing: list[str]
    quoteCurrency: str


class TickerDataAsset(TypedDict):
    id: NotRequired[str]
    name: NotRequired[str]
    usd: NotRequired[int | float | None]
    volumeUsd: NotRequired[int | float | None]
    changePct: NotRequired[int | float | None]
    irt: NotRequired[int | float | None]
    irtChangePct: NotRequired[int | float | None]
    kind: NotRequired[str]
    region: NotRequired[str | None]
    spark: NotRequired[list[int | float]]
    stale: NotRequired[bool]


class TickerDataStatsBestDay(TypedDict):
    at: NotRequired[int]
    changePct: NotRequired[int | float]


class TickerDataStatsWorstDay(TypedDict):
    at: NotRequired[int]
    changePct: NotRequired[int | float]


class TickerDataStats(TypedDict):
    unit: NotRequired[str]
    open: NotRequired[int | float | None]
    prevClose: NotRequired[int | float | None]
    dayHigh: NotRequired[int | float | None]
    dayLow: NotRequired[int | float | None]
    yearHigh: NotRequired[int | float | None]
    yearLow: NotRequired[int | float | None]
    volumeUsd: NotRequired[int | float | None]
    marketCapUsd: NotRequired[int | float | None]
    fdvUsd: NotRequired[int | float | None]
    rank: NotRequired[int | float | None]
    circulating: NotRequired[int | float | None]
    totalSupply: NotRequired[int | float | None]
    maxSupply: NotRequired[int | float | None]
    athUsd: NotRequired[int | float | None]
    athAt: NotRequired[int | float | None]
    athChangePct: NotRequired[int | float | None]
    atlUsd: NotRequired[int | float | None]
    atlAt: NotRequired[int | float | None]
    atlChangePct: NotRequired[int | float | None]
    volatilityPct: NotRequired[int | float | None]
    maxDrawdownPct: NotRequired[int | float | None]
    upDaysPct: NotRequired[int | float | None]
    sma50: NotRequired[int | float | None]
    sma200: NotRequired[int | float | None]
    rsi14: NotRequired[int | float | None]
    bestDay: NotRequired[TickerDataStatsBestDay | None]
    worstDay: NotRequired[TickerDataStatsWorstDay | None]


class TickerDataPerformanceItem(TypedDict):
    range: NotRequired[str]
    changePct: NotRequired[int | float | None]


class TickerDataAboutLinksItem(TypedDict):
    kind: NotRequired[str]
    url: NotRequired[str]


class TickerDataAbout(TypedDict):
    name: NotRequired[str]
    currency: NotRequired[str | None]
    category: NotRequired[str | None]
    description: NotRequired[str | None]
    since: NotRequired[str | None]
    links: NotRequired[list[TickerDataAboutLinksItem]]


class TickerData(TypedDict):
    asset: TickerDataAsset
    stats: TickerDataStats
    performance: list[TickerDataPerformanceItem]
    about: TickerDataAbout
    updatedAt: int
