import { randomInt } from 'crypto';
import type { ClimateRoom } from '../design/DesignRuntime';
import type { HomeyActions, ActionResult } from '../actions/ActionRunner';
import type { UiEvent } from '../panel/uiEvents';
import { formatNumber, Lang } from '../i18n';
import { buildClimateProps, ThermostatInfo } from '../panel/climateView';
import { truncate } from '../panel/text';

export interface RoomInfo extends ThermostatInfo { writable:boolean }
export const ROOM_KEYS = ['climate.title.txt','climate.tgt_lbl.txt','climate.tgt_txt.txt','climate.room_lbl.txt',
  'climate.room.txt','climate.info.txt','climate.status.txt','climate.tgt.val','climate.tmin.val',
  'climate.tmax.val','climate.tstep.val','climate.dsep.txt','climate.zz_room.val'];
const key=(id:string,cap:string)=>id+':'+cap;
const numeric=(v:unknown):number|null=>typeof v==='number'&&Number.isFinite(v)?v:null;

// Every screen activation/selection gets a fresh token. A stale debounced
// target command never gets resolved against a different thermostat.
export class ClimateRooms {
  private rooms:ClimateRoom[]=[];
  private info=new Map<string,RoomInfo>();
  private index=0;
  private token=0;
  private ready=false;
  private busy=new Set<string>();
  private counter=0;
  constructor(private readonly makeToken:()=>number=()=>randomInt(1,1000000000)) {}
  configure(rooms:ClimateRoom[]):void {
    this.rooms=rooms.slice(0,8);
    this.index=0;
    this.info.clear();
    if(this.ready)this.rotate();else this.token=0;
  }
  setInfo(id:string,info:RoomInfo):void { this.info.set(id,info); }
  disconnect():void { this.ready=false;this.token=0;this.info.clear(); }
  private rotate():void {
    // Random starting point, then monotonic sequence. No unbounded token history.
    if(this.counter===0) this.counter=Math.max(1,Math.min(999999999,Math.floor(this.makeToken())||1));
    else this.counter=this.counter===999999999?1:this.counter+1;
    this.token=this.counter;
  }
  get active():ClimateRoom|undefined { return this.rooms[this.index]; }
  get enhanced():boolean { return this.ready; }
  props(values:ReadonlyMap<string,unknown>,lang:Lang,outside:number|null):Record<string,string> {
    if (!this.ready) return {};
    const room=this.active;
    const info=room?this.info.get(room.deviceId):undefined;
    const current=room?numeric(values.get(key(room.deviceId,'measure_temperature'))):null;
    const raw=room?numeric(values.get(key(room.deviceId,'target_temperature'))):null;
    const usable=Boolean(info?.writable && raw!==null && raw>=info.min && raw<=info.max);
    const target=usable?raw:null;
    const p=buildClimateProps({lang,current,target,thermostat:info??null,outside});
    const nl=lang==='nl';
    p['climate.room_lbl.txt']=room?truncate((room.label||info?.zone||info?.name||'').toUpperCase(),24):'';
    p['climate.room.txt']=room?truncate(info?.name||room.label,24):'';
    const measured=room?.heatDemand?values.get(key(room.heatDemand.deviceId,room.heatDemand.capability)):undefined;
    const status=typeof measured==='boolean'?(measured?(nl?'Warmtevraag':'Heat demand'):(nl?'Geen warmtevraag':'No heat demand')):
      current!==null&&target!==null?(target>current+0.05?(nl?'Warmte gewenst':'Heat requested'):(nl?'Op temperatuur':'At temperature')):(nl?'Geen actuele waarde':'No current value');
    p['climate.status.txt']=status+(current!==null?' · '+formatNumber(current,1,lang)+'°':'');
    if (!usable) {
      p['climate.tgt.val']='0';p['climate.tmin.val']='0';p['climate.tmax.val']='0';p['climate.tstep.val']='0';
    }
    p['climate.dsep.txt']=nl?',':'.';
    if (this.rooms.length>1) p['climate.info.txt']=(this.index+1)+'/'+this.rooms.length+' · '+(nl?'Volgende »':'Next »');
    // Keep token last; firmware cache also replays zz_room after target props.
    p['climate.zz_room.val']=String(this.token);
    return p;
  }
  async handle(ev:UiEvent,homey:HomeyActions):Promise<ActionResult|null> {
    if(ev.type!=='touch'||ev.page!=='climate') return null;
    if(ev.action==='rooms_ready') {
      this.ready=true;
      this.rotate();
      return {refreshRooms:true};
    }
    if(ev.action==='room_next') {
      if(!this.ready){this.ready=true;this.rotate();return {refreshRooms:true};}
      if(ev.component!==String(this.token)) return {refreshRooms:true};
      if(this.rooms.length) this.index=(this.index+1)%this.rooms.length;
      this.rotate();
      return {refreshRooms:true};
    }
    if(ev.action!=='target_room') return null;
    if(!this.ready) return {};
    const match=/^([1-9]\d{0,8}):(\d{1,3})$/.exec(ev.component);
    const room=this.active;
    const info=room?this.info.get(room.deviceId):undefined;
    if(!match||Number(match[1])!==this.token||!room||!info?.writable) return {refreshRooms:true};
    const confirmed=numeric(homey.getCapability(room.deviceId,'target_temperature'));
    if(confirmed===null||confirmed<info.min||confirmed>info.max) return {refreshRooms:true};
    const raw=Number(match[2])/10;
    const step=info.step;
    if(raw<info.min||raw>info.max||step<=0||(raw!==info.max&&Math.abs((raw-info.min)/step-Math.round((raw-info.min)/step))>0.00001)) return {refreshRooms:true};
    if(this.busy.has(room.deviceId)) return {refreshRooms:true};
    const token=this.token,id=room.deviceId;
    this.busy.add(id);
    try {
      await homey.setCapability(id,'target_temperature',raw);
      return token===this.token?{refreshRooms:true}:{};
    } catch (e) {
      return token===this.token?{refreshRooms:true,error:(e as Error).message||String(e)}:{};
    } finally { this.busy.delete(id); }
  }
}

export function validRoomInfo(info:RoomInfo):RoomInfo {
  const valid=Number.isFinite(info.min)&&Number.isFinite(info.max)&&Number.isFinite(info.step)&&
    info.min>=0&&info.max<=50&&info.max>=info.min&&info.step>=0.1&&
    [info.min,info.max,info.step].every(n=>Math.abs(n*10-Math.round(n*10))<0.00001);
  return {...info,writable:info.writable&&valid};
}
