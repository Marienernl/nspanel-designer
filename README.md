# NSPanel Designer for Homey

Design your Sonoff NSPanel EU visually, using your existing Homey devices, capabilities and Flows.

NSPanel Designer is an independent fork of [Tim Broddin's original NSPanel for Homey](https://github.com/TimBroddin/be.titansofindustry.nspanel). It adds a local visual Studio and optional dashboard extensions while retaining his Homey, ESPHome and Nextion architecture.

[![Version](https://img.shields.io/badge/version-v0.2.0--alpha-blue)](https://github.com/Marienernl/nspanel-designer/releases/tag/v0.3.0-alpha) [![License](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

> **Alpha:** software tests are not proof of hardware compatibility. Physical NSPanel compatibility, real Homey integration, Windows setup and panel responsiveness still require practical testing.

## Get started on Windows

**[Download NSPanel Designer v0.3.0-alpha](https://github.com/Marienernl/nspanel-designer/releases/tag/v0.3.0-alpha)**

1. Download the `nspanel-designer-0.3.0-alpha.zip` asset and extract it to a folder.
2. Install [Git](https://git-scm.com/), [Python 3.13 (64-bit)](https://www.python.org/downloads/windows/) (with the Windows Launcher) and [Bun](https://bun.sh/) if not already installed.
3. Double-click `designer/setup-windows.cmd` and confirm the installation of the local Python packages and Chromium. Choose ESPHome if you need to install firmware. The Windows starter selects Python 3.13 explicitly, even when a newer Python is installed. If optional ESPHome setup fails, Studio can still be used for design.
4. Double-click `designer/start-windows.cmd` to open Studio.
5. Open **Aan de slag** to explore the demo without hardware, or **Paneel voorbereiden** for the guided firmware workflow.

Studio runs locally in your browser at [http://127.0.0.1:8765/studio](http://127.0.0.1:8765/studio). The setup script installs desktop dependencies and optionally ESPHome; it is not a standalone Windows executable and does not install the Homey app or flash the panel.

[Windows quickstart (Dutch)](docs/quickstart-nl.md) · [Setup assistant](docs/setup-assistant-nl.md) · [Advanced setup and other platforms](designer/README.md)

## What you can design

| Feature | Description |
| --- | --- |
| Visual Studio | Edit artwork and linked touchzones together; add, duplicate and delete decorative cards and labels. Studio generates the display images from the design. |
| Homey components | Configure the eight existing Moods tiles with device values, switches, Flows, stateless buttons, fixed numeric values and enum choices. |
| Climate | Configure up to eight thermostats on the existing climate page, using the optional room-aware TFT. |
| Screensaver | Configure clock and date, brightness, timeout, dark screen or disabled mode using the original screen settings. |
| Preview | Preview generated artwork from the current draft with simulated Homey values, including the protected boot screen, without changing saved files. |
| Guided installation | Prepare local Wi-Fi credentials, compile and install firmware, discover ESPHome devices and transfer a matching TFT with explicit checks. |
| Projects and export | Save local project copies, build HMI/TFT files, export validated manifests and prepare installation ZIPs. |

## Fixed household interface in development

The current development branch also contains a separately built personal TFT with a central home thermostat and fixed navigation to room-based climate, lights, shutters and music. Climate combines selected TRVs and air conditioners by Homey room. An explicitly selected Homey heat-demand signal turns the complete home screen orange while heating is active.

![Fixed household interface mockups](docs/mockups/personal-panel-overview.png)

This variant compiles to a real HMI/TFT and has runtime tests, but it is not yet part of the guided Studio installation and has not been verified on physical hardware. See [the Dutch implementation and test guide](docs/personal-panel-nl.md).

The Studio works with the original dashboard screens, including Home, Moods, Climate, Calendar, Media, Timer, Notifications and Screensaver. It is not yet a free-form editor for new functional pages.

![Original NSPanel dashboard screens with sample data](docs/screenshots.png)

<sub>Original display design with sample data. [Dutch screen renders](docs/screenshots-nl.png).</sub>

## How it works

The designer is an optional desktop tool. Homey remains responsible for devices and automation; ESPHome handles communication and the Nextion display runs the compiled TFT. The Studio can be closed after installation.

1. Open **Paneel voorbereiden** for a new panel: configure Wi-Fi, compile and install firmware using the guided steps. Existing compatible panels can skip firmware installation.
2. Install the updated Homey app separately and pair the panel. In **Homey en projecten**, connect to Homey with its IP address and Homey API key.
3. Edit your dashboard in **Ontwerpen** and save changes.
4. Open **Installeren**. Studio retrieves current Homey data, compares the design with your confirmed TFT backup and guides any necessary display transfer and settings publication. Check the physical result before activating settings. For normal compatible design updates, no terminal commands or manual JSON exchange are needed when the direct connection works. Switching the climate variant also supports direct publication after Studio transfers the matching TFT and you confirm the physical screen. Manual import remains a fallback for externally installed displays.

The original dashboard is preserved beneath the optional design overlay. Restoring it does not automatically restore a previously flashed TFT.

## Before installing on a physical NSPanel

Use the original Sonoff NSPanel EU (480 × 320). The local wizard supports new Wi-Fi configuration, ESPHome compilation and explicitly confirmed USB or OTA installation, local ESPHome discovery and TFT transfer. The updated Homey app is installed separately. Hardware identity, backups and physical results must be checked by the user.

Follow the [physical hardware test guide](docs/hardware-test-nl.md) in order: original firmware and TFT, unmodified compiler roundtrip, then a small design change. Only proceed with the optional extensions once the baseline works.

Back up the actual installed TFT, full Homey configuration and firmware recovery information. The fork retains the original Homey app ID, so do not assume it can be installed alongside Tim's app. Never work on an open panel connected to mains power.

## Documentation

| Guide | Purpose |
| --- | --- |
| [Quickstart](docs/quickstart-nl.md) | Install and explore Studio |
| [Visual Studio](docs/studio-visual-nl.md) | Screens, layers, component presets and preview |
| [Homey controls](docs/generic-controls-nl.md) | Supported capability actions |
| [Multiple thermostats](docs/multi-thermostat-nl.md) | Optional climate extension |
| [Screensaver](docs/screensaver-nl.md) | Clock, darkness and wake behaviour |
| [Projects](docs/projects-nl.md) | Save and reopen designs |
| [Installation and recovery](docs/install-preflight-nl.md) | Guided installation and recovery |
| [Firmware](firmware/README.md) · [Display build](tft/BUILD.md) | Original low-level installation and build details |
| [Release notes](docs/release-notes-alpha.md) · [Validation status](docs/alpha-readiness.md) | Known limitations and outstanding tests |

Most Studio guides are currently in Dutch. For Tim's original dashboard, supported Homey features and original development workflow, see the [upstream repository](https://github.com/TimBroddin/be.titansofindustry.nspanel).

## Credits and license

- Original Homey integration, ESPHome firmware, display design and architecture: [Tim Broddin / NSPanel for Homey](https://github.com/TimBroddin/be.titansofindustry.nspanel) and its contributors.
- Visual designer and extensions: [Marienernl / NSPanel Designer for Homey](https://github.com/Marienernl/nspanel-designer).
- Nextion conversion, validation, rendering and compilation: [nxwright by nixiewright](https://github.com/nixiewright/nxwright) (Apache 2.0).
- Original hardware support and Nextion project: [Blackymas / NSPanel HA Blueprint](https://github.com/Blackymas/NSPanel_HA_Blueprint) and its contributors.
- Fonts: [Inter](https://rsms.me/inter/) (SIL OFL), Ubuntu and Noto from the original project.
- Icons: [Homey icons by Athom](https://github.com/athombv/homey-vectors-public) and [Material Design Icons](https://pictogrammers.com/library/mdi/).

Licensed under [GNU GPL v3](LICENSE).
