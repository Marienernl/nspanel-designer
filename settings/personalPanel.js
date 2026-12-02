/* Shared fixed-screen contract. No values, commands, credentials or network calls. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports) module.exports=api;
  else root.PersonalPanel=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const screens=Object.freeze([
    {id:'home',label:'Woonkamer',role:'thermostat'},
    {id:'climate',label:'Klimaat',role:'climate'},
    {id:'lights',label:'Verlichting',role:'light'},
    {id:'music',label:'Muziek',role:'media'},
    {id:'shutters',label:'Rolluiken',role:'shutter'},
    {id:'screensaver',label:'Screensaver',role:null}
  ].map(Object.freeze));
  const readable=(d,id,type)=>{const m=d?.capabilitiesObj?.[id];return !!m&&m.getable===true&&(!type||m.type===type);};
  const writable=(d,id,type)=>{const m=d?.capabilitiesObj?.[id];return !!m&&m.setable===true&&(!type||m.type===type);};
  const exact=(d,id,value)=>writable(d,id,'enum')&&Array.isArray(d.capabilitiesObj[id].values)&&d.capabilitiesObj[id].values.some(v=>v.id===value);
  function roles(d){
    const out=[];
    const target=writable(d,'target_temperature','number')&&readable(d,'target_temperature','number');
    if(target)out.push('thermostat');
    // Generic candidate only: the user must select the actual official MHI device.
    if((target||readable(d,'target_temperature','number'))&&(d.class==='airconditioning'||((readable(d,'onoff','boolean')||writable(d,'onoff','boolean'))&&(readable(d,'thermostat_mode','enum')||writable(d,'thermostat_mode','enum')))))out.push('airco');
    if(!target&&(d.class==='light'||(!d.class&&writable(d,'onoff','boolean')))&&readable(d,'onoff','boolean'))out.push('light');
    if(writable(d,'speaker_playing','boolean')||writable(d,'speaker_next','boolean')||writable(d,'speaker_prev','boolean'))out.push('media');
    if((exact(d,'windowcoverings_state','up')&&exact(d,'windowcoverings_state','down'))||writable(d,'windowcoverings_set','number'))out.push('shutter');
    return out;
  }
  function candidates(devices,role){
    if(!['thermostat','airco','light','media','shutter'].includes(role))return [];
    return Object.entries(devices||{}).filter(([id,d])=>d&&typeof d.name==='string'&&d.driverId!=='nspanel'&&!String(d.driverId).endsWith(':nspanel')&&roles(d).includes(role))
      .map(([id,d])=>({id,name:d.name,zone:typeof d.zoneName==='string'?d.zoneName:'',zoneId:typeof d.zoneId==='string'?d.zoneId:'',role}))
      .sort((a,b)=>a.zone.localeCompare(b.zone,'nl')||a.name.localeCompare(b.name,'nl')||a.id.localeCompare(b.id));
  }
  function controls(d,role){
    if(!roles(d).includes(role))return [];
    const result=[];
    const add=(id,type,access)=>{if((access==='read'?readable:writable)(d,id,type))result.push({id,access});};
    if(role==='thermostat'||role==='airco'){
      add('measure_temperature','number','read');if(writable(d,'target_temperature','number'))add('target_temperature','number','write');else add('target_temperature','number','read');
      if(role==='airco'){for(const [id,type] of [['onoff','boolean'],['thermostat_mode','enum'],['fan_speed','enum']]){if(writable(d,id,type))add(id,type,'write');else add(id,type,'read');}}
    }else if(role==='light'){add('onoff','boolean','write');add('dim','number','write');}
    else if(role==='media'){add('speaker_playing','boolean','write');add('speaker_next','boolean','write');add('speaker_prev','boolean','write');add('volume_set','number','write');add('speaker_track','string','read');add('speaker_artist','string','read');}
    else if(role==='shutter'){
      for(const value of ['up','idle','down'])if(exact(d,'windowcoverings_state',value))result.push({id:'windowcoverings_state',access:'write',value});
      if(writable(d,'windowcoverings_set','number'))add('windowcoverings_set','number','write');else add('windowcoverings_set','number','read');
    }
    return result;
  }
  // A bounded, per-panel profile. The main thermostat and central player remain
  // in the existing home/media config; this contains only the additional choices.
  const groups=Object.freeze({climate:'thermostat',airco:'airco',lights:'light',shutters:'shutter'});
  const MAX_DEVICES=32;
  const validId=id=>typeof id==='string'&&id.length>0&&id.length<=200&&id.trim()===id&&!/[\x00-\x1f\x7f]/.test(id)&&!['__proto__','constructor','prototype'].includes(id);
  const validHeating=h=>h===null||(h&&typeof h==='object'&&!Array.isArray(h)&&Object.keys(h).every(k=>['deviceId','capability'].includes(k))&&validId(h.deviceId)&&validId(h.capability));
  function parseProfile(raw){
    if(raw===null)return null;
    if(!raw||typeof raw!=='object'||Array.isArray(raw)||raw.version!==1)throw Error('Ongeldige paneelindeling');
    if(Object.keys(raw).some(k=>!['version','livingZoneId','heating',...Object.keys(groups)].includes(k)))throw Error('Onbekende instelling in paneelindeling');
    if(raw.livingZoneId!==null&&!validId(raw.livingZoneId))throw Error('Ongeldige woonkamerzone');
    if(!validHeating(raw.heating??null))throw Error('Ongeldig verwarmingssignaal');
    const result={version:1,livingZoneId:raw.livingZoneId,heating:raw.heating??null};
    for(const key of Object.keys(groups)){
      const ids=raw[key];
      if(!Array.isArray(ids)||ids.length>MAX_DEVICES||!ids.every(validId)||new Set(ids).size!==ids.length)throw Error('Ongeldige apparaatselectie: '+key);
      result[key]=[...ids];
    }
    return result;
  }
  function emptyProfile(){return {version:1,livingZoneId:null,heating:null,climate:[],airco:[],lights:[],shutters:[]};}
  function validateProfile(raw,devices,previous=null){
    const p=parseProfile(raw);if(!p)return null;
    const old=previous?parseProfile(previous):emptyProfile();
    // Existing missing devices can be retained or removed, never silently remapped.
    for(const [key,role] of Object.entries(groups)){
      const available=new Set(candidates(devices,role).map(d=>d.id));
      for(const id of p[key])if(!old[key].includes(id)&&!available.has(id))throw Error('Apparaat niet beschikbaar voor '+key+': '+id);
    }
    if(p.livingZoneId!==null&&p.livingZoneId!==old.livingZoneId&&!Object.values(devices||{}).some(d=>d?.zoneId===p.livingZoneId))throw Error('Woonkamerzone niet beschikbaar');
    if(p.heating&&JSON.stringify(p.heating)!==JSON.stringify(old.heating)){
      const meta=devices?.[p.heating.deviceId]?.capabilitiesObj?.[p.heating.capability];
      if(!meta||meta.type!=='boolean'||meta.getable!==true)throw Error('Verwarmingssignaal is niet beschikbaar');
    }
    return p;
  }
  function selectedDevices(profile,devices,key){
    const p=parseProfile(profile);
    if(!p||!Object.hasOwnProperty.call(groups,key))return [];
    const byId=new Map(candidates(devices,groups[key]).map(d=>[d.id,d]));
    return p[key].map(id=>byId.get(id)||{id,name:'Niet beschikbaar',zone:'',zoneId:'',role:groups[key],unavailable:true});
  }
  return Object.freeze({screens,candidates,controls,groups,MAX_DEVICES,parseProfile,emptyProfile,validateProfile,selectedDevices});
});
