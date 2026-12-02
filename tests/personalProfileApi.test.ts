import { test, expect, spyOn } from 'bun:test';
import { normalizeConfig } from '../lib/config';
const api = require('../api');
const { HomeyAPI } = require('homey-api');

test('profile is per-panel, validates newly selected devices, and survives legacy saves', async () => {
  let config = normalizeConfig({ calendar:{url:'https://example.com/private',daysAhead:3}, buttons:{left:'event'} });
  let other = normalizeConfig({});
  let writes = 0;
  const panel = (id:string) => ({
    getData:()=>({id}),getName:()=>id,
    getStoreValue: (key:string)=> key==='dashboardConfig'?(id==='panel'?config:other):undefined,
    setStoreValue: async (_key:string,v:typeof config)=>{writes++;if(id==='panel')config=v;else other=v;},
    onConfigUpdated:async()=>{},
  });
  const panels=[panel('panel'),panel('other')];
  const homey={drivers:{getDriver:()=>({getDevices:()=>panels})}};
  const params={deviceId:'panel'};
  const spy=spyOn(HomeyAPI,'createAppAPI').mockResolvedValue({
    zones:{getZones:async()=>({living:{name:'Woonkamer'}})},
    devices:{getDevices:async()=>({lamp:{name:'Lamp',zone:'living',capabilities:['onoff'],capabilitiesObj:{onoff:{type:'boolean',getable:true,setable:true}}},heat:{name:'Ketel',zone:'living',capabilities:['alarm_heat'],capabilitiesObj:{alarm_heat:{type:'boolean',getable:true,setable:false}}}})},
  });
  const profile={version:1,livingZoneId:'living',heating:{deviceId:'heat',capability:'alarm_heat'},climate:[],airco:[],lights:['lamp'],shutters:[]};
  const save=(body:unknown)=>api.putConfig({homey,params,body});
  try {
    expect((await save({...config,personal:profile})).personal).toEqual(profile);
    expect(other.personal).toBeUndefined();
    const before=writes;
    await expect(save({...config,personal:{...profile,lights:['missing']}})).rejects.toThrow('Apparaat niet beschikbaar');
    expect(writes).toBe(before);
    const {personal,...legacy}=config;
    expect((await save(legacy)).personal).toEqual(profile);
    expect((await api.getDesignState({homey,params})).personal).toEqual(profile);
    expect(config.calendar?.url).toBe('https://example.com/private');
    expect((await save({...config,personal:null})).personal).toBeNull();
    expect(other.personal).toBeUndefined();
  } finally {spy.mockRestore();}
});
