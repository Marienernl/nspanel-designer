'use strict';

// Versioned, data-only contract shared by the designer, settings and Homey.
// v1 deliberately targets existing Nextion components and the existing tile event.
// No arbitrary Nextion properties, scripts, URL requests or executable expressions.
const DesignManifest = (() => {
  const FORMAT = 'nspanel-design';
  const TEMPLATE = 'soft-dark-eu-v1';
  const fail = msg => { throw new Error(msg); };
  const object = (v, name) => {
    if (!v || typeof v !== 'object' || Array.isArray(v)) fail('Invalid ' + name);
    return v;
  };
  const fields = (o, allowed, name) => {
    for (const k of Object.keys(o)) if (!allowed.includes(k)) fail('Unsupported ' + name + ' field: ' + k);
  };
  const string = (v, max, name, empty=false) => {
    if (typeof v !== 'string' || v.length > max || (!empty && !v.trim()) || /[\x00-\x1f\x7f]/.test(v)) fail('Invalid ' + name);
    return v;
  };
  function parse(raw, panelId) {
    const m = object(raw,'manifest');
    fields(m,['format','version','template','panelId','name','pages','components',...(m.version===2?['climate']:[])],'manifest');
    if (m.format !== FORMAT || ![1,2].includes(m.version) || m.template !== TEMPLATE) fail('Unsupported design format, version or display template');
    const id = string(m.panelId,200,'panel ID');
    if (panelId !== undefined && id !== panelId) fail('Design belongs to another panel');
    const pages = m.version===2 ? ['moods','climate'] : ['moods'];
    if (!Array.isArray(m.pages) || JSON.stringify(m.pages)!==JSON.stringify(pages)) fail('Unsupported page list');
    let climate;
    if (m.version===2) {
      const c=object(m.climate,'climate');
      fields(c,['rooms'],'climate');
      if (!Array.isArray(c.rooms) || c.rooms.length<1 || c.rooms.length>8) fail('Choose 1 to 8 thermostats');
      const used=new Set();
      climate={rooms:c.rooms.map(rawRoom=>{
        const room=object(rawRoom,'room');
        fields(room,['deviceId','label','heatDemand'],'room');
        const deviceId=string(room.deviceId,200,'thermostat ID');
        if (used.has(deviceId)) fail('Duplicate thermostat');
        used.add(deviceId);
        const label=string(room.label,24,'room label');
        let heatDemand=null;
        if (room.heatDemand!==null && room.heatDemand!==undefined) {
          const h=object(room.heatDemand,'heat demand');
          fields(h,['deviceId','capability'],'heat demand');
          heatDemand={deviceId:string(h.deviceId,200,'heat demand device'),capability:string(h.capability,160,'heat demand capability')};
        }
        return {deviceId,label,heatDemand};
      })};
    }
    if (!Array.isArray(m.components) || m.components.length > 8) fail('Too many components');
    const used = new Set();
    const components = m.components.map(rawComponent => {
      const c = object(rawComponent,'component');
      fields(c,['slot','label','icon','display','action'],'component');
      if (!Number.isInteger(c.slot) || c.slot < 1 || c.slot > 8 || used.has(c.slot)) fail('Invalid or duplicate tile slot');
      used.add(c.slot);
      const label = string(c.label,10,'label',true);
      const icon = string(c.icon,1,'icon',true);
      // The panel's Homey icon font uses BMP CJK codepoints.
      if (icon && !/^[\u4e00-\u9fff]$/.test(icon)) fail('Unsupported icon glyph');
      const d = object(c.display,'display');
      let display;
      if (d.kind === 'label') {
        fields(d,['kind'],'display');
        display = {kind:'label'};
      } else if (d.kind === 'value') {
        fields(d,['kind','deviceId','capability','unit','decimals','scale'],'display');
        if (!Number.isInteger(d.decimals) || d.decimals < 0 || d.decimals > 2 || ![1,100].includes(d.scale)) fail('Invalid number format');
        display = {kind:'value',deviceId:string(d.deviceId,200,'device ID'),capability:string(d.capability,160,'capability'),
          unit:string(d.unit,8,'unit',true),decimals:d.decimals,scale:d.scale};
      } else fail('Unsupported display kind');
      const a = object(c.action,'action');
      let action;
      if (a.kind === 'none') {
        fields(a,['kind'],'action');
        action = {kind:'none'};
      } else if (a.kind === 'toggle') {
        fields(a,['kind','deviceId'],'action');
        action = {kind:'toggle',deviceId:string(a.deviceId,200,'action device ID')};
      } else if (a.kind === 'flow') {
        fields(a,['kind','flowId','advanced'],'action');
        if (typeof a.advanced !== 'boolean') fail('Invalid Flow type');
        action = {kind:'flow',flowId:string(a.flowId,200,'Flow ID'),advanced:a.advanced};
      } else fail('Unsupported action kind');
      return {slot:c.slot,label,icon,display,action};
    }).sort((a,b)=>a.slot-b.slot);
    return {format:FORMAT,version:m.version,template:TEMPLATE,panelId:id,name:string(m.name,80,'design name'),pages,components,...(climate?{climate}:{})};
  }
  function validateTargets(manifest,devices,flows) {
    const byId = new Map(Object.values(devices).filter(d=>d && d.id).map(d=>[d.id,d]));
    const getDevice = id => {
      const d = byId.get(id);
      if (!d || d.driverId === 'nspanel' || String(d.driverId).endsWith(':nspanel')) fail('Device unavailable or is an NSPanel: ' + id);
      return d;
    };
    for (const room of manifest.climate?.rooms??[]) {
      const d=getDevice(room.deviceId);
      const caps=d.capabilitiesObj??{};
      if (!d.capabilities?.includes('measure_temperature') || caps.measure_temperature?.type!=='number' || caps.measure_temperature?.getable===false ||
          !d.capabilities?.includes('target_temperature') || caps.target_temperature?.type!=='number' ||
          (caps.target_temperature?.setable!==true || caps.target_temperature?.getable===false)) fail('Thermostat needs readable temperature and writable target: '+room.label);
      if (room.heatDemand) {
        const h=getDevice(room.heatDemand.deviceId),cap=room.heatDemand.capability;
        if (!h.capabilities?.includes(cap) || (h.capabilitiesObj?.[cap]?.type!=='boolean' || h.capabilitiesObj?.[cap]?.getable===false)) fail('Heat demand must be an explicitly selected boolean capability: '+room.label);
      }
    }
    for (const c of manifest.components) {
      if (c.display.kind === 'value') {
        const d = getDevice(c.display.deviceId);
        const id = c.display.capability, meta=d.capabilitiesObj?.[id];
        if (!d.capabilities?.includes(id) || (!['number','boolean','string','enum'].includes(meta?.type) || meta?.getable===false)) fail('Value capability unavailable in tile ' + c.slot);
      }
      if (c.action.kind === 'toggle') {
        const d = getDevice(c.action.deviceId);
        if (!d.capabilities?.includes('onoff') || d.capabilitiesObj?.onoff?.type !== 'boolean' || (d.capabilitiesObj?.onoff?.setable !== true || d.capabilitiesObj?.onoff?.getable === false)) fail('Device is not a writable on/off switch in tile ' + c.slot);
      }
      if (c.action.kind === 'flow' && !flows.some(f=>f.id===c.action.flowId && f.advanced===c.action.advanced)) fail('Flow unavailable in tile ' + c.slot);
    }
    return manifest;
  }
  function make(panelId,name,components,rooms=[]) {
    const climate=rooms.length?{climate:{rooms}}:{};
    return parse({format:FORMAT,version:rooms.length?2:1,template:TEMPLATE,panelId,name,pages:rooms.length?['moods','climate']:['moods'],components,...climate},panelId);
  }
  function formatValue(display,value,lang) {
    if (typeof value === 'number' && Number.isFinite(value * display.scale)) {
      return new Intl.NumberFormat(lang==='nl'?'nl-BE':'en-GB',{minimumFractionDigits:display.decimals,maximumFractionDigits:display.decimals,useGrouping:false}).format(value * display.scale) + display.unit;
    }
    if (typeof value === 'boolean') return lang==='nl'?(value?'Aan':'Uit'):(value?'On':'Off');
    if (typeof value === 'string') return value.replace(/[\x00-\x1f\x7f]/g,' ');
    return '…';
  }
  function tileLabel(component,value,lang) {
    const s = component.display.kind==='value' ? formatValue(component.display,value,lang) : '';
    const short = v => v.length>10?v.slice(0,9)+'…':v;
    return [component.label,short(s)].filter(Boolean).join('\n');
  }
  return {FORMAT,TEMPLATE,parse,make,validateTargets,formatValue,tileLabel};
})();
if (typeof module !== 'undefined') module.exports = DesignManifest;
