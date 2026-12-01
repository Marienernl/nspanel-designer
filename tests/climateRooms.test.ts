import { describe, expect, test } from 'bun:test';
import { ClimateRooms, validRoomInfo, ROOM_KEYS } from '../lib/climate/ClimateRooms';
import { parseDesign, validateDesignTargets } from '../lib/design/DesignRuntime';
import { normalizeConfig, watchedCapabilities, capKey } from '../lib/config';
import { parseUiEvent, UI_EVENT_NAME } from '../lib/panel/uiEvents';
import { PanelRenderer } from '../lib/panel/PanelRenderer';
import type { HomeyActions } from '../lib/actions/ActionRunner';

const rooms=[
  {deviceId:'living',label:'Woonkamer',heatDemand:{deviceId:'boiler',capability:'alarm_heat'}},
  {deviceId:'bed',label:'Slaapkamer',heatDemand:null},
];
const device=(id:string)=>({id,driverId:'test',capabilities:['measure_temperature','target_temperature'],capabilitiesObj:{
  measure_temperature:{type:'number'},target_temperature:{type:'number',setable:true,min:5,max:30,step:.5},
}});
const devices={living:device('living'),bed:device('bed'),boiler:{id:'boiler',driverId:'sensor',capabilities:['alarm_heat'],capabilitiesObj:{alarm_heat:{type:'boolean'}}}};
const raw=(r:unknown=rooms)=>({format:'nspanel-design',version:2,template:'soft-dark-eu-v1',panelId:'panel',name:'Rooms',pages:['moods','climate'],components:[],climate:{rooms:r}});
const ev=(action:string,component='')=>({type:'touch' as const,page:'climate',action,component});
function setup(){
  const controller=new ClimateRooms(()=>100);
  controller.configure(rooms);
  const info={name:'Adaptive Thermostat',zone:'Living',min:5,max:30,step:.5,writable:true};
  controller.setInfo('living',validRoomInfo(info));
  controller.setInfo('bed',validRoomInfo({...info,name:'TRV',zone:'Bed',min:7,max:25,step:1}));
  const values=new Map<string,unknown>([['living:measure_temperature',20.3],['living:target_temperature',21.5],['bed:measure_temperature',17.5],['bed:target_temperature',18],['boiler:alarm_heat',true]]);
  const calls:string[]=[];
  const homey:HomeyActions={
    async setMood(){},async triggerFlow(){},async fireTileTrigger(){},
    getCapability:(id,cap)=>values.get(capKey(id,cap)),
    async setCapability(id,cap,value){calls.push(id+':'+cap+':'+value);values.set(capKey(id,cap),value)},
  };
  return {controller,homey,values,calls,info};
}

describe('climate manifest v2',()=>{
  test('preserves v1 and subscribes only once per room capability',()=>{
    const m=parseDesign(raw(),'panel');
    expect(validateDesignTargets(m,devices,[])).toEqual(m);
    const cfg=normalizeConfig({design:m,home:{thermostat:{deviceId:'living'}}});
    expect(cfg.design).toEqual(m);
    expect(watchedCapabilities(cfg).map(r=>capKey(r.deviceId,r.capability))).toEqual([
      'living:measure_temperature','living:target_temperature','boiler:alarm_heat','bed:measure_temperature','bed:target_temperature',
    ]);
    const legacy={...raw(),version:1,pages:['moods']};
    delete (legacy as any).climate;
    expect(parseDesign(legacy).version).toBe(1);
    expect(watchedCapabilities(normalizeConfig({...cfg,design:null}))).toEqual([
      {deviceId:'living',capability:'measure_temperature'},{deviceId:'living',capability:'target_temperature'},
    ]);
  });
  test('rejects duplicate/empty rooms, read-only targets and nonboolean heat signals',()=>{
    for(const bad of [[],[rooms[0],rooms[0]],Array(9).fill(rooms[0]),[{...rooms[0],label:''}]])
      expect(()=>parseDesign(raw(bad))).toThrow();
    const wrong={...devices,living:{...device('living'),capabilitiesObj:{...device('living').capabilitiesObj,target_temperature:{type:'number',setable:false}}}};
    expect(()=>validateDesignTargets(parseDesign(raw()),wrong,[])).toThrow();
    expect(()=>validateDesignTargets(parseDesign(raw([{...rooms[0],heatDemand:{deviceId:'bed',capability:'measure_temperature'}}])),devices,[])).toThrow();
  });
});

describe('room-aware climate runtime',()=>{
  test('old display has no optional props; enhanced display uses selected room and measured heat demand',async()=>{
    const {controller,homey,values}=setup();
    expect(controller.props(values,'nl',10)).toEqual({});
    expect(await controller.handle(ev('target','215'),homey)).toBeNull();
    await controller.handle(ev('rooms_ready'),homey);
    const p=controller.props(values,'nl',10);
    expect(p['climate.room_lbl.txt']).toBe('WOONKAMER');
    expect(p['climate.tgt_txt.txt']).toBe('21,5°');
    expect(p['climate.status.txt']).toBe('Warmtevraag · 20,3°');
    expect(p['climate.info.txt']).toBe('1/2 · Volgende »');
    expect(Object.keys(p).at(-1)).toBe('climate.zz_room.val');
    await controller.handle(ev('room_next','100'),homey);
    const q=controller.props(values,'nl',10);
    expect(q['climate.room_lbl.txt']).toBe('SLAAPKAMER');
    expect(q['climate.tgt_txt.txt']).toBe('18,0°');
    expect(q['climate.tmin.val']).toBe('70');
    expect(q['climate.tmax.val']).toBe('250');
    expect(q['climate.tstep.val']).toBe('10');
    expect(q['climate.status.txt']).toBe('Warmte gewenst · 17,5°');
    expect(q['climate.zz_room.val']).toBe('101');
  });
  test('stale or malformed token and invalid ranges never write to selected thermostat',async()=>{
    const {controller,homey,calls}=setup();
    await controller.handle(ev('rooms_ready'),homey);
    await controller.handle(ev('room_next','100'),homey);
    for(const arg of ['100:220','101:185','101:300','101:-1','101:abc','0:180','101:180:3','1e2:180'])
      expect(await controller.handle(ev('target_room',arg),homey)).toEqual({refreshRooms:true});
    expect(calls).toEqual([]);
    await controller.handle(ev('target_room','101:190'),homey);
    expect(calls).toEqual(['bed:target_temperature:19']);
  });
  test('rapid room switch while a write is in flight keeps original device and drops stale response',async()=>{
    const {controller,homey,calls}=setup();
    await controller.handle(ev('rooms_ready'),homey);
    let release!:()=>void;
    homey.setCapability=async(id,cap,v)=>{calls.push(id+':'+cap+':'+v);if(id==='living')await new Promise<void>(r=>{release=r})};
    const first=controller.handle(ev('target_room','100:220'),homey);
    await controller.handle(ev('room_next','100'),homey);
    await controller.handle(ev('target_room','101:190'),homey);
    await controller.handle(ev('target_room','100:225'),homey);
    release();
    expect(await first).toEqual({});
    expect(calls).toEqual(['living:target_temperature:22','bed:target_temperature:19']);
  });
  test('missing values or limits disable buttons; actual heat demand false is not inferred as heating',async()=>{
    const {controller,homey,values,calls,info}=setup();
    await controller.handle(ev('rooms_ready'),homey);
    values.set('boiler:alarm_heat',false);
    expect(controller.props(values,'nl',null)['climate.status.txt']).toBe('Geen warmtevraag · 20,3°');
    values.delete('living:target_temperature');
    expect(controller.props(values,'nl',null)['climate.tstep.val']).toBe('0');
    await controller.handle(ev('target_room','100:220'),homey);
    expect(calls).toEqual([]);
    values.set('living:target_temperature',21.5);
    controller.setInfo('living',validRoomInfo({...info,step:0}));
    expect(controller.props(values,'nl',null)['climate.tstep.val']).toBe('0');
    await controller.handle(ev('target_room','100:220'),homey);
    expect(calls).toEqual([]);
  });
  test('reconfiguration and reconnect invalidate stale commands, original display is unaffected',async()=>{
    const {controller,homey,calls,info}=setup();
    await controller.handle(ev('rooms_ready'),homey);
    controller.configure([rooms[1],rooms[0]]);
    controller.setInfo('bed',validRoomInfo(info));
    await controller.handle(ev('target_room','100:220'),homey);
    expect(calls).toEqual([]);
    controller.disconnect();
    expect(await controller.handle(ev('target_room','101:220'),homey)).toEqual({});
    await controller.handle(ev('rooms_ready'),homey);
    expect(await controller.handle(ev('target_room','101:220'),homey)).toEqual({refreshRooms:true});
    expect(calls).toEqual([]);
  });
  test('existing firmware event parsing carries the room token and target as one slot',()=>{
    expect(parseUiEvent({service:UI_EVENT_NAME,isEvent:true,dataList:[
      {key:'type',value:'touch'},{key:'page',value:'climate'},{key:'slot',value:'100:215'},{key:'value',value:'target_room'},
    ]})).toEqual(ev('target_room','100:215'));
  });
  test('renderer sends room token after room data and does not replay optional key to legacy TFT',async()=>{
    const {controller,homey,values}=setup(),calls:string[][]=[];
    await controller.handle(ev('rooms_ready'),homey);
    const r=new PanelRenderer(async k=>{calls.push(k)},()=>{});
    r.setVisiblePage('climate');
    r.forget(ROOM_KEYS);
    r.update(controller.props(values,'nl',null));
    await r.flush();
    expect(calls[0].at(-1)).toBe('climate.zz_room.val');
    r.remove(['climate.zz_room.val']);
    r.reset();await r.flush();
    expect(calls[1]).not.toContain('climate.zz_room.val');
  });
});
