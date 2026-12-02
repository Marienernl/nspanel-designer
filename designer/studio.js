"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const screens=["boot","home","moods","climate","calendar","notification","screensaver","media","timer"];
  const labels=["Opstartscherm","Startscherm","Sferen","Klimaat","Agenda","Melding","Screensaver","Media","Timer"];
  let page="home",mode="artwork",loading=true,failed=false,selectedSlot=null,preview={},switching=false,activeProject="base",focusPreview=false,workspace="design";
  const token=document.querySelector('meta[name="designer-token"]').content;
  const geometry=()=> $("geometry").contentWindow?.StudioGeometry;
  const runtime=()=> $("runtime").contentWindow?.StudioRuntime;
  const notice=(message,error=false)=>{$("notice").textContent=message;$("notice").classList.toggle("error",error)};
  const paths=["M12 3v9 M7 5a8 8 0 1 0 10 0","M3 11l9-8 9 8 M5 10v10h14V10 M10 20v-6h4v6","M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z","M9 14V5a3 3 0 0 1 6 0v9a5 5 0 1 1-6 0z M12 8v9","M3 6h18v15H3z M7 3v6 M17 3v6 M3 11h18","M5 18h14l-2-3V9a5 5 0 0 0-10 0v6z M10 21h4","M20 15a9 9 0 0 1-11-11 9 9 0 1 0 11 11z","M9 18V5l11-2v13 M9 18a3 2 0 1 1-6 0 3 2 0 0 1 6 0 M20 16a3 2 0 1 1-6 0 3 2 0 0 1 6 0","M9 2h6 M12 6a8 8 0 1 0 0 16 8 8 0 0 0 0-16 M12 10v5l3 2"];
  const pageHelp={boot:"Vast opstartbeeld; alleen bekijken",home:"Vormgeving van het bestaande dashboard",moods:"8 bestaande tegels: vormgeving links, Homey-functie rechts",climate:"Vormgeving en thermostaten per ruimte",calendar:"Vormgeving; bestaande agendafunctie blijft",notification:"Vormgeving; bestaande meldingsfunctie blijft",screensaver:"Vormgeving en schermbeveiliging",media:"Vormgeving; bestaande mediabediening blijft",timer:"Vormgeving; bestaande timerfunctie blijft"};
  const navButtons=new Map();
  for(let i=0;i<screens.length;i++){
    const name=screens[i];$("screen").add(new Option(labels[i],name));
    const b=document.createElement("button"),svg=document.createElementNS("http://www.w3.org/2000/svg","svg"),p=document.createElementNS(svg.namespaceURI,"path");
    svg.setAttribute("viewBox","0 0 24 24");svg.setAttribute("aria-hidden","true");p.setAttribute("d",paths[i]);svg.append(p);
    b.append(svg,document.createTextNode(labels[i]));b.dataset.screen=name;b.onclick=()=>switchPage(name);$("screen-nav").append(b);navButtons.set(name,b);
  }
  $("screen").value=page;
  function refresh(){
    const g=geometry(), state=g?.status();
    const runtimeBusy=!!runtime()?.isBusy();
    const blocked=switching||runtimeBusy||loading||!state?.page||state.busy;
    $("geometry-box").inert=switching||runtimeBusy;
    $("open-setup").disabled=switching||runtimeBusy||loading||!runtime()||!!state?.busy;
    $("open-install").disabled=switching||runtimeBusy||loading||!runtime()||!!state?.busy;
    $("open-design").disabled=runtimeBusy||switching;
    $("open-manage").disabled=runtimeBusy||switching;
    const gs=$("graphics-status"),rs=$("runtime-status"),r=runtime();
    gs.textContent=state?.busy?"Grafisch: bezig":state?.dirty?"Grafisch: wijzigingen":state?.page?"Grafisch: opgeslagen":"Grafisch: laden";
    gs.dataset.state=state?.dirty?"dirty":state?.page&&!state.busy?"saved":"";
    const info=r?.summary();rs.textContent=!info?"Homey: laden":info.busy?"Homey: bezig":info.pending?"Homey: instellingen toepassen":info.demo?"Homey: demo":info.draft&&info.loaded?"Homey: project bewaren":info.loaded?"Homey: catalogus geladen":"Homey: niet gekoppeld";
    rs.dataset.state=info?.pending||info?.draft?"dirty":info?.loaded&&!info.demo?"saved":"";
    const guide=$("save-guide");
    const next=info?.pending?(workspace==="design"?"Pas de gewijzigde instellingen toe in het rechterpaneel.":"Ga naar Ontwerpen en pas de gewijzigde instellingen toe."):state?.dirty?(workspace==="design"?"Klik Ontwerp opslaan om de grafische wijzigingen te bewaren.":"Ga naar Ontwerpen en klik Ontwerp opslaan."):info?.draft&&info.demo?"Laad echte Homey-gegevens via Homey en projecten om je ontwerp te bewaren.":info?.draft&&info.loaded?(workspace==="manage"?"Bewaar een projectkopie of werk het geopende project bij.":"Open Homey en projecten om je projectkopie te bewaren."):"";
    const guideText=next?"Volgende stap: "+next:"";
    if(guide.textContent!==guideText)guide.textContent=guideText;
    guide.hidden=!next||workspace==="install";
    $("geometry-heading").textContent=labels[screens.indexOf(page)];
    $("preview-help").textContent=focusPreview?(page==="boot"?"Vast opstartbeeld · geen voorbeeldwaarden":"Gesimuleerde waarden · geen live bediening"):pageHelp[page];
    $("geometry-mode").textContent=page==="boot"&&mode==="artwork"?"Opstartscherm · alleen bekijken":mode==="native"?"Technische Nextion-editor":"Visueel ontwerpen";
    document.body.classList.toggle("no-context",!["moods","climate","screensaver"].includes(page));
    for(const [name,b] of navButtons){b.disabled=blocked;b.classList.toggle("active",name===page);if(name===page)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");}
    $("focus-preview").disabled=focusPreview?switching:blocked;
    $("focus-preview").setAttribute("aria-pressed",String(focusPreview));
    $("focus-preview").textContent=focusPreview?"Terug naar ontwerpen":"Voorbeeld";
    $("open-project").disabled=focusPreview||blocked||$("project-list").value===activeProject;
    $("project-list").disabled=switching||focusPreview;
    $("screen").disabled=blocked;
    $("native").disabled=focusPreview||(blocked&&!(failed&&mode==="artwork"));
    $("artwork").disabled=focusPreview||blocked;
    $("save-graphics").disabled=focusPreview||blocked||!state?.dirty;
    $("link").disabled=focusPreview||blocked||page!=="moods"||selectedSlot===null||!runtime();
    $("native").setAttribute("aria-pressed",String(mode==="native"));$("artwork").setAttribute("aria-pressed",String(mode==="artwork"));
    $("native").classList.toggle("active",mode==="native");
    $("artwork").classList.toggle("active",mode==="artwork");
    $("screen").value=page;
  }
  function showMode(next){
    loading=true;failed=false;selectedSlot=null;mode=next;$("editor-options").open=false;
    $("geometry").src=(mode==="native"?"/":"/artwork")+"?studio=1&page="+encodeURIComponent(page);
    refresh();
  }
  function clean(){
    const state=geometry()?.status();
    if(loading||!state?.page||state.busy) {notice("Grafische editor is bezig.",true);return false;}
    if(state.dirty){notice("Sla grafische wijzigingen eerst op of maak ze ongedaan.",true);return false;}
    return true;
  }
  async function switchPage(next){
    if(!screens.includes(next)||next===page)return;
    if(!clean()||runtime()?.hasPendingForm()){if(runtime()?.hasPendingForm())notice("Pas de gewijzigde Homey-instellingen eerst toe of verwerp ze.",true);refresh();return;}
    await geometry().load(next);
    if(page!==next)notice("Scherm kon niet worden geladen. Controleer de melding in de grafische editor.",true);
    refresh();
  }
  // Same-origin, narrowly scoped bridge. No external messages or Homey calls.
  window.Studio={
    geometryReady(info){
      page=info.page;loading=false;selectedSlot=info.slot??null;
      geometry()?.preview(preview);geometry()?.setCleanPreview(focusPreview);
      runtime()?.showPage(page);
      notice("Kies een bestaand scherm. Op Sferen koppel je tegels aan Homey. De overige schermen behouden grotendeels hun bestaande functies.");
      refresh();
    },
    geometryFailed(message){loading=false;failed=true;if(mode==="artwork"){notice("Visueel ontwerpen is hier niet beschikbaar. De geavanceerde editor wordt geopend.");showMode("native");return;}notice("Grafische editor kon niet laden: "+message,true);refresh();},
    geometryState(info){
      if(loading)return;
      if(info.page!==page){page=info.page;runtime()?.showPage(page);geometry()?.preview(preview); }
      const previousSlot=selectedSlot;
      if(!info.busy)selectedSlot=info.slot??null;
      if(info.dirty)runtime()?.invalidateInstallPlan();
      if(workspace==="design"&&page==="moods"&&selectedSlot!==null&&selectedSlot!==previousSlot&&!info.busy&&!runtime()?.hasPendingForm()&&!runtime()?.isBusy())runtime()?.selectSlot(selectedSlot);
      refresh();
    },
    runtimeReady(){runtime()?.showPage(page);runtime()?.setWorkspace(workspace);refresh();},
    runtimePreview(values){preview=values;geometry()?.preview(preview);},
    beforeExport(){return !switching&&clean();},
    projectSaved(){loadProjects();},
    activeProjectId:()=>activeProject,
    runtimeState(){refresh();},
    graphicsSaved(){const s=geometry()?.status();return !!s?.page&&!s.dirty&&!s.busy&&!switching&&!loading;},
    showTransfer(){setWorkspace("install",true);},
    setWorkspace(next){setWorkspace(next);}
  };
  async function loadProjects(){
    try{
      const response=await fetch("/api/projects"),data=await response.json();
      if(!response.ok)throw Error(data.error||"Projecten laden mislukt.");
      activeProject=data.active;
      const list=$("project-list");list.replaceChildren(new Option("Standaardontwerp","base"));
      for(const p of data.projects)list.add(new Option(p.name+" · v"+p.manifestVersion,p.id));
      list.value=activeProject;$("active-project").textContent="Actief: "+(list.selectedOptions[0]?.textContent||"project");
      refresh();
    }catch(e){notice(e.message,true)}
  }
  $("project-list").onchange=refresh;
  $("refresh-projects").onclick=loadProjects;
  $("open-project").onclick=async()=>{
    if(!clean()||runtime()?.isBusy())return;
    if(!confirm("Wissel de werkruimte voor deze lokale server? Sluit andere editortabbladen. Laad daarna een nieuwe Homey-catalogus en de opgeslagen projectkoppelingen."))return;
    if(runtime()?.hasDraft()&&!confirm("Niet-bewaarde Homey-koppelingen verwerpen? Bewaar anders eerst een projectkopie."))return;
    switching=true;refresh();$("geometry-box").inert=true;$("runtime-box").inert=true;
    try{
      const response=await fetch("/api/project/open",{method:"POST",headers:{"Content-Type":"application/json","X-Designer-Token":token},body:JSON.stringify({id:$("project-list").value})});
      const result=await response.json();if(!response.ok)throw Error(result.error||"Openen mislukt.");
      location.reload();
    }catch(e){switching=false;$("geometry-box").inert=false;$("runtime-box").inert=false;notice(e.message,true);refresh();}
  };
  function setFocusPreview(next){
    const g=geometry();if(next&&(!g||g.status().busy))return;
    focusPreview=next;document.body.classList.toggle("focus-preview",next);
    g?.setCleanPreview(next);
    notice(next?"Voorbeeldmodus: fictieve waarden; het opstartscherm is een vast beeld. Geen bediening of opslag.":"Terug in de editor. Je ontwerp en selectie zijn behouden.");
    refresh();
  }
  $("focus-preview").onclick=()=>setFocusPreview(!focusPreview);
  function setWorkspace(next,transfer=false){
    if(!["design","manage","install"].includes(next)||switching||(!transfer&&runtime()?.isBusy()))return;
    if(focusPreview)setFocusPreview(false);
    workspace=next;document.body.classList.toggle("manage-view",next==="manage");document.body.classList.toggle("install-view",next==="install");
    for(const [id,value] of [["open-design","design"],["open-manage","manage"],["open-install","install"]]){$(id).classList.toggle("active",next===value);$(id).setAttribute("aria-pressed",String(next===value));}
    $("runtime-heading").textContent=next==="design"?"Instellingen van dit scherm":next==="manage"?"Homey en projecten":"Installatie voorbereiden";
    runtime()?.setWorkspace(next);
    notice(next==="design"?"Kies links een scherm om te ontwerpen.":next==="manage"?"Homey-gegevens en projectkopieën blijven lokaal op deze computer.":"Controleer de actuele Homey-gegevens voordat je installatiebestanden downloadt.");
    refresh();
  }
  $("open-design").onclick=()=>setWorkspace("design");
  $("open-manage").onclick=()=>setWorkspace("manage");
  window.addEventListener("keydown",e=>{if(e.key==="Escape"&&focusPreview)setFocusPreview(false);});
  $("screen").onchange=()=>switchPage($("screen").value);
  $("native").onclick=()=>{if(mode!=="native"&&(failed||clean()))showMode("native")};
  $("artwork").onclick=()=>{if(mode!=="artwork"&&clean())showMode("artwork")};
  $("save-graphics").onclick=async()=>{if(!geometry()?.status().busy)await geometry()?.save();refresh();};
  $("link").onclick=()=>{if(selectedSlot!==null&&runtime()?.selectSlot(selectedSlot))notice("Tegel "+selectedSlot+" geselecteerd bij Homey-koppelingen.");};
  window.addEventListener("beforeunload",e=>{const state=geometry()?.status();if(!switching&&(state?.dirty||runtime()?.hasDraft())){e.preventDefault();e.returnValue="";}});
  showMode("artwork");loadProjects();
})();
