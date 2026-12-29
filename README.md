# Siegenia for Home Assistant

![Siegenia for Home Assistant](assets/homeassistant-siegenia-social.png)

[![Marketplace Catalog](https://img.shields.io/badge/Marketplace-Catalog-41BDF5.svg?style=for-the-badge)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=EvotecIT&repository=homeassistant-siegenia&category=integration)
[![CI](https://img.shields.io/github/actions/workflow/status/EvotecIT/homeassistant-siegenia/ci.yml?branch=master&style=for-the-badge&label=CI)](https://github.com/EvotecIT/homeassistant-siegenia/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/EvotecIT/homeassistant-siegenia?style=for-the-badge)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/EvotecIT/homeassistant-siegenia?style=for-the-badge)](https://github.com/EvotecIT/homeassistant-siegenia/stargazers)

Open, close, and air your Siegenia motorized windows from Home Assistant, over
your home network. Let the house ventilate itself on a schedule, close the
windows when it starts to rain, or check from bed that everything is shut.

## What you get

- **Window control:** open, close, stop, gap ventilation, and the other modes
  your controller supports.
- **Timers and opening lock,** plus the controller's own settings.
- **Alerts** when the controller reports a warning, with ready-made
  notifications, dashboard examples, and automation blueprints.
- **Works with MHS-family controllers,** each window shown as a standard
  Home Assistant cover.

Available modes depend on your controller. Moving windows can trap fingers:
keep them supervised and test automations with the opening clear.

Requires **Home Assistant 2026.7.2 or newer**. Update Home Assistant itself
before you install.

## Installation

### Home Assistant 2026.11 and newer

[![Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=EvotecIT&repository=homeassistant-siegenia&category=integration)

1. Open **Settings → Marketplace** and search for **Siegenia**.
2. Open the project and select **Install**.
3. Continue into the **Siegenia** setup flow.

If the project is missing from your catalog, choose **Add from link** and enter
`https://github.com/EvotecIT/homeassistant-siegenia`. Adding a custom repository
requires a GitHub connection.

A first installation can open setup without a restart. For updates, follow the
restart prompt shown by Home Assistant.

Existing HACS installations migrate automatically when Home Assistant upgrades
to 2026.11. The repository metadata remains in `hacs.json`.

### Home Assistant 2026.10 and older: HACS

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=EvotecIT&repository=homeassistant-siegenia&category=integration)

1. Open the repository with the button above. Alternatively, in HACS choose
   **Custom repositories**, add `https://github.com/EvotecIT/homeassistant-siegenia`,
   and select **Integration**.
2. Download **Siegenia** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration**, then choose
   **Siegenia**.

### Manual

1. Download the repository and copy `custom_components/siegenia` into your
   Home Assistant `config/custom_components` directory.
2. Restart Home Assistant.
3. Add **Siegenia** from **Settings → Devices & services**.

## Configuration

Enter the controller's host/IP, username, and password. Secure WebSockets
(`wss`, port **443**) are the default. Use certificate verification when the
certificate and hostname are trusted; otherwise keep the self-signed controller
and Home Assistant on a trusted local network.

Open **Configure** to adjust polling, heartbeat, warnings, and optional dashboard
controls. Start with the defaults, then test the available modes while the
window area is clear.

## Documentation

| I want to… | Guide |
| --- | --- |
| Remove a controller or uninstall | [Removal instructions](docs/configuration.md#remove-the-integration) |
| Configure connection and window behavior | [Configuration](docs/configuration.md) |
| Add a dashboard, timer, or automation | [Automations and dashboards](docs/automations.md) |
| Diagnose a connection or command failure | [Support and troubleshooting](docs/SUPPORT.md) |
| Use the controller from Python | [Python library](docs/python-library.md) |
| Contribute or release an update | [Development](docs/development.md) · [Releasing](docs/RELEASING.md) |

## Screenshots

![Siegenia integration overview](assets/screenshots/integration-overview.png)

## Support

[Report an issue](https://github.com/EvotecIT/homeassistant-siegenia/issues)
with the controller model, firmware, number of sashes, integration version, and
steps to reproduce. Attach diagnostics after reviewing them for personal
information. Never post controller credentials.

## Sponsor

Support development and maintenance through
[GitHub Sponsors](https://github.com/sponsors/PrzemyslawKlys).
Sponsorship is optional; these projects remain open source.

## More for your Home Assistant home

Other integrations and dashboards we maintain:

- [Dreame & MOVA mowers](https://github.com/EvotecIT/homeassistant-dreamelawnmower) — Mowing controls, maps, schedules, and supported cameras.
- [Lawn Mower Card](https://github.com/EvotecIT/lovelace-lawn-mower-card) — A dashboard for mower state, maps, and controls.
- [KEF](https://github.com/EvotecIT/homeassistant-kef) — Local control for modern and legacy speaker families.
- [Devialet](https://github.com/EvotecIT/homeassistant-devialet) — Local speaker control, with Dione support.
- [EasyControlX](https://github.com/EvotecIT/homeassistant-easycontrolx) — Connect supported Windows and macOS hosts.
- [Waste Pickup Planner](https://github.com/EvotecIT/lovelace-waste-pickup-planner) — Waste collection dates, bin overviews, cards, and badges.

For a native app connected to the same Home Assistant setup:

- [CasaRay](https://casaray.dev/) — rooms, devices, cameras, and home activity on
  iPhone, iPad, and Mac.
- [Tactra Remote](https://tactra.dev/) — media players, speakers, and TV controls
  on iPhone, iPad, Apple Watch, and Mac.

Neither app is required to use this project.


### Troubleshooting device states

Download diagnostics from the Siegenia integration entry after reproducing the
problem. Include your model, firmware, expected state and whether a physical
operation and a Home Assistant command behave differently. Review the report
before sharing it.

The report uses cached data. It counts single and per-sash responses, GENIUS B
aliases, unrecognized values and polling or push updates since setup. The most
recent 25 diagnostic event groups stay in memory. They omit raw payloads,
movement timestamps and unknown state text. Three polls without a recognizable
state raise a Repair. A recognized update clears it.
