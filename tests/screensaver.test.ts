import { describe, expect, test } from 'bun:test';
import { normalizeConfig, effectiveScreen, watchedCapabilities } from '../lib/config';
import { parseDesign, validateDesignTargets } from '../lib/design/DesignRuntime';
const M = require('../settings/designManifest.js');
const original={screensaverMinutes:12,screensaverBrightness:25};
const screen=(minutes:number,brightness:number)=>({screensaverMinutes:minutes,screensaverBrightness:brightness});
describe('screensaver uses the existing screen configuration',()=>{
  test('optional v4 supports clock, darkness and disabled; preserves original configuration',()=>{
    for(const settings of [screen(5,10),screen(2,0),screen(0,10),screen(240,100)]){
      const m=parseDesign(M.make('panel','Screen',[],[],settings),'panel');
      expect(m.version).toBe(4);
      expect(m.pages).toEqual(['moods','screensaver']);
      expect(validateDesignTargets(m,{},[])).toEqual(m);
      const c=normalizeConfig({screen:original,design:m});
      expect(c.screen).toEqual(original);
      expect(effectiveScreen(c)).toEqual(settings);
      expect(watchedCapabilities(c)).toEqual([]);
      expect(effectiveScreen(normalizeConfig({...c,design:null}))).toEqual(original);
    }
    const legacy=parseDesign(M.make('panel','Legacy',[]));
    expect(legacy.version).toBe(1);
    expect(effectiveScreen(normalizeConfig({screen:original,design:legacy}))).toEqual(original);
  });
  test('strictly validates fields, integer bounds, panel and version',()=>{
    const m=M.make('panel','Screen',[],[],screen(5,10));
    for(const bad of [screen(-1,10),screen(241,10),screen(1.5,10),screen(5,-1),screen(5,101),screen(5,10.5),{screensaverMinutes:'5',screensaverBrightness:10},{...screen(5,10),command:'dim=0'},null,undefined]){
      expect(()=>parseDesign({...m,screen:bad})).toThrow();
    }
    expect(()=>parseDesign({...m,version:3})).toThrow();
    expect(()=>parseDesign({...m,pages:['moods']})).toThrow();
    expect(()=>parseDesign(m,'other')).toThrow();
  });
  test('screen combines with existing room and generic capability actions',()=>{
    const c={slot:1,label:'Dim',icon:'',display:{kind:'label'},action:{kind:'capability',deviceId:'lamp',capability:'dim',mode:'set',value:.5}};
    const r={deviceId:'thermostat',label:'Room',heatDemand:null};
    const m=parseDesign(M.make('panel','Combined',[c],[r],screen(5,0)));
    expect(m.pages).toEqual(['moods','climate','screensaver']);
    expect(m.components[0].action).toEqual(c.action);
    expect(m.climate?.rooms).toEqual([r]);
    expect(m.screen).toEqual(screen(5,0));
    expect(M.make('panel','Combined',[c],[r],null).version).toBe(3);
  });
});
