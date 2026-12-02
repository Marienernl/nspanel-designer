import {expect,test} from 'bun:test';
import {PanelSession} from '../lib/personal/PanelSession';
import type {HomeyActions} from '../lib/actions/ActionRunner';
import type {PersonalProfile} from '../lib/config';

const profile:PersonalProfile={version:1,livingZoneId:'living',heating:null,climate:['trv'],airco:['ac'],lights:['lamp'],shutters:['blind']};
const devices={
 trv:{name:'Sonoff TRV',zoneName:'Slaapkamer',capabilitiesObj:{measure_temperature:{type:'number',getable:true},target_temperature:{type:'number',getable:true,setable:true,min:5,max:30,step:.5}}},
 ac:{name:'MHI',zoneName:'Woonkamer',capabilitiesObj:{onoff:{type:'boolean',getable:true,setable:true},target_temperature:{type:'number',getable:true,setable:true,min:16,max:30,step:.5}}},
 lamp:{name:'Sfeerverlichting',zoneName:'Woonkamer',zoneId:'living',capabilitiesObj:{onoff:{type:'boolean',getable:true,setable:true},dim:{type:'number',getable:true,setable:true,min:0,max:1,step:.1}}},
 blind:{name:'Somfy voor',zoneName:'Woonkamer',capabilitiesObj:{windowcoverings_set:{type:'number',getable:true,setable:true,min:0,max:1,step:.01}}},
};
const touch=(page:string,action:string,component='')=>({type:'touch' as const,page,action,component});

test('fixed pages expose room climate, lights and Somfy controls without a category carousel',async()=>{
 const session=new PanelSession();session.configure(profile,devices);
 const values=new Map<string,unknown>([['trv:measure_temperature',19.7],['trv:target_temperature',20.5],['lamp:onoff',true],['lamp:dim',.6],['blind:windowcoverings_set',.62]]);
 const calls:unknown[][]=[];
 const homey={getCapability:(id:string,cap:string)=>values.get(id+':'+cap),setCapability:async(...args:unknown[])=>{calls.push(args)}} as HomeyActions;
 session.setPage('climate');await session.handle(touch('climate','personal_ready'),homey);
 let props=session.props(values);expect(props['climate.p_group.txt']).toBe('Slaapkamer · Radiator');
 await session.handle(touch('climate','personal_plus',props['climate.zz_pkey.val']),homey);
 session.setPage('moods');await session.handle(touch('moods','personal_ready'),homey);props=session.props(values);
 expect(props['moods.p_name.txt']).toBe('Sfeerverlichting');
 await session.handle(touch('moods','personal_toggle',props['moods.zz_pkey.val']),homey);
 session.setPage('calendar');await session.handle(touch('calendar','personal_ready'),homey);props=session.props(values);
 expect(props['calendar.p_state.txt']).toBe('62% open');
 await session.handle(touch('calendar','personal_down',props['calendar.zz_pkey.val']),homey);
 expect(calls).toEqual([['trv','target_temperature',21],['lamp','onoff',false],['blind','windowcoverings_set',0]]);
});
