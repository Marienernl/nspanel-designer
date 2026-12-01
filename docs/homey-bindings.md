# Homey component bindings (phase 4.1/4.2)

The existing Homey app remains responsible for live capability subscriptions and
actions. This first library adds read-only value tiles to the eight existing
Moods slots. No new Nextion component IDs, TFT resources, event scripts or
ESPHome firmware are required. The existing thermostat, status icons, flow,
mood and toggle features continue working as before.

## Install / try

Install the updated Homey app from this branch (same app ID) with the existing
Bun/Homey CLI workflow in the root README. Back up your dashboard settings
before updating. The new feature needs the updated Homey app, but it does not
need a new TFT. The physical hardware compatibility test for the designer
remains outstanding.

In Homey → Apps → NSPanel → Settings → Moods, choose a tile of type
**Device value (read only)**. Select a device and capability. The app supplies
default units/decimal formatting; choose an icon and a short label. Save the
settings. Sensor updates are watched using the existing Homey CapabilitySource.
Missing or non-finite values display an ellipsis. Pressing a read-only tile
restores its normal background and does not trigger a device write or Flow.
Boolean status uses Homey's raw boolean semantics (On/Off), not inferred
open/closed or heating state.

## Local designer component library

Start the local designer as documented in [designer/README.md](../designer/README.md).
Choose **Homey-koppelingen** (http://127.0.0.1:8765/bindings).
The demo works without a Homey connection and has fictional sample devices.
Demo export is disabled.

1. In Homey Settings select the intended panel and open Moods.
2. Choose **Export catalog** and copy the JSON into the local designer.
3. Choose an empty or existing read-only tile; select a preset, compatible
   device and capability. Adjust the label, units, decimal places and optional
   percentage scaling. Apply the binding locally.
4. Export bindings, copy the JSON back to Homey and select **Import bindings**.
5. Review the changed tiles and explicitly click Save. Import does not write
   settings until the user saves. Wrong-panel imports, stale value slots,
   missing devices/capabilities and attempts to overwrite action tiles are
   rejected. Export a fresh catalog if a slot has changed.

Presets: temperature, target temperature, humidity, power, energy, battery,
on/off status, contact-alarm status, dim level (0–1 to percent), and generic
primitive values. Generic capabilities are matched by the advertised type.
The library does not assume that a particular virtual thermostat app offers
a specific custom capability. Select only capabilities actually available in
the catalog. The normal Climate page still controls one thermostat via the
existing standard capabilities; the new value tile only displays the selected
value and does not control temperature.

The local editor intentionally exchanges only metadata and edited value tiles.
No Homey tokens, Wi-Fi secrets, calendar URLs, live sensor values or Flow IDs
are exported. Device and room names and IDs are personal data; keep this
catalog private. Nothing is sent to a third-party service. The exchange is
manual and is not a continuous connection to Homey. The local preview shows
sample values, not live readings or an exact modified TFT layout.

## Tests and scope

CI tests the normalizer, preset matching, capability subscription updates,
read-only action handling, imports and browser workflow using simulated Homey
devices and the real settings UI. The hardware test still needs a real panel.
Use [the staged hardware test guide](hardware-test-nl.md) first, then test
the updated app with the known-good original TFT and a sensor-value tile.

Next phase: capability-aware actions, additional thermostat bindings and
synchronizing the layout preview with custom artwork. New arbitrary component
IDs, automatic Homey connection and multiple thermostat control are not part
of this first phase.
