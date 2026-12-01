"""Build the optional multi-room TFT from a COPY of the designer source.

Original HMI/TFT and the editable workspace are never modified.
Existing climate IDs stay stable; append a local token variable and hotspot.
"""
from __future__ import annotations

import argparse
import copy
import re
import shutil
import tempfile
import tomllib
from pathlib import Path

import tomli_w
from nxwright.source.nx_files import event_blocks
from nxwright.source.page_source import page_nx_path

from server import Designer, ROOT, FIRMWARE, cli, atomic, digest

SEND = [
    "printh 92", 'prints "localevent",0', "printh 00",
    "prints csv.txt,0", "printh 00", "printh FF FF FF",
]


def patch_climate(designer: Designer):
    path = designer.page_path("climate")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    tables = raw["component"]
    by_name = {c["name"]: c for c in tables}
    state = {i["name"]: i["attrs"] for i in designer.state("climate")["items"]}
    for name in ("tgt", "tmin", "tmax", "tstep", "tmp", "csv", "tm_send", "plus", "minus", "room", "room_lbl", "info"):
        if name not in by_name:
            raise ValueError(f"Incompatible climate source: missing {name}")
    if "zz_room" in by_name or "next_room" in by_name:
        raise ValueError("Climate source already contains room extension.")
    if state["csv"].get("txt_maxl", 0) < 34 or state["tmp"].get("txt_maxl", 0) < 9:
        raise ValueError("Climate event buffers are too small.")
    token = copy.deepcopy(by_name["tgt"])
    token["name"] = "zz_room"
    token["val"] = 0
    # Keep all existing component indices; new components are appended only.
    hotspot = copy.deepcopy(by_name["minus"])
    hotspot["name"] = "next_room"
    # Enclose the room card's existing text, including artwork layout changes.
    fields = [state[n] for n in ("room_lbl", "room", "info")]
    left = max(0, min(a["x"] for a in fields)-4)
    top = max(0, min(a["y"] for a in fields)-4)
    right = min(454, max(a["x"]+a["w"] for a in fields)+4)
    bottom = min(320, max(a["y"]+a["h"] for a in fields)+4)
    if right <= left or bottom <= top:
        raise ValueError("Room selector lies outside the visible display.")
    for name in ("plus","minus","go_home"):
        a=state[name]
        if left < a["x"]+a["w"] and right > a["x"] and top < a["y"]+a["h"] and bottom > a["y"]:
            raise ValueError("Room selector overlaps an existing control: "+name)
    hotspot.update(x=left,y=top,w=right-left,h=bottom-top)
    tables.extend([token,hotspot])

    event_path = designer.source / page_nx_path("climate")
    original = event_path.read_text(encoding="utf-8")
    blocks = event_blocks(original, str(event_path))
    replacements = {}

    def code(k):
        if k not in blocks:
            raise ValueError(f"Missing original event: {k}")
        return [s for _,s in blocks[k].code_lines()]

    def guarded(lines, condition):
        return [f"if({condition})", "{", *["  "+line for line in lines], "}"]

    loads = [k for k in blocks if k[0]=="climate" and any(l.strip()=="sendme" for l in code(k))]
    if len(loads)!=1:
        raise ValueError("Cannot identify original climate page load event.")
    k = loads[0]
    lines=code(k)
    if lines[-1].strip()!="sendme":
        raise ValueError("Original climate load event changed.")
    replacements[k] = [*lines[:-1], "zz_room.val=0", "tm_send.en=0",
        'csv.txt="climate,rooms_ready,"', *SEND, lines[-1]]
    for name in ("minus","plus"):
        k=(name,"up")
        lines=code(k)
        if not any("tgt.val" in l for l in lines) or not any("tm_send.en=1" in l.replace(" ","") for l in lines):
            raise ValueError("Original target control changed: "+name)
        replacements[k]=guarded(guarded(lines,"tstep.val>0"),"zz_room.val>0")

    k=("tm_send","timer")
    lines=code(k)
    if not any("climate,target," in l for l in lines):
        raise ValueError("Original target timer changed.")
    submit=[
        "covx zz_room.val,tmp.txt,0,0",
        'csv.txt="climate,target_room,"+tmp.txt',
        'csv.txt+=":"',
        "covx tgt.val,tmp.txt,0,0",
        "csv.txt+=tmp.txt",
        *SEND,
    ]
    replacements[k]=["tm_send.en=0", *guarded(submit,"zz_room.val>0")]
    # Flush a pending debounced adjustment using the OLD room token, then
    # disable the timer before selecting the next room.
    next_lines=[
        "if(zz_room.val>0)", "{",
        *["  "+line for line in guarded(["tm_send.en=0", *submit],"tm_send.en==1")],
        "  covx zz_room.val,tmp.txt,0,0",
        '  csv.txt="climate,room_next,"+tmp.txt',
        "}else", "{", '  csv.txt="climate,rooms_ready,"', "}",
        "tm_send.en=0", "zz_room.val=0", *SEND,
    ]

    def render(k, lines):
        return f"on {k[0]}.{k[1]}:\n" + "\n".join("  "+line for line in lines) + "\n"

    # Preserve all unrelated event text, in original block order.
    result=[]
    for k, block in blocks.items():
        if k in replacements:
            result.append(render(k,replacements[k]))
        else:
            result.append(block.text())
    result.append(render(("next_room","up"),next_lines))
    atomic(path,tomli_w.dumps(raw).encode("utf-8"))
    atomic(event_path,("\n".join(result)+"\n").encode("utf-8"))


def build_rooms(work: Path, output: Path):
    original=Designer(work)
    output=output.resolve()
    # Do not let a caller overwrite the original or editable workspace.
    if output.is_relative_to(original.source) or output.is_relative_to(ROOT/"tft"):
        raise ValueError("Choose a separate output directory.")
    with tempfile.TemporaryDirectory(prefix="nspanel-rooms-") as temp:
        variant=object.__new__(Designer)
        variant.work=Path(temp)
        variant.source=variant.work/"source"
        shutil.copytree(original.source,variant.source)
        from nxwright.testing.preview import Previews
        variant.preview=Previews()
        patch_climate(variant)
        log=cli("check",variant.source)
        hmi=variant.work/"nspanel_rooms.HMI"
        tft=variant.work/"nspanel_rooms.tft"
        log+=cli("build",variant.source,hmi)
        log+=cli("compile",variant.source,tft,"--firmware",FIRMWARE)
        output.mkdir(parents=True,exist_ok=True)
        for file in (hmi,tft):
            atomic(output/file.name,file.read_bytes())
        return {"sha256":digest(tft.read_bytes()),"tft":str(output/tft.name),"log":log}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,default=ROOT/".designer")
    parser.add_argument("--output",type=Path,default=ROOT/".designer"/"rooms-build")
    args=parser.parse_args()
    print(build_rooms(args.work,args.output))
