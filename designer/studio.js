"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const screens=["boot","home","moods","climate","calendar","notification","screensaver","media","timer"];
  const labels=["Opstarten","Startscherm","Sferen","Klimaat","Agenda","Melding","Screensaver","Media","Timer"];
  let page="home",mode="native",loading=true,failed=false,selectedSlot=null,preview={},switching=false,activeProject="base";
  const token=document.querySelector('meta[name="designer-token"]').content;
  const geometry=()=> $("geometry").contentWindow?.StudioGeometry;
  const runtime=()=> $("runtime").contentWindow?.StudioRuntime;
  const notice=(message,error=false)=>{$("notice").textContent=message;$("notice").classList.toggle("error",error)};
  for(let i=0;i<screens.length;i++) $("screen").add(new Option(labels[i],screens[i]));
  $("screen").value=page;
  function refresh(){
    const g=geometry(), state=g?.status();
    const runtimeBusy=!!runtime()?.isBusy();
    const blocked=switching||runtimeBusy||loading||!state?.page||state.busy;
    $("geometry-box").inert=switching||runtimeBusy;
    $("graphics-status").textContent=state?.dirty?"Grafisch: wijzigingen":state?.page?"Grafisch: opgeslagen":"Grafisch: laden";
    $("open-project").disabled=blocked||$("project-list").value===activeProject;
    $("project-list").disabled=switching;
    $("screen").disabled=blocked;
    $("native").disabled=blocked&&!(failed&&mode==="artwork");
    $("artwork").disabled=blocked||page==="boot";
    $("save-graphics").disabled=blocked||!state?.dirty;
    $("link").disabled=blocked||page!=="moods"||selectedSlot===null||!runtime();
    $("native").classList.toggle("active",mode==="native");
    $("artwork").classList.toggle("active",mode==="artwork");
    $("screen").value=page;
  }
  function showMode(next){
    loading=true;failed=false;selectedSlot=null;mode=next;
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
    if(next==="boot"&&mode==="artwork"){page=next;showMode("native");return;}
    await geometry().load(next);
    if(page!==next)notice("Scherm kon niet worden geladen. Controleer de melding in de grafische editor.",true);
    refresh();
  }
  // Same-origin, narrowly scoped bridge. No external messages or Homey calls.
  window.Studio={
    geometryReady(info){
      page=info.page;loading=false;selectedSlot=info.slot??null;
      geometry()?.preview(preview);
      runtime()?.showPage(page);
      notice("Grafisch ontwerp en Homey-voorbeeldwaarden delen deze werkruimte. Alleen opgeslagen grafische wijzigingen worden geëxporteerd.");
      refresh();
    },
    geometryFailed(message){loading=false;failed=true;notice("Grafische editor kon niet laden: "+message,true);refresh();},
    geometryState(info){
      if(loading)return;
      if(info.page!==page){page=info.page;runtime()?.showPage(page);}
      selectedSlot=info.slot??null;refresh();
    },
    runtimeReady(){runtime()?.showPage(page);refresh();},
    runtimePreview(values){preview=values;geometry()?.preview(preview);},
    beforeExport(){return !switching&&clean();},
    projectSaved(){loadProjects();},
    runtimeState(){refresh();}
  };
  async function loadProjects(){
    try{
      const response=await fetch("/api/projects"),data=await response.json();
      if(!response.ok)throw Error(data.error||"Projecten laden mislukt.");
      activeProject=data.active;
      const list=$("project-list");list.replaceChildren(new Option("Basiswerkruimte","base"));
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
  $("screen").onchange=()=>switchPage($("screen").value);
  $("native").onclick=()=>{if(mode!=="native"&&(failed||clean()))showMode("native")};
  $("artwork").onclick=()=>{if(mode!=="artwork"&&page!=="boot"&&clean())showMode("artwork")};
  $("save-graphics").onclick=async()=>{if(!geometry()?.status().busy)await geometry()?.save();refresh();};
  $("link").onclick=()=>{if(selectedSlot!==null&&runtime()?.selectSlot(selectedSlot))notice("Tegel "+selectedSlot+" geselecteerd bij Homey-koppelingen.");};
  window.addEventListener("beforeunload",e=>{const state=geometry()?.status();if(!switching&&(state?.dirty||runtime()?.hasDraft())){e.preventDefault();e.returnValue="";}});
  showMode("native");loadProjects();
})();
