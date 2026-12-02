"""Browser integration for the local designer and actual Homey settings UI.
No Homey account, credentials, device or hardware is required.
"""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
origin = "https://bindings.test"
catalog_devices = {
    "panel": {"id":"panel","name":"Test NSPanel","zoneName":"","driverId":"nspanel","capabilities":[],"capabilitiesObj":{}},
    "sensor": {"id":"sensor","name":"Adaptive Thermostat","zoneName":"Living","driverId":"virtual-thermostat",
               "capabilities":["measure_temperature","target_temperature"],"capabilitiesObj":{
                   "measure_temperature":{"title":"Temperature","type":"number","units":"°C"},
                   "target_temperature":{"title":"Target","type":"number","units":"°C","setable":True,"min":5,"max":30,"step":0.5}}},
    "bed": {"id":"bed","name":"Sonoff TRV","zoneName":"Bedroom","driverId":"trv","capabilities":["measure_temperature","target_temperature","alarm_heat"],"capabilitiesObj":{"measure_temperature":{"title":"Temperature","type":"number","units":"°C"},"target_temperature":{"title":"Target","type":"number","units":"°C","setable":True,"min":7,"max":25,"step":1},"alarm_heat":{"title":"Heat demand","type":"boolean"}}},
    "lamp": {"id":"lamp","name":"Hue","zoneName":"Kitchen","zoneId":"kitchen","driverId":"light","capabilities":["onoff","dim","mode","pulse"],"capabilitiesObj":{
        "onoff":{"title":"Switch","type":"boolean","units":"","getable":True,"setable":True},"dim":{"title":"Dim","type":"number","units":"","getable":True,"setable":True,"min":0,"max":1,"step":0.05,"uiComponent":"slider"},
        "mode":{"title":"Mode","type":"enum","getable":True,"setable":True,"uiComponent":"picker","values":[{"id":"eco","title":"Eco"},{"id":"comfort","title":"Comfort"}]},
        "pulse":{"title":"Pulse","type":"boolean","getable":False,"setable":True,"uiComponent":"button"}}}
}
config = {"version":1,"home":{"thermostat":{"deviceId":"sensor"},"chips":[None]*7,"values":[None]*4},
          "moods":[None,{"type":"flow","flowId":"f1","advanced":False,"icon":"","label":"Lights"},None,None,None,None,None,None],
          "media":{"players":[]},"calendar":None,"screen":{"screensaverMinutes":0,"screensaverBrightness":10},
          "buttons":{"left":"event","right":"event"}}
stub = f"""
(() => {{
const devices = {json.dumps(catalog_devices)};
let config = {json.dumps(config)};
window.savedConfig = null;
const H = {{ready(){{}},__(key){{return key.split('.').pop()}},api(method,path,body,cb){{
  let result;
  if(path==='/devices') result=devices;
  else if(path==='/icons') result={{}};
  else if(path==='/moods') result=[];
  else if(path==='/flows') result=[{{id:'f1',name:'Lights',advanced:false}}];
  else if(path==='/config/panel') {{
    if(method==='PUT') {{config=body;window.savedConfig=body;}}
    result=config;
  }}
  else return cb(Error('Unexpected path '+path));
  cb(null,JSON.parse(JSON.stringify(result)));
}}}};
window.addEventListener('DOMContentLoaded',()=>onHomeyReady(H));
}})();
"""

def route_asset(route):
    path=urlsplit(route.request.url).path
    if path == "/api/design-bundle":
        # Browser download contract only; real compilation is tested separately.
        assert route.request.method == "POST"
        assert route.request.headers.get("x-designer-token")
        m = route.request.post_data_json["manifest"]
        assert m["version"] == 2 and len(m["climate"]["rooms"]) == 2
        return route.fulfill(status=200, content_type="application/zip", body=b"simulated bundle download")
    if path == "/homey.js":
        return route.fulfill(status=200,content_type="text/javascript",body=stub)
    if path == "/bindings":
        return route.fulfill(status=200,content_type="text/html; charset=utf-8",path=ROOT/"designer/bindings.html")
    if path == "/runtime":
        return route.fulfill(status=200,content_type="text/html; charset=utf-8",path=ROOT/"designer/runtime.html")
    if path == "/design-manifest.js":
        return route.fulfill(status=200,content_type="text/javascript",path=ROOT/"settings/designManifest.js")
    if path == "/studio-theme.css":
        return route.fulfill(status=200,content_type="text/css",path=ROOT/"designer/studio-theme.css")
    if path == "/studio-icons.json":
        return route.fulfill(status=200,content_type="application/json",path=ROOT/"lib/homeyIcons.json")
    if path == "/studio-icons.woff2":
        return route.fulfill(status=200,content_type="font/woff2",path=ROOT/"settings/homey-icons.woff2")
    if path == "/component-library.js":
        return route.fulfill(status=200,content_type="text/javascript",path=ROOT/"settings/componentLibrary.js")
    if path == "/settings/":
        return route.fulfill(status=200,content_type="text/html; charset=utf-8",path=ROOT/"settings/index.html")
    if path.startswith("/settings/"):
        file=ROOT/path.lstrip("/")
        if file.is_file() and file.resolve().is_relative_to(ROOT/"settings"):
            return route.fulfill(status=200,path=file)
    route.abort()

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    context=browser.new_context(viewport={"width":1440,"height":900})
    context.route(origin+"/**",route_asset)
    settings=context.new_page()
    designer=context.new_page()
    errors=[]
    for page in [settings,designer]:
        page.on("pageerror",lambda e: errors.append(str(e)))
    settings.goto(origin+"/settings/")
    settings.locator("#form").wait_for()
    settings.locator('nav button[data-tab=personal]').click()
    settings.locator("#personal-zone").select_option("kitchen")
    settings.get_by_label("Kitchen · Hue",exact=True).check()
    settings.locator("#save").click()
    saved=settings.evaluate("window.savedConfig")
    assert saved["personal"]["lights"]==["lamp"] and saved["personal"]["livingZoneId"]=="kitchen"
    settings.locator('nav button[data-tab=home]').click()
    settings.locator('nav button[data-tab=personal]').click()
    assert settings.get_by_label("Kitchen · Hue",exact=True).is_checked()
    # Keep the existing unsaved-import assertions independent of the preceding save.
    settings.evaluate("window.savedConfig = null")
    settings.locator('nav button[data-tab=moods]').click()
    settings.locator("#export-catalog").click()
    raw=settings.locator("#binding-data").input_value()
    exported=json.loads(raw)
    assert exported["slots"][1]=={"type":"locked","label":"Lights"}
    designer.goto(origin+"/bindings")
    designer.locator("#demo").click()
    assert designer.locator("#export").is_disabled()
    designer.locator("#catalog").fill(raw)
    designer.locator("#load").click()
    assert designer.locator("#tiles button").count()==8
    designer.locator("#tiles button").nth(1).click()
    assert "bestaande Homey-actie" in designer.locator("#props").inner_text()
    designer.locator("#tiles button").first.click()
    designer.locator("#preset").select_option("target")
    designer.locator("#device").select_option("sensor")
    designer.locator("#cap").select_option("target_temperature")
    designer.locator("#label").fill("Doel")
    designer.get_by_role("button",name="Koppeling toepassen").click()
    assert "Doel" in designer.locator("#tiles button").first.inner_text()
    designer.locator("#tiles button").nth(2).click()
    designer.locator("#preset").select_option("dim")
    designer.locator("#device").select_option("lamp")
    designer.locator("#cap").select_option("dim")
    designer.get_by_role("button",name="Koppeling toepassen").click()
    designer.locator("#export").click()
    patch=designer.locator("#output").input_value()
    assert [c["slot"] for c in json.loads(patch)["changes"]]==[1,3]
    settings.locator("#binding-data").fill(patch)
    settings.locator("#import-bindings").click()
    assert settings.locator("#binding-status").inner_text()=="bindingsImported"
    assert settings.evaluate("window.savedConfig") is None
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig !== null")
    saved=settings.evaluate("window.savedConfig")
    assert saved["moods"][0]["capability"]=="target_temperature"
    assert saved["moods"][1]==config["moods"][1]
    assert saved["moods"][2]["scale"]==100
    assert saved["home"]==config["home"]
    # Reapplying a stale patch must not overwrite the current values.
    settings.locator("#import-bindings").click()
    assert "changed since export" in settings.locator("#binding-status").inner_text()
    # New optional manifest, including actual Homey settings import and rollback.
    settings.locator("#design-catalog").click()
    raw_design=settings.locator("#design-data").input_value()
    with settings.expect_download() as downloaded_catalog:
        settings.locator("#design-download-catalog").click()
    assert json.loads(Path(downloaded_catalog.value.path()).read_text(encoding="utf-8")) == json.loads(raw_design)
    designer.goto(origin+"/runtime")
    designer.locator("#demo").click()
    assert designer.locator("#export").is_disabled()
    assert designer.locator("#bundle").is_disabled()
    designer.locator("#catalog").fill(raw_design)
    designer.locator("#load").click()
    designer.locator("#display-device").select_option("sensor")
    designer.locator("#capability").select_option("measure_temperature")
    designer.locator("#label").fill("Woonkamer")
    designer.locator("#action").select_option("none")
    designer.get_by_role("button",name="Tegel opslaan").click()
    assert "21,5°C" in designer.locator("#tiles button").first.inner_text()
    designer.locator("#change-value").click()
    assert "22,0°C" in designer.locator("#tiles button").first.inner_text()
    designer.locator("#tiles button").nth(1).click()
    designer.locator("#display").select_option("value")
    designer.locator("#display-device").select_option("lamp")
    designer.locator("#capability").select_option("onoff")
    designer.locator("#label").fill("Licht")
    designer.locator("#action").select_option("toggle")
    designer.locator("#action-device").select_option("lamp")
    designer.get_by_role("button",name="Tegel opslaan").click()
    designer.locator("#simulate").click()
    assert "Aan" in designer.locator("#tiles button").nth(1).inner_text()
    designer.locator("#tiles button").nth(3).click()
    designer.locator("#display").select_option("label")
    designer.locator("#label").fill("Avond")
    designer.locator("#action").select_option("flow")
    designer.locator("#flow").select_option("0")
    designer.get_by_role("button",name="Tegel opslaan").click()
    designer.locator("#simulate").click()
    assert "Flow Lights gestart" in designer.locator("#simulation").inner_text()
    designer.locator("#export").click()
    manifest=designer.locator("#output").input_value()
    assert [c["slot"] for c in json.loads(manifest)["components"]]==[1,2,4]
    settings.on("dialog",lambda d:d.accept())
    settings.locator("#design-file").set_input_files({"name":"manifest.json","mimeType":"application/json","buffer":manifest.encode()})
    settings.wait_for_function("document.getElementById('design-status').textContent === 'designFileReady'")
    assert settings.evaluate("window.savedConfig.design") is None
    settings.locator("#design-import").click()
    assert settings.locator("#design-status").inner_text()=="designImported"
    assert settings.evaluate("window.savedConfig.design") is None
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design?.components.length === 3")
    assert settings.evaluate("window.savedConfig.moods") == saved["moods"]
    assert settings.locator("#tiles .row").nth(1).locator("select").is_disabled()
    settings.locator("#design-disable").click()
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design === null")
    assert settings.evaluate("window.savedConfig.moods") == saved["moods"]
    # v2 room catalog and simulated independent temperature control.
    settings.locator("#design-catalog").click()
    raw_rooms=settings.locator("#design-data").input_value()
    designer.locator("#catalog").fill(raw_rooms)
    designer.locator("#load").click()
    designer.locator("#add-room").click()
    designer.locator("#room-label").fill("Woonkamer")
    designer.get_by_role("button",name="Ruimte opslaan").click()
    assert "Woonkamer" in designer.locator("#room-preview").inner_text()
    designer.locator("#room-plus").click()
    living_target=designer.locator("#room-target").inner_text()
    designer.locator("#add-room").click()
    designer.locator("#room-label").fill("Slaapkamer")
    designer.locator("#heat-device").select_option("bed")
    designer.locator("#heat-cap").select_option("alarm_heat")
    designer.get_by_role("button",name="Ruimte opslaan").click()
    assert "Geen warmtevraag" in designer.locator("#room-preview").inner_text()
    designer.locator("#room-plus").click()
    bedroom_target=designer.locator("#room-target").inner_text()
    designer.locator("#room-next").click()
    assert designer.locator("#room-target").inner_text()==living_target
    designer.locator("#room-next").click()
    assert designer.locator("#room-target").inner_text()==bedroom_target
    designer.locator("#export").click()
    v2=designer.locator("#output").input_value()
    parsed=json.loads(v2)
    assert parsed["version"]==2
    assert [r["deviceId"] for r in parsed["climate"]["rooms"]]==["sensor","bed"]
    assert parsed["climate"]["rooms"][1]["heatDemand"]=={"deviceId":"bed","capability":"alarm_heat"}
    with designer.expect_download() as downloaded:
        designer.locator("#bundle").click()
    assert downloaded.value.suggested_filename == "nspanel-design.zip"
    assert Path(downloaded.value.path()).read_bytes() == b"simulated bundle download"
    assert settings.evaluate("window.savedConfig.design") is None
    settings.locator("#design-data").fill(v2)
    settings.locator("#design-import").click()
    assert settings.locator("#design-status").inner_text()=="designImported"
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design?.version === 2")
    assert len(settings.evaluate("window.savedConfig.design.climate.rooms"))==2
    settings.locator("#design-disable").click()
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design === null")
    assert settings.evaluate("window.savedConfig.moods")==saved["moods"]
    # V3 uses the same physical tiles and the actual settings import path.
    settings.locator("#design-catalog").click()
    fresh=settings.locator("#design-data").input_value()
    assert "pulse" in next(d for d in json.loads(fresh)["devices"] if d["id"]=="lamp")["capabilities"]
    designer.locator("#catalog").fill(fresh)
    designer.locator("#load").click()
    designer.locator("#display-device").select_option("lamp")
    designer.locator("#capability").select_option("dim")
    designer.locator("#label").fill("Dim 50%")
    designer.locator("#action").select_option("capability")
    designer.locator("#generic-device").select_option("lamp")
    designer.locator("#generic-capability").select_option("dim")
    designer.locator("#generic-number").fill("0.53")
    designer.get_by_role("button",name="Tegel opslaan").click()
    assert "step" in designer.locator("#status").inner_text()
    designer.locator("#generic-number").fill("0.5")
    designer.get_by_role("button",name="Tegel opslaan").click()
    designer.locator("#simulate").click()
    assert "50%" in designer.locator("#tiles button").first.inner_text()
    designer.locator("#tiles button").nth(1).click()
    designer.locator("#display").select_option("label")
    designer.locator("#label").fill("Eco")
    designer.locator("#action").select_option("capability")
    designer.locator("#generic-device").select_option("lamp")
    designer.locator("#generic-capability").select_option("mode")
    designer.locator("#generic-choice").select_option("eco")
    designer.get_by_role("button",name="Tegel opslaan").click()
    designer.locator("#tiles button").nth(2).click()
    designer.locator("#display").select_option("label")
    designer.locator("#label").fill("Pulse")
    designer.locator("#action").select_option("capability")
    designer.locator("#generic-device").select_option("lamp")
    designer.locator("#generic-capability").select_option("pulse")
    designer.get_by_role("button",name="Tegel opslaan").click()
    designer.locator("#simulate").click()
    assert "pulse ingedrukt" in designer.locator("#simulation").inner_text()
    designer.locator("#export").click()
    v3=designer.locator("#output").input_value()
    parsed=json.loads(v3)
    assert parsed["version"]==3
    assert [a["action"]["mode"] for a in parsed["components"]]==["set","set","press"]
    settings.locator("#design-data").fill(v3)
    settings.locator("#design-import").click()
    assert settings.locator("#design-status").inner_text()=="designImported"
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design?.version === 3")
    assert settings.evaluate("window.savedConfig.moods")==saved["moods"]
    # V4 applies only the screen overlay. Homey remains able to edit it and restore base values.
    designer.locator("#screen-mode").select_option("clock")
    designer.locator("#screen-minutes").fill("5")
    designer.locator("#screen-apply").click()
    designer.locator("#export").click()
    v4=designer.locator("#output").input_value()
    assert json.loads(v4)["screen"]=={"screensaverMinutes":5,"screensaverBrightness":10}
    settings.locator("#design-data").fill(v4)
    settings.locator("#design-import").click()
    assert settings.locator("#ss-min").input_value()=="5"
    assert settings.locator("#ss-dim").input_value()=="10"
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design?.version === 4")
    assert settings.evaluate("window.savedConfig.screen")==config["screen"]
    settings.evaluate("document.getElementById('ss-dim').value='0'")
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design?.screen.screensaverBrightness === 0")
    assert settings.evaluate("window.savedConfig.screen")==config["screen"]
    settings.locator("#design-disable").click()
    assert settings.locator("#ss-min").input_value()==str(config["screen"]["screensaverMinutes"])
    settings.locator("#save").click()
    settings.wait_for_function("window.savedConfig.design === null")
    assert settings.evaluate("window.savedConfig.screen")==config["screen"]
    assert not errors,errors
    browser.close()
    print("Homey settings and designer browser exchange passed: real UI, simulated devices, import, explicit save, protected actions and stale patch refusal.")
