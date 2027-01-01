## Syslog

Remote Logger sends Home Assistant's own log records, and the events you choose, to a remote syslog server. Home Assistant's built-in [Syslog](https://www.home-assistant.io/integrations/syslog/) integration is something else: it sends notifications to the local syslog, not Home Assistant's logs.

Messages are sent using the more recent [RFC5424](https://datatracker.ietf.org/doc/html/rfc5424) format, with additional structured data using OTEL taxonomy (see [Additional Attributes](https://remote-logger.rhizomatics.org.uk/usage/how_it_works/#additional-attributes)).

Syslog can be sent as TCP or UDP, and over TCP with TLS. RFC 5424 is understood by rsyslog and syslog-ng, as well as by aggregators such as Vector and Grafana Alloy.

**Strict RFC 5424 mode** is for receivers that check messages closely, such as Grafana Alloy. Turn it on in the Syslog setup form, or later with **Reconfigure**. Structured data then uses Home Assistant's own names, such as `name`, `source`, `exception` and `event_type`, and event data keys are shortened to fit the RFC's 32-character limit (for example `new_state.attributes.friendly_name` becomes `new.attr.friendly_name`). `MSGID` is cut to 32 characters, and the SD-ID is `homeassistant@<number>`, using the [IANA Private Enterprise Number](https://www.iana.org/assignments/enterprise-numbers/) you enter, or 67614, the Rhizomatics PEN, if you leave it empty. For testing, you can enter 32473, the RFC 5612 documentation number, instead. Without strict mode, the OTEL names below are used.

### Multi-line Messages

Stack traces, and some messages, have several lines. How they're sent depends on the transport:

- **TCP**: newlines are sent as they are, since each message is sent with its length.
- **UDP**: newlines are sent as `\n`, so that each message is one line. Some receivers, such as VictoriaLogs, otherwise split a message into a record for each line. VictoriaLogs shows `\n` in structured data, such as a stack trace, as a new line again; other receivers may show it as text. In strict mode it's always shown as text, since RFC 5424 has no escape for a newline.

VictoriaLogs cuts off a structured data value with newlines received over TCP, such as a stack trace, at its first space. Use UDP without strict mode, or [OTLP](https://remote-logger.rhizomatics.org.uk/configuration/otel/index.md), to keep them whole.

## Syslog Connection

Messages use [RFC 5424](https://datatracker.ietf.org/doc/html/rfc5424) format. Only one Syslog entry can be added.

| Setting                 | Default                  | Description                                                                                                                                                                                               |
| ----------------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Syslog server host      | (required)               | Hostname or IP address of the syslog server.                                                                                                                                                              |
| Syslog server port      | `514`                    | Port of the syslog server.                                                                                                                                                                                |
| Transport protocol      | `udp`                    | `udp` sends and forgets; `tcp` keeps a connection and uses octet-counted framing (RFC 6587).                                                                                                              |
| Use TLS (TCP only)      | off                      | Encrypt the TCP connection. Not available with UDP.                                                                                                                                                       |
| CA certificate file     | (none)                   | Path to a PEM file with the certificate authority for a private CA. Leave empty to use the system certificate store.                                                                                      |
| Client certificate file | (none)                   | Path to a PEM client certificate, for servers that require mutual TLS.                                                                                                                                    |
| Client key file         | (none)                   | Path to the PEM private key for the client certificate, if it isn't in the same file.                                                                                                                     |
| Application name        | `homeassistant`          | The `APP-NAME` field of each message.                                                                                                                                                                     |
| Hostname                | (the machine's hostname) | The `HOSTNAME` field of each message, to tell this Home Assistant from other log sources. In a container without host networking, the machine's hostname is often the container's ID, so set a name here. |
| Syslog facility         | `local0`                 | Facility used to work out the `PRI` value.                                                                                                                                                                |
| Batch max size          | `20`                     | Messages held before an early send, from 1 to 10000. See [Sending Logs](https://remote-logger.rhizomatics.org.uk/usage/how_it_works/#sending-logs).                                                       |
| Client timeout          | `10`                     | Seconds to wait when connecting over TCP, from 1 to 300.                                                                                                                                                  |
| Strict RFC 5424 mode    | off                      | Syslog-native output for receivers that check messages closely, such as Grafana Alloy. See [Syslog](#syslog).                                                                                             |
| Enterprise number       | `67614`                  | IANA Private Enterprise Number for the strict mode SD-ID `homeassistant@<number>`. 32473 (RFC 5612) can be used for testing.                                                                              |
| Web query URL           | (none)                   | Web address of the syslog server's own search page, if it has one. See [Web Query URL](https://remote-logger.rhizomatics.org.uk/configuration/quick_start/#web-query-url).                                |
