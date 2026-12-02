/* Shared fixed-screen contract. No values, commands, credentials or network calls. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports) module.exports=api;
  else root.PersonalPanel=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const screens=Object.freeze([
    {id:'home',label:'Woonkamer',role:'thermostat'},
    {id:'climate',label:'Klimaat',role:'thermostat'},
    {id:'airco',label:'Airco',role:'airco'},
    {id:'lights',label:'Verlichting',role:'light'},
    {id:'music',label:'Muziek',role:'media'},
    {id:'shutters',label:'Rolluiken',role:'shutter'},
    {id:'shutter',label:'Rolluik bedienen',role:'shutter'},
    {id:'screensaver',label:'Screensaver',role:null}
  ].map(Object.freeze));
  const readable=(d,id,type)=>{const m=d?.capabilitiesObj?.[id];return !!m&&m.getable===true&&(!type||m.type===type);};
  const writable=(d,id,type)=>{const m=d?.capabilitiesObj?.[id];return !!m&&m.setable===true&&(!type||m.type===type);};
  const exact=(d,id,value)=>writable(d,id,'enum')&&Array.isArray(d.capabilitiesObj[id].values)&&d.capabilitiesObj[id].values.some(v=>v.id===value);
  function roles(d){
    const out=[];
    const target=writable(d,'target_temperature','number')&&readable(d,'target_temperature','number');
    if(target)out.push('thermostat');
    // Some air conditioner drivers expose thermostat_mode as read-only.
    const mode=readable(d,'thermostat_mode','enum')||writable(d,'thermostat_mode','enum');
    if(target&&writable(d,'onoff','boolean')&&(mode||d.class==='airconditioning'))out.push('airco');
    if(!target&&(d.class==='light'||(!d.class&&readable(d,'dim','number')))&&writable(d,'onoff','boolean')&&readable(d,'onoff','boolean'))out.push('light');
    if(writable(d,'speaker_playing','boolean')||writable(d,'speaker_next','boolean')||writable(d,'speaker_prev','boolean'))out.push('media');
    if(exact(d,'windowcoverings_state','up')&&exact(d,'windowcoverings_state','down'))out.push('shutter');
    return out;
  }
  function candidates(devices,role){
    if(!['thermostat','airco','light','media','shutter'].includes(role))return [];
    return Object.entries(devices||{}).filter(([id,d])=>d&&typeof d.name==='string'&&d.driverId!=='nspanel'&&roles(d).includes(role))
      .map(([id,d])=>({id,name:d.name,zone:typeof d.zoneName==='string'?d.zoneName:'',role}))
      .sort((a,b)=>a.zone.localeCompare(b.zone,'nl')||a.name.localeCompare(b.name,'nl')||a.id.localeCompare(b.id));
  }
  function controls(d,role){
    if(!roles(d).includes(role))return [];
    const result=[];
    const add=(id,type,access)=>{if((access==='read'?readable:writable)(d,id,type))result.push({id,access});};
    if(role==='thermostat'||role==='airco'){
      add('measure_temperature','number','read');add('target_temperature','number','write');
      if(role==='airco'){add('onoff','boolean','write');if(writable(d,'thermostat_mode','enum'))add('thermostat_mode','enum','write');else add('thermostat_mode','enum','read');}
    }else if(role==='light'){add('onoff','boolean','write');add('dim','number','write');}
    else if(role==='media'){add('speaker_playing','boolean','write');add('speaker_next','boolean','write');add('speaker_prev','boolean','write');add('volume_set','number','write');add('speaker_track','string','read');add('speaker_artist','string','read');}
    else if(role==='shutter'){
      for(const value of ['up','idle','down'])if(exact(d,'windowcoverings_state',value))result.push({id:'windowcoverings_state',access:'write',value});
      add('windowcoverings_set','number','read');
    }
    return result;
  }
  return Object.freeze({screens,candidates,controls});
});
