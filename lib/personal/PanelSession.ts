import {randomInt} from 'crypto';
import type {HomeyActions} from '../actions/ActionRunner';
import type {PersonalProfile} from '../config';
import type {UiEvent} from '../panel/uiEvents';
import {rows,fields,writeSelected,Group,PersonalDevice} from './DeviceControls';

const groups:Group[]=['climate','airco','lights','shutters'];
export class PanelSession {
 private group:Group='climate';
 private index=0;
 private token=0;
 private visible=false;
 private known=false;
 private busy=false;
 private profile:PersonalProfile|null=null;
 private devices:Record<string,PersonalDevice>={};
 configure(profile:PersonalProfile|null,devices:Record<string,PersonalDevice>){
 this.profile=profile;this.devices=devices;this.index=0;this.rotate();
 }
 private rotate(){this.token=this.visible&&this.known?randomInt(1,1000000000):0;}
 setPage(page:string){const visible=page==='moods';if(visible===this.visible)return;this.visible=visible;this.rotate();}
 disconnect(){this.visible=false;this.known=false;this.token=0;}
 private list(){return this.profile?rows(this.profile,this.devices,this.group):[];}
 props(values:ReadonlyMap<string,unknown>):Record<string,string>{
 if(!this.known)return {};
 const list=this.list(),row=list[this.index],device=row?.device;
 const caps=device?fields(device,this.group):[];
 const state=caps.filter(c=>c.read).map(c=>{const v=values.get(row.id+':'+c.id);return v==null?'':String(v);}).filter(Boolean).join(' / ');
 return {'moods.p_name.txt':device?.name??'Geen apparaat','moods.p_state.txt':state||' ','moods.p_group.txt':this.group,'moods.p_count.txt':list.length?String(this.index+1)+'/'+list.length:'0/0','moods.zz_pkey.val':String(this.token)};
 }
 async handle(ev:UiEvent,homey:HomeyActions):Promise<boolean>{
 if(ev.type!=='touch'||ev.page!=='moods'||!ev.action.startsWith('personal_'))return false;
 if(ev.action==='personal_ready'){this.known=true;this.rotate();return true;}
 if(!this.visible||!this.known||!this.token||ev.component!==String(this.token)||this.busy)return true;
 if(ev.action==='personal_group'){this.group=groups[(groups.indexOf(this.group)+1)%groups.length];this.index=0;this.rotate();return true;}
 if(ev.action==='personal_next'){this.index=(this.index+1)%Math.max(1,this.list().length);this.rotate();return true;}
 const row=this.list()[this.index];if(!row?.device||!this.profile)return true;
 const action=ev.action.slice(9);
 let cap:string,value:unknown;
 if(action==='toggle'){cap='onoff';const old=homey.getCapability(row.id,cap);if(typeof old!=='boolean')return true;value=!old;}
 else if(['up','down','idle'].includes(action)){cap='windowcoverings_state';value=action;}
 else if(['plus','minus'].includes(action)){
 cap=this.group==='lights'?'dim':'target_temperature';
 const m=row.device.capabilitiesObj?.[cap],old=homey.getCapability(row.id,cap);
 if(typeof old!=='number'||!m||typeof m.min!=='number'||typeof m.max!=='number'||typeof m.step!=='number'||m.step<=0)return true;
 const step=m.step;const index=Math.round((old-m.min)/step)+(action==='plus'?1:-1);
 value=Math.round(Math.max(m.min,Math.min(m.max,m.min+index*step))*1000000)/1000000;
 }
 else return true;
 this.busy=true;
 try{await writeSelected(this.profile,this.devices,this.group,row.id,cap,value,homey);}
 finally{this.busy=false;}
 return true;
 }
}
