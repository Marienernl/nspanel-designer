# Design manifest and optional Homey runtime (v1)

The first version of the data-only design contract is a deliberately bounded
extension of Tim Broddin's existing Homey dashboard. The original dashboard
remains the default. The optional runtime overlays selected tiles on the
existing Moods page; it does not change the TFT, ESPHome, page IDs, component
IDs, picture IDs or event protocol. Unowned tiles still use the original view,
subscriptions and ActionRunner. No imported scripts or arbitrary Nextion
commands are executed.

## Design contract

The canonical v1 manifest is one JSON document. It identifies the destination
panel, template and version, and contains at most eight components. Each
component declares its existing tile slot, label and icon, an independent
display binding (static label or live capability value), and one action (none,
toggle a confirmed boolean onoff capability, or trigger a normal/Advanced
Flow). The target template is soft-dark-eu-v1. The Homey app validates the
manifest before storing it, including the actual available device capabilities
and writable onoff metadata and the Flow ID/type. Unknown fields, versions,
pages, duplicate slots, malformed targets and unsupported action types fail
validation. The original stored dashboard configuration is preserved.

For example (replace the IDs with real IDs from your own catalog):

```json
{
  "format": "nspanel-design",
  "version": 1,
  "template": "soft-dark-eu-v1",
  "panelId": "your-panel-id",
  "name": "Living room",
  "pages": ["moods"],
  "components": [
    {
      "slot": 1,
      "label": "Living",
      "icon": "",
      "display": {
        "kind": "value",
        "deviceId": "your-thermostat-id",
        "capability": "measure_temperature",
        "unit": "°C",
        "decimals": 1,
        "scale": 1
      },
      "action": { "kind": "none" }
    },
    {
      "slot": 2,
      "label": "Light",
      "icon": "",
      "display": { "kind": "label" },
      "action": { "kind": "toggle", "deviceId": "your-light-id" }
    }
  ]
}
```

This is the configuration half of the proposed future deployment bundle.
A ZIP containing a matching compiled TFT, full component graph, checksums and
atomic installation/recovery is not implemented. v1 does not verify the actual
installed TFT binary. Use only a panel running the compatible original
Soft Dark EU TFT (or a layout edit preserving its IDs and events).

## Design and test offline

Start the local designer as documented in [designer/README.md](../designer/README.md).
Open **Ontwerp-runtime** at http://127.0.0.1:8765/runtime. Click Demo to use
fictional devices. Select an existing tile slot, choose label or value, select
the capability and optionally a toggle or Flow action, then apply. The
simulator changes sample values and reports simulated actions. It never sends
commands to Homey; demo export is disabled. The preview is conceptual, not
an exact TFT rendering.

## Use with Homey

The updated Homey app must be installed from this branch first. Follow the
original CLI installation guide. Then in Homey Settings > NSPanel > Moods:

1. Select the intended panel. Export the **design catalog** (not the older
   value-only catalog). It includes device/capability metadata, Flow names
   and IDs, underlying tile labels, and the current manifest. Keep this
   private: it contains personal device and room metadata but no credentials.
2. Paste the catalog into the runtime editor. Configure the component and
   action for each slot to override. Existing actions are not deleted.
3. Export the manifest JSON. Paste it back into the design field in Homey.
   Choose Import design. Review the action targets and the warning about
   temporarily covered legacy tiles. Save explicitly to activate.
4. To roll back, choose Restore original dashboard and Save. All underlying
   original tiles and actions reappear. No reflash is required.

The runtime and the designer remain separate programs. The runtime
interprets the manifest; for subsequent v1 configuration changes you do not
need to reinstall the app. A new runtime version or new TFT component/event
types still require compatible software and possibly a new TFT.

## Performance

- CapabilitySource subscribes only to active bindings, deduplicated by device
  and capability. Overlaid legacy bindings are no longer watched unless used
  elsewhere. Bursts of capability events are coalesced in a 16 ms render window.
- The manifest is parsed and indexed on configuration changes, not each
  sensor update. The runtime overlays text and existing picture properties;
  all artwork remains compiled and static.
- PanelRenderer retains latest desired values and sends changed properties
  only. At most one property flush is in flight, with up to 40 properties per
  batch. Explicit touch corrections and the visible page have priority,
  including when they arrive during a background batch. The amount of work
  per flush is bounded. Reconnect invalidates old delivery state; failure
  retains dirty values without a tight retry loop.
- The existing ESP32 page cache and local Nextion touch feedback remain in
  place. Action execution is independent of the property flush. A custom
  toggle refuses unknown state, and an in-flight action is guarded against
  repeat taps on its tile.
- Tests exercise 1,000 updates across twenty sources, concurrent flushes,
  touch corrections during transfers, reconnect and latest-value behavior.
  These are software-level throughput/correctness tests, not measurements of
  physical display latency. The transport call returns after issuing the
  ESPHome service; it is not an acknowledgement that pixels have been drawn.

## Boundaries and next steps

The manifest is opt-in and v1 intentionally supports only the eight existing
Moods positions. There is no arbitrary page creation, no new event protocol,
no real-time local Homey connection, no direct deployment and no multiple
thermostat control. The original Climate page can still control its one
configured thermostat. Adaptive Thermostat can supply a value when the
advertised capability matches; its custom capabilities are not assumed.

Complete [hardware validation](hardware-test-nl.md) of the original TFT,
unmodified compiler output and edited TFT. Then test manifest activation,
read-only values, toggle/Flow actions, rollback and touch responsiveness on a
real panel. Use a harmless test device and Flow. Extend the manifest to typed
additional page/component kinds only after this baseline; keep compatibility
and latency budgets explicit. Target local touch feedback <100 ms, page
switch <300 ms and confirmed Homey feedback preferably <500 ms. These are
goals, not measured guarantees.
