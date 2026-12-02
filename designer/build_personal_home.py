"""Build the separate, first native personal-home TFT from the original HMI.

Only the home page and its two background resources are changed in a temporary
source tree. No flash, upload or Homey settings change. Existing page and
component IDs remain stable. This variant exposes thermostat, climate and media;
lighting and shutters are intentionally not yet on this native screen.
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
NEW_FIELDS = ("p_target","p_current","p_status","zz_pkey","zz_ptmp")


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


def artwork(style):
    im = Image.new("RGB",(480,320),style["bg"])
    d = ImageDraw.Draw(im)
    fg = foreground(style["bg"])
    font = lambda size, family="Regular": ImageFont.truetype(str(ROOT/"design/fonts"/("Inter-"+family+".ttf")),size)
    d.text((14,17),"Woonkamer",font=font(22,"Medium"),fill=fg)
    d.text((227,60),"Gewenst",font=font(17),fill=fg,anchor="mm")
    d.text((227,180),"Gemeten",font=font(14),fill=fg,anchor="mm")
    for x,label,color in ((20,"−",style["tile"]),(360,"+",style["accent"])):
        d.rounded_rectangle((x,100,x+70,170),radius=style["round"],fill=color)
        # Draw signs instead of depending on glyph availability.
        ink=foreground(color)
        d.line((x+23,135,x+47,135),fill=ink,width=3)
        if label=="+":
            d.line((x+35,123,x+35,147),fill=ink,width=3)
    for x,label in ((14,"Apparaten"),(232,"Muziek")):
        d.rounded_rectangle((x,254,x+208,307),radius=style["round"],fill=style["tile"])
        d.text((x+104,280),label,font=font(18,"Medium"),fill=foreground(style["tile"]),anchor="mm")
    return im


def patch_home(designer,style):
    path = designer.page_path("home")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    climate = tomllib.loads(designer.page_path("climate").read_text(encoding="utf-8"))
    home = {c["name"]:c for c in raw["component"]}
    other = {c["name"]:c for c in climate["component"]}
    state = {i["name"]:i["attrs"] for i in designer.state("home")["items"]}
    needed = set(HIDDEN_TEXT+HIDDEN_TOUCH+("time","nav_climate","nav_med","go_climate","go_cal","csv","tm_idle"))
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
        field(other["tgt_txt"],"p_target",(104,76,246,92)),
        field(home["in_cur"],"p_current",(135,191,184,39)),
        field(home["date"],"p_status",(94,230,266,20)),
        {**copy.deepcopy(other["tgt"]),"name":"zz_pkey","val":0},
        {**copy.deepcopy(other["tmp"]),"name":"zz_ptmp","txt":""},
    ])
    home["time"].update(x=314,y=10,w=126,h=36,font=home["date"]["font"],pco=pco,xcen=2)
    home["go_climate"].update(x=20,y=100,w=71,h=71)
    home["go_cal"].update(x=360,y=100,w=71,h=71)
    home["nav_climate"].update(x=14,y=254,w=209,h=54)
    home["nav_moods"].update(x=14,y=254,w=209,h=54)
    home["nav_med"].update(x=232,y=254,w=209,h=54)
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
    changes={k:[*code(k)[:-1],"zz_pkey.val=0",*[f"tsw {n},0" for n in HIDDEN_TOUCH], "tsw nav_climate,0", "tsw nav_moods,1",
                *[f"vis {n},0" for n in HIDDEN_TEXT],*ready,"sendme"]}
    for name,action in (("go_climate","personal_minus"),("go_cal","personal_plus")):
        k=(name,"up")
        if not any(s.strip().startswith("page ") for s in code(k)):
            raise ValueError("Original home shortcut changed")
        changes[k]=["covx zz_pkey.val,zz_ptmp.txt,0,0",f'csv.txt="home,{action},"+zz_ptmp.txt',*SEND]
    # The existing minute timer also recovers a handshake missed while offline.
    k=("tm_idle","timer")
    changes[k]=["if(zz_pkey.val==0)","{",*["  "+s for s in ready],"}",*code(k)]
    def render(k,lines):
        return f"on {k[0]}.{k[1]}:\n"+"\n".join("  "+line for line in lines)+"\n"
    atomic(path,tomli_w.dumps(raw).encode("utf-8"))
    atomic(ep,("\n".join(render(k,changes[k]) if k in changes else b.text() for k,b in blocks.items())+"\n").encode("utf-8"))
    native=designer.state("home")
    pictures=native["pictures"]
    if native["items"][0]["attrs"].get("pic") not in (49,pictures[49]):
        raise ValueError("Unexpected home picture ID")
    image=artwork(style)
    for idx in (49,56):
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
    return image



def patch_devices(designer,style):
    """Reuse the moods page ID for a native, token-gated device browser."""
    path=designer.page_path("moods")
    raw=tomllib.loads(path.read_text(encoding="utf-8"))
    home=tomllib.loads(designer.page_path("home").read_text(encoding="utf-8"))
    templates={c["name"]:c for c in home["component"]}
    ep=designer.source/page_nx_path("moods")
    blocks=event_blocks(ep.read_text(encoding="utf-8"),str(ep))
    names={c["name"] for c in raw["component"]}
    if "csv" not in names or "go_home" not in names:
        raise ValueError("Unexpected moods page layout")
    def field(name,x,y,w,h,label):
        c=copy.deepcopy(templates["p_status"])
        c.update(name=name,x=x,y=y,w=w,h=h,txt=label,sta=1,bco=rgb565(style["tile"]),pco=rgb565(foreground(style["tile"])))
        c.pop("picc",None)
        return c
    fields=[("p_group",15,12,300,40,"Apparaten"),("p_count",320,12,119,40,"0/0"),
            ("p_name",15,65,424,50," "),("p_state",15,120,424,48," ")]
    buttons=[("p_groupbtn",15,180,136,54,"Categorie","group"),("p_next",159,180,136,54,"Volgende","next"),
             ("p_toggle",303,180,136,54,"Aan/uit","toggle"),("p_minus",15,242,80,54,"-","minus"),
             ("p_plus",101,242,80,54,"+","plus"),("p_up",187,242,80,54,"Omhoog","up"),
             ("p_idle",273,242,80,54,"Stop","idle"),("p_down",359,242,80,54,"Omlaag","down")]
    raw["component"].extend(field(*v) for v in fields)
    raw["component"].extend(field(*v[:6]) for v in buttons)
    for name in ("zz_pkey","zz_ptmp"):
        raw["component"].append(copy.deepcopy(templates[name]))
    def render(k,lines):
        return f"on {k[0]}.{k[1]}:\\n"+"\\n".join("  "+line for line in lines)+"\\n"
    loads=[k for k,b in blocks.items() if k[0]=="moods" and any(s.strip()=="sendme" for _,s in b.code_lines())]
    if len(loads)!=1: raise ValueError("Unexpected moods load event")
    k=loads[0]
    # Keep original components for stable IDs, but hide legacy visual controls.
    state={i["name"]:i["attrs"] for i in designer.state("moods")["items"]}
    hidden=[n for n in names if n not in ("moods","csv","go_home") and all(a in state.get(n,{}) for a in ("x","y","w","h"))]
    load=[s for _,s in blocks[k].code_lines() if s.strip()!="sendme"]
    load+=["zz_pkey.val=0",*[f"vis {n},0" for n in hidden],*[f"tsw {n},0" for n in hidden],
           'csv.txt="moods,personal_ready,"',*SEND,"sendme"]
    events=[render(key,load) if key==k else b.text() for key,b in blocks.items()]
    for name,*_,action in buttons:
        events.append(render((name,"up"),["covx zz_pkey.val,zz_ptmp.txt,0,0",f'csv.txt="moods,personal_{action},"+zz_ptmp.txt',*SEND]))
    atomic(path,tomli_w.dumps(raw).encode("utf-8"))
    atomic(ep,("\\n".join(events)+"\\n").encode("utf-8"))

def build_personal_home(output,raw_style=None):
    output=Path(output).resolve()
    if output.is_relative_to(ROOT/"tft") or output.is_relative_to(ROOT/"firmware"):
        raise ValueError("Choose a separate output directory")
    style=style_values(raw_style)
    with tempfile.TemporaryDirectory(prefix="nspanel-personal-home-") as tmp:
        d=Designer(Path(tmp)/"work")
        image=patch_home(d,style)
        patch_devices(d,style)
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
        sha=digest(tft.read_bytes())
        atomic(output/"manifest.json",json.dumps({"variant":"personal-home-v1","sha256":sha,"style":style,
            "hardwareVerified":False},indent=2).encode())
        return {"sha256":sha,"tft":str(output/tft.name),"log":log}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/".designer"/"personal-home-build")
    parser.add_argument("--style",type=Path)
    args=parser.parse_args()
    print(build_personal_home(args.output,json.loads(args.style.read_text(encoding="utf-8")) if args.style else None))
