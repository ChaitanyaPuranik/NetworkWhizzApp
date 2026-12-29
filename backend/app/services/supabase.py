"""Calls to Supabase's auth and database REST APIs.

Database requests carry the signed-in user's token, so row level security still
applies and no secret (service role) key is needed.
"""

from typing import Any

import httpx


class SupabaseError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class Supabase:
    def __init__(self, client: httpx.AsyncClient, url: str, key: str):
        self.client = client
        self.url = url.rstrip("/")
        self.key = key

    async def request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        params: dict[str, str] | None = None,
        json: Any = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        all_headers = {"apikey": self.key, **(headers or {})}
        if token:
            all_headers["Authorization"] = f"Bearer {token}"
        try:
            res = await self.client.request(
                method, self.url + path, params=params, json=json, headers=all_headers
            )
        except httpx.HTTPError as exc:
            raise SupabaseError(502, "Could not reach the database service.") from exc

        if res.is_error:
            try:
                body = res.json()
            except ValueError:
                body = {}
            message = (
                body.get("msg")
                or body.get("error_description")
                or body.get("message")
                or "The database service returned an error."
            )
            raise SupabaseError(res.status_code if res.status_code < 500 else 502, message)

        return res.json() if res.content else None
