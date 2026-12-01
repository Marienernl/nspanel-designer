# NSPanel Designer for Homey

A community fork of [Tim Broddin's NSPanel for Homey](https://github.com/TimBroddin/be.titansofindustry.nspanel), adding a local visual editor to his existing Homey dashboard, ESPHome firmware and Nextion display project.

**Designer v0.1.0-alpha** · [Quickstart (Dutch)](docs/quickstart-nl.md) · [Release notes](docs/release-notes-alpha.md) · [Scope and validation gates](docs/alpha-readiness.md). Alpha software for testing; physical hardware and Windows setup remain unverified. Check GitHub Releases for publication status.

## Design your NSPanel visually

**NSPanel Designer** is an optional browser-based development tool for the original Sonoff NSPanel EU (480 × 320). It complements Tim's Homey integration: Homey still manages devices, capabilities and Flows, ESPHome still handles communication, and the Nextion display still runs the compiled TFT. The designer runs locally on your computer, not on Homey or the panel.

![NSPanel Designer for Homey: the original climate screen, component layers, alignment controls and property inspector](docs/nspanel-designer.png)

<sub>Actual editor screenshot captured by Chromium using the original Nextion project. Dynamic fields use preview labels, not live Homey data.</sub>

### Why use the designer?

- Import the original HMI and edit its real Nextion components without manually copying coordinates into Nextion Editor.
- Move and resize components with smart alignment guides, grid snapping, an EU safe-area guide and undo/redo.
- Edit supported text, font, colour and placement properties; inspect touchzones and replace existing picture resources.
- Open **Ontwerplagen** to edit the original cards, round buttons and baked-in labels, with their associated Nextion fields and touch areas moving together. Rebuild all existing picture variants without changing resource IDs.
- Save changes directly to Nextion source files, validate them with [nxwright](https://github.com/nixiewright/nxwright), and render an actual Nextion preview.
- Build downloadable HMI and TFT files with the original TFT firmware while keeping component identities and existing event scripts intact.

The original Homey configuration and firmware remain available as before. You can continue using Tim's original display workflow instead of the designer.

### Homey component library

Use the existing eight Moods tiles to show read-only device values alongside flows and switches. The local **Homey-koppelingen** editor offers a component library with device/capability selection and a guarded catalog exchange with Homey settings. No new TFT or ESPHome firmware is needed for these bindings. The preview uses sample values; Homey provides the live values on the panel. See the [binding guide](docs/homey-bindings.md).

### Optional design runtime (v1)

The local **Ontwerp-runtime** editor creates a validated JSON manifest for the eight existing Moods positions, with independent display bindings and actions. Homey loads the manifest as an optional overlay; the original dashboard is preserved. No firmware or TFT changes are necessary for v1. See [design runtime and simulator](docs/design-runtime.md) for the contract, activation and performance limits.

### Optional multi-room climate

The runtime editor supports up to eight thermostats in one climate page. Build the separate room-aware TFT without modifying the original design. The Homey app validates room-specific target commands. See the [Dutch guide](docs/multi-thermostat-nl.md). Hardware validation remains outstanding.

### Studio and saved projects

The integrated Studio shares graphics and Homey bindings. Save an editable local project copy and re-open with a fresh Homey catalog. See [Homey-first design principles](docs/homey-first-nl.md), [Studio](docs/studio-nl.md) and [project snapshots](docs/projects-nl.md). The designer never replaces Homey's device logic or automation engine.

### Generic Homey controls (v3)

Existing tiles can trigger metadata-validated Homey capabilities: boolean toggles, stateless buttons, fixed numeric values and enum choices. No firmware or new touch protocol is required. See [generic controls](docs/generic-controls-nl.md).

### Screensaver settings (v4)

Configure clock/date, dark screen, timeout and brightness in Studio using the original Homey and Nextion screen controls. The original settings remain recoverable. See [screensaver guide](docs/screensaver-nl.md). Physical wake at 0% brightness remains unverified.

### Offline installation preparation

Validate a trusted design bundle against a freshly exported Homey catalog and stage the display and manifest locally. No automatic flashing or live compatibility claim. See [installation preflight](docs/install-preflight-nl.md).

### Studio workflow

Open and save local projects, exchange Homey JSON files, search device names and prepare installation files from Studio. After setup, Windows users can launch `designer/start-windows.cmd`. See [the Studio workflow](docs/studio-workflow-nl.md). Physical testing is still required.

### Studio visual workflow

Screen navigation, searchable layers, existing Homey component presets and icons, and a read-only focus preview. See [visual workflow](docs/studio-visual-nl.md). The panel runtime is unchanged.

### First-time setup

Windows users can run `designer/setup-windows.cmd` to install local desktop dependencies after explicit confirmation, then `designer/start-windows.cmd`. Studio includes a guided setup and manual physical-test checklist. See [setup assistant (Dutch)](docs/setup-assistant-nl.md). No automatic flashing or Homey installation.

### Start the designer

Install Git, Python 3.11 or later and [Bun](https://bun.sh). From the repository directory on Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r designer/requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe designer/server.py --studio
```

Open [Studio](http://127.0.0.1:8765/studio) if the browser did not open automatically. The original HMI is extracted into `.designer/source/` on the first run; edited source is reused on subsequent starts. Built files are saved in `.designer/build/`. See the [designer guide](designer/README.md) for setup, source ownership, testing and limitations.

**Development status:** HMI import, component editing, native preview and TFT compilation have passed integration and browser tests. The rebuilt TFT is not byte-identical to the original and has not been verified on physical hardware. The artwork editor regenerates Tim's original background layers, not arbitrary bitmap contents. Existing tile actions and room-aware climate are supported by the software contract; arbitrary new functional components, live preview data and direct Wi-Fi deployment are not yet supported. Keep the original TFT as a backup and verify the unmodified roundtrip on hardware before deploying edited designs.

**Ready to test on a real panel?** Follow the [Dutch Windows hardware test guide](docs/hardware-test-nl.md) for the original TFT, unmodified nxwright roundtrip, first edited TFT and rollback checklist.

## Original NSPanel for Homey dashboard

A Homey dashboard for the **Sonoff NSPanel (EU)**: a dark, image-based display design, a thin ESPHome firmware and a Homey Pro app that drives everything live.

It started from [Blackymas' NSPanel HA Blueprint](https://github.com/Blackymas/NSPanel_HA_Blueprint) (built for Home Assistant) and replaces its Home Assistant side with a Homey app.

![All pages: home, moods, thermostat, calendar, media, kitchen timer, notification, screensaver](docs/screenshots.png)

<sub>Renders of the display design with sample data, in English ([Dutch version](docs/screenshots-nl.png)). Regenerate with `bun design/export.ts && bun design/screenshots.ts [en|nl]`.</sub>

**Pages**
- **Home:** clock, date, weather, the inside temperature and up to 7 device chips (any Homey capability), plus the next calendar item.
- **Moods:** 8 tiles. Each one starts a Homey mood or flow, toggles a device, or just fires a flow trigger.
- **Thermostat:** one thermostat with its target temperature.
- **Calendar:** any public iCal link, such as a shared iCloud calendar.
- **Media:** whichever of your speakers is playing (Sonos, Apple TV and other `speaker_*` devices), with cover art, controls and volume.
- **Kitchen timer:** runs on the panel itself, so it also works when Homey is offline.
- **Notifications and screensaver.**

The two physical buttons can switch their relays or only send flow triggers. The app uses capability subscriptions for device state; the original weather, calendar and media refreshes remain. The panel's language (English or Dutch), time format and screensaver are set in Homey.

## What's in this repo

| Path | What |
|---|---|
| `firmware/` | ESPHome firmware for the panel (`nspanel.yaml`, `nspanel_ui.h`) |
| `tft/nextion/` | Nextion Editor project (`.HMI`), the compiled display file (`.tft`) and the generated fonts (`.zi`) |
| `tft/` | Display design docs: component map (`COMPONENTS.md`), build guides, page images and fonts |
| `design/` | Tim's display design as code: layout → page images, component map, Editor guides |
| `designer/` | Local visual editor, native Nextion preview, nxwright build integration and tests |
| `drivers/`, `lib/`, `settings/`, `api.ts` | The Homey app |
| `scripts/` | TFT upload helper, icon font pipeline |

## What you need

- A Sonoff NSPanel **EU** (the square 480×320 model).
- A Homey Pro (2023 or later) on the same network.
- On your computer: [ESPHome](https://esphome.io/guides/installing_esphome) 2026.6 or newer, [Bun](https://bun.sh) and the [Homey CLI](https://apps.developer.homey.app/the-basics/getting-started) (`bunx homey` works too).
- For the very first flash only: a USB-to-serial adapter (3.3 V).

## 1. Firmware

1. Create your secrets file and fill it in:

   ```sh
   cp firmware/secrets.example.yaml firmware/secrets.yaml
   ```

   - `wifi_ssid` and `wifi_password`: your Wi-Fi.
   - `api_encryption_key`: a random 32-byte key, for example from `openssl rand -base64 32`. You enter the same key in Homey later.
   - `ota_password`: the password for updates over Wi-Fi. When you're replacing other firmware over Wi-Fi, this must be the password of the firmware that is on the panel now.

2. Set the device name: change `name` under `substitutions` at the top of `firmware/nspanel.yaml` (for example `nspanel-living`).

3. Compile and flash:

   ```sh
   esphome compile firmware/nspanel.yaml
   ```

   - **The panel already runs ESPHome**, for example Blackymas: update over Wi-Fi with `esphome upload firmware/nspanel.yaml --device <panel-ip>`.
   - **The panel still runs the Sonoff firmware:** the first flash goes over USB-serial. Follow the [Blackymas install guide](https://github.com/Blackymas/NSPanel_HA_Blueprint/blob/main/docs/install.md) for opening the panel, wiring and boot mode, but flash this firmware instead of theirs (`esphome run firmware/nspanel.yaml`, then pick the serial port). After that, every update goes over Wi-Fi.

More detail, including how to go back to Blackymas: [`firmware/README.md`](firmware/README.md).

## 2. Display (TFT)

The panel's screen has its own firmware: `tft/nextion/nspanel_soft_dark.tft`. It is uploaded over Wi-Fi via the ESP.

1. **If you just flashed the firmware, wait at least a minute.** A new firmware only counts as good after 60 seconds of uptime. If the upload reboots the panel before that, the panel falls back to the previous firmware.
2. If the Homey app is already installed, **disable it** for now (Homey → Apps → NSPanel → Disable). The upload blocks the panel for about 12 minutes.
3. From the repo folder:

   ```sh
   bun install
   bun scripts/upload-tft.ts --panel <panel-ip>
   ```

   The script serves the file from your computer and tells the panel to fetch it at 115200 baud. Follow progress with `esphome logs firmware/nspanel.yaml --device <panel-ip>`. The panel reboots when the upload is done.
4. Enable the Homey app again.

If an upload fails, reboot the ESP before retrying (flash the same firmware again over Wi-Fi), then run the script again. The display continues where it stopped. The [Blackymas TFT upload guide](https://github.com/Blackymas/NSPanel_HA_Blueprint/blob/main/docs/tft_upload.md) covers more failure modes; the [lessons learned](firmware/README.md#tft-upload-lessons-learned) list what bit us.

## 3. Homey app

1. Install the app on your Homey:

   ```sh
   bun install
   bunx homey login
   bunx homey app install
   ```

   If the Homey cloud rate-limits you, add `--discovery-strategies local`.

2. In Homey, add a device: **NSPanel** → it is found on your network (ESPHome mDNS). Open the device settings and enter the **Encryption Key** from `secrets.yaml`. Check the IP address too.
3. Configure the dashboard in **Homey → Apps → NSPanel → Settings**:
   - **Home:** thermostat and chips.
   - **Moods:** the 8 tiles.
   - **Media:** your speakers, in order of preference.
   - **Calendar:** the iCal link, which you can test there.
   - **Screen:** screensaver and button modes.

   The device settings hold the panel language, the date and time format, and weather.

### More than one panel

Every panel is its own Homey device with its own dashboard. Pick the panel at the top of the settings page; chips, moods, media players, calendar, screen and buttons are saved per panel, and so are language and time format (device settings). For the firmware, give every panel its own `name` in `firmware/nspanel.yaml` (the secrets can be shared) and flash each one.

Flow cards: show or clear a notification, go to a page, play a sound, wake the screen, refresh the calendar, start the kitchen timer; triggers for the physical buttons, mood tiles and "kitchen timer finished".

## Changing the display design

Use [NSPanel Designer](designer/README.md) to edit the extracted Nextion project and compile an updated TFT, or follow Tim's original workflow below. The designer uses the original TypeScript artwork generator for the editable layers, with workspace-local overrides. It does not rewrite `design/layout.ts` or automatically sync the Homey configuration preview.

### Original TypeScript and Nextion Editor workflow

The display is image-based: every page is a picture with text fields on top. Pictures and the component map are generated from `design/layout.ts`:

```sh
bun design/export.ts       # page images → tft/assets/
bun design/components.ts   # component map → tft/COMPONENTS.md
```

Then open `tft/nextion/nspanel_soft_dark.HMI` in [Nextion Editor](https://nextion.tech/nextion-editor/) (Windows; on a Mac it runs under CrossOver), apply the changes, compile, and export the `.tft`.
- `tft/BUILD.md` covers the full build.
- `tft/ROUND2.md` is an example of an incremental update.

After rebuilding, update the font and picture ids in `lib/tftIds.json`.

The panel icons are a font built from the [Homey icon set](https://github.com/athombv/homey-vectors-public) plus your devices' own icons: `scripts/icon-font/build.py`. Nextion Editor's font generator drops private-use characters, so the icons are mapped to U+4E00 and up.

## Development

```sh
bun test            # app, design and firmware (host-compiled C++) tests
bunx tsc --noEmit
bunx homey app validate
```

## Credits and license

- Original Homey integration, ESPHome firmware, display design and architecture: [Tim Broddin / NSPanel for Homey](https://github.com/TimBroddin/be.titansofindustry.nspanel) and its contributors. This fork builds on his work rather than replacing it.
- Visual designer and integration: [Marienernl / NSPanel Designer for Homey](https://github.com/Marienernl/nspanel-designer).
- Nextion source conversion, validation, rendering and compilation: [nxwright by nixiewright](https://github.com/nixiewright/nxwright) (Apache 2.0; see its license for details).
- Hardware support, the TFT boot page and the original Nextion project: [Blackymas/NSPanel_HA_Blueprint](https://github.com/Blackymas/NSPanel_HA_Blueprint) and its contributors.
- Fonts: [Inter](https://rsms.me/inter/) (SIL OFL), plus the Ubuntu and Noto fonts that came with the Blackymas project.
- Icons: [Homey icons](https://github.com/athombv/homey-vectors-public) by Athom, and [Material Design Icons](https://pictogrammers.com/library/mdi/) for the weather.

This project is licensed under the GNU GPL v3; see [`LICENSE`](LICENSE).
