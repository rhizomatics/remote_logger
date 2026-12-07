---
icon: material/cancel
descriptions: Guidance on removing Remote Logger from Home Assistant
---

# Removing Remote Logger

1. In Home Assistant, go to **Settings** > **Devices & services** > **Remote Logger**.
 - For each entry, open its menu (⋮) and choose **Delete**.
 - Log export stops straight away, and the diagnostic sensors and their device are removed.
2. To remove the integration's files as well, go to **Settings → Marketplace**, open **Remote Logger** and choose **Uninstall** from the three dots menu.
 - (**Delete and uninstall** there does step 1 as well.)
 - Before Home Assistant 2026.11, open **HACS**, find **Remote Logger**, choose **Remove**, then restart Home Assistant.
3. If you added `fire_event: true` under `system_log:` in `configuration.yaml` only for Remote Logger, you can take it out again.
