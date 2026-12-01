export type SendProps = (keys: string[], values: string[]) => Promise<void>;
export type Schedule = (fn: () => void, ms: number) => void;

export const MAX_BATCH = 40;

// Latest desired state, not a queue of intermediate sensor readings.
// One in-flight flush; touch corrections and visible page first.
export class PanelRenderer {
  private readonly desired = new Map<string,string>();
  private readonly sent = new Map<string,string>();
  private readonly urgent = new Set<string>();
  private readonly invalidations = new Map<string,number>();
  private scheduled = false;
  private running: Promise<void>|null = null;
  private epoch = 0;
  private page = '';

  constructor(
    private readonly send: SendProps,
    private readonly schedule: Schedule = (fn, ms) => { setTimeout(fn,ms); },
    private readonly windowMs = 50,
    private readonly onError: (err:unknown)=>void = ()=>{},
  ) {}

  update(props:Record<string,string>):void {
    for (const [k,v] of Object.entries(props)) this.desired.set(k,v);
    this.request();
  }

  setVisiblePage(page:string):void { this.page = page; }

  reset():void {
    this.epoch++;
    this.sent.clear();
    this.invalidations.clear();
    this.urgent.clear();
  }

  // Optional display extensions must not survive a reconnect to a legacy TFT.
  remove(keys:string[]):void {
    this.epoch++;
    for (const k of keys) {
      this.desired.delete(k);
      this.sent.delete(k);
      this.invalidations.delete(k);
      this.urgent.delete(k);
    }
  }

  forget(keys:string[]):void {
    for (const k of keys) {
      this.sent.delete(k);
      this.invalidations.set(k,(this.invalidations.get(k)??0)+1);
      this.urgent.add(k);
    }
  }

  private request():void {
    if (this.scheduled || this.running || !this.dirtyKeys().length) return;
    this.scheduled=true;
    this.schedule(()=>{
      this.scheduled=false;
      this.flush().catch(this.onError);
    },this.windowMs);
  }

  flush():Promise<void> {
    if (this.running) return this.running;
    const run = this.drain();
    this.running=run;
    // Register cleanup before callers await the promise. On failure retain the
    // dirty values for the next update/reconnect, never spin an offline loop.
    run.then(()=>{
      if (this.running===run) this.running=null;
      this.request();
    },()=>{
      if (this.running===run) this.running=null;
    });
    return run;
  }

  private async drain():Promise<void> {
    const epoch=this.epoch;
    // Fixed work budget per flush: sensor bursts cannot extend it indefinitely.
    const budget = Math.ceil(this.dirtyKeys().length / MAX_BATCH) + 1;
    for (let i=0; i<budget && epoch===this.epoch; i++) {
      // Recalculate between batches: a new visible-page or touch correction
      // can overtake background traffic instead of waiting for the whole flush.
      const keys=this.dirtyKeys().sort((a,b)=>this.priority(b)-this.priority(a));
      const batch=keys.slice(0,MAX_BATCH);
      if (!batch.length) break;
      const values=batch.map(k=>this.desired.get(k)!);
      const revisions=batch.map(k=>this.invalidations.get(k)??0);
      await this.send(batch,values);
      if (epoch!==this.epoch) return;
      batch.forEach((k,i)=>{
        if ((this.invalidations.get(k)??0)!==revisions[i]) return;
        this.sent.set(k,values[i]);
        this.urgent.delete(k);
        this.invalidations.delete(k);
      });
    }
  }

  private priority(key:string):number {
    return (this.urgent.has(key)?2:0)+(this.page&&key.startsWith(this.page+'.')?1:0);
  }

  private dirtyKeys():string[] {
    return [...this.desired].filter(([k,v])=>this.sent.get(k)!==v).map(([k])=>k);
  }
}
