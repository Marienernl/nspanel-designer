import { describe, expect, test } from 'bun:test';
const panel = require('../settings/personalPanel.js');
const num = {type:'number',getable:true,setable:true,min:5,max:30,step:.5};
const bool = {type:'boolean',getable:true,setable:true};
const state = {type:'enum',getable:true,setable:true,values:[{id:'up'},{id:'down'}]};
const device = (name:string, caps:Record<string,unknown>, zoneName='Woonkamer') => ({name,zoneName,capabilitiesObj:caps});
describe('personal panel fixed screens',()=>{
  test('thermostat candidate requires explicit read and write metadata',()=>{
    const devices={ok:device('Thermostaat',{target_temperature:num}),missing:device('Sensor',{target_temperature:{type:'number',setable:true}}),readOnly:device('Sensor',{target_temperature:{...num,setable:false}})};
    expect(panel.candidates(devices,'thermostat').map((d:any)=>d.id)).toEqual(['ok']);
  });
  test('shutter actions require exact supported enum values, stop and position are optional',()=>{
    const d=device('Rolluik',{windowcoverings_state:state});
    expect(panel.controls(d,'shutter')).toEqual([{id:'windowcoverings_state',access:'write',value:'up'},{id:'windowcoverings_state',access:'write',value:'down'}]);
    expect(panel.candidates({bad:device('Onbekend',{windowcoverings_state:{...state,values:[{id:'open'},{id:'close'}]}})},'shutter')).toEqual([]);
  });
  test('airco candidate is not an assumed MHI integration',()=>{
    const d=device('Airco',{onoff:bool,target_temperature:num,thermostat_mode:{type:'enum',setable:true,values:[{id:'heat'}]}});
    expect(panel.candidates({a:d},'airco').map((x:any)=>x.id)).toEqual(['a']);
    expect(panel.controls(d,'airco').map((x:any)=>x.id)).not.toContain('measure_temperature');
  });
  test('no hidden legacy screens and no panel device as a target',()=>{
    expect(panel.screens.map((x:any)=>x.id)).toEqual(['home','climate','airco','lights','music','shutters','shutter','screensaver']);
    expect(panel.candidates({panel:{...device('NSPanel',{onoff:bool}),driverId:'nspanel'}},'light')).toEqual([]);
    expect(panel.candidates({},'unknown')).toEqual([]);
  });
});
describe('device discovery regression',()=>{
  test('read-only thermostat mode remains visible without offering a write',()=>{
    const d=device('MHI',{onoff:bool,target_temperature:num,thermostat_mode:{type:'enum',getable:true,setable:false}});
    expect(panel.candidates({mhi:d},'airco').map((x:any)=>x.id)).toEqual(['mhi']);
    expect(panel.controls(d,'airco')).toContainEqual({id:'thermostat_mode',access:'read'});
    expect(panel.controls(d,'airco')).not.toContainEqual({id:'thermostat_mode',access:'write'});
  });
  test('air conditioners and generic switches do not appear as lights',()=>{
    const devices={lamp:{...device('Lamp',{onoff:bool}),class:'light'},airco:{...device('Airco',{onoff:bool,target_temperature:num}),class:'airconditioning'},switch:{...device('Switch',{onoff:bool}),class:'socket'}};
    expect(panel.candidates(devices,'light').map((x:any)=>x.id)).toEqual(['lamp']);
    expect(panel.candidates(devices,'airco').map((x:any)=>x.id)).toEqual(['airco']);
  });
});
