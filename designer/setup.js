"use strict";
(()=>{
 const $=id=>document.getElementById(id),dialog=$("setup-dialog"),runtime=()=>$("runtime").contentWindow?.StudioRuntime;
 const labels=["Computer","Homey of demo","Ontwerpen","Fysieke tests","Back-up en installatie"];
 const checks={python:"Python 3.11+",nxwright:"Nxwright",pillow:"Pillow",tomli_w:"TOML-editor",playwright:"Playwright",chromium:"Chromium",bun:"Bun",git:"Git",homey_dependencies:"Homey-afhankelijkheden",original_assets:"Originele schermbestanden"};
 let step=0,working=false,checked=false,prerequisites=false,installFlow=false;
 const nav=$("setup-steps"),panels=[...dialog.querySelectorAll("[data-setup-step]")];
 const buttons=labels.map((label,i)=>{const b=document.createElement("button");b.type="button";b.textContent=(i<3?i+1:i-2)+". "+label;b.onclick=()=>show(i);nav.append(b);return b;});
 const all=selector=>[...dialog.querySelectorAll(selector)].every(c=>c.checked);
 const installReady=()=>{const s=runtime()?.summary();return !!s?.loaded&&!s.demo&&checked&&prerequisites&&all("#setup-baseline input")&&all("#setup-backups input");};
 function refresh(){
  const s=runtime()?.summary();
  buttons.forEach((b,i)=>{b.hidden=installFlow?i<3:i>2;b.disabled=working;if(i===step)b.setAttribute("aria-current","step");else b.removeAttribute("aria-current");});
  panels.forEach((p,i)=>p.hidden=i!==step);
  $("setup-progress").textContent="Stap "+(installFlow?step-2:step+1)+" van "+(installFlow?2:3);
  $("setup-back").disabled=working||step===(installFlow?3:0);
  $("setup-next").disabled=working;
  $("setup-next").textContent=step===(installFlow?4:2)?"Sluiten":"Volgende";
  $("setup-close").disabled=working;
  $("setup-recheck").disabled=working;
  $("setup-manage").disabled=working||!runtime();
  $("setup-demo").disabled=working||!runtime();
  const ready=installReady();
  $("setup-install").disabled=working||!ready||!!s?.busy||!!s?.pending;
  $("setup-ready").textContent=ready?"Je hebt de voorbereidingen afgevinkt. Controleer bij de preflight opnieuw de actuele catalogus.":"Laad een echte catalogus, controleer de lokale software en rond de fysieke tests en back-ups af.";
 }
 function show(i){if(working)return;step=Math.max(installFlow?3:0,Math.min(installFlow?4:2,i));refresh();}
 async function run(task){if(working)return;working=true;refresh();try{await task();}finally{working=false;refresh();}}
 async function check(){await run(async()=>{
  checked=false;prerequisites=false;const box=$("setup-checks");box.textContent="Lokale software controleren…";
  try{
   const response=await fetch("/api/setup/check",{cache:"no-store"});
   const data=await response.json();if(!response.ok)throw Error(data.error||"Controle mislukt");
   box.replaceChildren();
   for(const c of data.checks){const row=document.createElement("div");row.className="setup-check";row.dataset.ok=String(c.ok);const title=document.createElement("strong"),detail=document.createElement("span");title.textContent=(c.ok?"✓ ":c.required?"! ":"○ ")+(checks[c.id]||c.id);detail.textContent=c.detail;row.append(title,detail);box.append(row);}
   checked=true;prerequisites=data.studioPrerequisitesPresent===true;
  }catch(e){box.textContent=e.message;}
 });}
 function open(flow){
  if(!runtime()||runtime()?.isBusy()||$("geometry").contentWindow?.StudioGeometry?.status().busy)return;
  installFlow=flow;step=flow?3:0;$("setup-title").textContent=flow?"Installeren voorbereiden":"Aan de slag";
  dialog.showModal();refresh();if(!checked)check();
 }
 $("open-setup").onclick=()=>open(false);
 $("open-install").onclick=()=>{if($("open-install").dataset.approved==="true"&&installReady())window.Studio?.setWorkspace("install");else open(true);};
 $("setup-recheck").onclick=check;
 $("setup-close").onclick=()=>{if(!working)dialog.close();};
 dialog.addEventListener("cancel",e=>{if(working)e.preventDefault();});
 $("setup-back").onclick=()=>show(step-1);
 $("setup-next").onclick=()=>{if(step===(installFlow?4:2))dialog.close();else show(step+1);};
 $("setup-start").onclick=()=>{dialog.close();$("open-design").click();};
 $("setup-manage").onclick=()=>{dialog.close();$("open-manage").click();};
 $("setup-demo").onclick=()=>run(async()=>{
  try{const demo=runtime()?.loadSetupDemo();$("setup-catalog-state").textContent=demo?"Demo geladen. Exporteren en installeren zijn niet mogelijk.":"Demo niet geladen.";}catch(e){$("setup-catalog-state").textContent=e.message;}
 });
 for(const c of dialog.querySelectorAll("input[type=checkbox]"))c.onchange=refresh;
 $("setup-install").onclick=()=>{
  if($("setup-install").disabled)return;
  if($("geometry").contentWindow?.StudioGeometry?.status().dirty){$("setup-ready").textContent="Sla grafische wijzigingen eerst op in de Studio.";return;}
  dialog.close();
  $("open-install").dataset.approved="true";$("open-install").click();
  runtime()?.focusInstall();
 };
 refresh();
})();
