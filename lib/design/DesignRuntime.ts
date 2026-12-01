import type { CapabilityRef, MoodTile, ScreenConfig } from '../config';
import type { Lang } from '../i18n';
import type { HomeyActions, ActionResult } from '../actions/ActionRunner';
import type { UiEvent } from '../panel/uiEvents';
import type { TilePictures } from '../panel/moodsView';
import { pad2 } from '../panel/text';

export type DisplayBinding = {kind:'label'} | {
  kind:'value'; deviceId:string; capability:string; unit:string; decimals:number; scale:1|100;
};
export type CapabilityAction = {kind:'capability';deviceId:string;capability:string;mode:'toggle'|'press'|'set';value?:number|string};
export type DesignAction = CapabilityAction | {kind:'none'} | {kind:'toggle';deviceId:string} | {kind:'flow';flowId:string;advanced:boolean};
export interface DesignComponent {slot:number; label:string; icon:string; display:DisplayBinding; action:DesignAction}
export interface ClimateRoom {deviceId:string; label:string; heatDemand:CapabilityRef|null}
export interface DesignManifest {
  format:'nspanel-design'; version:1|2|3|4; template:'soft-dark-eu-v1'; panelId:string; name:string;
  pages:['moods']|['moods','climate']|['moods','screensaver']|['moods','climate','screensaver']; components:DesignComponent[];
  climate?: {rooms:ClimateRoom[]};
  screen?: ScreenConfig;
}
interface ManifestContract {
  parse(raw:unknown,panelId?:string):DesignManifest;
  tileLabel(component:DesignComponent,value:unknown,lang:Lang):string;
  validateCapabilityAction(action:CapabilityAction,device:unknown):CapabilityAction;
  validateTargets(manifest:DesignManifest,devices:Record<string,unknown>,flows:unknown[]):DesignManifest;
}
// One data contract runs in the browser and the Homey runtime.
const contract: ManifestContract = require('../../settings/designManifest.js');
export const parseDesign = (raw:unknown,panelId?:string):DesignManifest => contract.parse(raw,panelId);
export const validateDesignTargets = (manifest:DesignManifest,devices:Record<string,unknown>,flows:unknown[]):DesignManifest =>
  contract.validateTargets(manifest,devices,flows);
export const storedDesign = (raw:unknown):DesignManifest|null => {
  if (raw === null || raw === undefined) return null;
  try { return parseDesign(raw); } catch { return null; }
};
const keyOf = (ref:CapabilityRef):string => ref.deviceId + ':' + ref.capability;
export function designRefs(design:DesignManifest|null|undefined):CapabilityRef[] {
  const refs = new Map<string,CapabilityRef>();
  for (const c of design?.components ?? []) {
    if (c.display.kind==='value') {
      const ref={deviceId:c.display.deviceId,capability:c.display.capability};
      refs.set(keyOf(ref),ref);
    }
    if (c.action.kind==='capability'&&c.action.mode!=='press') {
      const ref={deviceId:c.action.deviceId,capability:c.action.capability};
      refs.set(keyOf(ref),ref);
    }
    if (c.action.kind==='toggle') {
      const ref={deviceId:c.action.deviceId,capability:'onoff'};
      refs.set(keyOf(ref),ref);
    }
  }
  for (const room of design?.climate?.rooms??[]) {
    for (const capability of ['measure_temperature','target_temperature']) {
      const ref={deviceId:room.deviceId,capability};
      refs.set(keyOf(ref),ref);
    }
    if (room.heatDemand) refs.set(keyOf(room.heatDemand),room.heatDemand);
  }
  return [...refs.values()];
}

// Compile once per config change. Runtime never evaluates designer-supplied code.
// Unowned slots still use Tim's original view and ActionRunner.
export class DesignRuntime {
  private readonly slots = new Map<number,DesignComponent>();
  private readonly busy = new Set<number>();
  private readonly busyTargets = new Set<string>();
  private readonly actionDevices = new Map<string,unknown>();
  private metadataEpoch=0;
  constructor(design:DesignManifest|null|undefined) {
    for (const c of design?.components ?? []) this.slots.set(c.slot,c);
  }
  clearActionMetadata():void { this.metadataEpoch++;this.actionDevices.clear(); }
  async refreshActionMetadata(getDevice:(id:string)=>Promise<unknown>):Promise<void> {
    this.clearActionMetadata();
    const epoch=this.metadataEpoch;
    const ids=new Set<string>();
    for(const c of this.slots.values()) if(c.action.kind==='capability') ids.add(c.action.deviceId);
    await Promise.all([...ids].map(async id=>{
      try {
        const device=await getDevice(id);
        const d=device as {id?:string;driverId?:string};
        if(epoch===this.metadataEpoch&&d?.id===id&&d.driverId!=='nspanel'&&!String(d.driverId).endsWith(':nspanel')) this.actionDevices.set(id,device);
      } catch { /* Missing metadata deliberately leaves the action disabled. */ }
    }));
  }
  owns(slot:number):boolean { return this.slots.has(slot); }
  props(values:ReadonlyMap<string,unknown>,lang:Lang,pics:TilePictures|null,momentary:ReadonlySet<number>):Record<string,string> {
    const p:Record<string,string>={};
    for (const [slot,c] of this.slots) {
      const n=pad2(slot);
      const value=c.display.kind==='value'?values.get(keyOf(c.display)):null;
      p['moods.i'+n+'.txt']=c.icon;
      p['moods.l'+n+'.txt']=contract.tileLabel(c,value,lang);
      if (pics) {
        const active=c.action.kind==='toggle'?values.get(c.action.deviceId+':onoff')===true:
          c.action.kind==='capability'?(c.action.mode==='press'?momentary.has(slot-1):
            c.action.mode==='toggle'?values.get(keyOf(c.action))===true:
            values.get(keyOf(c.action))===c.action.value):c.action.kind==='flow'&&momentary.has(slot-1);
        p['moods.i'+n+'.picc']=p['moods.l'+n+'.picc']=String(active?pics.on:pics.off);
      }
    }
    return p;
  }
  // Returns null only for events outside the manifest. Owned slots never fall
  // through to a legacy action, including on failure or repeated touches.
  async handle(ev:UiEvent,homey:HomeyActions):Promise<ActionResult|null> {
    if (ev.type!=='touch'||ev.page!=='moods'||ev.action!=='tile') return null;
    if (!/^[1-8]$/.test(ev.component)) return {};
    const slot=Number(ev.component),c=this.slots.get(slot);
    if (!c) return null;
    const revert={revertTile:slot-1};
    if (c.action.kind==='none'||this.busy.has(slot)) return revert;
    const target=c.action.kind==='capability'?keyOf(c.action):c.action.kind==='toggle'?c.action.deviceId+':onoff':null;
    if(target&&this.busyTargets.has(target))return revert;
    if(target)this.busyTargets.add(target);
    this.busy.add(slot);
    try {
      if (c.action.kind==='toggle') {
        const current=homey.getCapability(c.action.deviceId,'onoff');
        if (typeof current!=='boolean') return {...revert,error:'Device state unavailable'};
        await homey.setCapability(c.action.deviceId,'onoff',!current);
        // Return to confirmed state until Homey publishes the new value.
        return revert;
      }
      if(c.action.kind==='capability') {
        const a=c.action;
        contract.validateCapabilityAction(a,this.actionDevices.get(a.deviceId));
        let value:unknown=a.mode==='press'?true:a.value;
        if(a.mode==='toggle'){
          const current=homey.getCapability(a.deviceId,a.capability);
          if(typeof current!=='boolean')return {...revert,error:'Device state unavailable'};
          value=!current;
        }
        await homey.setCapability(a.deviceId,a.capability,value);
        return a.mode==='press'?{momentaryTile:slot-1}:revert;
      }
      await homey.triggerFlow(c.action.flowId,c.action.advanced);
      return {momentaryTile:slot-1};
    } catch (error) {
      return {...revert,error:(error as Error).message||String(error)};
    } finally { this.busy.delete(slot);if(target)this.busyTargets.delete(target); }
  }
}
export function legacyTiles(moods:Array<MoodTile|null>,design:DesignManifest|null|undefined):Array<MoodTile|null> {
  const owned=new Set(design?.components.map(c=>c.slot)??[]);
  return moods.map((tile,i)=>owned.has(i+1)?null:tile);
}
