"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const screens=["boot","home","moods","climate","calendar","notification","screensaver","media","timer"];
  const labels=["Opstarten","Startscherm","Sferen","Klimaat","Agenda","Melding","Screensaver","Media","Timer"];
  let page="home",mode="native",loading=true,failed=false,selectedSlot=null,preview={};
  const geometry=()=> $("geometry").contentWindow?.StudioGeometry;
  const runtime=()=> $("runtime").contentWindow?.StudioRuntime;
  const notice=(message,error=false)=>{$("notice").textContent=message;$("notice").classList.toggle("error",error)};
  for(let i=0;i<screens.length;i++) $("screen").add(new Option(labels[i],screens[i]));
  $("screen").value=page;
  function refresh(){
    const g=geometry(), state=g?.status();
    const blocked=loading||!state?.page||state.busy;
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
    if(!clean()){refresh();return;}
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
    beforeExport(){return clean();}
  };
  $("screen").onchange=()=>switchPage($("screen").value);
  $("native").onclick=()=>{if(mode!=="native"&&(failed||clean()))showMode("native")};
  $("artwork").onclick=()=>{if(mode!=="artwork"&&page!=="boot"&&clean())showMode("artwork")};
  $("save-graphics").onclick=async()=>{if(!geometry()?.status().busy)await geometry()?.save();refresh();};
  $("link").onclick=()=>{if(selectedSlot!==null&&runtime()?.selectSlot(selectedSlot))notice("Tegel "+selectedSlot+" geselecteerd bij Homey-koppelingen.");};
  window.addEventListener("beforeunload",e=>{const state=geometry()?.status();if(state?.dirty||runtime()?.hasDraft()){e.preventDefault();e.returnValue="";}});
  showMode("native");
})();
