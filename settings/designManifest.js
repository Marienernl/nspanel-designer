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
  function parseScreen(raw) {
    const s=object(raw,'screen');
    fields(s,['screensaverMinutes','screensaverBrightness'],'screen');
    if(!Number.isInteger(s.screensaverMinutes)||s.screensaverMinutes<0||s.screensaverMinutes>240||
       !Number.isInteger(s.screensaverBrightness)||s.screensaverBrightness<0||s.screensaverBrightness>100)
      fail('Invalid screensaver settings');
    return {screensaverMinutes:s.screensaverMinutes,screensaverBrightness:s.screensaverBrightness};
  }
  function parse(raw, panelId) {
    const m = object(raw,'manifest');
    fields(m,['format','version','template','panelId','name','pages','components',...(m.version>=2?['climate']:[]),...(m.version===4?['screen']:[])],'manifest');
    if (m.format !== FORMAT || ![1,2,3,4].includes(m.version) || m.template !== TEMPLATE) fail('Unsupported design format, version or display template');
    const id = string(m.panelId,200,'panel ID');
    if (panelId !== undefined && id !== panelId) fail('Design belongs to another panel');
    const hasClimate=m.version===2||(m.version>=3&&m.climate!==undefined);
    const screen=m.version===4?parseScreen(m.screen):undefined;
    const pages = [...(hasClimate ? ['moods','climate'] : ['moods']),...(screen?['screensaver']:[])];
    if (!Array.isArray(m.pages) || JSON.stringify(m.pages)!==JSON.stringify(pages)) fail('Unsupported page list');
    let climate;
    if (hasClimate) {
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
      } else if (a.kind==='capability' && m.version>=3) {
        if (!['toggle','press','set'].includes(a.mode)) fail('Unsupported capability action');
        fields(a,['kind','deviceId','capability','mode',...(a.mode==='set'?['value']:[])],'action');
        action={kind:'capability',deviceId:string(a.deviceId,200,'action device ID'),
          capability:string(a.capability,160,'action capability'),mode:a.mode};
        if(a.mode==='set') {
          if(typeof a.value==='string') action.value=string(a.value,160,'enum value');
          else if(typeof a.value==='number'&&Number.isFinite(a.value)) action.value=a.value;
          else fail('Invalid capability value');
        }
      } else fail('Unsupported action kind');
      return {slot:c.slot,label,icon,display,action};
    }).sort((a,b)=>a.slot-b.slot);
    if(m.version===3&&!components.some(c=>c.action.kind==='capability')) fail('Version 3 requires a capability action');
    return {format:FORMAT,version:m.version,template:TEMPLATE,panelId:id,name:string(m.name,80,'design name'),pages,components,...(climate?{climate}:{}),...(screen?{screen}:{})};
  }
  // Match actual Homey metadata. No brand-specific actions or inferred limits.
  function enumOptions(meta) {
    if(!Array.isArray(meta?.values)||meta.values.length>256) return [];
    const ids=new Set(),out=[];
    for(const v of meta.values) {
      if(!v||typeof v.id!=='string'||!v.id.trim()||v.id.length>160||/[\x00-\x1f\x7f]/.test(v.id)||ids.has(v.id)) return [];
      ids.add(v.id);
      const title=typeof v.title==='string'?v.title:typeof v.title?.nl==='string'?v.title.nl:typeof v.title?.en==='string'?v.title.en:v.id;
      out.push({id:v.id,title:title.slice(0,100)});
    }
    return out;
  }
  // Export only capability definitions. Never export live values, tokens or URLs.
  function catalogDevices(devices) {
    const list=[];
    for(const d of Object.values(devices)) {
      if(!d||typeof d.id!=='string'||!d.id||d.id.length>200||d.driverId==='nspanel'||String(d.driverId).endsWith(':nspanel')||!Array.isArray(d.capabilities)) continue;
      const caps=[];
      for(const id of new Set(d.capabilities)) {
        const m=d.capabilitiesObj?.[id];
        if(typeof id!=='string'||!id||id.length>160||!m||!['boolean','number','enum','string'].includes(m.type))continue;
        if(m.getable===false&&!actionMode(m))continue;
        const clean={title:typeof m.title==='string'?m.title.slice(0,200):id,type:m.type,units:typeof m.units==='string'?m.units.slice(0,32):'',setable:m.setable===true};
        if(typeof m.getable==='boolean')clean.getable=m.getable;
        if(typeof m.uiComponent==='string'||m.uiComponent===null)clean.uiComponent=m.uiComponent;
        for(const k of ['min','max','step','excludeMin','excludeMax'])if(Number.isFinite(m[k]))clean[k]=m[k];
        if(m.type==='enum')clean.values=enumOptions(m);
        caps.push([id,clean]);
      }
      if(caps.length)list.push({id:d.id,name:typeof d.name==='string'?d.name.slice(0,200):d.id,zoneName:typeof d.zoneName==='string'?d.zoneName.slice(0,200):'',...(typeof d.zoneId==='string'&&d.zoneId.length<=200?{zoneId:d.zoneId}:{}),...(typeof d.class==='string'?{class:d.class}:{}),capabilities:caps.map(([id])=>id),capabilitiesObj:Object.fromEntries(caps)});
    }
    if(new Set(list.map(d=>d.id)).size!==list.length)fail('Duplicate device IDs');
    return list;
  }
  function actionMode(meta) {
    if(!meta||meta.setable!==true||meta.uiComponent===null||['sensor','battery','thermostat','color'].includes(meta.uiComponent)) return null;
    if(meta.type==='boolean'&&meta.getable===true) return 'toggle';
    if(meta.type==='boolean'&&meta.getable===false&&(meta.uiComponent===undefined||['button','media'].includes(meta.uiComponent))) return 'press';
    if(meta.getable!==true) return null;
    if(meta.type==='enum'&&enumOptions(meta).length) return 'set';
    if(meta.type==='number'&&[meta.min,meta.max,meta.step].every(Number.isFinite)&&meta.min<=meta.max&&meta.step>0&&
       Number.isFinite((meta.max-meta.min)/meta.step)&&((meta.max-meta.min)/meta.step)<=1e9) return 'set';
    return null;
  }
  function validateCapabilityAction(action,device) {
    const meta=device?.capabilitiesObj?.[action.capability];
    if(!device?.capabilities?.includes(action.capability)||actionMode(meta)!==action.mode) fail('Capability action unavailable: '+action.capability);
    if(action.mode==='set') {
      if(meta.type==='enum') {
        if(!enumOptions(meta).some(v=>v.id===action.value)) fail('Enum value unavailable');
      } else {
        const v=action.value;
        if(typeof v!=='number'||!Number.isFinite(v)||v<meta.min||v>meta.max) fail('Value outside Homey limits');
        const steps=(v-meta.min)/meta.step;
        if(Math.abs(steps-Math.round(steps))>1e-7) fail('Value does not match Homey step');
        if(typeof meta.excludeMin==='number'&&typeof meta.excludeMax==='number'&&v!==0&&v>meta.excludeMin&&v<meta.excludeMax) fail('Value in Homey excluded range');
      }
    }
    return action;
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
      if (c.action.kind === 'capability') validateCapabilityAction(c.action,getDevice(c.action.deviceId));
      if (c.action.kind === 'flow' && !flows.some(f=>f.id===c.action.flowId && f.advanced===c.action.advanced)) fail('Flow unavailable in tile ' + c.slot);
    }
    return manifest;
  }
  function make(panelId,name,components,rooms=[],screen=null) {
    const climate=rooms.length?{climate:{rooms}}:{};
    return parse({format:FORMAT,version:screen!==null?4:components.some(c=>c.action?.kind==='capability')?3:rooms.length?2:1,template:TEMPLATE,panelId,name,pages:[...(rooms.length?['moods','climate']:['moods']),...(screen!==null?['screensaver']:[])],components,...climate,...(screen!==null?{screen}:{})},panelId);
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
  return {FORMAT,TEMPLATE,parse,parseScreen,make,validateTargets,validateCapabilityAction,actionMode,enumOptions,catalogDevices,formatValue,tileLabel};
})();
if (typeof module !== 'undefined') module.exports = DesignManifest;
