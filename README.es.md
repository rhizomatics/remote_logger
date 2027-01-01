![Remote Logger](https://remote-logger.rhizomatics.org.uk/assets/images/remote-logger-dark-128x128.png){ align=left }


# Home Assistant Remote Logger

[![Rhizomatics Open Source](https://img.shields.io/badge/rhizomatics%20open%20source-lightseagreen)](https://github.com/rhizomatics) [![Home Assistant Marketplace][marketplacebadge]][marketplace] [![Quality scale: Platinum (self-assessed)](https://img.shields.io/badge/quality%20scale-platinum%20(self--assessed)-8a9ba8)](https://github.com/rhizomatics/remote_logger/blob/main/custom_components/remote_logger/quality_scale.yaml)

[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/rhizomatics/ha_remote_logger)
![Coverage](https://raw.githubusercontent.com/rhizomatics/ha_remote_logger/refs/heads/badges/badges/coverage.svg)
![Tests](https://raw.githubusercontent.com/rhizomatics/ha_remote_logger/refs/heads/badges/badges/tests.svg)
[![Github Deploy](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/deploy.yml)
[![CodeQL](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/github-code-scanning/codeql)
[![Dependabot Updates](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/dependabot/dependabot-updates/badge.svg)](https://github.com/rhizomatics/ha_remote_logger/actions/workflows/dependabot/dependabot-updates)

<br/>
<br/>
<br/>


Escucha los eventos del registro del sistema de Home Assistant y envía eventos de registro estructurados a un
colector remoto Syslog u OpenTelemetry (OTLP). Opcionalmente reenvía otros eventos de Home Assistant, como
eventos del ciclo de vida, llamadas a servicios, actualizaciones de configuración y cambios de estado.

![Ejemplo de traza de pila OTEL](https://remote-logger.rhizomatics.org.uk/assets/images/otel_stack_trace.png){width=600}

La estructura de los registros se preserva del evento interno de Home Assistant, por lo que los registros multilínea y las trazas de pila se conservan como entradas únicas, a diferencia de los scrapers de consola que crean un evento por línea, y captura correctamente nombres de scripts, números de línea y versiones.

Solo se admite el servidor de Home Assistant con sus componentes personalizados. Los registros de las *apps* (anteriormente llamadas «add-ins»), de HAOS o del supervisor de HA no se proporcionan como eventos capturables, por lo que requieren una solución alternativa. La [LogSpout Home Assistant App](https://github.com/bertbaron/hassio-addons/tree/main/logspout) de Bert Baron cubre estos casos. Puede usarse en combinación con *Remote Logger* para que Home Assistant tenga buenos registros estructurados y todo lo demás quede al menos registrado.

## Instalación

**Remote Logger** se instala desde el [Home Assistant Marketplace][marketplace]: ve a **Ajustes → Marketplace** y busca **Remote Logger**. Antes de Home Assistant 2026.11, instálalo desde [HACS](https://www.hacs.xyz/docs/use/).

La integración se instala desde la página de integraciones de Home Assistant y **no requiere configuración YAML**. Todos los ajustes se describen en [Configuración](https://remote-logger.rhizomatics.org.uk/configuration/).

![Elegir integración](https://remote-logger.rhizomatics.org.uk/assets/images/config_choose.png){width=400}

Solo si se activa **Usar system_log_event en lugar del registrador raíz de Python** es necesario un cambio en el YAML de la integración [System Log](https://www.home-assistant.io/integrations/system_log/) de Home Assistant para habilitar el reenvío de eventos `system_log_event`. Con el registrador raíz de Python, el predeterminado, no hace falta.

```yaml title="Configuración de Home Assistant"
system_log:
    fire_event: true
```

### Cambiar la configuración

Para cambiar a dónde se envían los registros (host, puerto, TLS, token, cabeceras y el resto de ajustes de conexión), abre la entrada en la página de la integración y elige **Reconfigurar**. El botón **Configurar** cubre el nivel de registro y qué eventos de Home Assistant se reenvían.

## Open Telemetry (OTEL)

Los registros se envían usando la especificación Open Telemetry Logs a través de una conexión [Open Telemetry Protocol](https://opentelemetry.io/docs/specs/otlp/) (OTLP), como Protobuf o JSON, actualmente solo por HTTP (gRPC podría añadirse en el futuro).

![Configurar OTLP](https://remote-logger.rhizomatics.org.uk/assets/images/config_otel.png){width=480}

Para más información, consulta [OpenTelemetry Logging](https://opentelemetry.io/docs/specs/otel/logs/).

Los registros se recopilan y se envían en lotes.

## Syslog

Los mensajes se envían usando el formato más reciente [RFC5424](https://datatracker.ietf.org/doc/html/rfc5424), con datos estructurados adicionales que utilizan la taxonomía OTEL (ver [Atributos adicionales](#atributos-adicionales)).

Syslog puede enviarse por TCP o UDP.

![Configurar Syslog](https://remote-logger.rhizomatics.org.uk/assets/images/config_syslog.png){width=360}

El **modo RFC 5424 estricto** es para receptores que comprueban los mensajes con detalle, como Grafana Alloy. Se activa en el formulario de configuración de Syslog, o más tarde con **Reconfigurar**. Los datos estructurados usan entonces los nombres propios de Home Assistant, como `name`, `source`, `exception` y `event_type`, y las claves de los datos del evento se acortan al límite de 32 caracteres del RFC (por ejemplo, `new_state.attributes.friendly_name` pasa a `new.attr.friendly_name`). `MSGID` se recorta a 32 caracteres, y el SD-ID es `homeassistant@<número>`, con el [IANA Private Enterprise Number](https://www.iana.org/assignments/enterprise-numbers/) indicado o, si se deja vacío, 67614, el PEN de Rhizomatics. Para pruebas puede indicarse 32473, el número de documentación de RFC 5612. Sin el modo estricto se usan los nombres OTEL que aparecen más abajo.

## Eventos

### Evento System Log

Ten en cuenta el requisito en [Instalación](#instalación) para habilitar este evento,
que no se activa por defecto.

*Remote Logger* excluirá sus propios eventos de registro del flujo, para evitar
la posibilidad de bucles de eventos. Como alternativa, las estadísticas y mensajes de error
están disponibles como entidades de diagnóstico.

#### Atributos adicionales

Los siguientes atributos adicionales, derivados directamente del
evento de registro de Home Assistant, se proporcionan como atributos `STRUCTURED-DATA` de Syslog o atributos OTEL.

* `code.file.path`
* `code.line.number`
* `code.function.name` (este es el valor `logger` de Home Assistant)
* `exception.count`
* `exception.first_occurred`
* `exception.stacktrace`

La taxonomía OTEL se usa tanto para OTEL como para Syslog ya que no existe una taxonomía estándar a este nivel de Syslog.

### Otros eventos

*Remote Logger* puede registrar cualquier evento de Home Assistant y conoce los
principales para crear mensajes más legibles.

Por comodidad, se pueden activar cuatro conjuntos de eventos predefinidos.

| Conjunto | Descripción |
| -------- | ----------- |
| Ciclo de vida | Eventos de inicio y parada del servidor Home Assistant |
| Cambios del núcleo | Carga o descarga de componentes y servicios, configuración reaplicada |
| Actividad del núcleo | Acciones, acciones móviles, scripts, automatizaciones ejecutadas |
| Cambios de estado | Cambios de estado de entidades y entradas del libro de registro, sin atributos ni contexto para evitar entradas de registro demasiado grandes |
| Cambios de estado completos | Cambios de estado de entidades y entradas del libro de registro, completos y sin reducir |

El campo de eventos en formato libre puede usarse como alternativa para seleccionar eventos
específicos de Home Assistant o cualquier otro evento de componentes personalizados.

![Eventos de Home Assistant en OpenObserve](https://remote-logger.rhizomatics.org.uk/assets/images/ha_events_in_openobserve.png){width=720}

## Servidores de registros

Existen infinidad de soluciones para capturar, analizar, agregar y almacenar registros.

Una combinación que funciona bien es [Vector](https://vector.dev) y [GreptimeDb](https://greptime.com) — rápidos, ligeros, de código abierto, personalizables y que funcionan con Docker. Vector admite el registro OTEL y Syslog, con buenas capacidades de remapping para ajustar cada fuente. Luego es fácil integrar registros de servidores Docker, cortafuegos, switches Unifi u otras fuentes en una única línea de tiempo, junto con métricas de servidor y red.


## Entidades de diagnóstico

Se crean y actualizan sensores de Home Assistant para monitorizar la actividad de los registros, así como cualquier error al generar mensajes de registro o al enviarlos a servidores remotos. Los contadores **Eventos de registro** y **Envíos** cambian en casi cada actualización, por lo que están desactivados por defecto; actívelos en el dispositivo Remote Logger si los necesita.

Si no llegan los registros, consulte [Solución de problemas](https://remote-logger.rhizomatics.org.uk/help/troubleshooting/), donde también se enumeran las limitaciones conocidas.

![Entidades de diagnóstico](https://remote-logger.rhizomatics.org.uk/assets/images/diagnostic_entities.png){width=480}

## Desinstalación

1. En Home Assistant, ve a **Ajustes** > **Dispositivos y servicios** > **Remote Logger**. En cada entrada, abre su menú (⋮) y elige **Eliminar**. La exportación de registros se detiene de inmediato y se eliminan los sensores de diagnóstico y su dispositivo.
2. Para eliminar también los archivos de la integración, ve a **Ajustes → Marketplace**, abre **Remote Logger** y elige **Desinstalar** en el menú de tres puntos. (**Eliminar y desinstalar** hace también el paso 1.) Antes de Home Assistant 2026.11, abre **HACS**, busca **Remote Logger**, elige **Eliminar** y reinicia Home Assistant.
3. Si añadiste `fire_event: true` bajo `system_log:` en `configuration.yaml` solo para Remote Logger, puedes quitarlo.

##  Rhizomatics Open Source para Home Assistant

### Home Assistant Marketplace
- [AutoArm](https://autoarm.rhizomatics.org.uk) - Arma y desarma automáticamente los paneles de control de alarma de Home Assistant usando botones físicos, presencia, calendarios, el sol y más
- [Supernotify](https://supernotify.rhizomatics.org.uk) - Notificación unificada para mensajería multicanal sencilla, con potente integración de timbres y cámaras de seguridad.


### Python / Docker

- [Anpr2MQTT](https://anpr2mqtt.rhizomatics.org.uk) - Integra cámaras ANPR/ALPR de reconocimiento de matrículas a través del sistema de archivos (NAS/FTP) hacia MQTT con análisis opcional de imágenes e integración con la DVLA del Reino Unido.
- [Updates2MQTT](https://updates2mqtt.rhizomatics.org.uk) - Notifica automáticamente por MQTT las actualizaciones de imágenes Docker, con gestión avanzada para extraer versiones y notas de versión de las imágenes, y la opción de activar remotamente la descarga y el reinicio de contenedores desde Home Assistant. También disponible en [PyPI](https://pypi.org/project/updates2mqtt/)

[marketplace]: https://www.home-assistant.io/integrations/marketplace
[marketplacebadge]: https://img.shields.io/badge/Home%20Assistant-Marketplace-blue.svg
