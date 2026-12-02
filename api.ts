'use strict';

import type { DashboardConfig } from './lib/config';

/* eslint-disable @typescript-eslint/no-explicit-any, @typescript-eslint/no-var-requires, global-require */
const { createHash }: typeof import('crypto') = require('crypto');
const { loadConfig, normalizeConfig, parsePersonalProfile, validatePersonalProfile }: typeof import('./lib/config') = require('./lib/config');
const { parseDesign, validateDesignTargets }: typeof import('./lib/design/DesignRuntime') = require('./lib/design/DesignRuntime');
const homeyIcons: Record<string, string> = require('./lib/homeyIcons.json');
const { fetchCalendar, parseUpcoming }: typeof import('./lib/sources/calendar') = require('./lib/sources/calendar');

async function appApi(homey: any): Promise<any> {
  const { HomeyAPI } = require('homey-api');
  return HomeyAPI.createAppAPI({ homey });
}

function findPanel(homey: any, deviceId: string): any {
  const device = homey.drivers.getDriver('nspanel').getDevices().find((d: any) => d.getData().id === deviceId);
  if (!device) throw new Error(`NSPanel ${deviceId} not found`);
  return device;
}

async function listDevices(homey: any): Promise<Record<string, unknown>> {
    const result: Record<string, unknown> = {};
    for (const device of homey.drivers.getDriver('nspanel').getDevices()) {
      const { id } = device.getData();
      result[id] = {
        id, name: device.getName(), zoneName: '', driverId: 'nspanel', capabilities: [], capabilitiesObj: {},
      };
    }
    const { HomeyAPI } = require('homey-api');
    const api = await HomeyAPI.createAppAPI({ homey });
    const [zones, devices] = await Promise.all([api.zones.getZones(), api.devices.getDevices()]);
    for (const [id, d] of Object.entries(devices) as [string, any][]) {
      if (result[id]) continue;
      result[id] = {
        id,
        name: d.name,
        zoneName: zones[d.zone]?.name ?? '',
        zoneId: typeof d.zone === 'string' ? d.zone : '',
        driverId: d.driverId,
        class: typeof d.class === 'string' ? d.class : '',
        iconUrl: d.iconObj?.url ?? null,
        capabilities: d.capabilities ?? [],
        capabilitiesObj: Object.fromEntries(Object.entries(d.capabilitiesObj ?? {})
          .map(([c, o]: [string, any]) => [c, { title: o?.title ?? c, units: o?.units ?? '', type: o?.type ?? '', getable: typeof o?.getable === 'boolean' ? o.getable : undefined, setable: o?.setable === true, min: o?.min, max: o?.max, step: o?.step, excludeMin: o?.excludeMin, excludeMax: o?.excludeMax, uiComponent: o?.uiComponent, values: Array.isArray(o?.values) ? o.values.map((v: any) => ({ id: v?.id, title: typeof v?.title === 'string' ? v.title : v?.title?.nl ?? v?.title?.en ?? v?.id })) : undefined }])),
      };
    }
    return result;
  }

async function listFlows(homey: any): Promise<Array<{ id: string; name: string; advanced: boolean }>> {
    const api = await appApi(homey);
    const [flows, advanced] = await Promise.all([api.flow.getFlows(), api.flow.getAdvancedFlows()]);
    return [
      ...Object.values(flows as Record<string, any>).map((f) => ({ id: f.id, name: f.name, advanced: false })),
      ...Object.values(advanced as Record<string, any>).map((f) => ({ id: f.id, name: f.name, advanced: true })),
    ].sort((a, b) => a.name.localeCompare(b.name));
  }

// Serialize configuration writes for each panel. The design-only endpoint
// never accepts a full dashboard config from the desktop.
const writes = new Map<string, Promise<unknown>>();
async function withPanelWrite<T>(id: string, work: () => Promise<T>): Promise<T> {
  const prior = writes.get(id) ?? Promise.resolve();
  const next = prior.catch(() => undefined).then(work);
  writes.set(id, next);
  try { return await next; } finally { if (writes.get(id) === next) writes.delete(id); }
}
function panelConfig(device: any): DashboardConfig {
  return loadConfig({ dashboardConfig: device.getStoreValue('dashboardConfig'), nspanelConfig: device.getStoreValue('nspanelConfig') });
}
function designState(config: DashboardConfig) {
  return {
    revision: createHash('sha256').update(JSON.stringify(config)).digest('hex'),
    design: config.design ?? null, moods: config.moods, screen: config.screen, personal: config.personal ?? null,
  };
}

module.exports = {
  async getDesignState({ homey, params }: { homey: any; params: { deviceId: string } }) {
    return designState(panelConfig(findPanel(homey, params.deviceId)));
  },

  async putDesignState({ homey, params, body }: { homey: any; params: { deviceId: string }; body: unknown }) {
    const raw = body && typeof body === 'object' ? body as Record<string, unknown> : {};
    if (typeof raw.expectedRevision !== 'string' || !/^[a-f0-9]{64}$/.test(raw.expectedRevision)) throw new Error('Invalid design revision');
    const design = parseDesign(raw.design, params.deviceId);
    return withPanelWrite(params.deviceId, async () => {
      const device = findPanel(homey, params.deviceId);
      const previous = panelConfig(device);
      if (designState(previous).revision !== raw.expectedRevision) throw new Error('Homey settings changed; reload and review the current design first');
      // Adding or removing the room layout changes the required TFT variant.
      if (Boolean(previous.design?.climate) !== Boolean(design.climate)) {
        const display = raw.confirmedDisplay as Record<string, unknown> | undefined;
        if (!display || display.userChecked !== true || display.variant !== (design.climate ? 'rooms' : 'standard')
          || typeof display.sha256 !== 'string' || !/^[a-f0-9]{64}$/.test(display.sha256)) {
          throw new Error('Climate display variant changed; install and physically verify the matching TFT in Studio first');
        }
      }
      const [devices, flows] = await Promise.all([
        listDevices(homey),
        design.components.some(c => c.action.kind === 'flow') ? listFlows(homey) : Promise.resolve([]),
      ]);
      validateDesignTargets(design, devices, flows);
      const latest = panelConfig(device);
      if (designState(latest).revision !== raw.expectedRevision) throw new Error('Homey settings changed; reload and review the current design first');
      const config = normalizeConfig({ ...latest, design });
      await device.setStoreValue('dashboardConfig', config);
      await device.onConfigUpdated();
      return designState(panelConfig(device));
    });
  },

  async getDevices({ homey }: { homey: any }): Promise<Record<string, unknown>> { return listDevices(homey); },

  // Icons a chip or mood tile can use: the Homey icon font on the panel (lib/homeyIcons.json).
  async getIcons(): Promise<Record<string, string>> {
    return homeyIcons;
  },

  async getConfig({ homey, params }: { homey: any; params: { deviceId: string } }): Promise<DashboardConfig> {
    const device = findPanel(homey, params.deviceId);
    return loadConfig({ dashboardConfig: device.getStoreValue('dashboardConfig'), nspanelConfig: device.getStoreValue('nspanelConfig') });
  },

  async putConfig({ homey, params, body }: { homey: any; params: { deviceId: string }; body: unknown }): Promise<DashboardConfig> {
    return withPanelWrite(params.deviceId, async () => {
      const device = findPanel(homey, params.deviceId);
      const previous = loadConfig({ dashboardConfig: device.getStoreValue('dashboardConfig'), nspanelConfig: device.getStoreValue('nspanelConfig') });
      const raw = body && typeof body === 'object' ? body as Record<string, unknown> : {};
      const hasDesign = Object.prototype.hasOwnProperty.call(raw, 'design');
      const design = hasDesign ? (raw.design === null ? null : parseDesign(raw.design, params.deviceId)) : previous.design;
      if (design && JSON.stringify(design) !== JSON.stringify(previous.design)) {
        const [devices, flows] = await Promise.all([
          listDevices(homey),
          design.components.some(c => c.action.kind === 'flow') ? listFlows(homey) : Promise.resolve([]),
        ]);
        validateDesignTargets(design, devices, flows);
      }
      const hasPersonal = Object.prototype.hasOwnProperty.call(raw, 'personal');
      const personal = hasPersonal ? parsePersonalProfile(raw.personal) : previous.personal;
      if (hasPersonal && personal && JSON.stringify(personal) !== JSON.stringify(previous.personal)) {
        validatePersonalProfile(personal, await listDevices(homey), previous.personal);
      }
      const config = normalizeConfig({ ...raw, ...(design !== undefined ? { design } : {}), ...(personal !== undefined ? { personal } : {}) });
      await device.setStoreValue('dashboardConfig', config);
      await device.onConfigUpdated();
      return config;
    });
  },

  async getMoods({ homey }: { homey: any }): Promise<Array<{ id: string; name: string; zone: string }>> {
    const api = await appApi(homey);
    const [moods, zones] = await Promise.all([api.moods.getMoods(), api.zones.getZones()]);
    return Object.values(moods as Record<string, any>)
      .map((m) => ({ id: m.id, name: m.name, zone: zones[m.zone]?.name ?? '' }))
      .sort((a, b) => (a.zone + a.name).localeCompare(b.zone + b.name));
  },

  async getFlows({ homey }: { homey: any }): Promise<Array<{ id: string; name: string; advanced: boolean }>> { return listFlows(homey); },

  async postCalendarTest({ homey, body }: { homey: any; body: { url?: string } }): Promise<Array<{ start: string; allDay: boolean; title: string }>> {
    const ics = await fetchCalendar(String(body?.url ?? '').trim());
    return parseUpcoming(ics, new Date(), 14, homey.clock.getTimezone())
      .slice(0, 5)
      .map((e) => ({ start: e.start.toISOString(), allDay: e.allDay, title: e.title }));
  },
};
/* eslint-enable @typescript-eslint/no-explicit-any, @typescript-eslint/no-var-requires, global-require */
