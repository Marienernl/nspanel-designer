// Offline only. A supplied catalog is a snapshot, not an authenticated Homey session.
const fs=require('node:fs');
const M=require('../settings/designManifest.js');
try {
  const {manifest,catalog}=JSON.parse(fs.readFileSync(0,'utf8'));
  if(!catalog||catalog.format!=='nspanel-design-catalog'||catalog.version!==1||
     typeof catalog.panelId!=='string'||!catalog.panelId.trim()||catalog.panelId==='demo'||
     !Array.isArray(catalog.devices)||catalog.devices.length>10000||
     !Array.isArray(catalog.flows)||catalog.flows.length>10000||
     !Array.isArray(catalog.slots)||catalog.slots.length!==8)throw Error('Invalid Homey design catalog');
  const devices=M.catalogDevices(catalog.devices);
  const flows=catalog.flows.filter(f=>f&&typeof f.id==='string'&&typeof f.advanced==='boolean');
  const m=M.parse(manifest,catalog.panelId);
  M.validateTargets(m,devices,flows);
  const previous=catalog.design==null?null:M.parse(catalog.design,catalog.panelId);
  const occupied=m.components.filter(c=>catalog.slots[c.slot-1]!=null).map(c=>c.slot);
  const oldSlots=new Set((previous?.components??[]).map(c=>c.slot));
  const newSlots=new Set(m.components.map(c=>c.slot));
  const replacedDesignSlots=[...oldSlots].filter(s=>newSlots.has(s));
  const restoredLegacySlots=[...oldSlots].filter(s=>!newSlots.has(s));
  const baseScreen=catalog.screen===undefined?null:M.parseScreen(catalog.screen);
  const screenChange=(m.screen||previous?.screen)?{before:previous?.screen??baseScreen,after:m.screen??baseScreen,override:!!m.screen}:null;
  process.stdout.write(JSON.stringify({panelId:m.panelId,occupied,replacedDesignSlots,restoredLegacySlots,previous,manifestVersion:m.version,...(screenChange?{screenChange}:{})}));
} catch(e) {console.error(e.message);process.exitCode=1;}
