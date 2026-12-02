import {randomInt} from 'crypto';
import type {HomeyActions} from '../actions/ActionRunner';
import type {PersonalProfile} from '../config';
import type {UiEvent} from '../panel/uiEvents';
import {climateRows,rows,fields,writeSelected,Group,PersonalDevice,PersonalRow} from './DeviceControls';

type PersonalPage='climate'|'moods'|'calendar';
const pageGroup:Record<PersonalPage,Group|null>={climate:null,moods:'lights',calendar:'shutters'};
export const PERSONAL_PAGE_KEYS=(['climate','moods','calendar'] as PersonalPage[]).flatMap(page=>
 ['p_name.txt','p_state.txt','p_group.txt','p_count.txt','zz_pkey.val'].map(key=>page+'.'+key));

const isPage=(page:string):page is PersonalPage=>Object.prototype.hasOwnProperty.call(pageGroup,page);
const number=(value:unknown):number|null=>typeof value==='number'&&Number.isFinite(value)?value:null;

export class PanelSession {
 private page:PersonalPage|null=null;
 private index=0;
 private token=0;
 private known=new Set<PersonalPage>();
 private busy=false;
 private profile:PersonalProfile|null=null;
 private devices:Record<string,PersonalDevice>={};
 configure(profile:PersonalProfile|null,devices:Record<string,PersonalDevice>){
  this.profile=profile;this.devices=devices;this.index=0;this.rotate();
 }
 private rotate(){this.token=this.page&&this.known.has(this.page)?randomInt(1,1000000000):0;}
 setPage(page:string){
  const next=isPage(page)?page:null;
  if(next===this.page)return;
  this.page=next;this.index=0;this.rotate();
 }
 disconnect(){this.page=null;this.known.clear();this.token=0;}
 private list():PersonalRow[]{
  if(!this.profile||!this.page)return [];
  const group=pageGroup[this.page];
  return group?rows(this.profile,this.devices,group):climateRows(this.profile,this.devices);
 }
 props(values:ReadonlyMap<string,unknown>):Record<string,string>{
  if(!this.page||!this.known.has(this.page))return {};
  const list=this.list(),row=list[this.index],device=row?.device;
  const caps=device&&row?fields(device,row.group):[];
  const value=(cap:string)=>row?values.get(row.id+':'+cap):undefined;
  const state:string[]=[];
  if(caps.some(c=>c.id==='measure_temperature'&&c.read)){const v=number(value('measure_temperature'));if(v!==null)state.push(v.toFixed(1).replace('.',',')+'° gemeten');}
  if(caps.some(c=>c.id==='target_temperature'&&c.read)){const v=number(value('target_temperature'));if(v!==null)state.push(v.toFixed(1).replace('.',',')+'° ingesteld');}
  if(caps.some(c=>c.id==='onoff'&&c.read))state.push(value('onoff')===true?'Aan':'Uit');
  if(caps.some(c=>c.id==='dim'&&c.read)){const v=number(value('dim'));if(v!==null)state.push(Math.round(v*100)+'%');}
  if(caps.some(c=>c.id==='thermostat_mode'&&c.read)&&typeof value('thermostat_mode')==='string')state.push(String(value('thermostat_mode')));
  if(caps.some(c=>c.id==='windowcoverings_set'&&c.read)){const v=number(value('windowcoverings_set'));if(v!==null)state.push(Math.round(v*100)+'% open');}
  const kind=row?.group==='airco'?'Airco':row?.group==='climate'?'Radiator':row?.group==='lights'?'Verlichting':'Rolluik';
  const room=device?.zoneName||'Geen ruimte';
  const prefix=this.page+'.';
  return {[prefix+'p_name.txt']:device?.name??'Geen apparaat',[prefix+'p_state.txt']:state.join(' · ')||' ',
   [prefix+'p_group.txt']:device?room+' · '+kind:kind,[prefix+'p_count.txt']:list.length?String(this.index+1)+'/'+list.length:'0/0',
   [prefix+'zz_pkey.val']:String(this.token)};
 }
 async handle(ev:UiEvent,homey:HomeyActions):Promise<boolean>{
  if(ev.type!=='touch'||!isPage(ev.page)||!ev.action.startsWith('personal_'))return false;
  if(ev.action==='personal_ready'){this.known.add(ev.page);if(this.page===ev.page)this.rotate();return true;}
  if(this.page!==ev.page||!this.known.has(ev.page)||!this.token||ev.component!==String(this.token)||this.busy)return true;
  if(ev.action==='personal_next'){this.index=(this.index+1)%Math.max(1,this.list().length);this.rotate();return true;}
  const row=this.list()[this.index];if(!row?.device||!this.profile)return true;
  const action=ev.action.slice(9);
  let cap:string,value:unknown;
  if(action==='toggle'){cap='onoff';const old=homey.getCapability(row.id,cap);if(typeof old!=='boolean')return true;value=!old;}
  else if(['up','down','idle'].includes(action)){
   const state=row.device.capabilitiesObj?.windowcoverings_state;
   if(state?.setable===true&&state.values?.some(v=>v.id===action)){cap='windowcoverings_state';value=action;}
   else if(action!=='idle'&&row.device.capabilitiesObj?.windowcoverings_set?.setable===true){cap='windowcoverings_set';value=action==='up'?1:0;}
   else return true;
  } else if(['plus','minus'].includes(action)){
   cap=row.group==='lights'?'dim':'target_temperature';
   const m=row.device.capabilitiesObj?.[cap],old=homey.getCapability(row.id,cap);
   if(typeof old!=='number'||!m||typeof m.min!=='number'||typeof m.max!=='number'||typeof m.step!=='number'||m.step<=0)return true;
   const index=Math.round((old-m.min)/m.step)+(action==='plus'?1:-1);
   value=Math.round(Math.max(m.min,Math.min(m.max,m.min+index*m.step))*1000000)/1000000;
  } else return true;
  this.busy=true;
  try{await writeSelected(this.profile,this.devices,row.group,row.id,cap,value,homey);}
  finally{this.busy=false;}
  return true;
 }
}
