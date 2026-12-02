"use strict";
(()=>{
 const $=id=>document.getElementById(id),dialog=$("firmware-dialog");
 let report=null,working=false,buildState="idle",pollTimer=null,interruptedUpload=false;
 const token=document.querySelector('meta[name="designer-token"]').content;
 const runtime=()=>$("runtime").contentWindow?.StudioRuntime;
 const target=()=>$("firmware-route").value==="new"?$("firmware-port").value:$("firmware-ip").value.trim();
 const checks=()=>Object.fromEntries([...document.querySelectorAll("[data-fw-check]")].map(e=>[e.dataset.fwCheck,e.checked]));
 const locked=()=>["installing","verify_firmware","recovery_required","interrupted"].includes(buildState);
 function render(){
  const serial=$("firmware-route").value==="new";
  $("firmware-serial").hidden=!serial;$("firmware-ota").hidden=serial;$("firmware-ip-field").hidden=serial;
  $("firmware-install").disabled=working||buildState!=="compiled"||!report||!target()||target()!==$("firmware-confirm-target").value.trim()||!Object.values(checks()).every(Boolean);
  $("firmware-install-fields").inert=working||locked();$("firmware-route").disabled=working||locked();$("firmware-port").disabled=working||locked();
  $("firmware-install-verification").hidden=!["verify_firmware","recovery_required"].includes(buildState);
  $("firmware-installed").hidden=buildState!=="verify_firmware";$("firmware-recovered").hidden=!["verify_firmware","recovery_required"].includes(buildState);
  $("firmware-build").disabled=working||buildState==="compiling"||locked()||!report?.esphome||!report?.sourcePresent||!report?.configurationPresent;
  $("firmware-recheck").disabled=working;$("firmware-close").disabled=working||locked();$("firmware-homey").disabled=working||locked();
  const next=$("firmware-next");
  if(!report){next.textContent="Controleer eerst de software op deze computer.";return;}
  if(!report.esphome||(serial&&!report.serialAvailable)){next.textContent="Installeer ESPHome en pyserial in dezelfde lokale Python-omgeving als Studio. Controleer daarna opnieuw.";return;}
  if(!report.sourcePresent){next.textContent="De oorspronkelijke firmwarebestanden ontbreken. Herstel de bronbestanden.";return;}
  if(serial&&!$("firmware-port").value){next.textContent="Selecteer de juiste USB-adapterpoort nadat het paneel veilig is voorbereid.";return;}
  if(!report.configurationPresent){next.textContent="Maak lokaal een secrets.yaml op basis van het meegeleverde voorbeeld. Bewaar dit bestand privé.";return;}
  next.textContent=serial?"Software en geselecteerde poort zijn aanwezig. Volg de seriële installatiehandleiding; de hardware is nog niet gecontroleerd.":"De firmwarebestanden zijn aanwezig. Controleer bestaande firmware, OTA-wachtwoord en herstelmogelijkheid voordat je de handleiding volgt.";
 }
 async function check(){
  if(working)return;working=true;report=null;render();
  $("firmware-checks").textContent="Lokale software en seriële poorten controleren…";
  $("firmware-port").replaceChildren(new Option("Selecteer een poort",""));
  try{
   const response=await fetch("/api/firmware/check",{method:"POST",headers:{"Content-Type":"application/json","X-Designer-Token":token},body:"{}"});
   const data=await response.json();if(!response.ok)throw Error(data.error||"Controle mislukt");
   report=data;
   const box=$("firmware-checks");box.replaceChildren();
   for(const [ok,label] of [[data.esphomeCommand,"ESPHome-opdracht"],[data.serialAvailable,"Seriële poorten uitleesbaar"],[data.sourcePresent,"Firmwarebron aanwezig"],[data.configurationPresent,"Lokale secrets.yaml aanwezig"]]){
    const row=document.createElement("p");row.textContent=(ok?"✓ ":"○ ")+label;box.append(row);
   }
   for(const p of (data.ports??[]).filter(p=>p.usb))$("firmware-port").add(new Option(p.device+" · "+p.description,p.device));
   if(!data.ports?.length){const row=document.createElement("p");row.textContent="Geen seriële poorten gedetecteerd.";box.append(row);}
  }catch(e){$("firmware-checks").textContent=e.message;}
  finally{working=false;render();}
 }
 async function buildRequest(action,body={}){
  const response=await fetch("/api/firmware/"+action,{method:"POST",headers:{"Content-Type":"application/json","X-Designer-Token":token},body:JSON.stringify(body)});
  const data=await response.json();if(!response.ok)throw Error(data.error||"Firmwarebuild mislukt.");return data;
 }
 function showBuild(data){
  buildState=data.state;interruptedUpload=data.interruptedUpload===true;clearTimeout(pollTimer);
  const messages={idle:"Nog geen build gestart.",compiling:"ESPHome compileert de firmware. Er wordt niets geïnstalleerd.",compiled:"Firmware gecompileerd. Nog niet geïnstalleerd.",failed:"Compilatie mislukt. Controleer de lokale ESPHome-configuratie met de handleiding.",source_changed:"Configuratie gewijzigd tijdens of na compilatie. Bouw opnieuw.",interrupted:"Eerdere firmwarebewerking onderbroken. Controleer het proces en volg zo nodig de herstelhandleiding.",installing:"Firmware wordt geïnstalleerd. Laat de verbinding en voeding intact.",verify_firmware:"Installatieproces beëindigd. Controleer het echte paneel.",recovery_required:"Installatie mislukt. Volg de herstelhandleiding.",verified:"Fysieke controle door gebruiker bevestigd.",recovered:"Herstel door gebruiker bevestigd. Compileer opnieuw voor een nieuwe installatie."};
  $("firmware-build-state").textContent=messages[buildState]||"Onbekende buildstatus.";
  $("firmware-build-recover").hidden=buildState!=="interrupted";render();
  if(data.active)pollTimer=setTimeout(refreshBuild,2000);
 }
 async function refreshBuild(){try{showBuild(await buildRequest("build/status"));}catch(e){$("firmware-build-state").textContent=e.message;}}
 $("firmware-build").onclick=async()=>{
  if($("firmware-build").disabled||!confirm("Firmware lokaal compileren? De eerste build kan afhankelijkheden downloaden. Er wordt niets geflasht."))return;
  working=true;render();try{showBuild(await buildRequest("build/start"));}catch(e){$("firmware-build-state").textContent=e.message;}finally{working=false;render();}
 };
 $("firmware-install").onclick=async()=>{
  if($("firmware-install").disabled||!confirm("Firmware installeren op "+target()+"? Onderbreek de verbinding niet."))return;
  working=true;render();try{showBuild(await buildRequest("install",{route:$("firmware-route").value,target:target(),confirmTarget:$("firmware-confirm-target").value.trim(),checks:checks()}));}catch(e){$("firmware-build-state").textContent=e.message;await refreshBuild();}finally{working=false;render();}
 };
 async function acknowledge(outcome){if(working||!confirm("Heb je het fysieke paneel en de herstelstatus gecontroleerd?"))return;working=true;render();try{showBuild(await buildRequest("install/acknowledge",{outcome}));}catch(e){$("firmware-build-state").textContent=e.message;}finally{working=false;render();}}
 $("firmware-installed").onclick=()=>acknowledge("checked");$("firmware-recovered").onclick=()=>acknowledge("recovered");
 $("firmware-build-refresh").onclick=refreshBuild;
 $("firmware-build-recover").onclick=async()=>{if(confirm(interruptedUpload?"Is het eerdere ESPHome-proces gestopt en is het paneel veilig hersteld?":"Is het eerdere ESPHome-compileerproces werkelijk gestopt?"))try{showBuild(await buildRequest("build/acknowledge",{confirmed:true,recoveryConfirmed:interruptedUpload}));}catch(e){$("firmware-build-state").textContent=e.message;}};
 $("open-firmware").onclick=()=>{if(runtime()?.isBusy()||$("setup-dialog").open||$("geometry").contentWindow?.StudioGeometry?.status().busy)return;dialog.showModal();check();refreshBuild();};
 $("firmware-close").onclick=()=>{if(!working&&!locked())dialog.close();};
 dialog.addEventListener("cancel",e=>{if(working||locked())e.preventDefault();});
 const resetTarget=()=>{$("firmware-confirm-target").value="";for(const el of document.querySelectorAll("[data-fw-check]"))el.checked=false;render();};
 $("firmware-route").onchange=resetTarget;$("firmware-port").onchange=resetTarget;$("firmware-ip").oninput=resetTarget;$("firmware-confirm-target").oninput=render;for(const e of document.querySelectorAll("[data-fw-check]"))e.onchange=render;$("firmware-recheck").onclick=check;
 $("firmware-homey").onclick=()=>{if(!working&&!locked()){dialog.close();window.Studio?.setWorkspace("manage");}};
})();
