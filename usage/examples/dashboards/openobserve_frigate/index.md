```json
{
  "version": 8,
  "dashboardId": "7535323818336714752",
  "title": "Frigate",
  "description": "Frigate NVR / MQTT pipeline health: message-type traffic, frigate container error/warning log rates, and recent review & event activity.",
  "role": "",
  "owner": "me",
  "created": "2026-12-06T12:46:37.819Z",
  "tabs": [
    {
      "tabId": "default",
      "name": "Default",
      "panels": [
        {
          "id": "frigate_logs_1h",
          "type": "line",
          "title": "Frigate Log Errors/Warnings — Last Hour",
          "description": "ERROR and WARNING lines from the frigate container's own log output (docker_logs source), not the MQTT event stream.",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "1h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 minute') AS x_axis_1, CASE WHEN body LIKE '%ERROR%' THEN 'ERROR' WHEN body LIKE '%WARNING%' THEN 'WARNING' END AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE service_name = 'frigate' AND source_type = 'docker_logs' AND (body LIKE '%ERROR%' OR body LIKE '%WARNING%') GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Level",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 0,
            "y": 0,
            "w": 64,
            "h": 16,
            "i": 4
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "frigate_logs_24h",
          "type": "line",
          "title": "Frigate Log Errors/Warnings — Last 24 Hours",
          "description": "ERROR and WARNING lines from the frigate container's own log output (docker_logs source), not the MQTT event stream.",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "24h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 hour') AS x_axis_1, CASE WHEN body LIKE '%ERROR%' THEN 'ERROR' WHEN body LIKE '%WARNING%' THEN 'WARNING' END AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE service_name = 'frigate' AND source_type = 'docker_logs' AND (body LIKE '%ERROR%' OR body LIKE '%WARNING%') GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Level",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 64,
            "y": 0,
            "w": 64,
            "h": 16,
            "i": 5
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "frigate_logs_7d",
          "type": "line",
          "title": "Frigate Log Errors/Warnings — Last 7 Days",
          "description": "ERROR and WARNING lines from the frigate container's own log output (docker_logs source), not the MQTT event stream.",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "7d"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '6 hour') AS x_axis_1, CASE WHEN body LIKE '%ERROR%' THEN 'ERROR' WHEN body LIKE '%WARNING%' THEN 'WARNING' END AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE service_name = 'frigate' AND source_type = 'docker_logs' AND (body LIKE '%ERROR%' OR body LIKE '%WARNING%') GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Level",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 128,
            "y": 0,
            "w": 64,
            "h": 16,
            "i": 6
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "recent_activity",
          "type": "table",
          "title": "Recent Reviews & Events",
          "description": "Most recent frigate_event and frigate_review MQTT messages.",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "table_dynamic_columns": true,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "7d"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT to_timestamp_micros(_timestamp) AS time, log_type, camera, body, score, severity FROM \"default\" WHERE source_type = 'mqtt' AND log_type IN ('frigate_event', 'frigate_review') ORDER BY _timestamp DESC LIMIT 50",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [],
                "y": [],
                "z": [],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 0,
            "y": 16,
            "w": 192,
            "h": 18,
            "i": 10
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        }
      ]
    },
    {
      "tabId": "60497",
      "name": "MQTT",
      "panels": [
        {
          "id": "mqtt_type_1h",
          "type": "line",
          "title": "MQTT Messages by Type — Last Hour",
          "description": "Count of MQTT messages ingested via mqtt_to_json, one line per log_type (e.g. frigate_event, frigate_review, frigate_stats).",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "1h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 minute') AS x_axis_1, log_type AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Message type",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 0,
            "y": 0,
            "w": 63,
            "h": 16,
            "i": 1
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "mqtt_type_24h",
          "type": "line",
          "title": "MQTT Messages by Type — Last 24 Hours",
          "description": "Count of MQTT messages ingested via mqtt_to_json, one line per log_type (e.g. frigate_event, frigate_review, frigate_stats).",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "24h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 hour') AS x_axis_1, log_type AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Message type",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 64,
            "y": 0,
            "w": 63,
            "h": 16,
            "i": 2
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "mqtt_type_7d",
          "type": "line",
          "title": "MQTT Messages by Type — Last 7 Days",
          "description": "Count of MQTT messages ingested via mqtt_to_json, one line per log_type (e.g. frigate_event, frigate_review, frigate_stats).",
          "config": {
            "show_legends": true,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "7d"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '6 hour') AS x_axis_1, log_type AS breakdown_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1, breakdown_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "breakdown": [
                  {
                    "label": "Message type",
                    "alias": "breakdown_1",
                    "column": "breakdown_1",
                    "color": null
                  }
                ],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 128,
            "y": 0,
            "w": 64,
            "h": 16,
            "i": 3
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "mqtt_volume_1h",
          "type": "line",
          "title": "MQTT Message Volume — Last Hour",
          "description": "Total MQTT message count across all topics, regardless of type.",
          "config": {
            "show_legends": false,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "1h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 minute') AS x_axis_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 0,
            "y": 16,
            "w": 64,
            "h": 15,
            "i": 4
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "mqtt_volume_24h",
          "type": "line",
          "title": "MQTT Message Volume — Last 24 Hours",
          "description": "Total MQTT message count across all topics, regardless of type.",
          "config": {
            "show_legends": false,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "24h"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '1 hour') AS x_axis_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 64,
            "y": 16,
            "w": 63,
            "h": 15,
            "i": 5
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        },
        {
          "id": "mqtt_volume_7d",
          "type": "line",
          "title": "MQTT Message Volume — Last 7 Days",
          "description": "Total MQTT message count across all topics, regardless of type.",
          "config": {
            "show_legends": false,
            "legends_position": "bottom",
            "base_map": null,
            "map_view": null,
            "connect_nulls": false,
            "show_gridlines": true,
            "panel_time_enabled": true,
            "panel_time_range": {
              "type": "relative",
              "relativeTimePeriod": "7d"
            }
          },
          "queryType": "sql",
          "queries": [
            {
              "query": "SELECT histogram(_timestamp, '6 hour') AS x_axis_1, count(*) AS y_axis_1 FROM \"default\" WHERE source_type = 'mqtt' GROUP BY x_axis_1 ORDER BY x_axis_1 ASC",
              "vrlFunctionQuery": "",
              "customQuery": true,
              "fields": {
                "stream": "default",
                "stream_type": "logs",
                "x": [
                  {
                    "label": "Time",
                    "alias": "x_axis_1",
                    "column": "x_axis_1",
                    "color": null
                  }
                ],
                "y": [
                  {
                    "label": "Count",
                    "alias": "y_axis_1",
                    "column": "y_axis_1",
                    "color": null
                  }
                ],
                "z": [],
                "filter": {
                  "filterType": "group",
                  "logicalOperator": "AND",
                  "conditions": []
                }
              },
              "config": {
                "promql_legend": ""
              }
            }
          ],
          "layout": {
            "x": 128,
            "y": 16,
            "w": 64,
            "h": 15,
            "i": 6
          },
          "htmlContent": "",
          "markdownContent": "",
          "customChartContent": ""
        }
      ]
    }
  ],
  "variables": {
    "list": [],
    "showDynamicFilters": false
  },
  "defaultDatetimeDuration": {
    "type": "relative",
    "relativeTimePeriod": "15m"
  }
}
```
