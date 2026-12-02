"use strict";
(()=>{
 const $=id=>document.getElementById(id),dialog=$("firmware-dialog");
 let report=null,working=false,buildState="idle",pollTimer=null;
 const token=document.querySelector('meta[name="designer-token"]').content;
 const runtime=()=>$("runtime").contentWindow?.StudioRuntime;
 function render(){
  const serial=$("firmware-route").value==="new";
  $("firmware-serial").hidden=!serial;$("firmware-ota").hidden=serial;
  $("firmware-build").disabled=working||buildState==="compiling"||buildState==="interrupted"||!report?.esphome||!report?.sourcePresent||!report?.configurationPresent;
  $("firmware-recheck").disabled=working;$("firmware-close").disabled=working;$("firmware-homey").disabled=working;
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
   for(const p of data.ports??[])$("firmware-port").add(new Option(p.device+" · "+p.description,p.device));
   if(!data.ports?.length){const row=document.createElement("p");row.textContent="Geen seriële poorten gedetecteerd.";box.append(row);}
  }catch(e){$("firmware-checks").textContent=e.message;}
  finally{working=false;render();}
 }
 async function buildRequest(action,body={}){
  const response=await fetch("/api/firmware/build/"+action,{method:"POST",headers:{"Content-Type":"application/json","X-Designer-Token":token},body:JSON.stringify(body)});
  const data=await response.json();if(!response.ok)throw Error(data.error||"Firmwarebuild mislukt.");return data;
 }
 function showBuild(data){
  buildState=data.state;clearTimeout(pollTimer);
  const messages={idle:"Nog geen build gestart.",compiling:"ESPHome compileert de firmware. Er wordt niets geïnstalleerd.",compiled:"Firmware gecompileerd. Nog niet geïnstalleerd.",failed:"Compilatie mislukt. Controleer de lokale ESPHome-configuratie met de handleiding.",source_changed:"Configuratie gewijzigd tijdens of na compilatie. Bouw opnieuw.",interrupted:"Eerdere build onderbroken. Controleer eerst of het ESPHome-proces is gestopt."};
  $("firmware-build-state").textContent=messages[buildState]||"Onbekende buildstatus.";
  $("firmware-build-recover").hidden=buildState!=="interrupted";render();
  if(data.active)pollTimer=setTimeout(refreshBuild,2000);
 }
 async function refreshBuild(){try{showBuild(await buildRequest("status"));}catch(e){$("firmware-build-state").textContent=e.message;}}
 $("firmware-build").onclick=async()=>{
  if($("firmware-build").disabled||!confirm("Firmware lokaal compileren? De eerste build kan afhankelijkheden downloaden. Er wordt niets geflasht."))return;
  working=true;render();try{showBuild(await buildRequest("start"));}catch(e){$("firmware-build-state").textContent=e.message;}finally{working=false;render();}
 };
 $("firmware-build-refresh").onclick=refreshBuild;
 $("firmware-build-recover").onclick=async()=>{if(confirm("Heb je gecontroleerd dat het eerdere ESPHome-compileerproces werkelijk gestopt is?"))try{showBuild(await buildRequest("acknowledge",{confirmed:true}));}catch(e){$("firmware-build-state").textContent=e.message;}};
 $("open-firmware").onclick=()=>{if(runtime()?.isBusy()||$("setup-dialog").open||$("geometry").contentWindow?.StudioGeometry?.status().busy)return;dialog.showModal();check();refreshBuild();};
 $("firmware-close").onclick=()=>{if(!working)dialog.close();};
 dialog.addEventListener("cancel",e=>{if(working)e.preventDefault();});
 $("firmware-route").onchange=render;$("firmware-port").onchange=render;$("firmware-recheck").onclick=check;
 $("firmware-homey").onclick=()=>{if(!working){dialog.close();window.Studio?.setWorkspace("manage");}};
})();
