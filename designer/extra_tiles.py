"""Experimental compiler for additional mood tile components.

Only modifies a disposable source snapshot. It does not expose additional
slots to the Homey runtime or change the installed display.
"""
from __future__ import annotations

import copy
import re
import tomllib

import tomli_w
from nxwright.source.nx_files import event_blocks
from nxwright.source.page_source import page_nx_path

from server import atomic


def append_tiles(designer, tiles):
    """Clone the real native icon/label pair and its event handlers.

    tiles: list of {slot, x, y, w, h}. Geometry is in panel pixels.
    The original eight IDs and all existing event blocks remain unchanged.
    """
    if not isinstance(tiles, list) or not 1 <= len(tiles) <= 8:
        raise ValueError("Choose one to eight additional tiles")
    path = designer.page_path("moods")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    tables = raw["component"]
    by_name = {c["name"]: c for c in tables}
    state = {i["name"]: i["attrs"] for i in designer.state("moods")["items"]}
    event_path = designer.source / page_nx_path("moods")
    original = event_path.read_text(encoding="utf-8")
    blocks = event_blocks(original, str(event_path))
    additions = []
    used = set()
    rectangles = []
    for tile in tiles:
        if not isinstance(tile, dict) or set(tile) != {"slot", "x", "y", "w", "h"} or any(type(v) is not int for v in tile.values()):
            raise ValueError("Invalid tile geometry")
        slot, x, y, w, h = (tile[k] for k in ("slot", "x", "y", "w", "h"))
        if slot not in range(9, 17) or slot in used:
            raise ValueError("Additional slots must be unique and between 9 and 16")
        if min(x, y) < 0 or w < 32 or h < 32 or x+w > 454 or y+h > 320:
            raise ValueError("Tile falls outside usable display area")
        # Use the caller's card rectangle. Split into two disjoint hit regions.
        # Check all original native control geometry; hidden slots may still
        # exist and cannot safely be reused by this experimental compiler.
        for a in [state[n] for n in ("go_home", "title", *[f"{p}{i:02}" for i in range(1,9) for p in ("i","l")]) if n in state] + rectangles:
            if all(k in a for k in ("x","y","w","h")) and x < a["x"]+a["w"] and x+w > a["x"] and y < a["y"]+a["h"] and y+h > a["y"]:
                raise ValueError("Additional tile overlaps an existing control")
        rectangles.append({"x":x,"y":y,"w":w,"h":h})
        used.add(slot)
        names = {p+"01":p+f"{slot:02}" for p in ("i","l")}
        if any(n in by_name for n in names.values()):
            raise ValueError("Additional component already exists")
        for old, new in names.items():
            entry = copy.deepcopy(by_name[old])
            entry.update(name=new, x=x+2, w=w-4, y=y+2 if old.startswith("i") else y+h//2,
                         h=h//2-2 if old.startswith("i") else h-h//2-2, txt="")
            tables.append(entry)
            matched = [(key, block) for key, block in blocks.items() if key[0] == old]
            if not matched:
                raise ValueError("Original tile event missing")
            for key, block in matched:
                lines = []
                for _, line in block.code_lines():
                    for previous, replacement in names.items():
                        line = re.sub(r"\b"+previous+r"\b", replacement, line)
                    # Original events encode the slot as a CSV token.
                    line = re.sub(r'(moods,tile,)1(?=["\s]|$)', lambda m:m.group(1)+str(slot), line)
                    lines.append(line)
                additions.append(f"on {new}.{key[1]}:\n"+"\n".join("  "+line for line in lines)+"\n")
    # Verify a slot-specific event was actually generated before writing.
    for slot in used:
        if not any(f"moods,tile,{slot}" in block for block in additions):
            raise ValueError("Original tile event format is not supported")
    atomic(path, tomli_w.dumps(raw).encode("utf-8"))
    atomic(event_path, (original.rstrip()+"\n\n"+"\n".join(additions)+"\n").encode("utf-8"))
