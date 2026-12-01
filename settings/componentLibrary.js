'use strict';

// Shared by Homey settings and the local designer. Only existing mood slots
// are addressed; no credentials, arbitrary commands or new component IDs.
const ComponentLibrary = (() => {
  const PRESETS = [
    { id: 'temperature', nl: 'Temperatuur', en: 'Temperature', cap: 'measure_temperature', type: 'number', unit: '°C', decimals: 1, scale: 1 },
    { id: 'target', nl: 'Doeltemperatuur', en: 'Target temperature', cap: 'target_temperature', type: 'number', unit: '°C', decimals: 1, scale: 1 },
    { id: 'humidity', nl: 'Luchtvochtigheid', en: 'Humidity', cap: 'measure_humidity', type: 'number', unit: '%', decimals: 0, scale: 1 },
    { id: 'power', nl: 'Vermogen', en: 'Power', cap: 'measure_power', type: 'number', unit: 'W', decimals: 0, scale: 1 },
    { id: 'energy', nl: 'Energie', en: 'Energy', cap: 'meter_power', type: 'number', unit: 'kWh', decimals: 1, scale: 1 },
    { id: 'battery', nl: 'Batterij', en: 'Battery', cap: 'measure_battery', type: 'number', unit: '%', decimals: 0, scale: 1 },
    { id: 'switch', nl: 'Aan/uit-status', en: 'On/off status', cap: 'onoff', type: 'boolean', unit: '', decimals: 0, scale: 1 },
    { id: 'contact', nl: 'Contactstatus', en: 'Contact status', cap: 'alarm_contact', type: 'boolean', unit: '', decimals: 0, scale: 1 },
    { id: 'dim', nl: 'Dimniveau', en: 'Dim level', cap: 'dim', type: 'number', unit: '%', decimals: 0, scale: 100 },
    { id: 'generic', nl: 'Andere waarde', en: 'Other value', cap: '', type: '', unit: '', decimals: 1, scale: 1 },
  ];
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const str = v => typeof v === 'string' ? v : '';
  const primitive = new Set(['number','boolean','string','enum']);
  const capMatch = (id, base) => id === base || id.startsWith(base + '.');
  function capabilities(device, presetId='generic') {
    const preset = PRESETS.find(p => p.id === presetId);
    if (!preset || !device) return [];
    return (Array.isArray(device.capabilities) ? device.capabilities : [])
      .filter(id => typeof id === 'string' && id.length <= 160 && device.capabilitiesObj?.[id]?.getable !== false)
      .map(id => ({ id, title: str(device.capabilitiesObj?.[id]?.title) || id,
        type: str(device.capabilitiesObj?.[id]?.type), units: str(device.capabilitiesObj?.[id]?.units) }))
      .filter(c => primitive.has(c.type) && (!preset.cap || (capMatch(c.id,preset.cap) && c.type === preset.type)));
  }
  function defaults(cap) {
    const p = PRESETS.find(x => x.cap && capMatch(cap.id,x.cap) && x.type === cap.type);
    return { unit: p ? p.unit : (cap.type === 'number' ? cap.units.slice(0,8) : ''), decimals: p?.decimals ?? (cap.type === 'number' ? 1 : 0), scale: p?.scale ?? 1 };
  }
  function cleanBinding(raw) {
    if (!raw || raw.type !== 'value' || !str(raw.deviceId).trim() || !str(raw.capability).trim()) throw Error('Invalid value binding');
    const deviceId = str(raw.deviceId).trim(), capability = str(raw.capability).trim();
    if (deviceId.length > 200 || capability.length > 160) throw Error('Invalid device or capability ID');
    const short = (v,n) => str(v).replace(/[\x00-\x1f\x7f]/g,' ').slice(0,n);
    return { type:'value', deviceId, capability, icon:short(raw.icon,2), label:short(raw.label,10),
      unit:short(raw.unit,8), decimals:Number.isInteger(raw.decimals) ? Math.min(2,Math.max(0,raw.decimals)) : 1,
      scale:raw.scale === 100 ? 100 : 1 };
  }
  function snapshot(tile) {
    return tile == null ? null : tile.type === 'value' ? cleanBinding(tile) : { type:'locked', label:str(tile.label).slice(0,20) };
  }
  function catalog(panelId, devices, tiles) {
    if (!str(panelId)) throw Error('Select a panel');
    const list = Object.values(devices).filter(d => d && d.driverId !== 'nspanel' && !str(d.driverId).endsWith(':nspanel'))
      .map(d => ({ id:str(d.id), name:str(d.name), zoneName:str(d.zoneName), capabilities:capabilities(d).map(c=>c.id),
        capabilitiesObj:Object.fromEntries(capabilities(d).map(c=>[c.id,{title:c.title,type:c.type,units:c.units}])) }))
      .filter(d=>d.id && d.capabilities.length);
    return { format:'nspanel-device-catalog', version:1, panelId, devices:list,
      slots:Array.from({length:8},(_,i)=>snapshot(tiles[i])) };
  }
  function validateCatalog(raw) {
    if (!raw || raw.format!=='nspanel-device-catalog' || raw.version!==1 || !str(raw.panelId) ||
        !Array.isArray(raw.devices) || raw.devices.length>10000 || !Array.isArray(raw.slots) || raw.slots.length!==8) throw Error('Invalid NSPanel catalog');
    const devices = raw.devices.filter(d=>d && str(d.id) && Array.isArray(d.capabilities));
    if (new Set(devices.map(d=>d.id)).size!==devices.length) throw Error('Duplicate device IDs');
    return {...catalog(raw.panelId,devices,raw.slots.map(s=>s?.type==='locked'?{type:'locked',label:s.label}:s)),slots:raw.slots.map(snapshot)};
  }
  const same = (a,b) => JSON.stringify(snapshot(a))===JSON.stringify(snapshot(b));
  function patch(panelId, before, after) {
    return {format:'nspanel-value-bindings',version:1,panelId,changes:before.flatMap((b,i)=>{
      if (b?.type==='locked' || same(b,after[i])) return [];
      return [{slot:i+1,before:snapshot(b),binding:after[i]===null?null:cleanBinding(after[i])}];
    })};
  }
  function applyPatch(raw, panelId, devices, tiles) {
    if (!raw || raw.format!=='nspanel-value-bindings' || raw.version!==1 || raw.panelId!==panelId ||
        !Array.isArray(raw.changes) || raw.changes.length>8) throw Error('Invalid bindings file or wrong panel');
    const next=tiles.slice(), seen=new Set();
    for (const change of raw.changes) {
      if (!change || !Number.isInteger(change.slot) || change.slot<1 || change.slot>8 || seen.has(change.slot) || !own(change,'before') || !own(change,'binding')) throw Error('Invalid or duplicate slot');
      seen.add(change.slot);
      const i=change.slot-1, old=tiles[i];
      if (old && old.type!=='value') throw Error('Slot '+change.slot+' contains an existing action; clear it in Homey first');
      if (!same(old,change.before)) throw Error('Slot '+change.slot+' changed since export; export a fresh catalog');
      if (change.binding===null) { next[i]=null; continue; }
      const binding=cleanBinding(change.binding);
      const device=own(devices,binding.deviceId)?devices[binding.deviceId]:null;
      if (!device || device.driverId==='nspanel' || str(device.driverId).endsWith(':nspanel') || !capabilities(device).some(c=>c.id===binding.capability))
        throw Error('Device or capability unavailable for slot '+change.slot);
      next[i]=binding;
    }
    return next;
  }
  return { PRESETS, capabilities, defaults, cleanBinding, catalog, validateCatalog, patch, applyPatch };
})();
if(typeof module!=='undefined') module.exports=ComponentLibrary;
