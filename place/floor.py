import time
import imgui
from .walls import Wall
from .utils import floor_types, draw_eyes, draw_floor_glue, draw_oneway_gate, imgui_glue_editor, glue_string_floor, imgui_oneway_editor, oneway_string_inline, ONEWAY_MARKERS, GLUE_FLOOR, imgui_conveyor_editor, imgui_conveyor_link_widgets, conveyor_string_inline, conveyor_string_floor, draw_conveyor, conveyor_draw_rgb, CONVEYOR_DIRS, imgui_gate_editor, imgui_gate_button_widgets, imgui_gate_box_widgets, gate_string_inline, gate_string_extra, gate_string_all, draw_gate_button, draw_gate_box, gate_button_draw_rgb, gate_box_draw_rgb, default_gate_button, default_gate_box, imgui_portal_editor, imgui_portal_widgets, portal_string_standalone, portal_draw_rgb, portal_is_linked, draw_portal, default_portal
fast_travel_polyline = [
    (0.4, 0.35), (0.5, 0.25), (0.6, 0.35)
]
class Floor:
    id = None

    def __init__(self, x, y, floor_type, extra_data):
        self.x = int(x)
        self.y = int(y)
        self.type = floor_type
        try:
            self.floor_index = floor_types.index(floor_type)
        except ValueError:
            self.floor_index = -1
        self.extra_data = extra_data
        self.parent = None
        self.glue = 0
        self.oneway = ''
        self.conveyor = ''
        self.conveyor_link = None
        self.gate_button = None
        self.gate_box = None
        self.portal = None

    def __repr__(self):
        return f'<Floor of type {self.type} at ({self.x},{self.y}) inside of {self.parent}>'

    def copy(self, level, held=False):
        f = Floor(0, 0, self.type, self.extra_data)
        f.glue = self.glue
        f.oneway = self.oneway
        f.conveyor = self.conveyor
        f.conveyor_link = dict(self.conveyor_link) if self.conveyor_link else None
        f.gate_button = dict(self.gate_button) if self.gate_button else None
        f.gate_box = dict(self.gate_box) if self.gate_box else None
        f.portal = dict(self.portal) if self.portal else None
        return f

    def save(self, level, indent, saved_blocks):
        if self.type in ONEWAY_MARKERS:
            letter = "B" if self.type == "BoxOnly" else "P"
            text = "\n" + "\t"*indent + f"!O {int(self.x)} {int(self.y)} {letter}"
            text += gate_string_all(self, self.x, self.y, indent)
            if self.portal:
                text += portal_string_standalone(self.portal, self.x, self.y, indent)
            text += conveyor_string_floor(self.conveyor, self.conveyor_link, self.x, self.y, indent)
            text += glue_string_floor(self.glue, self.x, self.y, indent)
            return text
        if self.type == "None":
            text = ""
            if self.oneway in ("P", "B"):
                text += "\n" + "\t"*indent + f"!O {int(self.x)} {int(self.y)} {self.oneway}"
            text += gate_string_all(self, self.x, self.y, indent)
            if self.portal:
                text += portal_string_standalone(self.portal, self.x, self.y, indent)
            text += conveyor_string_floor(self.conveyor, self.conveyor_link, self.x, self.y, indent)
            text += glue_string_floor(self.glue, self.x, self.y, indent)
            return text
        line = ["Floor", int(self.x), int(self.y), self.type]
        if self.extra_data and self.extra_data != "":
            line.append(str(self.extra_data).replace(" ","_").replace('\n','\\n'))
        text = "\n" + "\t"*indent + " ".join(str(i) for i in line)
        text += oneway_string_inline(self)
        text += conveyor_string_inline(self)
        text += gate_string_inline(self)
        text += gate_string_extra(self, self.x, self.y, indent)
        if self.portal:
            text += portal_string_standalone(self.portal, self.x, self.y, indent)
        text += glue_string_floor(self.glue, self.x, self.y, indent)
        return text

    def draw(self, draw_list, x, y, width, height, level, depth, flip):
        border = True
        color = imgui.get_color_u32_rgba(1,1,1,.5) if self.parent else 0x7fffffff
        gate = ""
        if self.type == "PlayerOnly": gate = "P"
        elif self.type == "BoxOnly": gate = "B"
        elif self.oneway in ("P", "B"): gate = self.oneway
        if (self.type == "None" and (self.glue or gate or self.conveyor
                or self.gate_button or self.gate_box or self.portal)) \
                or (gate and self.type in ONEWAY_MARKERS):
            border = False

        if self.type == "PlayerButton":
            draw_eyes(draw_list, x + width/10, y + height/10, width * 8/10, height * 8/10, True, color, blink_offset = ((time.time())*-7.12+1))
            other = self.parent.get_child(self.x, self.y) if self.parent else None
            if other and type(other) != Floor and other.player:
                draw_list.add_rect(x, y, x+width, y+height, 0xffffffff, thickness=min(width,height)/20)
        elif self.type == "Button":
            other = self.parent.get_child(self.x, self.y) if self.parent else None
            if other and type(other) != Floor and type(other) != Wall and not other.player:
                draw_list.add_rect(x, y, x+width, y+height, 0xffffffff, thickness=min(width,height)/20)
        elif self.type == "FastTravel":
            border = False
            draw_list.add_polyline([(x + u*width, y + v*height) for u, v in fast_travel_polyline], color, True, thickness=min(width,height)/7)
            draw_list.add_polyline([(x + u*width, y + (1-v)*height) for u, v in fast_travel_polyline], color, True, thickness=min(width,height)/7)
        elif self.type == "Info":
            draw_list.add_rect_filled(x + 0.45*width, y + 0.45*height, x + 0.55*width, y + 0.8*height, color)
            draw_list.add_circle_filled(x + 0.5*width, y + 0.3*height, min(width,height)/15, color)
        elif self.type == "Portal":
            draw_list.add_rect_filled(x + 0.3*width, y + 0.2*height, x + 0.4*width, y + 0.8*height, color)
            draw_list.add_rect_filled(x + 0.3*width, y + 0.8*height, x + 0.7*width, y + 0.7*height, color)
        elif self.type == "PlayerButtont":
            color = 0x7f0000ff
            draw_eyes(draw_list, x + width/10, y + height/10, width * 8/10, height * 8/10, True, color, blink_offset = ((time.time())*-7.12+1))
            other = self.parent.get_child(self.x, self.y) if self.parent else None
            if other and type(other) != Floor and other.player:
                draw_list.add_rect(x, y, x+width, y+height, 0x7f0000ff, thickness=min(width,height)/20)
        elif self.type == "Buttont":
            color = 0x7f0000ff
        if gate:
            draw_oneway_gate(draw_list, x, y, width, height, gate)
        if self.glue:
            draw_floor_glue(draw_list, x, y, width, height)
        if self.conveyor:
            draw_conveyor(draw_list, x, y, width, height, self.conveyor, conveyor_draw_rgb(self))
        if self.gate_button:
            rgb = gate_button_draw_rgb(self)
            if rgb:
                draw_gate_button(draw_list, x, y, width, height, rgb)
        if self.gate_box:
            rgb = gate_box_draw_rgb(self)
            if rgb:
                draw_gate_box(draw_list, x, y, width, height, rgb)
        if self.portal:
            rgb = portal_draw_rgb(self)
            if rgb:
                draw_portal(draw_list, x, y, width, height, rgb,
                            portal_is_linked(self, level), self.portal.get("link", 0))
        if border:
            draw_list.add_rect(x + width/10, y + height/10, x + width*9/10, y + height*9/10, color, thickness=min(width,height)/20)

    def menu(self, level):
        imgui_glue_editor(self)
        if self.type in ONEWAY_MARKERS:
            imgui.text("One-way gate tile (saves !O line)")
        else:
            imgui_oneway_editor(self)
        imgui_conveyor_editor(self)
        imgui_gate_editor(self)
        imgui_portal_editor(self)
        if self.type == "None":
            imgui.text("Empty tile - saves only its !G / !O / !C / !D / !P lines")
        imgui.separator()
        changed, value = imgui.combo("Floor Type",self.floor_index,floor_types)
        if changed:
            self.type = floor_types[value]
            self.floor_index = value
            if self.type in ONEWAY_MARKERS:
                self.oneway = ""
        if self.type == "None" and not self.glue and not self.oneway and not self.conveyor \
                and not self.conveyor_link and not self.gate_button and not self.gate_box and not self.portal:
            self.parent.remove_child(self)
        if self.type == 'Info':
            changed, value = imgui.input_text_multiline("Info Text", self.extra_data or "", 2048)
            if changed:
                self.extra_data = value
        elif self.type == 'Portal':
            if not level.is_hub:
                imgui.push_style_color(imgui.COLOR_TEXT, 1.0, 0.2, 0.2)
                imgui.text('Non-hub levels will not load if they have a Portal floor in them!')
                imgui.pop_style_color(1)
            else:
                changed, value = imgui.input_text("Level Name", str(self.extra_data or ""), 256)
                if changed:
                    self.extra_data = value
    def empty_menu(level, parent, px, py):
        holder = None
        for child in parent.get_children(px, py):
            if type(child) == Floor and child.type == "None":
                holder = child
                break

        def ensure_holder():
            nonlocal holder
            if holder is None:
                holder = Floor(px, py, "None", "")
                parent.place_child(px, py, holder)
            elif holder.parent is None:
                parent.place_child(px, py, holder)
            return holder

        imgui.text("Glue:")
        imgui.same_line()
        imgui.push_id("glueEmpty")
        c, v = imgui.checkbox("Sticky", holder is not None and bool(holder.glue & GLUE_FLOOR))
        if c:
            f = ensure_holder()
            f.glue = (f.glue | GLUE_FLOOR) if v else (f.glue & ~GLUE_FLOOR)
        imgui.pop_id()

        imgui.text("Conveyor:")
        imgui.same_line()
        for i, d in enumerate(CONVEYOR_DIRS):
            if i: imgui.same_line()
            imgui.push_id("cvEmpty" + d)
            c, v = imgui.checkbox(d, holder is not None and holder.conveyor == d)
            if c:
                if v:
                    f = ensure_holder()
                    f.conveyor = d
                elif holder is not None:
                    holder.conveyor = ''
                    holder.conveyor_link = None
            imgui.pop_id()
        if holder is not None and holder.conveyor:
            imgui_conveyor_link_widgets(holder)

        imgui.text("Button Gate:")
        imgui.same_line()
        imgui.push_id("gateEmptyBU")
        if holder is not None and holder.gate_button:
            imgui_gate_button_widgets(holder)
        elif imgui.button("Add"):
            f = ensure_holder()
            f.gate_button = default_gate_button()
        imgui.pop_id()
        imgui.text("Gate Box:")
        imgui.same_line()
        imgui.push_id("gateEmptyBO")
        if holder is not None and holder.gate_box:
            imgui_gate_box_widgets(holder)
        elif imgui.button("Add"):
            f = ensure_holder()
            f.gate_box = default_gate_box()
        imgui.pop_id()

        imgui.text("Portal (!P):")
        imgui.same_line()
        imgui.push_id("portalEmptyP")
        if holder is not None and holder.portal:
            imgui_portal_widgets(holder)
        elif imgui.button("Add"):
            f = ensure_holder()
            f.portal = default_portal()
        imgui.pop_id()

        imgui.separator()
        changed, value = imgui.combo("Floor Type",0,floor_types)
        if changed:
            if floor_types[value] != "None":
                f = Floor(px, py, floor_types[value], "")
                if holder is not None:
                    f.glue = holder.glue
                    f.oneway = holder.oneway
                    f.conveyor = holder.conveyor
                    f.conveyor_link = holder.conveyor_link
                    f.gate_button = holder.gate_button
                    f.gate_box = holder.gate_box
                    f.portal = holder.portal
                    parent.remove_child(holder)
                parent.place_child(px, py, f)
