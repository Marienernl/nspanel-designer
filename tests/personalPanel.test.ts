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
    expect(panel.screens.map((x:any)=>x.id)).toEqual(['home','climate','lights','music','shutters','screensaver']);
    expect(panel.candidates({panel:{...device('NSPanel',{onoff:bool}),driverId:'nspanel'}},'light')).toEqual([]);
    expect(panel.candidates({},'unknown')).toEqual([]);
  });
});

describe('personal profile',()=>{
  test('select only explicit available devices and preserve missing saved choices',()=>{
    const devices={lamp:{...device('Lamp',{onoff:bool}),zoneId:'living'},other:device('Sensor',{measure_temperature:num})};
    const p={...panel.emptyProfile(),livingZoneId:'living',lights:['lamp']};
    expect(panel.validateProfile(p,devices)).toEqual(p);
    expect(()=>panel.validateProfile({...p,lights:['other']},devices)).toThrow('Apparaat niet beschikbaar');
    expect(()=>panel.validateProfile({...p,livingZoneId:'missing'},devices)).toThrow('Woonkamerzone');
    expect(panel.validateProfile(p,{},p)).toEqual(p);
    expect(panel.selectedDevices(p,{},'lights')).toEqual([{id:'lamp',name:'Niet beschikbaar',zone:'',zoneId:'',role:'light',unavailable:true}]);
  });
  test('reject malformed or duplicate selections and extra arbitrary fields',()=>{
    for(const bad of [{...panel.emptyProfile(),lights:['a','a']},{...panel.emptyProfile(),lights:Array.from({length:33},(_,i)=>'id'+i)},{...panel.emptyProfile(),lights:['__proto__']},{...panel.emptyProfile(),command:'on'}]){
      expect(()=>panel.parseProfile(bad)).toThrow();
    }
  });
  test('heating colour requires an explicit readable boolean signal',()=>{
    const devices={heat:device('Ketel',{alarm_heat:{type:'boolean',getable:true,setable:false}})};
    const p={...panel.emptyProfile(),heating:{deviceId:'heat',capability:'alarm_heat'}};
    expect(panel.validateProfile(p,devices)).toEqual(p);
    expect(()=>panel.validateProfile({...p,heating:{deviceId:'heat',capability:'missing'}},devices)).toThrow('Verwarmingssignaal');
  });
  test('exclude namespaced NSPanel driver',()=>{
    expect(panel.candidates({panel:{...device('NSPanel',{onoff:bool}),driverId:'homey:app:be.titansofindustry.nspanel:nspanel'}},'light')).toEqual([]);
  });
});
