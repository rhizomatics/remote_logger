from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import re
import socket
import ssl
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

# in system_log.const from 2026.11, which 2026.6 lacks; the package re-exports it implicitly
from homeassistant.components.system_log import EVENT_SYSTEM_LOG  # type: ignore[attr-defined,unused-ignore]
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_PROTOCOL
from homeassistant.util.ssl import client_context

from custom_components.remote_logger.const import (
    CONF_APP_NAME,
    CONF_BATCH_MAX_SIZE,
    CONF_CLIENT_TIMEOUT,
    CONF_ENTERPRISE_NUMBER,
    CONF_FACILITY,
    CONF_HOSTNAME,
    CONF_STRICT_MODE,
    CONF_SUPPRESS_SYSTEM_LOG_EVENT_NAME,
    CONF_TLS_CA_FILE,
    CONF_TLS_CLIENT_CERT,
    CONF_TLS_CLIENT_KEY,
    CONF_USE_TLS,
    DEFAULT_CLIENT_TIMEOUT,
)
from custom_components.remote_logger.exporter import LogExporter, LogMessage, LogSubmission
from custom_components.remote_logger.helpers import flatten_event_data, isotimestamp, record_timestamp

from .const import (
    DEFAULT_APP_NAME,
    DEFAULT_ENTERPRISE_NUMBER,
    DEFAULT_FACILITY,
    DEFAULT_SYSLOG_SEVERITY,
    HOSTNAME_MAX_LENGTH,
    MSGID_MAX_LENGTH,
    OTEL_SD_NAMES,
    PROTOCOL_UDP,
    SD_ID,
    SD_NAME_MAX_LENGTH,
    STRICT_PARAM_ABBREVIATIONS,
    STRICT_SD_ID,
    STRICT_SD_NAMES,
    SYSLOG_FACILITY_MAP,
    SYSLOG_SEVERITY_MAP,
)

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import Mapping

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


@dataclass
class SyslogMessage(LogMessage):
    payload: bytes


class SyslogSubmission(LogSubmission):
    def __init__(self, records: list[SyslogMessage], protocol: str) -> None:
        self.records: list[SyslogMessage] = records
        self.protocol: str = protocol

    def for_display(self) -> dict[str, Any]:
        return {
            "protocol": self.protocol,
            "data": cast("str", os.linesep).join(r.payload.decode("utf-8") for r in self.records),
        }


class SyslogExporter(LogExporter):
    """Buffers system_log_event records and flushes them as RFC 5424 syslog messages."""

    logger_type = "syslog"
    event_body_indent = None  # on one line, as many receivers split messages on newlines

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass)
        self.name = entry.title
        self._in_progress: list[SyslogMessage] = []
        self._lock = asyncio.Lock()

        opts = {**entry.data, **entry.options}

        self._host = opts[CONF_HOST]
        self._port = opts[CONF_PORT]
        self._protocol = opts.get(CONF_PROTOCOL, PROTOCOL_UDP)
        self.destination = (self._host, str(self._port), self._protocol)
        self._use_tls = opts.get(CONF_USE_TLS, False)
        self._tls_files: tuple[str | None, str | None, str | None] = (
            opts.get(CONF_TLS_CA_FILE) or None,
            opts.get(CONF_TLS_CLIENT_CERT) or None,
            opts.get(CONF_TLS_CLIENT_KEY) or None,
        )
        self._app_name = _header_field(opts.get(CONF_APP_NAME, DEFAULT_APP_NAME))
        facility_name = opts.get(CONF_FACILITY, DEFAULT_FACILITY)
        self._facility = SYSLOG_FACILITY_MAP.get(facility_name, 1)
        self._batch_max_size = opts.get(CONF_BATCH_MAX_SIZE, 10)
        self._client_timeout = opts.get(CONF_CLIENT_TIMEOUT, DEFAULT_CLIENT_TIMEOUT)
        self._suppress_system_log_event_name = opts.get(CONF_SUPPRESS_SYSTEM_LOG_EVENT_NAME, True)
        self._strict_mode = opts.get(CONF_STRICT_MODE, False)
        if self._strict_mode:
            self._sd_id = f"{STRICT_SD_ID}@{opts.get(CONF_ENTERPRISE_NUMBER) or DEFAULT_ENTERPRISE_NUMBER}"
            self._sd_names = STRICT_SD_NAMES
        else:
            self._sd_id = SD_ID
            self._sd_names = OTEL_SD_NAMES
        hostname: str = (opts.get(CONF_HOSTNAME) or "").strip() or socket.gethostname()
        self._hostname = _header_field(hostname)[:HOSTNAME_MAX_LENGTH]

        # TCP connection state (lazily created)
        self._tcp_reader: asyncio.StreamReader | None = None
        self._tcp_writer: asyncio.StreamWriter | None = None

        # UDP transport state (lazily created)
        self._udp_transport: asyncio.DatagramTransport | None = None

        self.endpoint_desc = (
            f"syslog://{self._host}:{self._port} ({self._protocol.upper()}"
            f"{'+TLS' if self._use_tls and self._protocol != PROTOCOL_UDP else ''})"
        )
        _LOGGER.info(f"remote_logger: syslog configured for {self.endpoint_desc}")
        if self._use_tls and self._protocol == PROTOCOL_UDP:
            # the config flow now refuses this, but older entries may have it
            _LOGGER.warning("remote_logger: TLS is not available for syslog over UDP, logs are sent unencrypted")

    async def async_check_connection(self) -> str | None:
        """Check the syslog server can be reached. Returns an error key, or None."""
        return await validate(self._hass, self._host, self._port, self._protocol, self._use_tls, *self._tls_files)

    def create_log_record(
        self,
        event_data: Mapping[str, Any],
        event_type: str | None = None,
        time_fired: dt.datetime | None = None,
        message_override: list[str] | None = None,
        level_override: str | None = None,
        state_only: bool = False,
    ) -> SyslogMessage:
        """Convert a system_log_event payload to an RFC 5424 syslog message."""
        """
            "name": str
            "message": list(str)
            "level": str
            "source": (str,int)
            "timestamp": float
            "exception": str
            "count": int
            "first_occurred": float
        """
        data = event_data
        level: str = level_override or data.get("level", "INFO").upper()
        severity = SYSLOG_SEVERITY_MAP.get(level, DEFAULT_SYSLOG_SEVERITY)
        pri = self._facility * 8 + severity

        # RFC 3339 timestamp
        timestamp_s: float = record_timestamp(data, time_fired.timestamp() if time_fired else time.time())
        timestamp = isotimestamp(timestamp_s)

        # Message body
        messages: list[str] = message_override or data.get("message", [])
        msg = " ".join(messages) if messages else "-"

        # Structured data with meta info
        sd = "-"
        sd_params: list[str] = []
        names = self._sd_names
        if event_type == EVENT_SYSTEM_LOG or event_type is None:
            # without an event type, it's a record from the Python root logger, with the same fields
            source = data.get("source")
            if source and isinstance(source, tuple):
                source_path, source_linenum = source
                if self._strict_mode:
                    sd_params.append(f'source="{self._sd_value(f"{source_path}:{source_linenum}")}"')
                else:
                    sd_params.extend(
                        [
                            f'code.file.path="{self._sd_value(source_path)}"',
                            f'code.line.number="{source_linenum}"',
                        ]
                    )
            logger_name = data.get("name")
            if logger_name:
                sd_params.append(f'{names["logger"]}="{self._sd_value(logger_name)}"')
            if data.get("count"):
                sd_params.append(f'{names["count"]}="{data["count"]}"')
            if data.get("first_occurred"):
                sd_params.append(f'{names["first_occurred"]}="{isotimestamp(data["first_occurred"])}"')

            exception = data.get("exception")
            if exception:
                sd_params.append(f'{names["exception"]}="{self._sd_value(exception)}"')
            if event_type is not None and not self._suppress_system_log_event_name:
                sd_params.append(f'{names["event_type"]}="{EVENT_SYSTEM_LOG}"')
                msgid: str = EVENT_SYSTEM_LOG
            else:
                msgid = "-"
        else:
            sd_params.append(f'{names["event_type"]}="{self._sd_value(event_type)}"')
            # Use HA event type as MSGID for non-system-log events; "-" otherwise
            msgid = event_type
            for k, v in data.items():
                if self._strict_mode:
                    for flat_key, flat_val in flatten_event_data(k, v, state_only):
                        sd_params.append(f'{_strict_param_name(flat_key)}="{self._sd_value(str(flat_val))}"')
                else:
                    for flat_key, flat_val in flatten_event_data(
                        f"event.data.{k}" if k != "event.data" else k, v, state_only
                    ):
                        sd_params.append(f'{_sd_name(flat_key)}="{self._sd_value(str(flat_val))}"')

        if sd_params:
            sd = f"[{self._sd_id} {' '.join(sd_params)}]"
        msgid = self._msgid(msgid)

        # RFC 5424: <PRI>VERSION SP TIMESTAMP SP HOSTNAME SP APP-NAME SP PROCID SP MSGID SP SD [SP MSG]
        # VERSION = 1, PROCID = -
        syslog_line = _no_forged_records(
            f"<{pri}>1 {timestamp} {self._hostname} {self._app_name} - {msgid} {sd} {self._msg(msg)}"
        )

        return SyslogMessage(payload=syslog_line.encode("utf-8", errors="replace"))

    def _msgid(self, msgid: str) -> str:
        """Make a valid MSGID, truncated to the RFC 5424 limit in strict mode."""
        msgid = _header_field(msgid)
        return msgid[:MSGID_MAX_LENGTH] if self._strict_mode else msgid

    def _sd_value(self, value: str) -> str:
        """Escape a structured data value, keeping a UDP message on one line.

        Newlines are sent as ``\\n``, which receivers such as VictoriaLogs turn back into newlines. RFC 5424 has
        no such escape, and has receivers take it as plain text. Some reject it, so in strict mode the backslash
        is itself escaped.
        """
        if self._protocol != PROTOCOL_UDP:
            return _sd_escape(value)
        if self._strict_mode:
            return _sd_escape(_one_line(value))
        return _one_line(_sd_escape(value))

    def _msg(self, message: str) -> str:
        """The MSG text, on one line for UDP. Over TCP each message is sent with its length, so newlines are safe."""
        return _one_line(message) if self._protocol == PROTOCOL_UDP else message

    def log_direct(self, event_name: str, message: str, level: str, attributes: dict[str, Any] | None = None) -> None:
        """Buffer a custom syslog record without requiring a HA Event."""
        severity = SYSLOG_SEVERITY_MAP.get(level.upper(), DEFAULT_SYSLOG_SEVERITY)
        pri = self._facility * 8 + severity
        timestamp = isotimestamp(time.time())
        sd = "-"
        if attributes:
            param_name = _strict_param_name if self._strict_mode else _sd_name
            sd_params = [f'{param_name(k)}="{self._sd_value(str(v))}"' for k, v in attributes.items()]
            sd = f"[{self._sd_id} {' '.join(sd_params)}]"
        syslog_line = _no_forged_records(
            f"<{pri}>1 {timestamp} {self._hostname} {self._app_name} - {self._msgid(event_name)} {sd} {self._msg(message)}"
        )
        record = SyslogMessage(payload=syslog_line.encode("utf-8", errors="replace"))
        self._buffer.append(record)
        self.on_event()
        if len(self._buffer) >= self._batch_max_size:
            self._hass.async_create_task(self.flush())

    async def flush(self) -> None:
        """Flush all buffered log records to the syslog endpoint."""
        records: list[SyslogMessage] | None = None
        async with self._lock:
            if not self._in_progress:
                if not self._buffer:
                    return
                records = cast("list[SyslogMessage]", list(self._buffer))
                self._buffer.clear()

        try:
            if records:
                self._in_progress = records
            else:
                self._in_progress = [m for m in self._in_progress if not m.sent]

            if self._protocol == PROTOCOL_UDP:
                await self._send_udp(self._in_progress)
            else:
                await self._send_tcp(self._in_progress)
            sent: list[SyslogMessage] = [m for m in self._in_progress if m.sent]
            if sent:
                self.last_sent_payload = SyslogSubmission(sent, protocol=self._protocol)
                self.on_success()
            self._in_progress = [m for m in self._in_progress if not m.sent]
        except Exception as e:
            _LOGGER.exception("remote_logger: unexpected error sending syslog messages")
            self.on_posting_error(str(e))

    async def _send_udp(self, messages: list[SyslogMessage]) -> None:
        """Send syslog messages over UDP."""
        try:
            if self._udp_transport is None or self._udp_transport.is_closing():
                loop = asyncio.get_running_loop()
                self._udp_transport, _ = await loop.create_datagram_endpoint(
                    asyncio.DatagramProtocol,
                    remote_addr=(self._host, self._port),
                )
            for msg in messages:
                self._udp_transport.sendto(msg.payload)
                msg.sent = True
            self.on_reachable()
        except OSError as err:
            self.on_unreachable(err)
            self.on_posting_error(str(err))
            self._udp_transport = None

    async def _send_tcp(self, messages: list[SyslogMessage]) -> None:
        """Send syslog messages over TCP with octet-counting framing (RFC 6587)."""
        try:
            if self._tcp_writer is None or self._tcp_writer.is_closing():
                await self._connect_tcp()

            writer: asyncio.StreamWriter | None = self._tcp_writer
            if writer is None:
                raise OSError("Unable to create TCP writer")  # Set by _connect_tcp above

            for msg in messages:
                # Octet-counting: "LEN SP MSG"
                frame = f"{len(msg.payload)} ".encode("ascii") + msg.payload
                writer.write(frame)
            await writer.drain()
            for msg in messages:
                msg.sent = True
            self.on_reachable()
        except (OSError, ConnectionError) as err:
            self.on_unreachable(err)
            self.on_posting_error(str(err))
            await self._close_tcp()

    async def _connect_tcp(self) -> None:
        """Establish a TCP connection to the syslog server."""
        ssl_ctx: ssl.SSLContext | None = await _async_ssl_context(self._hass, self._use_tls, *self._tls_files)

        self._tcp_reader, self._tcp_writer = await asyncio.wait_for(
            asyncio.open_connection(self._host, self._port, ssl=ssl_ctx),
            timeout=self._client_timeout,
        )

    async def _close_tcp(self) -> None:
        """Close the TCP connection."""
        if self._tcp_writer is not None:
            with contextlib.suppress(Exception):
                self._tcp_writer.close()
                await self._tcp_writer.wait_closed()
            self._tcp_writer = None
            self._tcp_reader = None

    async def close(self) -> None:
        """Clean up transport resources."""
        if self._udp_transport is not None:
            self._udp_transport.close()
            self._udp_transport = None
        await self._close_tcp()


def _sd_escape(value: str) -> str:
    """Escape special characters for RFC 5424 structured data values."""
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("]", "\\]")


# RFC 5424 SD-NAME: printable US-ASCII (33-126) except '=', ']' and '"'
_SD_NAME_CHARS = frozenset(chr(c) for c in range(33, 127)) - set('="]')


def _sd_name(key: str) -> str:
    """Make a valid RFC 5424 PARAM-NAME, so a key from event data can't add or alter structured data."""
    return "".join(c if c in _SD_NAME_CHARS else "_" for c in key)


def _strict_param_name(key: str) -> str:
    """Make a valid RFC 5424 PARAM-NAME, shortening common Home Assistant terms in dotted keys."""
    name = ".".join(STRICT_PARAM_ABBREVIATIONS.get(segment, segment) for segment in key.split("."))
    return _sd_name(name)[:SD_NAME_MAX_LENGTH]


def _header_field(value: str) -> str:
    """Make a valid RFC 5424 HOSTNAME, APP-NAME or MSGID: printable US-ASCII with no spaces, so it stays one field."""
    return "".join(c if 33 <= ord(c) <= 126 else "_" for c in value) or "-"


def _one_line(text: str) -> str:
    """Write newlines as ``\\n``. Some receivers split even a UDP datagram, a single message by RFC 5426, on newlines."""
    return text.replace("\r\n", "\n").replace("\n", "\\n").replace("\r", "\\r")


def _no_forged_records(line: str) -> str:
    """Indent any continuation line starting with '<', which a receiver that splits on newlines
    would read as the PRI of a new record. Multi-line messages and stack traces are otherwise kept."""
    return re.sub(r"([\r\n])<", r"\1 <", line)


def _build_ssl_context(ca_file: str | None, client_cert: str | None, client_key: str | None) -> ssl.SSLContext:
    """A verifying TLS context for a private certificate authority and/or a client certificate. Reads files."""
    context = ssl.create_default_context(cafile=ca_file)
    if client_cert:
        context.load_cert_chain(client_cert, client_key)
    return context


async def _async_ssl_context(
    hass: Any, use_tls: bool, ca_file: str | None = None, client_cert: str | None = None, client_key: str | None = None
) -> ssl.SSLContext | None:
    if not use_tls:
        return None
    if ca_file or client_cert:
        return cast(
            "ssl.SSLContext", await hass.async_add_executor_job(_build_ssl_context, ca_file, client_cert, client_key)
        )
    # HA's shared client context is built once at startup; ssl.create_default_context() loads
    # the CA store on every call, which HA reports as blocking I/O in the event loop.
    return client_context()


async def validate(
    hass: Any,
    host: str,
    port: int,
    protocol: str,
    use_tls: bool,
    ca_file: str | None = None,
    client_cert: str | None = None,
    client_key: str | None = None,
) -> str | None:
    """Test connectivity to a syslog endpoint. Returns error key or None."""
    loop = hass.loop
    try:
        ssl_ctx = await _async_ssl_context(hass, use_tls and protocol != PROTOCOL_UDP, ca_file, client_cert, client_key)
    except OSError as err:  # includes ssl.SSLError
        _LOGGER.error("remote_logger: Syslog TLS files can't be used: %s", err)
        return "invalid_tls_files"
    try:
        if protocol == PROTOCOL_UDP:
            # Quick UDP test: just resolve and create a socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setblocking(False)
                await loop.run_in_executor(
                    None, lambda: socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_DGRAM)
                )
            finally:
                sock.close()
        else:
            # TCP: actually connect
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port, ssl=ssl_ctx),
                timeout=10,
            )
            writer.close()
            await writer.wait_closed()
    except (OSError, TimeoutError, ConnectionRefusedError) as err:
        _LOGGER.error("remote_logger: Syslog connect failed: %s", err)
        return "cannot_connect"
    except Exception as err:
        _LOGGER.error("remote_logger: Syslog connect unknown error: %s", err)
        return "unknown"
    return None
