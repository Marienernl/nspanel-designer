# NSPanel Designer (native Nextion preview)

This is the local browser editor for the existing Sonoff NSPanel EU HMI. It uses
the original project as a template and the tested nxwright 0.5.6 commit. No
Homey credentials or panel connection are required to edit or build.

## Windows

For the v0.3.0-alpha test version, see the [Dutch quickstart](../docs/quickstart-nl.md) and [release notes](../docs/release-notes-alpha.md).

For guided setup, run `designer/setup-windows.cmd` after installing Git, Python 3.13 (64-bit) for Windows and Bun. Confirm the local dependency installation, then use `designer/start-windows.cmd`. In Studio, **Aan de slag** covers starting a design; **Homey en projecten** holds catalog and project actions; **Installeren** presents hardware and backup checks before installation preparation. See [setup assistant (Dutch)](../docs/setup-assistant-nl.md).

### Advanced setup / troubleshooting only

The Windows installer is the recommended route. If it cannot be used, install Git, Python 3.13 (64-bit) for Windows and Bun and run these commands from the repository in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r designer/requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe designer/server.py --studio
```

Open http://127.0.0.1:8765/studio in Chrome or Edge if needed. On Linux/macOS, substitute
`python3 -m venv .venv` and `.venv/bin/python`.

## Guided firmware installation

Choose **Paneel voorbereiden** in Studio. For firmware operations, install ESPHome in the same virtual environment (the Windows setup offers this separately). For existing panels, retain the original secrets.yaml and firmware recovery information. For new panels, the wizard can create the local Wi-Fi configuration once. Local ESPHome discovery and TCP reachability are not proof of panel identity. See [the setup guide](../docs/setup-assistant-nl.md).

## Artwork mode (optional dependencies)

The full setup above includes Chromium and the browser package. For native editing only, install `designer/requirements-native.txt` instead. To add artwork mode later, install [Bun](https://bun.sh) and:

```powershell
.\.venv\Scripts\python.exe -m pip install -r designer/requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

Open **Ontwerplagen bewerken** in the editor (or `http://127.0.0.1:8765/artwork`). The artwork mode reads the original fitted `PAGES` from `design/layout.ts` using Bun. It uses Tim's actual `renderPage` function to regenerate the normal, active and hidden picture variants. The editing canvas shows approximate sample data; the saved native preview comes from nxwright.

Select a card, round button or static label and drag, resize or adjust its properties. Explicit bindings move and scale the associated existing Nextion components and touch zones, while preserving their names, IDs and code. Timer preset labels and the nested notification card follow their parent. Add decorative cards or static labels (no new actions). Existing functional artwork cannot be deleted. Boot artwork and firmware-controlled cover geometry are protected in this mode.

Saving requires confirmation and regenerates the entire page's background variants. This replaces any manually imported pictures used by that page. It validates the source and rolls back on errors. Existing picture IDs and file formats are retained. The source and artwork metadata live in `.designer/source/` and `.designer/artwork/`; back up both together. Only the original layer geometry and supported properties are editable, not arbitrary gradients or bitmap content. The Homey settings preview and upstream `design/layout.ts` are not rewritten.

## Homey component bindings (standalone fallback)

Prefer **Homey en projecten** in Studio for direct catalog retrieval and compatible settings publication. For offline use, open **Homey-koppelingen** in the local editor or navigate to http://127.0.0.1:8765/bindings. Use a demo catalog or export actual device metadata from the updated Homey app. Apply read-only value tiles to empty or existing value slots, then import the patch into Homey settings and save. No new TFT is needed. See [Homey bindings](../docs/homey-bindings.md) for the full workflow and limitations.

## Design runtime and simulator (standalone fallback)

Open **Ontwerp-runtime** or http://127.0.0.1:8765/runtime. Use the demo without Homey, or import a design catalog from the updated app. Configure values, toggles and Flows, simulate offline and export the versioned manifest. Import into Homey and explicitly save; disable the overlay to restore the original dashboard. See [design runtime](../docs/design-runtime.md). v1 preserves existing component IDs and events and does not build a new TFT.

## Multiple thermostats (optional)

Use the Klimaat section of the runtime editor to configure up to eight rooms and simulate their independent target temperatures. Version 2 requires the separate room-aware TFT built by `designer/build_rooms.py`. See [Dutch setup and hardware test guide](../docs/multi-thermostat-nl.md).

## Offline design bundle

In /runtime, choose **Bouw ontwerp-ZIP** to compile the saved graphics and the current manifest into one offline ZIP. The manifest determines the standard or room-aware TFT. This does not install anything; the existing Homey JSON import remains available. See [Dutch bundle guide](../docs/design-bundle-nl.md) for validation, CLI usage and limitations.

## Integrated Studio

Open **Studio** or http://127.0.0.1:8765/studio to edit the saved graphics alongside Homey bindings and simulated values. Screen selection, graphical save guards and export are shared. See [Studio guide (Dutch)](../docs/studio-nl.md). The standalone editors still work.

## Saved projects

Save a local project copy from the runtime or Studio with the current validated manifest and saved graphics. Re-open it in the Studio project selector or using the existing workspace argument, then load a fresh Homey catalog. See [project guide (Dutch)](../docs/projects-nl.md) and [Homey-first principles](../docs/homey-first-nl.md).

## Generic Homey controls

Choose Homey-capability bedienen in the runtime inspector to configure a validated action on an existing tile. See [generic controls (Dutch)](../docs/generic-controls-nl.md).

## Screensaver settings

Select Screensaver in Studio to edit the existing screen behavior, simulate clock or darkness and include the settings in a v4 manifest. See [screensaver (Dutch)](../docs/screensaver-nl.md).

## Offline installation preflight (fallback)

Prefer **Installeren** in Studio and its direct Homey connection. For offline use, use the existing design ZIP and a fresh Homey catalog to validate and prepare local installation files. See [installation preflight (Dutch)](../docs/install-preflight-nl.md).

## Studio workflow and Windows launcher

After the initial setup, double-click `designer/start-windows.cmd` or run `python designer/server.py --studio` in the configured environment. See [the Dutch Studio workflow](../docs/studio-workflow-nl.md) for projects, catalog files and installation preparation.

## Visual workflow

See [Studio visual workflow (Dutch)](../docs/studio-visual-nl.md) for screen navigation, component presets, original Homey icons and the non-saving preview mode.

## Workflow

1. On first start, the original HMI is extracted to `.designer/source/`.
   Subsequent starts reuse that folder. It is the authoritative editable source
   for this workflow; Tim's TypeScript generator is not automatically synced.
2. Select a page and a real Nextion component. Drag, resize or enter positions;
   use smart snapping, grid, touchzone overlay and the EU safe-area guide.
3. Save. The actual page TOML is updated and nxwright checks the source;
   a failed check rolls back the edit. The original HMI, resource order,
   component IDs, names and event scripts are not changed.
4. Use Echte preview for the nxwright-rendered saved page. It shows the
   component defaults, not live Homey values. The editing canvas approximates
   text and shows placeholders where Homey fills in the values.
5. Build HMI and TFT with the original TFT firmware. The generated artifacts
   are in `.designer/build/` and can be downloaded from the editor.

In the native component mode, backgrounds and buttons baked into page pictures
are not movable Nextion objects. Use the artwork mode for those original
layers and their variants, or replace a picture manually using an image with
the same dimensions. Manual replacements can be overwritten by artwork saves.
Adding/removing/renaming functional components and editing events are deliberately
not supported: those operations require coordinated Homey and ESPHome changes.

In native component mode, moving a touchzone does not move the graphic
underneath it; use the artwork mode for coordinated changes. Media cover placement is firmware-defined;
do not change cover geometry without adjusting and testing ESPHome.

## Flashing

Follow the [staged hardware test guide (Dutch, Windows)](../docs/hardware-test-nl.md).
For normal updates, use **Paneel voorbereiden** and **Installeren** in Studio. For the first hardware compatibility test only, confirm the original TFT works, then test an unmodified nxwright roundtrip and a small edit. The compiler output is not byte-identical to the original. The hardware guide retains the explicit CLI reference-TFT upload for these tests and recovery. Do not mix the CLI and Studio upload workflows. Physical verification is mandatory.

Keep backups of `.designer/source/` before larger edits. To start over, stop
the server and rename both `.designer/source/` and `.designer/artwork/`; the next start extracts the original HMI.

## Tests

`python designer/test_native.py -v` exercises the real HMI, page rendering,
validation, source preservation and compilation. Browser testing uses
Playwright (`pip install playwright`, `python -m playwright install chromium`,
then `python designer/test_browser.py`). With Bun also installed, run
`python designer/test_artwork.py -v` to test linked touch areas, artwork
variants, persistence, browser editing and compilation. CI runs these tests.

The server listens on localhost only. Do not expose it on the network.
