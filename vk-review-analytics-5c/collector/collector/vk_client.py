import asyncio
import aiohttp
from typing import Any, Dict

class VKClient:
    def __init__(self, service_token: str, api_version: str = "5.199", concurrency: int = 2, min_delay_s: float = 0.35):
        self.service_token = service_token
        self.api_version = api_version
        self.sem = asyncio.Semaphore(concurrency)
        self.min_delay_s = float(min_delay_s)

    async def _call(self, session: aiohttp.ClientSession, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"https://api.vk.com/method/{method}"
        params = dict(params)
        params["access_token"] = self.service_token
        params["v"] = self.api_version

        async with self.sem:
            async with session.get(url, params=params, timeout=30) as resp:
                data = await resp.json()
            await asyncio.sleep(self.min_delay_s)

        if "error" in data:
            raise RuntimeError(f"VK error in {method}: {data['error']}")
        return data["response"]

    async def resolve_screen_name(self, session: aiohttp.ClientSession, screen_name: str) -> Dict[str, Any]:
        return await self._call(session, "utils.resolveScreenName", {"screen_name": screen_name})

    async def wall_search(self, session: aiohttp.ClientSession, owner_id: int, query: str, count: int = 100, offset: int = 0) -> Dict[str, Any]:
        return await self._call(session, "wall.search", {
            "owner_id": int(owner_id),
            "query": query,
            "count": min(count, 100),
            "offset": int(offset)
        })

    async def get_comments(self, session: aiohttp.ClientSession, owner_id: int, post_id: int, count: int = 100, offset: int = 0) -> Dict[str, Any]:
        return await self._call(session, "wall.getComments", {
            "owner_id": int(owner_id),
            "post_id": int(post_id),
            "count": min(count, 100),
            "offset": int(offset),
            "extended": 0,
            "thread_items_count": 0
        })
