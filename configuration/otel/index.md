## Open Telemetry (OTEL)

Logs are sent using Open Telemetry Logs specification over a [Open Telemetry Protocol](https://opentelemetry.io/docs/specs/otlp/)(**OTLP**) connection, either as Protobuf or JSON, and currently only as HTTP (gRPC may be added in future).

For more information, see [OpenTelemetry Logging](https://opentelemetry.io/docs/specs/otel/logs/).

Log records are collected and sent in a bundle

## OpenTelemetry (OTLP) Connection

Logs are posted over HTTP to `http(s)://<host>:<port><path>`.

| Setting                    | Default    | Description                                                                                                                                                                                                                                        |
| -------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Collector host             | (required) | Hostname or IP address of the OTLP collector.                                                                                                                                                                                                      |
| Collector port             | `4318`     | HTTP port of the collector. gRPC (port 4317) isn't supported.                                                                                                                                                                                      |
| Use TLS (HTTPS)            | off        | Send over HTTPS. The collector's certificate is checked.                                                                                                                                                                                           |
| Payload encoding           | `protobuf` | `protobuf` or `json`. Both are standard OTLP; use `json` if your collector only accepts that.                                                                                                                                                      |
| Batch max size             | `20`       | Records held before an early send, from 1 to 10000. See [Sending Logs](https://remote-logger.rhizomatics.org.uk/usage/how_it_works/#sending-logs).                                                                                                 |
| Custom resource attributes | (none)     | Comma-separated `key=value` pairs added to the resource of every record, for example `deployment.environment=production,service.namespace=home`.                                                                                                   |
| Token type                 | `bearer`   | How the token is put in the `Authorization` header: `bearer` sends `Bearer <token>`; `basic` base64-encodes a `username:password` token; `raw_basic` sends `Basic <token>` with a token that is already encoded; `api_key` sends `ApiKey <token>`. |
| Access token               | (none)     | Optional token for the `Authorization` header. Use TLS when sending a token, or a repair issue is raised.                                                                                                                                          |
| Additional headers         | (none)     | Extra HTTP headers, one `Name: value` per entry, for example `stream-name: my-stream`.                                                                                                                                                             |
| Logs endpoint path         | `/v1/logs` | Path after `host:port`. Some services add a prefix, such as `/api/otlp/v1/logs`.                                                                                                                                                                   |
| Client timeout             | `10`       | Seconds to wait for the collector, from 1 to 300.                                                                                                                                                                                                  |
| Web query URL              | (none)     | Web address of the log store's own search page, such as OpenObserve's logs page. See [Web Query URL](https://remote-logger.rhizomatics.org.uk/configuration/quick_start/#web-query-url).                                                           |

If the collector answers HTTP 401 or 403, Home Assistant asks for a new token (re-authentication) and shows the entry as needing attention.
