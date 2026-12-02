import {expect,test} from 'bun:test';
import {rows,fields,writeSelected,PersonalDevice} from '../lib/personal/DeviceControls';
import type {HomeyActions} from '../lib/actions/ActionRunner';
const profile={version:1 as const,livingZoneId:'living',climate:[],airco:['ac'],lights:['other','lamp'],shutters:['blind']};
const devices:Record<string,PersonalDevice>={
 other:{name:'Other',zoneId:'other'},lamp:{name:'Lamp',zoneId:'living'},
 ac:{name:'MHI',capabilitiesObj:{thermostat_mode:{type:'enum',getable:true,setable:false,values:[{id:'heat'}]}}},
 blind:{name:'Somfy',capabilitiesObj:{windowcoverings_state:{type:'enum',setable:true,values:[{id:'up'},{id:'down'}]}}}
};
test('living room first',()=>expect(rows(profile,devices,'lights').map(r=>r.id)).toEqual(['lamp','other']));
test('read-only mode and exact Somfy commands',async()=>{
 const calls:unknown[][]=[];
 const homey={setCapability:async(...args:unknown[])=>{calls.push(args)}} as HomeyActions;
 expect(fields(devices.ac,'airco')).toEqual([{id:'thermostat_mode',read:true,write:false}]);
 expect(await writeSelected(profile,devices,'airco','ac','thermostat_mode','heat',homey)).toBe(false);
 expect(await writeSelected(profile,devices,'shutters','blind','windowcoverings_state','idle',homey)).toBe(false);
 expect(await writeSelected(profile,devices,'shutters','blind','windowcoverings_state','up',homey)).toBe(true);
 expect(calls).toEqual([['blind','windowcoverings_state','up']]);
});
