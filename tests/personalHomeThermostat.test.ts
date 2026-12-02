import { test, expect } from 'bun:test';
import { HomeThermostat } from '../lib/personal/HomeThermostat';
import type { HomeyActions } from '../lib/actions/ActionRunner';
import type { UiEvent } from '../lib/panel/uiEvents';

const touch=(action:string,component=''):UiEvent=>({type:'touch',page:'home',action,component});
const setup=()=>{
  const runtime=new HomeThermostat(()=>42);
  runtime.configure('living',{deviceId:'boiler',capability:'alarm_heat'});
  runtime.setInfo({deviceId:'living',min:5,max:30,step:.5});
  const values=new Map<string,unknown>([['living:target_temperature',21],['living:measure_temperature',20.3],['boiler:alarm_heat',false]]);
  const calls:unknown[][]=[];
  const homey:HomeyActions={
    getCapability:(id,cap)=>values.get(id+':'+cap),
    setCapability:async(id,cap,value)=>{calls.push([id,cap,value]);},
    setMood:async()=>{},triggerFlow:async()=>{},fireTileTrigger:async()=>{},
  };
  return {runtime,values,calls,homey};
};
test('legacy TFT receives no personal props; native handshake enables confirmed target and measured temperature',async()=>{
  const {runtime,values,calls,homey}=setup();
  runtime.setPage('home');
  expect(runtime.props(values,'nl')).toEqual({});
  expect(await runtime.handle(touch('target','210'),homey)).toBeNull();
  await runtime.handle(touch('personal_ready'),homey);
  const props=runtime.props(values,'nl');
  expect(props['home.p_target.txt']).toBe('21,0°');
  expect(props['home.p_current.txt']).toBe('20,3°');
  expect(props['home.p_status.txt']).toBe(' ');
  expect(props['home.pic']).toBe('49');
  await runtime.handle(touch('personal_plus',props['home.zz_pkey.val']),homey);
  expect(calls).toEqual([['living','target_temperature',21.5]]);
  // No optimistic state: the old target stays until the Homey subscription updates it.
  expect(runtime.props(values,'nl')['home.p_target.txt']).toBe('21,0°');
  values.set('living:target_temperature',21.5);
  expect(runtime.props(values,'nl')['home.p_target.txt']).toBe('21,5°');
});
test('only an explicit active heating signal turns the complete home screen orange',async()=>{
  const {runtime,values,homey}=setup();runtime.setPage('home');await runtime.handle(touch('personal_ready'),homey);
  values.set('boiler:alarm_heat',true);
  expect(runtime.props(values,'nl')).toMatchObject({'home.pic':'56','home.p_status.txt':'Verwarming actief'});
  values.set('boiler:alarm_heat',false);
  expect(runtime.props(values,'nl')['home.pic']).toBe('49');
});
test('wrong page, old token, configuration changes and unavailable values never write',async()=>{
  const {runtime,values,calls,homey}=setup();
  runtime.setPage('home');
  await runtime.handle(touch('personal_ready'),homey);
  const token=runtime.props(values,'nl')['home.zz_pkey.val'];
  runtime.setPage('media');
  await runtime.handle(touch('personal_plus',token),homey);
  runtime.setPage('home');
  await runtime.handle(touch('personal_plus',token),homey);
  const fresh=runtime.props(values,'nl')['home.zz_pkey.val'];
  runtime.configure('bedroom');
  await runtime.handle(touch('personal_minus',fresh),homey);
  expect(runtime.props(values,'nl')['home.zz_pkey.val']).toBe('0');
  runtime.disconnect();
  runtime.setPage('home');
  await runtime.handle(touch('personal_plus',fresh),homey);
  expect(calls).toEqual([]);
});
test('range and step are enforced; missing temperature is not fabricated',async()=>{
  const {runtime,values,calls,homey}=setup();
  runtime.setPage('home');
  await runtime.handle(touch('personal_ready'),homey);
  runtime.setInfo({deviceId:'living',min:5,max:21.2,step:.5});
  let token=runtime.props(values,'nl')['home.zz_pkey.val'];
  await runtime.handle(touch('personal_plus',token),homey);
  expect(calls.at(-1)).toEqual(['living','target_temperature',21.2]);
  values.set('living:target_temperature',21.2);
  await runtime.handle(touch('personal_minus',token),homey);
  expect(calls.at(-1)).toEqual(['living','target_temperature',21]);
  values.delete('living:target_temperature');
  values.delete('living:measure_temperature');
  expect(runtime.props(values,'nl')).toMatchObject({'home.p_target.txt':' ','home.p_current.txt':' ','home.p_status.txt':'Niet beschikbaar','home.zz_pkey.val':'0'});
  await runtime.handle(touch('personal_plus',token),homey);
  expect(calls).toHaveLength(2);
});
test('a repeated ready event invalidates queued touches and only one action may be in flight',async()=>{
  const {runtime,values,calls,homey}=setup();
  runtime.setPage('home');
  await runtime.handle(touch('personal_ready'),homey);
  const old=runtime.props(values,'nl')['home.zz_pkey.val'];
  await runtime.handle(touch('personal_ready'),homey);
  await runtime.handle(touch('personal_plus',old),homey);
  const token=runtime.props(values,'nl')['home.zz_pkey.val'];
  let resolve!:()=>void;
  homey.setCapability=async(...args)=>{calls.push(args);await new Promise<void>(r=>{resolve=r;});};
  const first=runtime.handle(touch('personal_plus',token),homey);
  await runtime.handle(touch('personal_minus',token),homey);
  expect(calls).toHaveLength(1);
  resolve();await first;
});
