import os
import imgui
from random import random
from pathlib import Path
from state import usefulmod
from place.walls import Wall
from place.utils import * 
from place.palette import Palette
from place.floor import Floor
from place.block import Block
from place.ref import Ref
from state import Design
from usefull.keywords import headers, tags

def _oneway_marker(parent, x, y, letter):
    """Standalone "!O X Y P/B" line: update an existing OneWay marker floor on
    that tile, otherwise annotate a real floor inline, otherwise place a new
    marker floor (a plain Floor object of type BoxOnly / PlayerOnly)."""
    marker_type = "PlayerOnly" if letter == "P" else "BoxOnly"
    for child in parent.get_children(x, y):
        if type(child) == Floor and child.type in ONEWAY_MARKERS:
            if child.type != marker_type:
                print(f"!O {x} {y}: both P and B on one tile - editor keeps {child.type}")
            return
    for child in parent.get_children(x, y):
        if type(child) == Floor:
            if child.oneway in ("", letter):
                child.oneway = letter
                return
            break
    parent.place_child(x, y, Floor(x, y, marker_type, ""))

def _conveyor_tile(parent, x, y, direction, link=None):
    """Standalone "!C X Y TAG" line: a tile carries ONE conveyor direction
    plus its OPTIONAL button link (re-applying overwrites both - same
    last-line-wins rule as the game's ConveyorData.ApplyToTile, where a
    plain direction tag clears a previous link). The direction lands on an
    existing conveyor carrier first, then the first real floor (saves
    inline), then any other floor object (OneWay marker / type-None holder),
    else on a fresh invisible holder."""
    carrier = None
    real = None
    other = None
    for child in parent.get_children(x, y):
        if type(child) != Floor:
            continue
        if child.conveyor:
            carrier = child
            break
        if child.type not in ONEWAY_MARKERS and child.type != "None":
            if real is None:
                real = child
        elif other is None:
            other = child
    target = carrier or real or other
    if target is None:
        target = Floor(x, y, "None", "")
        parent.place_child(x, y, target)
    if target.conveyor and target.conveyor != direction:
        print(f"!C {x} {y}: {target.conveyor} replaced with {direction} (one direction per tile)")
    target.conveyor = direction
    target.conveyor_link = link

def _gate_tile(parent, x, y, kind, spec):
    """Standalone "!D X Y BU/BO ..." line: a tile carries at most ONE button
    AND ONE gate box (same rule as the game's GateData dictionaries). The
    spec lands on an existing same-kind carrier first, then the first real
    floor (saves inline), then any other floor object (OneWay marker /
    type-None holder), else on a fresh invisible holder. The latest line of
    a kind replaces the earlier one. A 'C' id stays a LIVE link to the
    adjacent same-kind gate - it is kept as-is in the model and saved back
    as a C line."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    carrier = None
    real = None
    other = None
    for child in parent.get_children(x, y):
        if type(child) != Floor:
            continue
        if getattr(child, attr, None):
            carrier = child
            break
        if child.type not in ONEWAY_MARKERS and child.type != "None":
            if real is None:
                real = child
        elif other is None:
            other = child
    target = carrier or real or other
    if target is None:
        target = Floor(x, y, "None", "")
        parent.place_child(x, y, target)
    if getattr(target, attr, None):
        print(f"!D {x} {y}: {kind} replaced (one {kind} per tile)")
    setattr(target, attr, spec)

def _portal_tile(parent, x, y, spec):
    """Standalone "!P X Y LINK [H S V] [ORDER]" line: ONE portal per tile -
    the latest line wins. The spec lands on an existing portal carrier
    first, then the first real floor (the !P line re-saves right after the
    floor), then any other floor object (OneWay marker / type-None holder),
    else on a fresh invisible holder."""
    carrier = None
    real = None
    other = None
    for child in parent.get_children(x, y):
        if type(child) != Floor:
            continue
        if getattr(child, "portal", None):
            carrier = child
            break
        if child.type not in ONEWAY_MARKERS and child.type != "None":
            if real is None:
                real = child
        elif other is None:
            other = child
    target = carrier or real or other
    if target is None:
        target = Floor(x, y, "None", "")
        parent.place_child(x, y, target)
    if getattr(target, "portal", None):
        print(f"!P {x} {y}: portal replaced (one portal per tile)")
    target.portal = spec

class Level:
    def __init__(self, name, data, level_number = -1, hub_parent = False, difficulty: int = 0, possess_fx = False, credits = '', **level_args):
        self.name = name
        self.is_hub = name == 'hub.txt'
        Design.hub = self.is_hub
        self.hub_parent = hub_parent
        self.level_number = level_number
        self.difficulty = int(difficulty)
        self.possess_fx = possess_fx
        self.blocks = {}
        self.next_free = 0
        self.credits = credits
        self.music = {}
        self.editor_options = {'preopen': True}
        useful_warn = False
        try:
            [metadata, data] = data.split("\n#\n")
        except ValueError:
            raise Exception('Selected file isn\'t a level/Loading Error!')
        metadata = [e.split(" ", 1) for e in metadata.split("\n")]
        self.metadata = {e[0]: e[1] for e in metadata}
        if not "attempt_order" in self.metadata: self.metadata["attempt_order"] = "push,enter,eat,possess"
        read_metadata = self.metadata["attempt_order"].split(",")
        self.metadata["attempt_order"] = [[a,True] for a in read_metadata]
        self.metadata["attempt_order"].extend([[a,False] for a in ['push','enter','eat','possess'] if a not in read_metadata])
        self.metadata["shed"] = "shed" in self.metadata and self.metadata["shed"] == "1"
        self.metadata["inner_push"] = "inner_push" in self.metadata and self.metadata["inner_push"] == "1"
        if not "draw_style" in self.metadata: self.metadata["draw_style"] = "normal"
        self.metadata["custom_level_music"] = -1 if "custom_level_music" not in self.metadata else int(self.metadata["custom_level_music"])
        self.metadata["custom_level_palette"] = -1 if "custom_level_palette" not in self.metadata else int(self.metadata["custom_level_palette"])
        for use_meta in headers:
            if not usefulmod.purge:
                if use_meta in self.metadata:
                    self.metadata[use_meta] = int(self.metadata[use_meta])
                    useful_warn = True
                else:
                    self.metadata[use_meta] = headers[use_meta]["default"]
        data = data.split("\n")
        indent = 0
        last_block = None
        parent = None
        refs = []
        kwargs = {"usefulTags":[],"usefulVal":{}}
        stack = []
        if "area_data" in level_args:
            raw_area_data = level_args["area_data"]
            area_data_lines = raw_area_data.split("\n")
            music={}
            for line in area_data_lines:
                parts = line.split(" ")
                if len(parts) != 2:
                    continue
                area, musicnum = parts
                try:
                    musicnum = int(musicnum)
                except ValueError:
                    continue
                music[area]=musicnum
            kwargs["music"] = music
        
        for line in data:
            trimmed = line.replace("\t","")
            args = trimmed.split(" ")

            last_indent = indent
            indent = len(line) - len(trimmed)
            if indent == last_indent:
                pass
            elif indent == 0:
                parent = None
                stack = []
            elif indent > last_indent:
                if type(last_block) == Block:
                    parent = last_block
                    stack.append(last_block)
                else:
                    raise Exception('Error parsing level: Indent after non-Block')
            elif indent < last_indent:
                for _ in range(last_indent - indent):
                    parent = parent.parent
                    stack.pop()
            if parent == None and indent != 0:
                parent = stack[-1]

            if len(args) > 0 and args[0] == "!G":
                try:
                    x = int(args[1])
                    y = int(args[2])
                    glue_flags = GLUE_FLOOR
                    if parent:
                        applied = False
                        for child in parent.get_children(x, y):
                            if type(child) == Floor:
                                child.glue |= glue_flags
                                applied = True
                        if not applied:
                            holder = Floor(x, y, "None", "")
                            holder.glue = glue_flags
                            parent.place_child(x, y, holder)
                except (ValueError, IndexError):
                    pass
                continue

            if len(args) > 0 and args[0] == "!O":
                try:
                    x = int(args[1])
                    y = int(args[2])
                    letter = parse_oneway_tag("".join(args[3:]))
                    if letter and parent:
                        _oneway_marker(parent, x, y, letter)
                except (ValueError, IndexError):
                    pass
                continue

            if len(args) > 0 and args[0] == "!C":
                try:
                    x = int(args[1])
                    y = int(args[2])
                    payload = args[3] if len(args) > 3 else ""
                    direction = parse_conveyor_tag(payload)
                    if direction and parent:
                        _conveyor_tile(parent, x, y, direction, parse_conveyor_link(payload))
                except (ValueError, IndexError):
                    pass
                continue

            if len(args) > 0 and args[0] == "!D":
                try:
                    x = int(args[1])
                    y = int(args[2])
                    parsed = parse_gate_args(args[3:])
                    if parsed and parent:
                        _gate_tile(parent, x, y, parsed[0], parsed[1])
                except (ValueError, IndexError):
                    pass
                continue

            if len(args) > 0 and args[0] == "!P":
                try:
                    x = int(args[1])
                    y = int(args[2])
                    spec = parse_portal_args(args[3:])
                    if spec and parent:
                        _portal_tile(parent, x, y, spec)
                except (ValueError, IndexError):
                    pass
                continue

            glue_flags = 0
            oneway_letter = ""
            conveyor_letter = ""
            conveyor_link = None
            gate_tags = []
            portal_spec = None
            clean_args = []
            for a in args:
                if a.startswith("!G"):
                    glue_flags |= parse_glue_tag(a)
                elif a.startswith("!O"):
                    oneway_letter = parse_oneway_tag(a) or oneway_letter
                elif a.startswith("!C"):
                    letter = parse_conveyor_tag(a)
                    if letter:
                        conveyor_letter = letter
                        conveyor_link = parse_conveyor_link(a)
                elif a.startswith("!D"):
                    gate = parse_gate_tag(a)
                    if gate:
                        gate_tags.append(gate)
                elif a.startswith("!P"):
                    portal_spec = parse_portal_args(a[2:].replace(",", " ").split()) or portal_spec
                else:
                    clean_args.append(a)
            args = clean_args
            block_type = ""
            if len(args)>0:
                block_type = args.pop(0)
            
            if block_type == "#":
                if len(args)>0:
                    setting = args.pop(0)
                    if setting == "ZyganLazyLoad":
                        self.editor_options['preopen'] = False
            if usefulmod.purge:
                kwargs["purge"] = True
            if block_type == "Block":
                block = Block(self, *args, **kwargs)
                block.glue = glue_flags
                block.oneway = oneway_letter
                kwargs["usefulTags"]=[]
                kwargs["usefulVal"]={}
                block.parent = parent
                if parent:
                    parent.place_child(int(block.x), int(block.y), block)
                last_block = block
                if block.fillwithwalls != 1:
                    if not int(block.id) in self.blocks:
                        self.blocks[int(block.id)] = block
                    else:
                        print("duplicate block with id " + str(block.id))
            elif block_type == "Ref":
                args = [a for a in args if a != ""]
                ref = Ref(self, *args, **kwargs)
                ref.glue = glue_flags
                ref.oneway = oneway_letter
                kwargs["usefulTags"]=[]
                kwargs["usefulVal"]={}
                if not int(ref.infenter):
                    refs.append(ref)
                if parent:
                    parent.place_child(int(ref.x), int(ref.y), ref)
                else: 
                    pass
                last_block = ref
            elif block_type == "Wall":
                if len(args) > 6:
                    wall = Wall(*args[:5],"_".join(args[5:]))
                else:
                    wall = Wall(*args)
                wall.glue = glue_flags
                wall.oneway = oneway_letter
                if parent:
                    parent.place_child(int(wall.x), int(wall.y), wall)
                else:
                    print("Discarding wall at root level")
                last_block = wall
            elif block_type == "Floor":
                floor = Floor(*args[:3], " ".join(args[3:]).replace("_"," ").replace('\\n','\n'))
                floor.glue = glue_flags
                floor.oneway = oneway_letter
                floor.conveyor = conveyor_letter
                floor.conveyor_link = conveyor_link
                for kind, spec in gate_tags:
                    if kind == "BU": floor.gate_button = spec
                    else: floor.gate_box = spec
                if portal_spec:
                    floor.portal = portal_spec
                if parent:
                    parent.place_child(int(floor.x), int(floor.y), floor)
                else:
                    print("Discarding floor at root level")
                last_block = floor
            elif len(block_type) > 0 and block_type[0]=="?":
                useful_warn = True
                if block_type[1:] in tags["base"]:
                    kwargs["usefulTags"].append(block_type[1:])
                elif block_type[1:] in tags["short"]:
                    kwargs["usefulVal"][block_type[1:]] = int(args[0]) if args else 0
                elif block_type[1:] in tags["long"]:
                    kwargs["usefulVal"][block_type[1:]] = " ".join(args)
                else:
                    print("Unkown UM ", block_type[1:])
            else:
                if block_type == "Block":
                    block = Block(self, *args, **kwargs)
                    block.glue = glue_flags
                    block.parent = parent
                    if parent:
                        parent.place_child(int(block.x), int(block.y), block)
                    last_block = block
                    if block.fillwithwalls != 1:
                        if not int(block.id) in self.blocks:
                            self.blocks[int(block.id)] = block
                        else:
                            print("duplicate block with id " + str(block.id))
                elif block_type == "Ref":
                    args = [a for a in args if a != ""]
                    ref = Ref(self, *args, **kwargs)
                    ref.glue = glue_flags
                    if not int(ref.infenter):
                        refs.append(ref)
                    if parent:
                        parent.place_child(int(ref.x), int(ref.y), ref)
                    else: 
                        pass
                    last_block = ref
                elif block_type == "Wall":
                    if len(args) > 6:
                        wall = Wall(*args[:5],"_".join(args[5:]))
                    else:
                        wall = Wall(*args)
                    wall.glue = glue_flags
                    if parent:
                        parent.place_child(int(wall.x), int(wall.y), wall)
                    else:
                        print("Discarding wall at root level")
                    last_block = wall
                elif block_type == "Floor":
                    floor = Floor(*args[:3], " ".join(args[3:]).replace("_"," ").replace('\\n','\n'))
                    floor.glue = glue_flags
                    if parent:
                        parent.place_child(int(floor.x), int(floor.y), floor)
                    else:
                        print("Discarding floor at root level")
                    last_block = floor
                else:
                    pass
                preserved = {}
                if "music" in kwargs: preserved["music"] = kwargs["music"]
                if "purge" in kwargs: preserved["purge"] = kwargs["purge"]
                kwargs = {"usefulTags":[],"usefulVal":{}}
                kwargs.update(preserved)
        for idx, val in self.music.items():
            if idx in self.blocks:
                self.blocks[idx].music = val
        for ref in refs:
            if ref.id in self.blocks:
                self.blocks[ref.id].refs.add(ref)
        if useful_warn and not usefulmod.enabled and not usefulmod.purge:
            usefulmod.warn = True
        usefulmod.purge = False

    def save(self):
        data = "version 4\n"
        if ",".join([a[0] for a in self.metadata["attempt_order"]]) != "push,enter,eat,possess" or not all([a[1] for a in self.metadata["attempt_order"]]):
            data += "attempt_order " + ",".join([a[0] for a in self.metadata["attempt_order"] if a[1]]) + "\n"
        if self.metadata["shed"]:
            data += "shed 1\n"
        if self.metadata["inner_push"]:
            data += "inner_push 1\n"
        if self.metadata["draw_style"] != "normal":
            data += "draw_style " + self.metadata["draw_style"] + "\n"
        if self.metadata["custom_level_music"] != -1:
            data += "custom_level_music " + str(self.metadata["custom_level_music"]) + "\n"
        if self.metadata["custom_level_palette"] != -1:
            data += "custom_level_palette " + str(self.metadata["custom_level_palette"]) + "\n"
        for useful_header in headers:
            if self.metadata[useful_header] != headers[useful_header]["default"]:
                data += useful_header+" "+str(self.metadata[useful_header])+"\n"
        data += "#\n"
        if self.editor_options['preopen'] == False:
            data += "# ZyganLazyLoad\n"
        to_save = list(self.blocks.values())
        saved_blocks = []
        seen = []
        areas = []
        area_ids = []
        if self.is_hub:
            for block in self.blocks.values():
                ref_positions = [(i, c) for i, c in enumerate(block.children) if type(c) == Ref]
                if len(ref_positions) > 1:
                    sorted_refs = sorted([c for _, c in ref_positions], key=lambda c: c.id)
                    for (pos, _), ref in zip(ref_positions, sorted_refs):
                        block.children[pos] = ref
        while len(to_save):
            current = to_save[0]
            seen.append(current)
            while current.parent and not (current.parent in seen):
                current = current.parent
                seen.append(current)
            if self.is_hub:
                if os.path.exists(f'{Path(self.name).stem}.png'):
                    os.remove(f'{Path(self.name).stem}.png')
                for child in current.children:
                    if type(child) == Ref:
                        if child.id not in area_ids:
                            areas.append([child.area_name, child.get_music()])
                            area_ids.append(child.id)
            data += current.save(self, 0, saved_blocks)
            for block in saved_blocks:
                if block in to_save:
                    to_save.remove(block)
        if self.is_hub and areas:
            paired = list(zip(area_ids, areas))
            paired.sort(key=lambda x: x[0])
            areas = [a for _, a in paired]
        return data, self.is_hub, self.hub_parent, self.level_number, areas, self.credits, int(self.possess_fx), self.difficulty

    def edit_menu(self):
        changed, value = imgui.combo("Palette", self.metadata["custom_level_palette"] + 1, [p.name for p in Palette.pals.values()])
        if changed:
            self.metadata["custom_level_palette"] = value - 1
        changed, value = imgui.combo("Music", self.metadata["custom_level_music"] + 1, ["None", "Intro", "Enter", "Empty", "Eat", "Reference", "Center", "Clone", "Transfer", "Open", "Flip", "Cycle", "Swap", "Player", "Possess", "Wall", "Infinite Exit", "Infinite Enter", "Multi Infinite", "Reception", "Appendix", "Pause (buggy)", "Credits"])
        if changed:
            self.metadata["custom_level_music"] = value - 1
        style = 0
        if self.metadata["draw_style"] == "tui": style = 1
        if self.metadata["draw_style"] == "grid": style = 2
        if self.metadata["draw_style"] == "oldstyle": style = 3
        changed, value = imgui.combo("Draw Style", style, ["Normal", "ASCII", "Grid", "Dev Graphics (Gallery)"])
        if changed:
            if value == 0: self.metadata["draw_style"] = "normal"
            if value == 1: self.metadata["draw_style"] = "tui"
            if value == 2: self.metadata["draw_style"] = "grid"
            if value == 3: self.metadata["draw_style"] = "oldstyle"
        imgui.separator()
        changed, value = imgui.checkbox("Extrude / Shed", self.metadata["shed"])
        if changed:
            self.metadata["shed"] = value
        changed, value = imgui.checkbox("Inner Push", self.metadata["inner_push"])
        if changed:
            self.metadata["inner_push"] = value
        if imgui.begin_menu("Priority / Attempt Order"):
            excluded = {}
            order = self.metadata["attempt_order"]
            for i, item in enumerate(order):
                if not item[1]:
                    excluded[i] = item[0]
                    continue
                item = item[0]
                if imgui.arrow_button(item + "-u", imgui.DIRECTION_UP) and i != 0:
                    order[i], order[i-1] = order[i-1], order[i]
                imgui.same_line()
                if imgui.arrow_button(item + "-d", imgui.DIRECTION_DOWN) and i != len(order) - 1:
                    order[i], order[i+1] = order[i+1], order[i]
                imgui.same_line()
                if imgui.checkbox(item,order[i][1])[0]:
                    order[i][1] = False
            if len(excluded) not in [0,4]:
                imgui.separator()
            for i, item in excluded.items():
                if imgui.checkbox(item,order[i][1])[0]:
                    order[i][1] = True
            imgui.end_menu()
        imgui.separator()
        if not self.hub_parent:
            changed, value = imgui.checkbox("Hub Level", self.is_hub)
            if changed:
                self.is_hub = value
        if not self.is_hub:
            changed, value = imgui.checkbox("Has Parent Hub", self.hub_parent)
            if changed:
                self.hub_parent = value
            if self.hub_parent:
                changed, value = imgui.input_int("Level Number", self.level_number)
                if changed:
                    self.level_number = value
                changed, value = imgui.combo("Border", self.difficulty, ['Normal','Hard','Special'])
                if changed:
                    self.difficulty = value
                changed, value = imgui.checkbox("Possess Effect on Start", self.possess_fx)
                if changed:
                    self.possess_fx = value
        else:
            changed, value = imgui.input_text_multiline("Credits", self.credits,100000)
            if changed:
                self.credits = value
