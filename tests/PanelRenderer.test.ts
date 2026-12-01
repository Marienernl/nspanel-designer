import { describe, expect, test } from 'bun:test';
import { MAX_BATCH, PanelRenderer } from '../lib/panel/PanelRenderer';

function setup() {
  const calls: Array<[string[], string[]]> = [];
  const timers: Array<() => void> = [];
  const r = new PanelRenderer(async (k, v) => { calls.push([k, v]); }, (fn) => { timers.push(fn); }, 50);
  const tick = async () => { const fns = timers.splice(0); fns.forEach((f) => f()); await Promise.resolve(); await Promise.resolve(); };
  return { r, calls, timers, tick };
}

describe('PanelRenderer', () => {
  test('coalesces updates within one window into one call', async () => {
    const { r, calls, timers, tick } = setup();
    r.update({ 'home.a.txt': '1' });
    r.update({ 'home.b.txt': '2' });
    expect(timers).toHaveLength(1);
    await tick();
    expect(calls).toEqual([[['home.a.txt', 'home.b.txt'], ['1', '2']]]);
  });

  test('does not resend unchanged values', async () => {
    const { r, calls, timers, tick } = setup();
    r.update({ 'home.a.txt': '1' });
    await tick();
    r.update({ 'home.a.txt': '1' });
    expect(timers).toHaveLength(0);
    r.update({ 'home.a.txt': '2', 'home.b.txt': 'x' });
    await tick();
    expect(calls[1]).toEqual([['home.a.txt', 'home.b.txt'], ['2', 'x']]);
  });

  test('reset() makes the next update resend everything', async () => {
    const { r, calls, tick } = setup();
    r.update({ 'home.a.txt': '1', 'home.b.txt': '2' });
    await tick();
    r.reset();
    r.update({});
    await tick();
    expect(calls[1]).toEqual([['home.a.txt', 'home.b.txt'], ['1', '2']]);
  });

  test('splits large updates into batches', async () => {
    const { r, calls } = setup();
    const props: Record<string, string> = {};
    for (let i = 0; i < MAX_BATCH + 5; i++) props[`home.c${i}.txt`] = String(i);
    r.update(props);
    await r.flush();
    expect(calls.map(([k]) => k.length)).toEqual([MAX_BATCH, 5]);
  });

  test('failed send is retried on the next flush', async () => {
    let fail = true;
    const sent: string[][] = [];
    const r = new PanelRenderer(async (k) => { if (fail) throw new Error('offline'); sent.push(k); }, () => {}, 50);
    r.update({ 'home.a.txt': '1' });
    await expect(r.flush()).rejects.toThrow('offline');
    fail = false;
    await r.flush();
    expect(sent).toEqual([['home.a.txt']]);
  });
});

describe('PanelRenderer.forget', () => {
  test('forgotten keys are resent even when the desired value did not change (panel changed it locally)', async () => {
    const calls: string[][] = [];
    const r = new PanelRenderer(async (k) => { calls.push(k); }, () => {}, 50);
    r.update({ 'moods.i01.picc': '3', 'moods.l01.picc': '3', 'moods.title.txt': 'Sferen' });
    await r.flush();
    r.forget(['moods.i01.picc', 'moods.l01.picc']);
    await r.flush();
    expect(calls[1]).toEqual(['moods.i01.picc', 'moods.l01.picc']);
  });
});


describe('PanelRenderer pressure and ordering', () => {
  test('1000 readings from 20 devices coalesce into latest values, not an update backlog', async () => {
    const { r, calls, timers, tick } = setup();
    for(let i=0;i<1000;i++) r.update({['moods.sensor'+(i%20)+'.txt']:String(i)});
    expect(timers).toHaveLength(1);
    await tick();
    expect(calls).toHaveLength(1);
    expect(calls[0][0]).toHaveLength(20);
    expect(calls[0][1]).toEqual(Array.from({length:20},(_,i)=>String(980+i)));
  });

  test('visible and explicit touch corrections get priority over background data', async()=>{
    const { r,calls }=setup();
    r.setVisiblePage('climate');
    const props=Object.fromEntries(Array.from({length:80},(_,i)=>['calendar.c'+i+'.txt',String(i)]));
    r.update({...props,'climate.tgt_txt.txt':'21.5','moods.i01.picc':'50'});
    r.forget(['moods.i01.picc']);
    await r.flush();
    expect(calls[0][0].slice(0,2)).toEqual(['moods.i01.picc','climate.tgt_txt.txt']);
    expect(calls.every(([k])=>k.length<=MAX_BATCH)).toBe(true);
  });

  test('one in-flight send; concurrent flushes and updates cannot overwrite the newest state',async()=>{
    const calls:Array<[string[],string[]]>=[];
    const timers:Array<()=>void>=[];
    let release!:()=>void, active=0,peak=0;
    const r=new PanelRenderer(async(k,v)=>{
      active++;peak=Math.max(active,peak);calls.push([k,v]);
      if(calls.length===1)await new Promise<void>(resolve=>{release=resolve});
      active--;
    },fn=>{timers.push(fn)});
    r.update({'home.a.txt':'0'});
    const first=r.flush();
    for(let i=1;i<=200;i++) r.update({'home.a.txt':String(i)});
    expect(r.flush()).toBe(first);
    expect(calls).toHaveLength(1);
    release();await first;await r.flush();
    expect(peak).toBe(1);
    expect(calls).toEqual([[['home.a.txt'],['0']],[['home.a.txt'],['200']]]);
  });

  test('touch invalidation while sending forces resend, even when value stays the same',async()=>{
    const calls:string[][]=[];
    let release!:()=>void;
    const r=new PanelRenderer(async(k)=>{calls.push(k);if(calls.length===1)await new Promise<void>(resolve=>{release=resolve})},()=>{});
    r.update({'moods.i01.picc':'50'});
    const first=r.flush();
    r.forget(['moods.i01.picc']);
    release();await first;await r.flush();
    expect(calls).toEqual([['moods.i01.picc'],['moods.i01.picc']]);
  });

  test('touch correction arriving during a background batch overtakes remaining background work',async()=>{
    const calls:string[][]=[];
    let release!:()=>void;
    const r=new PanelRenderer(async(k)=>{calls.push(k);if(calls.length===1)await new Promise<void>(resolve=>{release=resolve})},()=>{});
    r.update(Object.fromEntries(Array.from({length:85},(_,i)=>['calendar.c'+i+'.txt',String(i)])));
    const first=r.flush();
    r.setVisiblePage('climate');
    r.forget(['climate.tgt_txt.txt']);
    r.update({'climate.tgt_txt.txt':'21.5'});
    release();await first;
    expect(calls[1][0]).toBe('climate.tgt_txt.txt');
    expect(calls.every(k=>k.length<=MAX_BATCH)).toBe(true);
  });

  test('reset during send cannot mark stale transport data as delivered',async()=>{
    const calls:string[][]=[];
    let release!:()=>void;
    const r=new PanelRenderer(async(k)=>{calls.push(k);if(calls.length===1)await new Promise<void>(resolve=>{release=resolve})},()=>{});
    r.update({'home.a.txt':'1'});
    const first=r.flush();r.reset();r.update({'home.a.txt':'2'});
    release();await first;await r.flush();
    expect(calls).toEqual([['home.a.txt'],['home.a.txt']]);
  });
});
