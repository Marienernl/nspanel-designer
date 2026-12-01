import { test, expect, spyOn } from 'bun:test';
import { normalizeConfig } from '../lib/config';
const api = require('../api');
const { HomeyAPI } = require('homey-api');

test('design publication preserves other settings and rejects stale and concurrent writes', async () => {
  let config = normalizeConfig({ calendar: { url: 'https://example.com/private', daysAhead: 3 },
    buttons: { left: 'event' }, moods: [{ type: 'trigger', label: 'Legacy', icon: '' }] });
  let writes = 0;
  let updates = 0;
  const panel = {
    getData: () => ({ id: 'panel' }), getName: () => 'NSPanel',
    getStoreValue: (key: string) => key === 'dashboardConfig' ? config : undefined,
    setStoreValue: async (_key: string, value: typeof config) => { writes++; config = value; },
    onConfigUpdated: async () => { updates++; },
  };
  const homey = { drivers: { getDriver: () => ({ getDevices: () => [panel] }) } };
  const params = { deviceId: 'panel' };
  const make = (name: string) => ({
    format: 'nspanel-design', version: 1, template: 'soft-dark-eu-v1', panelId: 'panel',
    pages: ['moods'], name, components: [{ slot: 1, label: 'Test', icon: '', display: { kind: 'label' }, action: { kind: 'none' } }],
  });
  const spy = spyOn(HomeyAPI, 'createAppAPI').mockResolvedValue({
    zones: { getZones: async () => ({}) }, devices: { getDevices: async () => ({}) },
  });
  try {
    const start = await api.getDesignState({ homey, params });
    expect(start.revision).toMatch(/^[a-f0-9]{64}$/);
    expect(start.calendar).toBeUndefined();
    const before = config;
    const publish = (name: string, revision: string) => api.putDesignState({ homey, params, body: { expectedRevision: revision, design: make(name) } });
    const first = await publish('New', start.revision);
    expect(first.design).toEqual(make('New'));
    expect(first.revision).not.toBe(start.revision);
    expect(config.calendar).toEqual(before.calendar);
    expect(config.buttons).toEqual(before.buttons);
    expect(config.moods).toEqual(before.moods);
    await expect(publish('Stale', start.revision)).rejects.toThrow('Homey settings changed');
    const changedClimate = { ...make('Climate'), version: 2, pages: ['moods', 'climate'], climate: { rooms: [{ deviceId: 'thermostat', label: 'Room', heatDemand: null }] } };
    await expect(api.putDesignState({ homey, params, body: { expectedRevision: first.revision, design: changedClimate } })).rejects.toThrow('Climate display variant changed');
    const results = await Promise.allSettled([publish('A', first.revision), publish('B', first.revision)]);
    expect(results.filter(result => result.status === 'fulfilled')).toHaveLength(1);
    expect(results.filter(result => result.status === 'rejected')).toHaveLength(1);
    expect(writes).toBe(2);
    expect(updates).toBe(2);
  } finally { spy.mockRestore(); }
});
