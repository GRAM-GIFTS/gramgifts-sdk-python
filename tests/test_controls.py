from __future__ import annotations

import asyncio
import unittest
from urllib.parse import parse_qs, urlsplit

import httpx

from gramgifts import AsyncClient, Client, RateLimiter
from gramgifts.testing import MockTransport, mock_problem, mock_success


class ControlTests(unittest.TestCase):
    def test_batch_and_budget(self):
        items = [
            {"slug": "examplegift-1", "ok": True, "data": {"slug": "examplegift-1"}},
            {"slug": "examplegift-2", "ok": False, "error": {"status": 404, "code": "not_found"}},
        ]
        transport = MockTransport(
            mock_success({"items": items}, partial=True, credits_charged=2),
            mock_success({"page": 1, "items": [{}], "deeper": True}, stale=True, credits_charged=6),
            mock_problem(422, "credit_budget_exceeded"),
            mock_success({"offset": 0, "limit": 1, "transactions": [{}]}, credits_charged=8),
        )
        with Client("test-key", transport=transport) as client:
            response = client.get_gifts(
                ["https://t.me/nft/ExampleGift-1", "examplegift1", "examplegift2"]
            )
            pages = list(client.iter_listings(max_credits=9))
            wallet = list(client.iter_wallet("wallet", limit=1, max_pages=1))
        self.assertEqual(response.data["items"], items)
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0].meta.freshness, "stale")
        self.assertEqual(len(wallet), 1)
        self.assertEqual(len(transport.requests), 4)
        queries = [parse_qs(urlsplit(url).query) for url in transport.requests]
        self.assertEqual(queries[0]["slugs"], ["examplegift-1,examplegift-2"])
        self.assertEqual([query["max_credits"][0] for query in queries[1:3]], ["9", "3"])


class AsyncControlTests(unittest.IsolatedAsyncioTestCase):
    async def test_coalesces_only_overlapping_requests(self):
        started = asyncio.Event()
        release = asyncio.Event()
        replies = MockTransport(
            mock_success({"slug": "examplegift-1"}),
            mock_success({"slug": "examplegift-1"}),
        )

        async def respond(request):
            started.set()
            await release.wait()
            return replies.handle_request(request)

        limiter = RateLimiter(1000)
        async with AsyncClient(
            "test-key",
            transport=httpx.MockTransport(respond),
            coalesce_requests=True,
            rate_limiter=limiter,
        ) as client:
            leader = asyncio.create_task(client.get_gift("ExampleGift-1"))
            await started.wait()
            follower = asyncio.create_task(client.get_gift("examplegift1"))
            await asyncio.sleep(0)
            leader.cancel()
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await leader
            await follower
            await client.get_gift("examplegift1")
        self.assertEqual(len(replies.requests), 2)
