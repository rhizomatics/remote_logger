"""Set up a freshly started preview Home Assistant, sending its logs to the preview's OpenObserve.

`mise run preview-start` runs this every time, and it does nothing once seeded.

This finishes onboarding with `alice` as owner, adds `bob` as a user, both with the password
`preview`, then adds Remote Logger with an OTLP destination: the preview's OpenObserve, with its
logs page as the web query URL. A long-lived token for `alice` is left in homeassistant/.preview_token,
for ha-repl.

Only a preview that hasn't been onboarded yet is seeded - `mise run preview-clean` to start again.
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path
from typing import Any

import aiohttp

CONFIG_DIR = Path(__file__).parent / "homeassistant"
TOKEN_FILE = CONFIG_DIR / ".preview_token"
PASSWORD = "preview"
USERS = {"alice": "Alice", "bob": "Bob"}
# installed beside Home Assistant by openobserve.sh
OPENOBSERVE = {
    "host": "localhost",
    "port": 8080,
    "path": "/api/default/v1/logs",
    "token_type": "basic",
    "token": "preview@example.com:Preview-logs-1",
    "headers": ["stream-name: default"],
}


class Preview:
    def __init__(self, session: aiohttp.ClientSession, url: str) -> None:
        self.session = session
        self.url = url.rstrip("/")
        self.client_id = f"{self.url}/"
        self.token = ""
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._ws_id = 0

    async def wait_until_up(self) -> None:
        gone = 0
        for _ in range(150):
            try:
                async with self.session.get(f"{self.url}/api/onboarding") as response:
                    if response.status == 200:
                        return
                    # not there early in a start, nor ever again once an onboarded Home Assistant restarts
                    gone = gone + 1 if response.status == 404 else 0
                    if gone == 5:
                        return
            except aiohttp.ClientError:
                gone = 0
            await asyncio.sleep(2)
        raise SystemExit(f"Home Assistant not answering at {self.url}")

    async def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        async with self.session.post(f"{self.url}{path}", json=json or {}, headers=headers) as response:
            if response.status >= 400:
                raise SystemExit(f"POST {path} failed {response.status}: {await response.text()}")
            return await response.json() if response.content_type == "application/json" else None

    async def ws(self, message_type: str, **fields: Any) -> Any:
        if self._ws is None:
            self._ws = await self.session.ws_connect(f"{self.url}/api/websocket")
            await self._ws.receive_json()
            await self._ws.send_json({"type": "auth", "access_token": self.token})
            if (await self._ws.receive_json())["type"] != "auth_ok":
                raise SystemExit("websocket authentication failed")
        self._ws_id += 1
        await self._ws.send_json({"id": self._ws_id, "type": message_type, **fields})
        result = await self._ws.receive_json()
        if not result.get("success"):
            raise SystemExit(f"{message_type} failed: {result.get('error')}")
        return result.get("result")

    async def onboarded(self) -> bool:
        async with self.session.get(f"{self.url}/api/onboarding") as response:
            return response.status == 404 or any(step["done"] for step in await response.json())

    async def onboard(self, account: str, person: str) -> None:
        result = await self.post(
            "/api/onboarding/users",
            {"client_id": self.client_id, "name": person, "username": account, "password": PASSWORD, "language": "en"},
        )
        data = {"grant_type": "authorization_code", "code": result["auth_code"], "client_id": self.client_id}
        async with self.session.post(f"{self.url}/auth/token", data=data) as response:
            self.token = str((await response.json())["access_token"])
        await self.post("/api/onboarding/core_config")
        await self.post("/api/onboarding/analytics")
        await self.post("/api/onboarding/integration", {"client_id": self.client_id, "redirect_uri": self.client_id})
        await self.ws("config/core/update", location_name="Remote Logger Preview", country="GB")
        TOKEN_FILE.write_text(
            await self.ws("auth/long_lived_access_token", client_name="ha-repl preview", lifespan=3650)
        )

    async def remote_logger(self, query_url: str) -> None:
        # the OTLP step sends a test record, so OpenObserve has to be up first
        for _ in range(30):
            result = await self.post("/api/config/config_entries/flow", {"handler": "remote_logger"})
            result = await self.post(f"/api/config/config_entries/flow/{result['flow_id']}", {"next_step_id": "otel"})
            flow = f"/api/config/config_entries/flow/{result['flow_id']}"
            result = await self.post(flow, {**OPENOBSERVE, "query_url": query_url})
            if result.get("step_id") == "common":
                break
            await asyncio.sleep(2)
        else:
            raise SystemExit(f"OpenObserve refused Remote Logger's test record: {result.get('errors')}")
        events = {"log_ha_lifecycle": True, "log_ha_core_activity": True, "log_ha_state_changes": True}
        result = await self.post(flow, {"ha_standard_events": events})
        if result.get("type") != "create_entry":
            raise SystemExit(f"Remote Logger flow stopped at {result.get('step_id')}: {result.get('errors')}")


async def seed(url: str, query_url: str) -> None:
    async with aiohttp.ClientSession() as session:
        preview = Preview(session, url)
        await preview.wait_until_up()
        if await preview.onboarded():
            print(f"{url} is seeded already - `mise run preview-clean` to start again")
            return
        owner, owner_person = next(iter(USERS.items()))
        await preview.onboard(owner, owner_person)
        for account, person in list(USERS.items())[1:]:
            user = (await preview.ws("config/auth/create", name=account, group_ids=["system-users"]))["user"]
            await preview.ws(
                "config/auth_provider/homeassistant/create", user_id=user["id"], username=account, password=PASSWORD
            )
            await preview.ws("person/create", name=person, user_id=user["id"])
        await preview.remote_logger(query_url)
        print(f"Seeded {url} - log in as {', '.join(USERS)}, logs at {query_url}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://localhost:9124")
    parser.add_argument("--query-url", default=os.environ.get("QUERY_URL", "http://localhost:8080/web/logs"))
    args = parser.parse_args()
    asyncio.run(seed(args.url, args.query_url))


if __name__ == "__main__":
    main()
