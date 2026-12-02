"""Build the separate, first native personal-home TFT from the original HMI.

The original page IDs remain stable, but Home, Climate, Moods and Calendar are
turned into the fixed household interface. Moods is the light page and Calendar
is the shutter page. The original source, firmware and recovery TFT stay intact.
"""
from __future__ import annotations

import argparse
import copy
import io
import json
import re
import tempfile
import tomllib
from pathlib import Path

import tomli_w
from PIL import Image, ImageDraw, ImageFont
from nxwright.source.nx_files import event_blocks
from nxwright.source.page_source import page_nx_path

from server import Designer, ROOT, FIRMWARE, cli, atomic, digest
from build_rooms import SEND

DEFAULT = {"bg": "#101722", "tile": "#202c3b", "accent": "#f2b56b", "round": 14}
HIDDEN_TEXT = ("date","wx_icon","wx_temp","wx_hilo","chips","in_lbl","in_cur",
               "in_tgt","nx_lbl","nx1_t","nx1","nx2","tmr")
HIDDEN_TOUCH = ("tmr","nav_timer","nav_cal")
NEW_FIELDS = ("p_target","p_current","p_status","p_nav_climate","p_nav_lights",
              "p_nav_shutters","p_nav_music","zz_pkey","zz_ptmp")
PERSONAL_PAGES = {"climate":"Klimaat","moods":"Verlichting","calendar":"Rolluiken"}


def style_values(raw=None):
    if raw is None:
        return DEFAULT.copy()
    if not isinstance(raw,dict) or raw.get("format") != "nspanel-personal-style-concept" or raw.get("version") != 1:
        raise ValueError("Invalid personal style concept")
    base, pages = raw.get("baseStyle"),raw.get("pageStyle")
    if not isinstance(base,dict) or not isinstance(pages,dict) or not isinstance(pages.get("home",{}),dict):
        raise ValueError("Invalid personal style settings")
    values = {**DEFAULT,**base,**pages.get("home",{})}
    if set(values) != set(DEFAULT):
        raise ValueError("Unknown personal home style field")
    for key in ("bg","tile","accent"):
        if not isinstance(values[key],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",values[key]):
            raise ValueError("Invalid color: "+key)
    if str(values["round"]) not in {str(n) for n in range(23)}:
        raise ValueError("Invalid corner radius")
    values["round"] = int(values["round"])
    return values


def rgb(color):
    return tuple(int(color[i:i+2],16) for i in (1,3,5))


def foreground(color):
    # Choose the higher contrast of black and white using relative luminance.
    linear = [v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in rgb(color)]
    lum = sum(v*w for v,w in zip(linear,(.2126,.7152,.0722)))
    return "#ffffff" if (1.05/(lum+.05)) >= ((lum+.05)/.05) else "#000000"


def rgb565(color):
    r,g,b = rgb(color)
    return ((r>>3)<<11)|((g>>2)<<5)|(b>>3)


def artwork(style, heating=False):
    background = "#f46b19" if heating else style["bg"]
    tile = "#d94f08" if heating else style["tile"]
    accent = "#ffffff" if heating else style["accent"]
    im = Image.new("RGB",(480,320),background)
    d = ImageDraw.Draw(im)
    fg = foreground(background)
    font = lambda size, family="Regular": ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    d.text((14,17),"Woonkamer",font=font(22,"Medium"),fill=fg)
    d.text((227,49),"Gewenst",font=font(15),fill=fg,anchor="mm")
    d.text((227,174),"Gemeten",font=font(13),fill=fg,anchor="mm")
    for x,label,color in ((20,"−",tile),(360,"+",accent)):
        d.rounded_rectangle((x,92,x+70,162),radius=style["round"],fill=color)
        # Draw signs instead of depending on glyph availability.
        ink=foreground(color)
        d.line((x+23,127,x+47,127),fill=ink,width=3)
        if label=="+":
            d.line((x+35,115,x+35,139),fill=ink,width=3)
    labels=("Klimaat","Licht","Rolluiken","Muziek")
    for i,label in enumerate(labels):
        x=14+i*109
        d.rounded_rectangle((x,257,x+101,307),radius=min(style["round"],12),fill=tile)
        d.text((x+50,282),label,font=font(13,"Medium"),fill=foreground(tile),anchor="mm")
    return im


def page_artwork(page,style):
    im=Image.new("RGB",(480,320),style["bg"])
    d=ImageDraw.Draw(im);fg=foreground(style["bg"]);tile=style["tile"]
    font=lambda size,family="Regular":ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    d.text((15,18),PERSONAL_PAGES[page],font=font(22,"Medium"),fill=fg)
    d.line((430,27,439,18,448,27),fill=fg,width=2)
    d.rectangle((433,26,445,38),outline=fg,width=2)
    d.rounded_rectangle((15,64,439,166),radius=style["round"],fill=tile)
    d.rounded_rectangle((15,178,439,230),radius=style["round"],fill=tile)
    labels={"climate":("Volgende","−","+","Aan/uit"),"moods":("Volgende","−","+","Aan/uit"),
            "calendar":("Volgende","Omhoog","Stop","Omlaag")}[page]
    for i,label in enumerate(labels):
        x=15+i*107
        d.rounded_rectangle((x,242,x+101,306),radius=min(style["round"],12),fill=style["accent"] if i==3 else tile)
        d.text((x+50,274),label,font=font(13,"Medium"),fill=foreground(style["accent"] if i==3 else tile),anchor="mm")
    return im


def static_artwork(page,style):
    im=Image.new("RGB",(480,320),"#000000" if page=="screensaver" else style["bg"])
    d=ImageDraw.Draw(im);fg="#ffffff" if page=="screensaver" else foreground(style["bg"])
    font=lambda size,family="Regular":ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    if page=="screensaver":
        d.text((227,122),"10:42",font=font(76,"Light"),fill=fg,anchor="mm")
        d.text((227,194),"Woensdag 2 december",font=font(18),fill="#a7b6c8",anchor="mm")
    else:
        d.text((15,18),"Muziek · Spotify",font=font(22,"Medium"),fill=fg)
        d.rounded_rectangle((20,64,116,160),radius=10,fill="#365565")
        d.text((136,78),"Midnight Drive",font=font(22,"Medium"),fill=fg)
        d.text((136,112),"Voorbeeldartiest",font=font(16),fill="#a7b6c8")
        for x,label in ((130,"‹"),(216,"▶"),(302,"›")):
            d.rounded_rectangle((x,188,x+64,252),radius=style["round"],fill=style["accent"] if label=="▶" else style["tile"])
            d.text((x+32,220),label,font=font(25),fill=foreground(style["accent"] if label=="▶" else style["tile"]),anchor="mm")
        d.text((227,284),"Volume 35%",font=font(14),fill="#a7b6c8",anchor="mm")
    return im


def device_mockup(page,style):
    im=page_artwork(page,style);d=ImageDraw.Draw(im);fg=foreground(style["tile"])
    font=lambda size,family="Regular":ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    samples={
        "climate":("Woonkamer · Radiator","Sonoff TRV woonkamer","20,3° gemeten · 21,0° ingesteld","1/5"),
        "moods":("Woonkamer · Verlichting","Sfeerverlichting","Aan · 65%","1/8"),
        "calendar":("Woonkamer · Rolluik","Woonkamer voor","62% open","1/3"),
    }
    group,name,state,count=samples[page]
    d.text((28,76),group,font=font(14,"Medium"),fill=fg)
    d.text((417,76),count,font=font(14),fill=fg,anchor="ra")
    d.text((28,120),name,font=font(21,"Medium"),fill=fg)
    d.text((28,194),state,font=font(15),fill=fg)
    return im


def home_mockup(style,heating=False):
    im=artwork(style,heating);d=ImageDraw.Draw(im);background="#f46b19" if heating else style["bg"];fg=foreground(background)
    font=lambda size,family="Regular":ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    d.text((227,111),"21,0°",font=font(62,"Light"),fill=fg,anchor="mm")
    d.text((227,195),"20,3°",font=font(28),fill=fg,anchor="mm")
    if heating:d.text((227,233),"Verwarming actief",font=font(14,"Medium"),fill=fg,anchor="mm")
    d.text((421,25),"10:42",font=font(15),fill=fg,anchor="mm")
    return im


def patch_home(designer,style):
    path = designer.page_path("home")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    climate = tomllib.loads(designer.page_path("climate").read_text(encoding="utf-8"))
    home = {c["name"]:c for c in raw["component"]}
    other = {c["name"]:c for c in climate["component"]}
    state = {i["name"]:i["attrs"] for i in designer.state("home")["items"]}
    needed = set(HIDDEN_TEXT+HIDDEN_TOUCH+("time","nav_moods","nav_climate","nav_med","nav_cal","go_climate","go_cal","csv","tm_idle"))
    if not needed <= home.keys() or not {"tgt_txt","tgt","tmp"} <= other.keys() or set(NEW_FIELDS)&home.keys():
        raise ValueError("Incompatible original home page")
    if state["csv"].get("txt_maxl",0) < 32:
        raise ValueError("Home event buffer too small")
    if "picc" not in home["in_cur"] or "font" not in home["date"]:
        raise ValueError("Expected home picture/font attributes missing")
    crop = home["in_cur"]["picc"]
    pco = rgb565(foreground(style["bg"]))
    def field(template,name,rect):
        result=copy.deepcopy(template)
        result.update(name=name,x=rect[0],y=rect[1],w=rect[2],h=rect[3],
                      picc=crop,pco=pco,xcen=1,ycen=1,txt=" ")
        return result
    raw["component"].extend([
        field(other["tgt_txt"],"p_target",(104,65,246,94)),
        field(home["in_cur"],"p_current",(135,184,184,39)),
        field(home["date"],"p_status",(94,225,266,20)),
        {**field(home["date"],"p_nav_climate",(14,257,101,50)),"sta":1,"bco":rgb565(style["tile"]),"pco":rgb565(foreground(style["tile"])),"txt":"Klimaat"},
        {**field(home["date"],"p_nav_lights",(123,257,101,50)),"sta":1,"bco":rgb565(style["tile"]),"pco":rgb565(foreground(style["tile"])),"txt":"Licht"},
        {**field(home["date"],"p_nav_shutters",(232,257,101,50)),"sta":1,"bco":rgb565(style["tile"]),"pco":rgb565(foreground(style["tile"])),"txt":"Rolluiken"},
        {**field(home["date"],"p_nav_music",(341,257,101,50)),"sta":1,"bco":rgb565(style["tile"]),"pco":rgb565(foreground(style["tile"])),"txt":"Muziek"},
        {**copy.deepcopy(other["tgt"]),"name":"zz_pkey","val":0},
        {**copy.deepcopy(other["tmp"]),"name":"zz_ptmp","txt":""},
    ])
    home["time"].update(x=314,y=10,w=126,h=36,font=home["date"]["font"],pco=pco,xcen=2)
    home["go_climate"].update(x=20,y=92,w=71,h=71)
    home["go_cal"].update(x=360,y=92,w=71,h=71)
    ep=designer.source/page_nx_path("home")
    blocks=event_blocks(ep.read_text(encoding="utf-8"),str(ep))
    def code(k):
        if k not in blocks:
            raise ValueError("Missing home event: "+str(k))
        return [s for _,s in blocks[k].code_lines()]
    loads=[k for k in blocks if k[0]=="home" and any(s.strip()=="sendme" for s in code(k))]
    if len(loads)!=1 or code(loads[0])[-1].strip()!="sendme":
        raise ValueError("Original home page load changed")
    ready=['csv.txt="home,personal_ready,"',*SEND]
    k=loads[0]
    changes={k:[*code(k)[:-1],"zz_pkey.val=0",*[f"tsw {n},0" for n in HIDDEN_TOUCH],
                *[f"tsw {n},0" for n in ("nav_moods","nav_climate","nav_med","nav_cal")],
                *[f"vis {n},0" for n in HIDDEN_TEXT],*ready,"sendme"]}
    for name,action in (("go_climate","personal_minus"),("go_cal","personal_plus")):
        k=(name,"up")
        if not any(s.strip().startswith("page ") for s in code(k)):
            raise ValueError("Original home shortcut changed")
        changes[k]=["covx zz_pkey.val,zz_ptmp.txt,0,0",f'csv.txt="home,{action},"+zz_ptmp.txt',*SEND]
    for name,page in (("p_nav_climate","climate"),("p_nav_lights","moods"),("p_nav_shutters","calendar"),("p_nav_music","media")):
        changes[(name,"up")]=["page "+page]
    # The existing minute timer also recovers a handshake missed while offline.
    k=("tm_idle","timer")
    changes[k]=["if(zz_pkey.val==0)","{",*["  "+s for s in ready],"}",*code(k)]
    def render(k,lines):
        return f"on {k[0]}.{k[1]}:\n"+"\n".join("  "+line for line in lines)+"\n"
    atomic(path,tomli_w.dumps(raw).encode("utf-8"))
    events=[render(k,changes[k]) if k in changes else b.text() for k,b in blocks.items()]
    events.extend(render(k,v) for k,v in changes.items() if k not in blocks)
    atomic(ep,("\n".join(events)+"\n").encode("utf-8"))
    native=designer.state("home")
    pictures=native["pictures"]
    if native["items"][0]["attrs"].get("pic") not in (49,pictures[49]):
        raise ValueError("Unexpected home picture ID")
    images={49:artwork(style),56:artwork(style,True)}
    for idx,image in images.items():
        picture=designer.picture_path(pictures[idx])
        with Image.open(picture) as old:
            if old.size!=(480,320) or old.format not in ("PNG","JPEG","BMP"):
                raise ValueError("Unexpected home image resource")
            fmt=old.format
        out=io.BytesIO()
        image.save(out,format=fmt)
        atomic(picture,out.getvalue())
        for old_source in picture.parent.glob(picture.stem+".source.*"):
            old_source.unlink()
    return images[49]



def patch_personal_pages(designer,style):
    """Create fixed climate, light and shutter pages on existing page IDs."""
    home=tomllib.loads(designer.page_path("home").read_text(encoding="utf-8"))
    templates={c["name"]:c for c in home["component"]}
    configs={
        "climate":[("p_next","Volgende","next"),("p_minus","−","minus"),("p_plus","+","plus"),("p_toggle","Aan/uit","toggle")],
        "moods":[("p_next","Volgende","next"),("p_minus","−","minus"),("p_plus","+","plus"),("p_toggle","Aan/uit","toggle")],
        "calendar":[("p_next","Volgende","next"),("p_up","Omhoog","up"),("p_idle","Stop","idle"),("p_down","Omlaag","down")],
    }
    for page,buttons in configs.items():
        path=designer.page_path(page);raw=tomllib.loads(path.read_text(encoding="utf-8"))
        ep=designer.source/page_nx_path(page);blocks=event_blocks(ep.read_text(encoding="utf-8"),str(ep))
        names={c["name"] for c in raw["component"]}
        if "go_home" not in names or (page,"load") not in blocks: raise ValueError("Unexpected "+page+" layout")
        def field(name,x,y,w,h,label,background=style["tile"]):
            c=copy.deepcopy(templates["p_status"])
            c.update(name=name,x=x,y=y,w=w,h=h,txt=label,sta=1,bco=rgb565(background),pco=rgb565(foreground(background)))
            c.pop("picc",None);return c
        raw["component"].extend([
            field("p_group",15,64,330,42," "),field("p_count",350,64,89,42,"0/0"),
            field("p_name",15,108,424,56," "),field("p_state",15,178,424,52," "),
        ])
        for i,(name,label,_) in enumerate(buttons):
            raw["component"].append(field(name,15+i*107,242,101,64,label,style["accent"] if i==3 else style["tile"]))
        if "csv" not in names: raw["component"].append(copy.deepcopy(templates["csv"]))
        for name in ("zz_pkey","zz_ptmp"): raw["component"].append(copy.deepcopy(templates[name]))
        state={i["name"]:i["attrs"] for i in designer.state(page)["items"]}
        hidden=[n for n in names if n not in (page,"csv","go_home") and all(a in state.get(n,{}) for a in ("x","y","w","h"))]
        def code(k): return [s for _,s in blocks[k].code_lines()]
        load=[s for s in code((page,"load")) if s.strip()!="sendme"]
        load+=["zz_pkey.val=0",*[f"vis {n},0" for n in hidden],*[f"tsw {n},0" for n in hidden],
               f'csv.txt="{page},personal_ready,"',*SEND,"sendme"]
        changes={(page,"load"):load}
        for name,_,action in buttons:
            changes[(name,"up")]=["covx zz_pkey.val,zz_ptmp.txt,0,0",f'csv.txt="{page},personal_{action},"+zz_ptmp.txt',*SEND]
        def render(k,lines): return f"on {k[0]}.{k[1]}:\n"+"\n".join("  "+line for line in lines)+"\n"
        events=[render(k,changes[k]) if k in changes else b.text() for k,b in blocks.items()]
        events.extend(render(k,v) for k,v in changes.items() if k not in blocks)
        atomic(path,tomli_w.dumps(raw).encode("utf-8"));atomic(ep,("\n".join(events)+"\n").encode("utf-8"))
        native=designer.state(page);pictures=native["pictures"];page_pic=native["items"][0]["attrs"].get("pic")
        idx=pictures.index(page_pic) if isinstance(page_pic,str) else page_pic
        picture=designer.picture_path(pictures[idx]);image=page_artwork(page,style);out=io.BytesIO()
        with Image.open(picture) as old: fmt=old.format
        image.save(out,format=fmt);atomic(picture,out.getvalue())
        for old_source in picture.parent.glob(picture.stem+".source.*"): old_source.unlink()

def build_personal_home(output,raw_style=None):
    output=Path(output).resolve()
    if output.is_relative_to(ROOT/"tft") or output.is_relative_to(ROOT/"firmware"):
        raise ValueError("Choose a separate output directory")
    style=style_values(raw_style)
    with tempfile.TemporaryDirectory(prefix="nspanel-personal-home-") as tmp:
        d=Designer(Path(tmp)/"work")
        image=patch_home(d,style)
        patch_personal_pages(d,style)
        log=cli("check",d.source)
        hmi,tft=Path(tmp)/"nspanel_personal_home.HMI",Path(tmp)/"nspanel_personal_home.tft"
        log+=cli("build",d.source,hmi)
        log+=cli("compile",d.source,tft,"--firmware",FIRMWARE)
        output.mkdir(parents=True,exist_ok=True)
        for file in (hmi,tft):
            atomic(output/file.name,file.read_bytes())
        out=io.BytesIO()
        image.save(out,format="PNG")
        atomic(output/"home-background.png",out.getvalue())
        previews={"home":home_mockup(style),"home-heating":home_mockup(style,True),
                  "climate":device_mockup("climate",style),"lights":device_mockup("moods",style),
                  "shutters":device_mockup("calendar",style),"music":static_artwork("music",style),
                  "screensaver":static_artwork("screensaver",style)}
        for name,preview in previews.items():
            data=io.BytesIO();preview.save(data,format="PNG");atomic(output/("mockup-"+name+".png"),data.getvalue())
        sha=digest(tft.read_bytes())
        atomic(output/"manifest.json",json.dumps({"variant":"personal-home-v2","sha256":sha,"style":style,
            "hardwareVerified":False},indent=2).encode())
        return {"sha256":sha,"tft":str(output/tft.name),"log":log}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/".designer"/"personal-home-build")
    parser.add_argument("--style",type=Path)
    args=parser.parse_args()
    print(build_personal_home(args.output,json.loads(args.style.read_text(encoding="utf-8")) if args.style else None))
