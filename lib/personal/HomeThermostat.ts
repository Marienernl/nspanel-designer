import { randomInt } from 'crypto';
import type { HomeyActions, ThermostatTarget } from '../actions/ActionRunner';
import type { UiEvent } from '../panel/uiEvents';
import { formatNumber, Lang } from '../i18n';
import type { CapabilityRef } from '../config';

export const PERSONAL_HOME_KEYS = ['home.pic','home.time.picc','home.p_target.picc','home.p_current.picc','home.p_status.picc',
  'home.p_target.txt','home.p_current.txt','home.p_status.txt','home.zz_pkey.val'];
export const PERSONAL_HOME_PICS = { normal:49, heating:56 } as const;
const number = (v: unknown): number | null => typeof v === 'number' && Number.isFinite(v) ? v : null;
const valid = (t: ThermostatTarget): boolean => t.min >= 0 && t.max <= 50 && t.max >= t.min && t.step >= .1
  && [t.min,t.max,t.step].every(n=>Number.isFinite(n)&&Math.abs(n*10-Math.round(n*10))<.00001);

interface Result {refresh:boolean;error?:string}

// Opt-in through a distinct native TFT event. No extra props or commands on a
// legacy panel. Selection/configuration changes invalidate every prior token.
export class HomeThermostat {
  private known = false;
  private visible = false;
  private token = 0;
  private sequence = 0;
  private id: string | null = null;
  private heating: CapabilityRef | null = null;
  private info: ThermostatTarget | null = null;
  private busy = false;

  constructor(private readonly makeToken:()=>number=()=>randomInt(1,1000000000)) {}

  private rotate():void {
    this.sequence=this.sequence===0?Math.max(1,Math.min(999999999,Math.floor(this.makeToken())||1)):this.sequence===999999999?1:this.sequence+1;
    this.token=this.sequence;
  }
  configure(id:string|null,heating:CapabilityRef|null=null):void {
    this.id=id;this.heating=heating;this.info=null;this.token=0;
    if(this.known&&this.visible)this.rotate();
  }
  disconnect():void {
    this.known=false;this.visible=false;this.token=0;this.info=null;
  }
  setPage(page:string):boolean {
    const next=page==='home';
    if(next===this.visible)return false;
    this.visible=next;
    this.token=0;
    if(next&&this.known)this.rotate();
    return this.known;
  }
  setInfo(info:ThermostatTarget|null):void {
    this.info=info&&info.deviceId===this.id&&valid(info)?info:null;
  }

  private target(raw:unknown):number|null {
    const n=number(raw),t=this.info;
    if(n===null||!t||n<t.min||n>t.max)return null;
    const steps=(n-t.min)/t.step;
    return n===t.max||Math.abs(steps-Math.round(steps))<.00001?n:null;
  }
  props(values:ReadonlyMap<string,unknown>,lang:Lang):Record<string,string> {
    if(!this.known)return {};
    const nl=lang==='nl', id=this.id;
    const raw=id?values.get(id+':target_temperature'):null;
    const measured=id?number(values.get(id+':measure_temperature')):null;
    const target=this.target(raw);
    const active=this.heating?values.get(this.heating.deviceId+':'+this.heating.capability)===true:false;
    const picture=String(active?PERSONAL_HOME_PICS.heating:PERSONAL_HOME_PICS.normal);
    const deg=(n:number)=>formatNumber(n,1,lang)+'°';
    return {
      'home.pic': picture,'home.time.picc':picture,'home.p_target.picc':picture,'home.p_current.picc':picture,'home.p_status.picc':picture,
      'home.p_target.txt': target===null?' ':deg(target),
      'home.p_current.txt': measured===null?' ':deg(measured),
      'home.p_status.txt': active?(nl?'Verwarming actief':'Heating active'):!id?(nl?'Kies thermostaat':'Choose thermostat'):target===null?(nl?'Niet beschikbaar':'Unavailable'):' ',
      'home.zz_pkey.val': this.visible&&target!==null?String(this.token):'0',
    };
  }
  async handle(ev:UiEvent,homey:HomeyActions):Promise<Result|null> {
    if(ev.type!=='touch'||ev.page!=='home'||!['personal_ready','personal_plus','personal_minus'].includes(ev.action))return null;
    const wasKnown=this.known;
    this.known=true;
    if(this.visible&&(ev.action==='personal_ready'||!this.token))this.rotate();
    // A first touch after reconnect can recover the handshake, never write.
    if(ev.action==='personal_ready'||!wasKnown||!this.visible||!this.token||ev.component!==String(this.token)||this.busy)return {refresh:true};
    const t=this.info,id=this.id;
    if(!id||!t||t.deviceId!==id)return {refresh:true};
    const old=this.target(homey.getCapability(id,'target_temperature'));
    if(old===null)return {refresh:true};
    const min=Math.round(t.min*10),max=Math.round(t.max*10),step=Math.round(t.step*10),cur=Math.round(old*10);
    const ix=(cur-min)/step;
    const next=ev.action==='personal_plus'?Math.min(max,min+(Math.floor(ix)+1)*step):Math.max(min,min+(Math.ceil(ix)-1)*step);
    if(next===cur)return {refresh:true};
    const token=this.token;
    this.busy=true;
    try {
      await homey.setCapability(id,'target_temperature',next/10);
      return {refresh:true};
    } catch(e) {
      return token===this.token?{refresh:true,error:(e as Error).message||String(e)}:{refresh:true};
    } finally {this.busy=false;}
  }
}
