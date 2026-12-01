import { CapabilityRef, capKey } from '../config';

export interface CapabilityInstance { destroy(): void }

export interface WatchableDevice {
  capabilitiesObj?: Record<string, { value?: unknown }> | null;
  makeCapabilityInstance(capabilityId: string, listener: (value: unknown) => void): CapabilityInstance;
}

export interface DeviceProvider { getDevice(deviceId: string): Promise<WatchableDevice> }

// Live view of subscribed Homey values. No additional polling.
// Failed refs remain null and are retried on the next watch() call.
export class CapabilitySource {
  readonly values = new Map<string, unknown>();
  private readonly instances = new Map<string, CapabilityInstance>();
  private readonly listeners = new Map<string, symbol>();
  private generation = 0;

  constructor(
    private readonly devices: DeviceProvider,
    private readonly onChange: () => void,
    private readonly error: (...args: unknown[]) => void = () => {},
  ) {}

  async watch(refs: CapabilityRef[]): Promise<void> {
    const generation = ++this.generation;
    const wanted = new Map(refs.map((r) => [capKey(r.deviceId, r.capability), r]));
    let changed = false;

    for (const [key, instance] of this.instances) {
      if (wanted.has(key)) continue;
      this.listeners.delete(key);
      this.instances.delete(key);
      instance.destroy();
    }
    for (const key of [...this.values.keys()]) {
      if (wanted.has(key)) continue;
      this.values.delete(key);
      changed = true;
    }

    // One device lookup per watch pass, even when several tiles use its values.
    const devices = new Map<string, Promise<WatchableDevice>>();
    for (const [key, ref] of wanted) {
      if (generation !== this.generation) return;
      if (this.instances.has(key)) continue;
      const token = Symbol(key);
      try {
        let pending = devices.get(ref.deviceId);
        if (!pending) {
          pending = this.devices.getDevice(ref.deviceId);
          devices.set(ref.deviceId, pending);
        }
        const device = await pending;
        // A newer configuration or destroy() invalidates an outstanding lookup.
        if (generation !== this.generation) return;
        this.values.set(key, device.capabilitiesObj?.[ref.capability]?.value ?? null);
        this.listeners.set(key, token);
        const instance = device.makeCapabilityInstance(ref.capability, (value) => {
          // A callback already queued by a removed subscription must be ignored.
          if (this.listeners.get(key) !== token) return;
          this.values.set(key, value);
          this.onChange();
        });
        if (generation !== this.generation || this.listeners.get(key) !== token) {
          if (this.listeners.get(key) === token) this.listeners.delete(key);
          instance.destroy();
          return;
        }
        this.instances.set(key, instance);
      } catch (err) {
        if (generation !== this.generation) return;
        this.listeners.delete(key);
        this.error(`Cannot watch ${key}:`, err);
        this.values.set(key, null);
      }
      changed = true;
    }
    if (changed && generation === this.generation) this.onChange();
  }

  destroy(): void {
    this.generation++;
    this.listeners.clear();
    for (const instance of this.instances.values()) instance.destroy();
    this.instances.clear();
    this.values.clear();
  }
}
