import type { HomeyActions } from '../actions/ActionRunner';
import type { PersonalProfile } from '../config';

type Meta = {type?:string;getable?:boolean;setable?:boolean;min?:number;max?:number;step?:number;values?:{id:string}[]};
export type PersonalDevice = {name:string;zoneId?:string;zoneName?:string;capabilitiesObj?:Record<string,Meta>};
export type Group = 'climate'|'airco'|'lights'|'shutters';
export type PersonalRow = {id:string;device:PersonalDevice|null;group:Group};
const allowed: Record<Group,string[]> = {
 climate:['measure_temperature','target_temperature'],
 airco:['measure_temperature','target_temperature','onoff','thermostat_mode','fan_speed'],
 lights:['onoff','dim'],
 shutters:['windowcoverings_state','windowcoverings_set'],
};
export function rows(profile:PersonalProfile,devices:Record<string,PersonalDevice>,group:Group):PersonalRow[]{
 return profile[group].map(id=>({id,device:devices[id]??null,group})).sort((a,b)=>{
 const priority=(d:PersonalDevice|null)=>group==='lights'&&profile.livingZoneId!==null&&d?.zoneId===profile.livingZoneId?0:1;
 return priority(a.device)-priority(b.device)||(a.device?.zoneName??'').localeCompare(b.device?.zoneName??'','nl');
 });
}
export function climateRows(profile:PersonalProfile,devices:Record<string,PersonalDevice>):PersonalRow[]{
 return [...rows(profile,devices,'climate'),...rows(profile,devices,'airco')].sort((a,b)=>
  (a.device?.zoneName??'').localeCompare(b.device?.zoneName??'','nl')||
  a.group.localeCompare(b.group)||
  (a.device?.name??a.id).localeCompare(b.device?.name??b.id,'nl'));
}
export function fields(device:PersonalDevice,group:Group){
 return allowed[group].flatMap(id=>{
 const meta=device.capabilitiesObj?.[id];
 return meta&&(meta.getable===true||meta.setable===true)?[{id,read:meta.getable===true,write:meta.setable===true}]:[];
 });
}
export async function writeSelected(profile:PersonalProfile,devices:Record<string,PersonalDevice>,group:Group,id:string,cap:string,value:unknown,homey:HomeyActions):Promise<boolean>{
 if(!profile[group].includes(id)||!allowed[group].includes(cap))return false;
 const m=devices[id]?.capabilitiesObj?.[cap];
 if(m?.setable!==true)return false;
 if(m.type==='boolean'){if(typeof value!=='boolean')return false;}
 else if(m.type==='enum'){if(typeof value!=='string'||!m.values?.some(v=>v.id===value))return false;}
 else if(m.type==='number'){
 if(typeof value!=='number'||!Number.isFinite(value)||typeof m.min!=='number'||typeof m.max!=='number'||!Number.isFinite(m.min)||!Number.isFinite(m.max)||value<m.min||value>m.max)return false;
 if(typeof m.step==='number'&&m.step>0&&Math.abs((value-m.min)/m.step-Math.round((value-m.min)/m.step))>1e-6)return false;
 }else return false;
 await homey.setCapability(id,cap,value);
 return true;
}
