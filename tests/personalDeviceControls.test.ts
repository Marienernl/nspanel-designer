import {expect,test} from 'bun:test';
import {climateRows,rows,fields,writeSelected,PersonalDevice} from '../lib/personal/DeviceControls';
import type {HomeyActions} from '../lib/actions/ActionRunner';
const profile={version:1 as const,livingZoneId:'living',heating:null,climate:['trv'],airco:['ac'],lights:['other','lamp'],shutters:['blind']};
const devices:Record<string,PersonalDevice>={
 other:{name:'Other',zoneId:'other'},lamp:{name:'Lamp',zoneId:'living'},
 ac:{name:'MHI',zoneName:'Woonkamer',capabilitiesObj:{thermostat_mode:{type:'enum',getable:true,setable:false,values:[{id:'heat'}]}}},
 trv:{name:'Sonoff TRV',zoneName:'Slaapkamer',capabilitiesObj:{target_temperature:{type:'number',getable:true,setable:true,min:5,max:30,step:.5}}},
 blind:{name:'Somfy',capabilitiesObj:{windowcoverings_state:{type:'enum',setable:true,values:[{id:'up'},{id:'down'}]}}}
};
test('living room first',()=>expect(rows(profile,devices,'lights').map(r=>r.id)).toEqual(['lamp','other']));
test('TRV and airco share the room-oriented climate list',()=>expect(climateRows(profile,devices).map(r=>[r.id,r.group])).toEqual([['trv','climate'],['ac','airco']]));
test('read-only mode and exact Somfy commands',async()=>{
 const calls:unknown[][]=[];
 const homey={setCapability:async(...args:unknown[])=>{calls.push(args)}} as HomeyActions;
 expect(fields(devices.ac,'airco')).toEqual([{id:'thermostat_mode',read:true,write:false}]);
 expect(await writeSelected(profile,devices,'airco','ac','thermostat_mode','heat',homey)).toBe(false);
 expect(await writeSelected(profile,devices,'shutters','blind','windowcoverings_state','idle',homey)).toBe(false);
 expect(await writeSelected(profile,devices,'shutters','blind','windowcoverings_state','up',homey)).toBe(true);
 expect(calls).toEqual([['blind','windowcoverings_state','up']]);
});
