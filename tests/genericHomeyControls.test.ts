import { describe, expect, test } from 'bun:test';
import { DesignRuntime, parseDesign, validateDesignTargets, designRefs } from '../lib/design/DesignRuntime';
import type { HomeyActions } from '../lib/actions/ActionRunner';
const M = require('../settings/designManifest.js');
const device = {id:'lamp',driverId:'light',name:'Lamp',capabilities:['dim','mode','pulse','custom.switch','readonly','hidden'],capabilitiesObj:{
  dim:{type:'number',getable:true,setable:true,min:0,max:1,step:.05,uiComponent:'slider',value:.2},
  mode:{type:'enum',getable:true,setable:true,uiComponent:'picker',values:[{id:'eco',title:{nl:'Eco'}},{id:'comfort',title:'Comfort'}]},
  pulse:{type:'boolean',getable:false,setable:true,uiComponent:'button'},
  'custom.switch':{type:'boolean',getable:true,setable:true,uiComponent:'toggle'},
  readonly:{type:'number',getable:true,setable:false},
  hidden:{type:'boolean',getable:true,setable:true,uiComponent:null}
}};
const component=(slot:number,capability:string,mode:string,value?:unknown)=>({slot,label:'Test',icon:'',display:{kind:'label'},action:{kind:'capability',deviceId:'lamp',capability,mode,...(value===undefined?{}:{value})}});
const make=(components:unknown[])=>parseDesign(M.make('panel','Test',components));
const event=(slot:number)=>({type:'touch' as const,page:'moods',action:'tile',component:String(slot)});
const manifest=()=>make([component(1,'dim','set',.5),component(2,'mode','set','eco'),component(3,'pulse','press'),component(4,'custom.switch','toggle'),component(5,'dim','set',.8)]);
function actions(calls:unknown[][], values=new Map<string,unknown>()):HomeyActions {
 return {async setMood(){throw Error('unexpected mood')},async triggerFlow(){throw Error('unexpected flow')},async fireTileTrigger(){throw Error('unexpected trigger')},async setCapability(...args){calls.push(args)},getCapability:(id,cap)=>values.get(id+':'+cap)};
}
describe('Homey-first generic controls',()=>{
 test('v3 is explicit, backward compatible and metadata only',()=>{
  const m=manifest();
  expect(m.version).toBe(3);
  expect(validateDesignTargets(m,{lamp:device},[])).toEqual(m);
  expect(M.make('panel','Legacy',[]).version).toBe(1);
  expect(()=>parseDesign({...m,version:1})).toThrow();
  expect(()=>parseDesign({...m,components:[]})).toThrow();
  const catalog=M.catalogDevices([{...device,token:'secret'}]);
  expect(JSON.stringify(catalog)).not.toContain('secret');
  expect(catalog[0].capabilitiesObj.dim.value).toBeUndefined();
  expect(catalog[0].capabilitiesObj.mode.values[0]).toEqual({id:'eco',title:'Eco'});
  expect(M.actionMode(catalog[0].capabilitiesObj.pulse)).toBe('press');
  expect(M.actionMode(catalog[0].capabilitiesObj.hidden)).toBeNull();
 });
 test('rejects unknown enum, invalid numeric step, out-of-range, read-only and wrong mode',()=>{
  for(const c of [component(1,'dim','set',.53),component(1,'dim','set',1.1),component(1,'mode','set','missing'),component(1,'readonly','set',1),component(1,'pulse','toggle'),component(1,'hidden','toggle')]){
   expect(()=>validateDesignTargets(make([c]),{lamp:device},[])).toThrow();
  }
  expect(()=>validateDesignTargets(manifest(),{lamp:{...device,driverId:'nspanel'}},[])).toThrow();
 });
 test('dispatches exact capability values; stateless button never subscribed',async()=>{
  const m=manifest(),rt=new DesignRuntime(m),calls:unknown[][]=[];
  const values=new Map<string,unknown>([['lamp:custom.switch',false],['lamp:dim',.2],['lamp:mode','comfort']]);
  const homey=actions(calls,values);
  expect(designRefs(m).map(r=>r.capability)).toEqual(['dim','mode','custom.switch']);
  expect((await rt.handle(event(1),homey))?.error).toBeDefined();
  expect(calls).toEqual([]);
  let fetches=0;
  await rt.refreshActionMetadata(async()=>{fetches++;return device});
  expect(fetches).toBe(1);
  expect(await rt.handle(event(1),homey)).toEqual({revertTile:0});
  expect(await rt.handle(event(2),homey)).toEqual({revertTile:1});
  expect(await rt.handle(event(3),homey)).toEqual({momentaryTile:2});
  expect(await rt.handle(event(4),homey)).toEqual({revertTile:3});
  expect(calls).toEqual([['lamp','dim',.5],['lamp','mode','eco'],['lamp','pulse',true],['lamp','custom.switch',true]]);
  expect(rt.props(values,'nl',{off:50,on:51},new Set([2]))['moods.i01.picc']).toBe('50');
  values.set('lamp:dim',.5);
  expect(rt.props(values,'nl',{off:50,on:51},new Set([2]))['moods.i01.picc']).toBe('51');
  expect(fetches).toBe(1);
  rt.clearActionMetadata();
  expect((await rt.handle(event(1),homey))?.error).toBeDefined();
 });
 test('blocks simultaneous writes to the same target and unavailable state',async()=>{
  const rt=new DesignRuntime(manifest()),calls:unknown[][]=[];
  await rt.refreshActionMetadata(async()=>device);
  const homey=actions(calls);
  let release!:()=>void;
  homey.setCapability=async(...args)=>{calls.push(args);await new Promise<void>(resolve=>{release=resolve})};
  const pending=rt.handle(event(1),homey);
  expect(await rt.handle(event(5),homey)).toEqual({revertTile:4});
  release();await pending;
  expect(calls.length).toBe(1);
  expect((await rt.handle(event(4),homey))?.error).toBeDefined();
  await rt.refreshActionMetadata(async()=>({...device,capabilitiesObj:{...device.capabilitiesObj,dim:{...device.capabilitiesObj.dim,max:.3}}}));
  expect((await rt.handle(event(1),homey))?.error).toBeDefined();
  expect(calls.length).toBe(1);
 });
});
