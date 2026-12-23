# Guition Essential

**English** · [Português](README.pt-BR.md)

A wall panel for Home Assistant built with **ESPHome + LVGL**, for the **Guition ESP32-4848S040C_I** board: ESP32-S3, 4" 480×480 ST7701S screen and GT911 capacitive touch.

Install the **Guition Essential integration from the Home Assistant Marketplace**. It ships a **blueprint** that works as a form: when you save the automation, the integration generates the panel's interface and creates the device in the **ESPHome Device Builder**, where you install it with one click. The firmware combines that interface with a **remote package** holding the hardware, network and fonts, downloaded from this repository. When the integration is updated from the Marketplace, the blueprint, the generator and the remote package version change together.

## Getting started

In short: in the **Marketplace**, add `https://github.com/victorvcunha/guition-essential` as a custom repository (type Integration), download Guition Essential, restart and add the integration. Create an automation from the **Guition Essential** blueprint, save it, and install the panel from the Device Builder (over USB-C the first time).

- [Installation](docs/installation.md): from scratch to a working panel, and how to update.
- [Blueprint plan](docs/plano-blueprint.md) (in Portuguese): decisions, stages and what is still missing.

## Screens

| | | |
| :-: | :-: | :-: |
| <img src="docs/telas/botoes.png" width="240" alt="Button page"><br>Button page | <img src="docs/telas/resumo.png" width="240" alt="Summary"><br>Summary | <img src="docs/telas/previsao.png" width="240" alt="Weather forecast"><br>Weather forecast |
| <img src="docs/telas/luz.png" width="240" alt="Light"><br>Light | <img src="docs/telas/midia.png" width="240" alt="Media player"><br>Media player | <img src="docs/telas/ar.png" width="240" alt="Air conditioning"><br>Air conditioning |
| <img src="docs/telas/persiana.png" width="240" alt="Cover"><br>Cover | <img src="docs/telas/ventilador.png" width="240" alt="Fan"><br>Fan | <img src="docs/telas/aspirador.png" width="240" alt="Vacuum"><br>Vacuum |
| <img src="docs/telas/aquecedor.png" width="240" alt="Water heater"><br>Water heater | <img src="docs/telas/interruptor.png" width="240" alt="Switch"><br>Switch | <img src="docs/telas/protetor.png" width="240" alt="Screensaver"><br>Screensaver |

The images are simulations of the screens (in Portuguese), made from the panel's layout and colors. Icons and some measurements may differ slightly from the device.

- **Button pages:** up to 4 pages of 4×3 (empty ones are left out of the navigation), with dots at the bottom showing the open page. A row with fewer buttons is split among them: one fills the whole row, two get half each. Any entity and any MDI icon. Each button's **highlight** can be set like the Summary cards (automatic, in use, in use in the alert color, or never). With no name in the blueprint, the button uses the entity's name without the area name, which is already shown below it ("Bedroom Main Light" becomes "Main Light").
  - **Lights:** brightness arc, icon, state, name and area. In the details: color wheel (only on lights with color), brightness bar, 6 preset color temperatures and the effects button (on lights that have them).
  - **Media:** title and artist, controls, volume and the album art as the background. What the device doesn't support is grayed out.
  - **Air conditioning:** temperature and modes across the full width; Fan and Swing in two cards with the current mode, which open the list to choose from. Supports several devices; in the blueprint's Advanced Settings you can choose the modes shown for each one.
  - **Cover:** open, stop and close, position bar and preset positions (0/25/50/75/100%).
  - **Fan:** on/off, oscillation, mode (a list with the device's modes), speed bar and preset speeds.
  - **Vacuum:** state, battery, start/pause, stop and return to dock.
  - **Water heater:** target temperature, modes and on/off.
  - **Switch, button, scene and script:** a big card that toggles or activates with one tap.
  - **Other domains** (lock, sensors...): show the state in the panel's language and, when possible, toggle with one tap.
  - **Tap behavior:** a single tap opens the details or toggles; a double tap does the opposite. A button with a **custom action** tells HA when it is tapped (event `esphome.guition_essential`), and the blueprint's automation runs the action.
- **Summary:** clock, date and a 3×3 grid with 9 free cards (a row with fewer cards is split among them). Each card shows the state in the panel's language (door "Open" in amber, cover "Open 40%", air conditioning "Cool  23°", sensor with its unit), and each card's **highlight** can be set (automatic, in use, alert or never). A `weather` entity shows the condition with the weather icon and the temperature. A tap opens the entity's details (an option per card), runs the custom action or toggles.
- **Weather forecast:** opened from the weather card on the Summary, it shows 5 days (swipe sideways to change the day): condition, high and low, chance and amount of rain, and wind. The blueprint's automation fetches the forecast when the panel asks for it (at boot, every 30 minutes and when the page opens).
- **Screensaver:** after "Timeout Sleep", a big clock, date, temperature (if there is a sensor in the blueprint) and up to 4 sensor lines. The block moves every minute so it doesn't mark the screen. A tap wakes the panel on the "Wake-up page". The wake-up sensors (presence, motion, door) wake the panel and keep it from dimming or sleeping while they are on.
- **Settings:** screen brightness and time to sleep ("Display Brightness" and "Timeout Sleep").
- **Language:** English or Portuguese, in the blueprint's Advanced Settings (by default, the Home Assistant language). It changes the on-screen text, the numbers (point or comma), the date and the clock: 12-hour with AM/PM in English, 24-hour in Portuguese. The blueprint and the integration's notifications follow the Home Assistant language.

**Navigation:** swiping sideways changes the button pages, in a loop. Swiping down opens the Summary; swiping up goes back. On the Summary, swiping sideways goes to the main page, chosen in the blueprint.

**Idle timeouts** (as in NSPanel Essential; 0 = never):

- **Timeout Page:** goes back to the main page (chosen in the blueprint; by default, the first button page).
- **Timeout Dimming:** dims the screen to the "Dimdown" brightness. A tap brings back the normal brightness.
- **Timeout Sleep:** opens the screensaver, at the "Sleep" brightness (0 = off).

**Limits that still exist:** at most one cover, and at least one light. The generator rejects a configuration outside these with a clear message.

## Entities in Home Assistant

The names are the same as in NSPanel Essential (in English, in both languages), so the entities of both panels follow the same pattern. "Current Page" and "Detailed Entity" are only published when the value changes.

| Entity | Type | What it does |
| :- | :- | :- |
| Display Brightness | number (config) | Screen brightness in use (1–100%) |
| Display Brightness Dimdown | number (config) | Dimmed screen brightness (1–100%) |
| Display Brightness Sleep | number (config) | Screensaver brightness (0–100%; 0 = off) |
| Timeout Page | number (config) | Seconds without a touch until going back to the main page |
| Timeout Dimming | number (config) | Seconds without a touch until dimming |
| Timeout Sleep | number (config) | Seconds without a touch until the screensaver opens |
| Wake-up page | select (config) | Page on wake-up: `buttonpage01` to `buttonpage04` (the ones that exist) or `resumo` |
| Current Page | sensor | Open page: `buttonpage01` to `buttonpage04`, `resumo`, `previsao`, `luz`, `midia`, `ar`, `persiana`, `ventilador`, `aspirador`, `aquecedor`, `interruptor`, `configuracoes`, or `screensaver` |
| Detailed Entity | sensor | `entity_id` open in the details (empty outside them) |
| Device Name | sensor (diagnostic) | Panel name in the format of the `esphome.*` actions |
| Version - Firmware | sensor (diagnostic) | Firmware version (`VERSAO` in the generator) |
| Restart | button | Restarts the panel |
| Factory reset | button (disabled by default) | Erases the saved settings |

The page values of "Current Page" and "Wake-up page" are the same in both languages (summary, forecast, light, media, air conditioning, cover, fan, vacuum, water heater, switch and settings), so automations keep working if you change the language. Left out from NSPanel are only the hardware entities this board doesn't have (relays, physical buttons, temperature sensor) and the Nextion and blueprint ones (TFT, "Version - TFT" and "Version - Blueprint").

## Files

| File | What it is |
| :- | :- |
| `custom_components/guition_essential/` | **The integration**, which the Marketplace installs: the `guition_essential.gerar` action, the generator (`gerar_painel.py`), the on-screen text in English and Portuguese (`textos.json`), the icons (`mdi_icones.json`) and the blueprint in both languages |
| `esphome/guition_essential.yaml` | **Base package** (remote): hardware, network, fonts and the fixed entities. The same for every panel. Generated |
| `painel-quarto-principal.yaml` | **Interface** of the example panel: pages, sensors and scripts for the entities. Generated |
| `exemplos/dispositivo.yaml` | Template for the device file (the integration creates the same one) |
| `dispositivo-local.yaml` | The same, with the local base package: it is what CI validates and compiles |
| `gerar_painel.py` | Shortcut to the integration's generator, for use in the repository |
| `gerar_blueprint.py` | Generates the blueprint (in English and Portuguese), inside the integration |
| `config/quarto-principal.json` | The example panel's configuration, in the format the blueprint sends |
| `hacs.json` | Repository data for the Marketplace |

## Without Home Assistant

1. Edit `config/quarto-principal.json` (the same format the blueprint sends; any icon from `custom_components/guition_essential/mdi_icones.json`; `"idioma": "en"` for English).
2. Generate with `python3 gerar_painel.py` (or `--config other.json --saida other.yaml`).
3. Copy `secrets.example.yaml` to `secrets.yaml`, fill it in, then compile and install `dispositivo-local.yaml` with ESPHome.

## Changing the code

- The generator lives in `custom_components/guition_essential/gerar_painel.py` (the `gerar_painel.py` at the root is a shortcut). It generates the interface and the base package; `gerar_blueprint.py` generates the blueprint in English and Portuguese. No generated file is edited by hand, and CI checks that they match the generators.
- **Languages:** the on-screen text lives in `textos.json` (`pt` and `en`, with the same keys); the generator has no visible text written in the code. The blueprint text sits side by side in `gerar_blueprint.py`. CI also generates and compiles a panel in English.
- The generator runs inside HA, as a subprocess of the integration, so it only uses the Python standard library. What touches files in the integration lives in `arquivos.py`, with nothing from HA, so it can be tested outside it.
- What doesn't depend on the entities goes into the base package: the generator splits the two parts (`SECOES_BASE`), and the package must come out the same for any configuration.
- **Version:** `VERSAO` in the generator and `version` in the integration's `manifest.json`, always equal (CI checks). The blueprint name shows it too ("Guition Essential (v2026.12.9)"), and the integration installs the blueprint in `blueprints/automation/victorvcunha/guition_essential_blueprint.yaml`, the same pattern as NSPanel Essential. When compiling, the interface checks that the base package is the same version. A new version needs a `vYYYY.MM.N` tag and a GitHub release: the tag is the remote package's `ref:`, and the Marketplace offers the releases as updates.
- The code, comments and the project's internal notes are in Portuguese.

## Technical details

- ESPHome **2026.12.2** or newer (the minimum is 2026.12.0; ESP-IDF 6.1, LVGL 9). CI validates and compiles with this version on every push.
- Screen: `mipi_rgb`, model `GUITION-4848S040`, `rotation: 90` (cable down); touch calibrated from 0 to 479, with `mirror_x` and `mirror_y`.
- Performance: CPU at 240 MHz and `compiler_optimization: PERF`. Compiling needs about 3–4 GB of free RAM; with less, use `SIZE`. `flash_chip: boya`.
- Look: black background (`#000000`) and Roboto fonts from 17 to 28 px for text (the button name and area are 17 and 15), plus the big numbers.
- Icons: Material Design Icons; the fixed ones are in the base package's `ic_*` substitutions, and the configured ones in the interface's `icm_*`.

## License

MIT
