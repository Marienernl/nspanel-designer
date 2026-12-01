import { describe, expect, test } from 'bun:test';
import { normalizeConfig, watchedCapabilities, capKey } from '../lib/config';
import { buildMoodsProps } from '../lib/panel/moodsView';
import { ActionRunner, HomeyActions } from '../lib/actions/ActionRunner';
import { CapabilitySource } from '../lib/sources/CapabilitySource';

const L = require('../settings/componentLibrary.js');
const device = { id: 'sensor', name: 'Living room', zoneName: 'Downstairs', driverId: 'test',
  capabilities: ['measure_temperature', 'measure_temperature.external', 'dim', 'onoff', 'secret'],
  capabilitiesObj: {
    measure_temperature: { type:'number', title:'Temperature', units:'°C', value:21.5 },
    'measure_temperature.external': { type:'number', title:'External temperature', units:'°C' },
    dim: { type:'number', title:'Dim', value:0.6 },
    onoff: { type:'boolean', title:'On' }, secret:{type:'object',value:{token:'hidden'}},
  }, token:'secret-token' };
const devices = { sensor:device };
const action = { type:'flow', flowId:'f1', icon:'X', label:'Lights', advanced:false };
const value = L.cleanBinding({type:'value',deviceId:'sensor',capability:'measure_temperature',label:'Living',unit:'°C',decimals:1,scale:1,icon:''});

describe('Homey component library', () => {
  test('matches primitive capabilities and exact/suffixed preset names', () => {
    expect(L.capabilities(device,'temperature').map(c=>c.id)).toEqual(['measure_temperature','measure_temperature.external']);
    expect(L.capabilities(device,'generic').map(c=>c.id)).not.toContain('secret');
    expect(L.defaults(L.capabilities(device,'dim')[0])).toEqual({unit:'%',decimals:0,scale:100});
  });
  test('does not expose write-only Homey capabilities as sensor values', () => {
    const stateless={...device,capabilities:['onoff','measure_temperature'],capabilitiesObj:{
      onoff:{type:'boolean',getable:false,setable:true},
      measure_temperature:{type:'number',getable:true,setable:false}
    }};
    expect(L.capabilities(stateless).map(c=>c.id)).toEqual(['measure_temperature']);
    expect(L.catalog('panel',{sensor:stateless},[]).devices[0].capabilities).toEqual(['measure_temperature']);
  });
  test('catalog contains metadata only, does not export actions or secrets', () => {
    const c = L.catalog('panel',devices,[null,action,value]);
    expect(c.slots[1]).toEqual({type:'locked',label:'Lights'});
    const serialized=JSON.stringify(c);
    expect(serialized).not.toContain('secret-token');
    expect(serialized).not.toContain('flowId');
    expect(serialized).not.toContain('"value":21.5');
    expect(L.validateCatalog(JSON.parse(serialized))).toEqual(c);
  });
  test('a valid patch changes only value slots, preserves existing action', () => {
    const tiles = [null,action,value,null,null,null,null,null];
    const c = L.catalog('panel',devices,tiles);
    const after = c.slots.slice(); after[0]=value; after[2]=null;
    const patch=L.patch('panel',c.slots,after);
    expect(patch.changes.map(c=>c.slot)).toEqual([1,3]);
    const next=L.applyPatch(patch,'panel',devices,tiles);
    expect(next[0]).toEqual(value);
    expect(next[1]).toBe(action);
    expect(next[2]).toBeNull();
    expect(tiles[0]).toBeNull();
    expect(normalizeConfig({moods:next}).moods[0]).toEqual(value);
  });
  test('rejects wrong panel, stale, action, duplicate and nonexistent capability atomically', () => {
    const tiles=[null,action,value,null,null,null,null,null];
    const valid={format:'nspanel-value-bindings',version:1,panelId:'panel',changes:[{slot:1,before:null,binding:value}]};
    expect(()=>L.applyPatch(valid,'other',devices,tiles)).toThrow();
    for(const invalid of [
      {slot:2,before:null,binding:value},
      {slot:3,before:null,binding:null},
      {slot:1,before:null,binding:{...value,capability:'missing'}},
      {slot:1,before:null,binding:{...value,deviceId:'missing'}},
      {slot:1,before:null,binding:{...value,type:'toggle'}},
      {slot:9,before:null,binding:value},
      {slot:1,before:null,binding:null},
    ]) {
      if (invalid.slot === 1 && invalid.binding === null) {
        expect(()=>L.applyPatch({...valid,changes:[...valid.changes,invalid]},'panel',devices,tiles)).toThrow();
      } else {
        expect(()=>L.applyPatch({...valid,changes:[invalid]},'panel',devices,tiles)).toThrow();
      }
    }
    expect(()=>L.applyPatch({...valid,changes:[valid.changes[0],{slot:2,before:null,binding:value}]},'panel',devices,tiles)).toThrow();
    expect(tiles[0]).toBeNull();
    expect(tiles[1]).toBe(action);
  });
});

describe('runtime read-only bindings', () => {
  test('normalize, subscribe and render two-line live values, units and missing values', () => {
    const cfg=normalizeConfig({home:{chips:[{deviceId:'sensor',capability:'onoff',icon:''}]},moods:[
      value,{...value,capability:'dim',unit:'%',decimals:0,scale:100},{...value,capability:'onoff',unit:'',decimals:0},
      {...value,capability:'missing'},action,{...value,capability:''}]});
    expect(cfg.moods[5]).toBeNull();
    expect(watchedCapabilities(cfg).map(r=>capKey(r.deviceId,r.capability))).toEqual(['sensor:onoff','sensor:measure_temperature','sensor:dim','sensor:missing']);
    const values=new Map<string,unknown>([['sensor:measure_temperature',21.5],['sensor:dim',0.6],['sensor:onoff',false]]);
    const p=buildMoodsProps(cfg,Array(8).fill(true),'nl',{off:50,on:51},values);
    expect(p['moods.l01.txt']).toBe('Living\n21,5°C');
    expect(p['moods.l02.txt']).toBe('Living\n60%');
    expect(p['moods.l03.txt']).toBe('Living\nUit');
    expect(p['moods.l04.txt']).toBe('Living\n…');
    expect(p['moods.i01.picc']).toBe('50');
    expect(p['moods.i05.picc']).toBe('51');
    expect(buildMoodsProps(cfg,[],'en',null,values)['moods.l01.txt']).toBe('Living\n21.5°C');
  });
  test('subscription changes update the existing renderer and removed bindings unsubscribe',async()=>{
    const listeners=new Map<string,(v:unknown)=>void>();
    let changes=0,destroyed=0;
    const source=new CapabilitySource({getDevice:async()=>({
      capabilitiesObj:device.capabilitiesObj,
      makeCapabilityInstance(id,listener){listeners.set(id,listener);return {destroy(){listeners.delete(id);destroyed++}}},
    })},()=>{changes++});
    const cfg=normalizeConfig({moods:[value]});
    await source.watch(watchedCapabilities(cfg));
    expect(source.values.get('sensor:measure_temperature')).toBe(21.5);
    listeners.get('measure_temperature')!(22.3);
    expect(buildMoodsProps(cfg,[],'nl',null,source.values)['moods.l01.txt']).toBe('Living\n22,3°C');
    expect(changes).toBe(2);
    await source.watch([]);
    expect(source.values.size).toBe(0);
    expect(destroyed).toBe(1);
  });
  test('touching a read-only tile restores the off image without a Flow or device action',async()=>{
    const calls:string[]=[];
    const homey:HomeyActions={
      async setMood(){calls.push('mood')},async triggerFlow(){calls.push('flow')},
      async setCapability(){calls.push('write')},getCapability:()=>false,async fireTileTrigger(){calls.push('trigger')},
    };
    const runner=new ActionRunner(()=>normalizeConfig({moods:[value]}),homey,()=>null,()=>{});
    expect(await runner.handle({type:'touch',page:'moods',action:'tile',component:'1'})).toEqual({revertTile:0});
    expect(calls).toEqual([]);
  });
});
