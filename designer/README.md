# NSPanel Designer (native Nextion preview)

This is the local browser editor for the existing Sonoff NSPanel EU HMI. It uses
the original project as a template and the tested nxwright 0.5.6 commit. No
Homey credentials or panel connection are required to edit or build.

## Windows

From this repository in PowerShell, with Git and Python 3.11+ installed:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "git+https://github.com/nixiewright/nxwright.git@e9443a409cc9deb866db7486854fa962d382accc"
.\.venv\Scripts\python.exe designer/server.py
```

Open http://127.0.0.1:8765 in Chrome or Edge. On Linux/macOS, substitute
`python3 -m venv .venv` and `.venv/bin/python`.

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

Backgrounds and buttons baked into a page's pictures are not movable Nextion
objects. Replace an existing picture using an image with the same dimensions,
which retains the resource ID. If the picture is shared or has state variants,
check all affected screens and update corresponding variants separately.
This is not yet a full visual recreation of Tim's TypeScript artwork editor.
Adding/removing/renaming functional components and editing events are deliberately
not supported: those operations require coordinated Homey and ESPHome changes.

Moving a touchzone does not move the graphic underneath it, and vice versa.
Keep artwork and touchzones aligned. Media cover placement is firmware-defined;
do not change cover geometry without adjusting and testing ESPHome.

## Flashing

Do not deploy the rebuilt TFT until the physical device has been verified with
the unmodified roundtrip TFT. The compiler output differs in binary form from
the original. To deploy after verification, make a backup of the original
TFT and use Tim's upload helper with the rebuilt file at its expected path;
see the upstream README. This editor deliberately never uploads firmware.

Keep backups of `.designer/source/` before larger edits. To start over, stop
the server and rename that folder; the next start extracts the original HMI.

## Tests

`python designer/test_native.py -v` exercises the real HMI, page rendering,
validation, source preservation and compilation. Browser testing uses
Playwright (`pip install playwright`, `python -m playwright install chromium`,
then `python designer/test_browser.py`). CI runs both.

The server listens on localhost only. Do not expose it on the network.
