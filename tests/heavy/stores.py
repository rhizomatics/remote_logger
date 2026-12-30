"""Real log stores for the heavy tests. To add one, subclass LogStore and add it to STORES."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import aiohttp
import pytest

from custom_components.remote_logger.otel.const import VALIDATION_MESSAGE

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

LOCALHOST = "127.0.0.1"
STARTUP_SECONDS = 20
ARRIVAL_SECONDS = 15
# after the expected records arrive, how long to wait for any that shouldn't be there
SETTLE_SECONDS = 1


@dataclass
class StoredRecord:
    """A log record as the store holds it, with the store's own field naming taken out."""

    message: str
    hostname: str | None
    # Remote Logger's structured data or OTLP attributes, by the names it sent them with
    attributes: dict[str, str]
    raw: dict[str, Any]


def free_port(kind: socket.SocketKind = socket.SOCK_STREAM) -> int:
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind((LOCALHOST, 0))
        port: int = sock.getsockname()[1]
        return port


class LogStore(ABC):
    """A log store, empty when started, for one test."""

    name: str
    # of "udp", "tcp" and "otlp", those it takes logs by
    transports: frozenset[str]

    @abstractmethod
    async def start(self, workdir: Path) -> None:
        """Start the store, returning once it's ready for logs."""

    @abstractmethod
    def stop(self) -> None:
        """Stop the store, if it was started."""

    @abstractmethod
    def entry_data(self, transport: str) -> dict[str, Any]:
        """The Remote Logger connection settings to send here."""

    @abstractmethod
    async def records(self) -> list[StoredRecord]:
        """Every record held now, whatever sent it."""

    async def exported(self) -> list[StoredRecord]:
        """Every record held now but the one Remote Logger tests an OTLP connection with."""
        return [r for r in await self.records() if r.message != VALIDATION_MESSAGE]

    async def wait_for(self, count: int) -> list[StoredRecord]:
        """Every exported record, once there are at least `count` and time has been allowed for unexpected ones."""
        async with asyncio.timeout(ARRIVAL_SECONDS):
            while len(await self.exported()) < count:
                await asyncio.sleep(0.2)
        await asyncio.sleep(SETTLE_SECONDS)
        return await self.exported()


class VictoriaLogs(LogStore):
    name = "victorialogs"
    transports = frozenset({"udp", "tcp", "otlp"})

    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None
        self._http = free_port()
        self._ports = {"udp": free_port(socket.SOCK_DGRAM), "tcp": free_port()}

    async def start(self, workdir: Path) -> None:
        binary = os.environ.get("VICTORIA_LOGS_BIN")
        if not binary:
            # not skipped: these only run when asked for, and a release mustn't pass without them
            pytest.fail("VICTORIA_LOGS_BIN isn't set: run the heavy tests with `mise run test-heavy`")
        log = workdir / "victoria-logs.log"
        with log.open("wb") as output:
            self._process = subprocess.Popen(  # noqa: ASYNC220 - returns at once
                [
                    binary,
                    f"-storageDataPath={workdir / 'data'}",
                    f"-httpListenAddr={LOCALHOST}:{self._http}",
                    f"-syslog.listenAddr.udp={LOCALHOST}:{self._ports['udp']}",
                    f"-syslog.listenAddr.tcp={LOCALHOST}:{self._ports['tcp']}",
                    # as issue #187's reporter had it: a syslog message without a hostname gets the sender's address
                    "-syslog.useRemoteIP.udp",
                    "-syslog.useRemoteIP.tcp",
                    # tests can use fixed times, however old
                    "-retentionPeriod=100y",
                ],
                stdout=output,
                stderr=subprocess.STDOUT,
            )
        try:
            async with asyncio.timeout(STARTUP_SECONDS):
                while not await self._healthy():
                    if self._process.poll() is not None:
                        pytest.fail(f"VictoriaLogs exited with {self._process.returncode}:\n{log.read_text()}")
                    await asyncio.sleep(0.1)
        except TimeoutError:
            pytest.fail(f"VictoriaLogs wasn't ready after {STARTUP_SECONDS} seconds:\n{log.read_text()}")

    async def _healthy(self) -> bool:
        try:
            await self._request("GET", "/health")
        except aiohttp.ClientError:
            return False
        return True

    async def _request(self, method: str, path: str, **params: str) -> str:
        async with (
            aiohttp.ClientSession(raise_for_status=True) as session,
            session.request(method, f"http://{LOCALHOST}:{self._http}{path}", params=params) as response,
        ):
            return await response.text()

    def stop(self) -> None:
        if self._process:
            self._process.terminate()
            try:
                self._process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()

    def entry_data(self, transport: str) -> dict[str, Any]:
        if transport == "otlp":
            return {
                "backend": "otel",
                "host": LOCALHOST,
                "port": self._http,
                "path": "/insert/opentelemetry/v1/logs",
                "use_tls": False,
                "encoding": "protobuf",
            }
        return {
            "backend": "syslog",
            "host": LOCALHOST,
            "port": self._ports[transport],
            "protocol": transport,
            "use_tls": False,
        }

    async def records(self) -> list[StoredRecord]:
        # new records are otherwise held for a second or so before they can be searched
        await self._request("POST", "/internal/force_flush")
        lines = (await self._request("GET", "/select/logsql/query", query="* | sort by (_time)")).splitlines()
        return [self._record(json.loads(line)) for line in lines if line]

    @staticmethod
    def _record(raw: dict[str, Any]) -> StoredRecord:
        # structured data fields are named `<SD-ID>.<name>`
        sd_ids = ("opentelemetry.", "homeassistant@67614.")
        attributes = {next((k.removeprefix(i) for i in sd_ids if k.startswith(i)), k): v for k, v in raw.items()}
        return StoredRecord(raw.get("_msg", ""), raw.get("hostname"), attributes, raw)


STORES: dict[str, Callable[[], LogStore]] = {VictoriaLogs.name: VictoriaLogs}
