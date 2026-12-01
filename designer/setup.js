"use strict";
(()=>{
 const $=id=>document.getElementById(id),dialog=$("setup-dialog"),runtime=()=>$("runtime").contentWindow?.StudioRuntime;
 const labels=["Computer","Homey","Project","Fysieke tests","Back-up en installatie"];
 const checks={python:"Python 3.11+",nxwright:"Nxwright",pillow:"Pillow",tomli_w:"TOML-editor",playwright:"Playwright",chromium:"Chromium",bun:"Bun",git:"Git",homey_dependencies:"Homey-afhankelijkheden",original_assets:"Originele schermbestanden"};
 let step=0,working=false,checked=false,prerequisites=false;
 const nav=$("setup-steps"),panels=[...dialog.querySelectorAll("[data-setup-step]")];
 const buttons=labels.map((label,i)=>{const b=document.createElement("button");b.type="button";b.textContent=(i+1)+". "+label;b.onclick=()=>show(i);nav.append(b);return b;});
 const all=selector=>[...dialog.querySelectorAll(selector)].every(c=>c.checked);
 function refresh(){
  const s=runtime()?.summary(),real=!!s?.loaded&&!s.demo;
  buttons.forEach((b,i)=>{b.disabled=working;if(i===step)b.setAttribute("aria-current","step");else b.removeAttribute("aria-current");});
  panels.forEach((p,i)=>p.hidden=i!==step);
  $("setup-progress").textContent="Stap "+(step+1)+" van "+labels.length;
  $("setup-back").disabled=working||step===0;
  $("setup-next").disabled=working;
  $("setup-next").textContent=step===labels.length-1?"Sluiten":"Volgende";
  $("setup-close").disabled=working;
  $("setup-recheck").disabled=working;
  $("setup-load").disabled=working||!runtime()||!$("setup-catalog").files.length;
  $("setup-demo").disabled=working||!runtime();
  $("setup-save").disabled=working||!real||!!s?.pending||!!s?.busy;
  const ready=real&&checked&&prerequisites&&all("#setup-baseline input")&&all("#setup-backups input");
  $("setup-install").disabled=working||!ready||!!s?.busy||!!s?.pending;
  $("setup-ready").textContent=ready?"Je hebt de voorbereidingen afgevinkt. Controleer bij de preflight opnieuw de actuele catalogus.":"Laad een echte catalogus, controleer de lokale software en rond de fysieke tests en back-ups af.";
 }
 function show(i){if(working)return;step=Math.max(0,Math.min(labels.length-1,i));refresh();}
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
 $("open-setup").onclick=()=>{
  if(!runtime()||runtime()?.isBusy()||$("geometry").contentWindow?.StudioGeometry?.status().busy)return;
  $("setup-name").value=runtime()?.setupProjectName()||"Mijn dashboard";
  dialog.showModal();refresh();if(!checked)check();
 };
 $("setup-recheck").onclick=check;
 $("setup-close").onclick=()=>{if(!working)dialog.close();};
 dialog.addEventListener("cancel",e=>{if(working)e.preventDefault();});
 $("setup-back").onclick=()=>show(step-1);
 $("setup-next").onclick=()=>{if(step===labels.length-1)dialog.close();else show(step+1);};
 $("setup-catalog").onchange=refresh;
 $("setup-load").onclick=()=>run(async()=>{
  try{
   const file=$("setup-catalog").files[0];if(!file||file.size>8*1024*1024)throw Error("Kies een catalogus van maximaal 8 MB.");
   const raw=JSON.parse(await file.text());
   if(raw.panelId==="demo")throw Error("Gebruik Demo voor een voorbeeldcatalogus.");
   const loaded=runtime()?.loadSetupCatalog(raw);
   $("setup-catalog-state").textContent=loaded?"Catalogus geladen in de Studio. Dit is een offline momentopname.":"Catalogus niet vervangen.";
   if(loaded)$("setup-name").value=runtime().setupProjectName();
  }catch(e){$("setup-catalog-state").textContent=e.message;}
 });
 $("setup-demo").onclick=()=>run(async()=>{
  try{const demo=runtime()?.loadSetupDemo();$("setup-catalog-state").textContent=demo?"Demo geladen. Exporteren en installeren zijn niet mogelijk.":"Demo niet geladen.";}catch(e){$("setup-catalog-state").textContent=e.message;}
 });
 $("setup-save").onclick=()=>run(async()=>{
  const status=$("setup-project-state");status.textContent="Projectkopie maken…";
  try{const result=await runtime()?.saveSetupProject($("setup-name").value);status.textContent=result?"Projectkopie opgeslagen: "+result.name+". Open via de projectkiezer.":"Niet opgeslagen. Controleer de melding in de Studio.";}catch(e){status.textContent=e.message;}
 });
 for(const c of dialog.querySelectorAll("input[type=checkbox]"))c.onchange=refresh;
 $("setup-install").onclick=()=>{
  if($("setup-install").disabled)return;
  if($("geometry").contentWindow?.StudioGeometry?.status().dirty){$("setup-ready").textContent="Sla grafische wijzigingen eerst op in de Studio.";return;}
  dialog.close();
  if(document.body.classList.contains("focus-preview"))$("focus-preview").click();
  runtime()?.focusInstall();
 };
 refresh();
})();
