import { describe, expect, test } from 'bun:test';
import { DesignRuntime, parseDesign, validateDesignTargets, designRefs } from '../lib/design/DesignRuntime';
import { normalizeConfig, watchedCapabilities, capKey } from '../lib/config';
import { buildMoodsProps } from '../lib/panel/moodsView';
import type { HomeyActions } from '../lib/actions/ActionRunner';
import { ActionRunner } from '../lib/actions/ActionRunner';

const sensor = {id:'sensor',driverId:'virtual',capabilities:['measure_temperature'],capabilitiesObj:{measure_temperature:{type:'number'}}};
const lamp = {id:'lamp',driverId:'light',capabilities:['onoff'],capabilitiesObj:{onoff:{type:'boolean',setable:true}}};
const readonly = {...lamp,id:'readonly',capabilitiesObj:{onoff:{type:'boolean',setable:false}}};
const devices = {sensor,lamp,readonly};
const flows = [{id:'night',name:'Night',advanced:true}];
const display = {kind:'value',deviceId:'sensor',capability:'measure_temperature',unit:'°C',decimals:1,scale:1};
const base = {slot:1,label:'Living',icon:'',display,action:{kind:'none'}};
const raw = (components:unknown[]) => ({format:'nspanel-design',version:1,template:'soft-dark-eu-v1',panelId:'panel',name:'My design',pages:['moods'],components});
const manifest = () => parseDesign(raw([base,{slot:2,label:'Light',icon:'',display:{kind:'label'},action:{kind:'toggle',deviceId:'lamp'}},
  {slot:3,label:'Night',icon:'',display:{kind:'label'},action:{kind:'flow',flowId:'night',advanced:true}}]),'panel');
const event = (slot:string) => ({type:'touch' as const,page:'moods',action:'tile',component:slot});

describe('versioned design contract',()=>{
  test('normalizes and validates only known existing slots, with exact capability and Flow types',()=>{
    const m=manifest();
    expect(validateDesignTargets(m,devices,flows)).toEqual(m);
    expect(designRefs(m)).toEqual([{deviceId:'sensor',capability:'measure_temperature'},{deviceId:'lamp',capability:'onoff'}]);
    expect(parseDesign(JSON.parse(JSON.stringify(m)))).toEqual(m);
  });
  test('rejects incompatible versions, unknown pages/fields, duplicate slots, scripts and invalid formatting',()=>{
    for(const bad of [
      {...raw([base]),version:2},{...raw([base]),template:'other'},{...raw([base]),pages:['custom']},
      {...raw([base]),panelId:'other'},raw([base,base]),raw([{...base,slot:9}]),
      raw([{...base,command:'page boot'}]),raw([{...base,display:{...display,kind:'script'}}]),
      raw([{...base,display:{...display,scale:999}}]),raw([{...base,action:{kind:'shell',command:'x'}}]),
      raw([{...base,icon:'A'}]),raw([{...base,label:'too long for display'}]),
    ]) expect(()=>parseDesign(bad,'panel')).toThrow();
  });
  test('rejects absent value, read-only onoff and missing or wrong-kind Flow',()=>{
    expect(()=>validateDesignTargets(parseDesign(raw([{...base,display:{...display,capability:'missing'}}])),devices,flows)).toThrow();
    expect(()=>validateDesignTargets(parseDesign(raw([{...base,action:{kind:'toggle',deviceId:'readonly'}}])),devices,flows)).toThrow();
    expect(()=>validateDesignTargets(parseDesign(raw([{...base,action:{kind:'flow',flowId:'night',advanced:false}}])),devices,flows)).toThrow();
  });
  test('Homey read/write metadata excludes stateless toggles and values, including custom capabilities',()=>{
    const stateless={...lamp,id:'stateless',capabilitiesObj:{onoff:{type:'boolean',setable:true,getable:false}}};
    const custom={id:'custom',driverId:'virtual',capabilities:['custom.value','custom.command'],capabilitiesObj:{
      'custom.value':{type:'number',getable:true,setable:false},
      'custom.command':{type:'boolean',getable:false,setable:true}
    }};
    const current={...devices,stateless,custom};
    const value=(capability:string)=>parseDesign(raw([{...base,display:{...display,deviceId:'custom',capability}}]));
    expect(validateDesignTargets(value('custom.value'),current,flows)).toEqual(value('custom.value'));
    expect(()=>validateDesignTargets(value('custom.command'),current,flows)).toThrow();
    expect(()=>validateDesignTargets(parseDesign(raw([{...base,action:{kind:'toggle',deviceId:'stateless'}}])),current,flows)).toThrow();
  });
  test('config retains underlying legacy actions and restores them when manifest disabled',()=>{
    const original={type:'toggle',deviceId:'old',label:'Old',icon:''};
    const c=normalizeConfig({moods:[original],design:manifest()});
    expect(c.moods[0]).toEqual(original);
    expect(c.design).toEqual(manifest());
    expect(watchedCapabilities(c).map(r=>capKey(r.deviceId,r.capability))).toEqual(['sensor:measure_temperature','lamp:onoff']);
    const restored=normalizeConfig({...c,design:null});
    expect(watchedCapabilities(restored)).toEqual([{deviceId:'old',capability:'onoff'}]);
    expect(restored.moods[0]).toEqual(original);
    expect(normalizeConfig({...c,design:{version:2}}).design).toBeNull();
    expect(normalizeConfig({}).design).toBeUndefined();
  });
});

describe('optional runtime',()=>{
  test('overlays only owned slots and formats live value, state, momentary action and missing data',()=>{
    const c=normalizeConfig({moods:[null,null,null,{type:'trigger',label:'Legacy',icon:'X'}],design:manifest()});
    const runtime=new DesignRuntime(c.design);
    const values=new Map<string,unknown>([['sensor:measure_temperature',21.5],['lamp:onoff',true]]);
    const pics={off:50,on:51};
    const props={...buildMoodsProps(c,[],'nl',pics,values),...runtime.props(values,'nl',pics,new Set([2]))};
    expect(props['moods.l01.txt']).toBe('Living\n21,5°C');
    expect(props['moods.l02.txt']).toBe('Light');
    expect(props['moods.i02.picc']).toBe('51');
    expect(props['moods.i03.picc']).toBe('51');
    expect(props['moods.l04.txt']).toBe('Legacy');
    expect(runtime.props(new Map(),'nl',pics,new Set())['moods.l01.txt']).toBe('Living\n…');
    expect(new DesignRuntime(null).props(values,'nl',pics,new Set())).toEqual({});
  });
  test('owned read-only, toggle and Flow actions are distinct; legacy fallback only for unowned slots',async()=>{
    const calls:string[]=[];
    const homey:HomeyActions={
      async setMood(id){calls.push('mood:'+id)},async triggerFlow(id,advanced){calls.push('flow:'+id+':'+advanced)},
      async setCapability(id,cap,value){calls.push(id+':'+cap+':'+value)},getCapability:()=>false,
      async fireTileTrigger(slot,label){calls.push('trigger:'+slot+':'+label)},
    };
    const c=normalizeConfig({moods:[{type:'flow',flowId:'hidden',label:'Hidden',icon:''},null,null,{type:'trigger',label:'Legacy',icon:'X'}],design:manifest()});
    const rt=new DesignRuntime(c.design),legacy=new ActionRunner(()=>c,homey,()=>null);
    const handle=async(slot:string)=>(await rt.handle(event(slot),homey))??legacy.handle(event(slot));
    expect(await handle('1')).toEqual({revertTile:0});
    expect(await handle('2')).toEqual({revertTile:1});
    expect(await handle('3')).toEqual({momentaryTile:2});
    expect(await handle('4')).toEqual({momentaryTile:3});
    expect(await handle('1e0')).toEqual({});
    expect(calls).toEqual(['lamp:onoff:true','flow:night:true','trigger:4:Legacy']);
  });
  test('unknown state is never blindly toggled, failed actions revert and repeated taps do not overlap',async()=>{
    let calls=0,resolve!:()=>void;
    const homey:HomeyActions={
      async setMood(){},async triggerFlow(){throw new Error('offline')},
      async setCapability(){calls++;await new Promise<void>(r=>{resolve=r})},getCapability:()=>null,
      async fireTileTrigger(){},
    };
    const rt=new DesignRuntime(manifest());
    expect(await rt.handle(event('2'),homey)).toEqual({revertTile:1,error:'Device state unavailable'});
    expect(calls).toBe(0);
    expect(await rt.handle(event('3'),homey)).toEqual({revertTile:2,error:'offline'});
    homey.getCapability=()=>false;
    const first=rt.handle(event('2'),homey);
    expect(await rt.handle(event('2'),homey)).toEqual({revertTile:1});
    expect(calls).toBe(1);
    resolve();expect(await first).toEqual({revertTile:1});
  });
});
