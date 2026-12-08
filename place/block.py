import imgui, colorsys
from place.walls import Wall
from .utils import to_bool, draw_epsilon, draw_shine, draw_eyes, draw_weight, draw_pin, draw_glue_edges, draw_oneway_gate, useful_change, special_effects, inbounds, imgui_label_left, imgui_glue_editor, glue_string_inline, imgui_oneway_editor, oneway_string_inline, gate_copy_lines, gate_root_groups, gate_link_pairs, gate_tile_at, gate_tile_root, gate_box_draw_rgb, gate_button_draw_rgb
from state import Design, UIstate, usefulmod
from .palette import Palette
from .ref import Ref
from .floor import Floor
from random import random
import math
from usefull.keywords import savekeys, umenu
class Block:
    def __init__(self, level, x, y, id, width, height, hue, sat, val, zoomfactor, fillwithwalls, player, possessable, playerorder, fliph, floatinspace, specialeffect, **kwargs):
        self.x = int(x)
        self.y = int(y)
        self.id = int(id)
        self.width = int(width)
        self.height = int(height)
        self.hue = float(hue)
        self.sat = float(sat)
        self.val = float(val)
        self.zoomfactor = float(zoomfactor)
        self.fillwithwalls = to_bool(fillwithwalls)
        self.player = to_bool(player)
        self.possessable = to_bool(possessable)
        self.playerorder = int(playerorder)
        self.fliph = int(fliph)
        self.floatinspace = to_bool(floatinspace)
        self.specialeffect = int(specialeffect)
        self.blinkoffset = random()*26
        self.parent = None
        self.children = []
        self.window_size = 130
        self.exitref = None
        self.refs = set()
        self.level = level
        self.show = False
        self.music = None
        self.glue = 0
        self.oneway = ''
        if "usefulTags" in kwargs: self.usefulTags = kwargs["usefulTags"]
        else: self.usefulTags = []
        if "usefulVal" in kwargs: self.usefulVal = kwargs["usefulVal"]
        else: self.usefulVal = {}
    def get_useful(self):
        return {"usefulTags": self.usefulTags.copy(), "usefulVal": self.usefulVal}
    def __repr__(self):
        return f'<Block of ID {self.id} at ({self.x},{self.y}) inside of {f"<{self.parent.__class__.__name__} of ID {self.parent.id} at ({self.x},{self.y})>" if self.parent is not None else None} with {len(self.children)} children>'
    def get_refs(self):
        for ref in self.refs.copy():
            if ref.parent == None or ref.id != self.id:
                self.refs.remove(ref)
        return self.refs
    def copy(self, level=None, held=False):

        if self.fillwithwalls: return self.full_copy(level)
        if (held or self.parent or (self.exitref and self.exitref.id == self.id and self.exitref.parent is not None)):
            if self.parent and not inbounds(self):
                self.parent.remove_child(self)
                return self
            elif (self.exitref and self.exitref.id == self.id and self.exitref.parent is not None):
                if not inbounds(self.exitref):
                    self.exitref.parent.remove_child(self.exitref)
                    return self
            return self.make_ref(level)
        else:
            return self

    def full_copy(self, level, id=None):
        if self.fillwithwalls or not Design.true_dupe: return Block(level, 0, 0, id if id else self.id, self.width, self.height, self.hue, self.sat, self.val, self.zoomfactor, self.fillwithwalls, self.player, self.possessable, self.playerorder, self.fliph, self.floatinspace, self.specialeffect, **self.get_useful())
        base = Block(level, 0, 0, id if id else self.id, self.width, self.height, self.hue, self.sat, self.val, self.zoomfactor, self.fillwithwalls, self.player, self.possessable, self.playerorder, self.fliph, self.floatinspace, self.specialeffect, **self.get_useful())
        for place in self.children:
            check = type(place)
            if check == Floor or check == Wall:
                base.place_child(place.x, place.y, place.copy(None))
            if check == Block:
                if place.id == -1:
                    base.place_child(place.x, place.y, place.copy(None))
            if check == Ref and place.exitblock == False:
                base.place_child(place.x, place.y, place.copy(level))
        return base

    def make_ref(self, level, new=True, saved=False):
        options = {}
        if saved:
            options["decoy"] = True
        return Ref(level, 0 if new else self.x, 0 if new else self.y, self.id, 0 if new else 1, 0, 0, 0, 0, -1, self.player, self.possessable, self.playerorder, self.fliph, self.floatinspace, self.specialeffect, **options)

    def save(self, level, indent, saved_blocks):
        if self in saved_blocks and not self.fillwithwalls:
            ref = self.make_ref(level, False, True).save(level, indent, saved_blocks)
            self.exitref = None
            return ref
        else:
            saved_blocks.append(self)

        line = ["Block", int(self.x), int(self.y), int(self.id), int(self.width), int(self.height), f"{self.hue:1.3g}", f"{self.sat:1.3g}", f"{self.val:1.3g}", f"{self.zoomfactor:1.3g}", int(self.fillwithwalls), int(self.player), int(self.possessable), int(self.playerorder), int(self.fliph), int(self.floatinspace), int(self.specialeffect)]
        block = "\n" + "\t"*indent + " ".join(str(i) for i in line)
        block += glue_string_inline(self.glue)
        block += oneway_string_inline(self)

        block = savekeys(self, indent) + block

        non_floors = [c for c in self.children if type(c) != Floor]
        floors = [c for c in self.children if type(c) == Floor]
        for child in list(reversed(non_floors)) + floors:
            if 0 <= child.x < self.width and 0 <= child.y < self.height:
                block += child.save(level, indent + 1, saved_blocks)
            else:
                pass
        block += gate_copy_lines(self, indent + 1)
        return block

    def draw_children(self, draw_list, x, y, width, height, level, depth, fliph):
        if self.width > 0 and self.height > 0:
            inner_width = width / self.width
            inner_height = height / self.height
            if min(inner_width,inner_height) < 1 or depth > 10:
                return
            for child in self.children:
                if not inbounds(child):
                    continue
                if fliph:
                    child.draw(draw_list, x + (self.width - 1 - child.x) * inner_width, y + (self.height - 1 - child.y) * inner_height, inner_width, inner_height, level, depth + 1, True)
                else:
                    child.draw(draw_list, x + child.x * inner_width, y + (self.height - 1 - child.y) * inner_height, inner_width, inner_height, level, depth + 1, False)
            self.draw_gate_links(draw_list, x, y, inner_width, inner_height, fliph)

    def draw_gate_links(self, draw_list, x, y, inner_width, inner_height, fliph):
        side = min(inner_width, inner_height)

        def center(tx, ty):
            if fliph:
                tx = self.width - 1 - tx
            return (x + tx * inner_width + inner_width / 2.0,
                    y + (self.height - 1 - ty) * inner_height + inner_height / 2.0)

        for kind in ("BO", "BU"):
            for root, tiles in gate_root_groups(self, kind):
                rgb = gate_box_draw_rgb(root) if kind == "BO" else gate_button_draw_rgb(root)
                if rgb is None:
                    continue
                r, g, b = rgb
                for tile in tiles:
                    if not (0 <= tile.x < self.width and 0 <= tile.y < self.height):
                        continue
                    for nx, ny in ((tile.x + 1, tile.y), (tile.x, tile.y + 1)):
                        neighbor = gate_tile_at(self, nx, ny, kind)
                        if neighbor is None or gate_tile_root(neighbor, kind) is not root:
                            continue
                        ax, ay = center(tile.x, tile.y)
                        bx, by = center(nx, ny)
                        if kind == "BO":
                            if ay == by:
                                draw_list.add_rect_filled(min(ax, bx), ay - inner_height * 0.4,
                                                          max(ax, bx), ay + inner_height * 0.4,
                                                          imgui.get_color_u32_rgba(r, g, b, 0.5))
                            else:
                                draw_list.add_rect_filled(ax - inner_width * 0.4, min(ay, by),
                                                          ax + inner_width * 0.4, max(ay, by),
                                                          imgui.get_color_u32_rgba(r, g, b, 0.5))
                        else:
                            draw_list.add_line(ax, ay, bx, by,
                                               imgui.get_color_u32_rgba(r, g, b, 0.8),
                                               max(side * 0.3, 1.0))

        thickness = max(side / 8.0, 1.0)
        for box_root, box_tiles, btn_root, btn_tiles in gate_link_pairs(self):
            rgb = gate_box_draw_rgb(box_root)
            if rgb is None:
                continue
            box_tiles = [t for t in box_tiles if 0 <= t.x < self.width and 0 <= t.y < self.height]
            btn_tiles = [t for t in btn_tiles if 0 <= t.x < self.width and 0 <= t.y < self.height]
            if not box_tiles or not btn_tiles:
                continue
            r, g, b = rgb
            bx = sum(center(t.x, t.y)[0] for t in box_tiles) / len(box_tiles)
            by = sum(center(t.x, t.y)[1] for t in box_tiles) / len(box_tiles)
            px = sum(center(t.x, t.y)[0] for t in btn_tiles) / len(btn_tiles)
            py = sum(center(t.x, t.y)[1] for t in btn_tiles) / len(btn_tiles)
            draw_list.add_line(bx, by, px, py, imgui.get_color_u32_rgba(r, g, b, 0.3), thickness)

    def draw(self, draw_list, x, y, width, height, level, depth, fliph):

        border_padding = 0

        draw_list.add_rect_filled(x+border_padding/1.5, y+border_padding/1.5, x+width-border_padding/1.25, y+height-border_padding/1.25, self.color(level, 1 if self.fillwithwalls else 0.5))
        if depth >= 0:
            draw_list.add_rect(x+border_padding/2, y+border_padding/2, x+width-border_padding/2, y+height-border_padding/2, 0xff000000, thickness=0)
            self.draw_children(draw_list, x+border_padding, y+border_padding, width-2*border_padding, height-2*border_padding, level, depth, fliph ^ self.fliph)
        else:
            if Design.grid:
                for vert in range(1,self.width):
                    draw_list.add_line(x+vert*width/self.width,y,x+vert*width/self.width,y+height,imgui.get_color_u32_rgba(*Design.gridstyle), Design.gridwidth)
                for horz in range(1,self.height):
                    draw_list.add_line(x,y+horz*height/self.height,x+width,y+horz*height/self.height,imgui.get_color_u32_rgba(*Design.gridstyle), Design.gridwidth)
            self.draw_children(draw_list, x, y, width, height, level, depth, fliph ^ self.fliph)

        if self.exitref and depth > -1:
            if self.exitref.infenter:
                w = width / (self.exitref.infenternum + 1) * 1.3
                h = height / (self.exitref.infenternum + 1)
                h2 = h * 1.3
                for i in range(self.exitref.infenternum + 1):
                    draw_epsilon(draw_list, x + width/2 - w/2, y + (h - h2)/2 + i*h, w, h2)


        if self.fliph and depth >= 0:
            draw_shine(draw_list, x, y, width, height, fliph ^ self.fliph)
        if depth >= 0:
            if self.usefulTags and "WEI" in self.usefulTags:
                draw_weight(draw_list, x, y, width, height)
            if self.usefulTags and "PIN" in self.usefulTags:
                draw_pin(draw_list, x, y, width, height)
        if self.specialeffect in [2,3]:
            draw_shine(draw_list, x, y, width, height, self.specialeffect == 3)
        if self.player:
            draw_eyes(draw_list, x, y, width, height, True, blink_offset = self.blinkoffset, order = self.playerorder)
        elif self.possessable:
            draw_eyes(draw_list, x, y, width, height, False)

        if min(width,height) > 15 and depth > -1:
            draw_list.add_text(x + width/20, y + height/30, 0xffffffff, str(self.id))
        draw_glue_edges(draw_list, x, y, width, height, self.glue)
        if self.oneway:
            draw_oneway_gate(draw_list, x, y, width, height, self.oneway, True)

    def color(self, level, brightness=1):
        color = Palette.pals[level.metadata["custom_level_palette"]].get_color((self.hue, self.sat, self.val))
        r, g, b = colorsys.hsv_to_rgb(color[0], color[1], color[2] * brightness)
        return imgui.get_color_u32_rgba(r, g, b, 1)

    def get_children(self, x, y):
        children = []
        for child in self.children:
            if child.x == x and child.y == y:
                children.append(child)
        return children

    def get_child(self, x, y):
        floor = None
        for child in self.children:
            if child.x == x and child.y == y:
                if type(child) == Floor:
                    floor = child
                else:
                    return child
        return floor

    def remove_child(self, child):
        child.parent = None
        if child in self.children:
            self.children.remove(child)
        return child

    def place_child(self, x, y, child, refcheck=True):
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return
        if type(child) == Floor:
            self.children.append(child)
            child.parent = self
        else:
            self.children.insert(0, child)
            child.parent = self
            if type(child) == Ref and (child.exitblock and not child.infexit and not child.infenter
                and refcheck and child.id in self.level.blocks and not Design.hub):
                self.remove_child(child)
                self.place_child(x, y, self.level.blocks[child.id])
                return
            if type(child) == Block:
                if child.id == self.id:
                    self.remove_child(self)
                    exit_ref = self.make_ref(self.level, False)
                    self.place_child(x, y, exit_ref, False)
                    return
                elif self.parent:
                    turn_ref = False
                    curr = self.parent
                    while curr != None:
                        if curr.id == self.id:
                            turn_ref = True
                            break
                        curr = curr.parent
                    if turn_ref:
                        parent = self.parent
                        parent.remove_child(self)
                        exit_ref = self.make_ref(self.level, False)
                        parent.place_child(exit_ref.x, exit_ref.y, exit_ref, False)
        child.x = x
        child.y = y

    def menu(self, level):
        if self.level.editor_options['preopen'] == False:
            changed, value = imgui.checkbox("Show", to_bool(self.show))
            if changed:
                self.show=value
            imgui.separator()
        if Design.placedebug:
            imgui.bullet_text(str(self))
            imgui.bullet_text("Exit:"+str(self.exitref))
            imgui.bullet_text("Par:"+str(self.parent))
            imgui.bullet_text("Music:"+str(self.music))
        imgui_glue_editor(self)
        imgui_oneway_editor(self)
        imgui.separator()
        imgui.core.push_item_width(90)
        try:
            imgui_label_left(" ID :")
            imgui.core.push_id("block_ID")
            changed, value = imgui.input_int("", self.id, flags=imgui.INPUT_TEXT_ENTER_RETURNS_TRUE)
            imgui.core.pop_id()
            imgui.same_line()
            if changed:
                if not UIstate.focused:
                    UIstate.focused = True
                    delta = math.copysign(1, value - self.id)
                    while value in [block.id for block in level.blocks.values()] :
                        value += delta

                    refs = self.get_refs()
                    level.blocks.pop(self.id, None)
                    self.id = value
                    level.blocks[self.id] = self
                    for ref in refs:
                        ref.id = value
                    UIstate.focused = False
        except:
            pass

        imgui_label_left("Zoom Factor")

        imgui.core.push_id("block_zf")
        imgui.core.push_item_width(55)
        changed, value = imgui.input_float("", self.zoomfactor)
        imgui.core.pop_item_width()
        imgui.core.pop_id()
        if changed:
            self.zoomfactor = value
        imgui_label_left("Width")
        imgui.core.push_id("block_width")
        changed, value = imgui.input_int("", self.width)
        imgui.core.pop_id()
        if changed and value > 0:
            self.width = value
            if imgui.get_io().key_shift:
                self.height = value
        imgui.same_line()
        imgui_label_left("Height")
        imgui.core.push_id("block_height")
        changed, value = imgui.input_int("", self.height)
        imgui.core.pop_id()
        imgui.pop_item_width()
        if changed and value > 0:
            self.height = value
            if imgui.get_io().key_shift:
                self.width = value
        imgui.separator()


        if imgui.begin_menu("Change Block Color"):
            for color in Palette.pals[0].colors:
                h, s, v = Palette.pals[level.metadata["custom_level_palette"]].get_color(color)
                r, g, b = colorsys.hsv_to_rgb(h, s, v)
                if imgui.color_button(str(color), r, g, b, 1, width=20, height=20):
                    self.hue = color[0]
                    self.sat = color[1]
                    self.val = color[2]
                imgui.same_line()
            imgui.new_line()
            imgui.separator()

            r, g, b = colorsys.hsv_to_rgb(self.hue, self.sat, self.val)
            changed, (r, g, b) = imgui.color_edit3("Color", r, g, b, imgui.COLOR_EDIT_HSV | imgui.COLOR_EDIT_FLOAT)
            if changed:
                self.hue, self.sat, self.val = colorsys.rgb_to_hsv(r, g, b)
            imgui.end_menu()
        changed, value = imgui.checkbox("Fill With Walls", to_bool(self.fillwithwalls))
        if changed:
            self.fillwithwalls = int(value)
            if value:
                while len(self.children) != 0:
                    for child in self.children:
                        self.remove_child(child)
        if self.exitref is not None:
            is_unenterable = to_bool(self.exitref.infexit)
            imgui.push_id("block_unenterable")
            changed, value = imgui.checkbox("Unenterable", is_unenterable)
            if changed:
                if value:
                    self.exitref.infexit = 1
                else:
                    self.exitref.infexit = 0
            imgui.pop_id()
            if imgui.is_item_hovered():
                imgui.set_tooltip(
                    "Makes this box unenterable by the player.\n" +
                    "Sets: infinite exit on the exit ref.\n" +
                    "To hide the inf-exit glyph: set Special Effect to 11,\n" +
                    "and add a separate floating-in-space infinite exit ref\n" +
                    "at a different tile position."
                )
        changed, value = imgui.checkbox("Player", to_bool(self.player))
        if changed:
            self.player = int(value)
        if self.player:
            imgui.indent()
            changed, value = imgui.input_int("Player Order", self.playerorder)
            if changed:
                self.playerorder = value
            imgui.unindent()
        imgui.same_line()
        changed, value = imgui.checkbox("Possessable", to_bool(self.possessable))
        if changed:
            self.possessable = int(value)
        if not usefulmod.enabled:
            changed, value = imgui.checkbox("Flip Horizontally", to_bool(self.fliph))
            if changed:
                self.fliph = int(value)
        else:
            changed, value = imgui.checkbox("Flip Horizontally", to_bool(self.fliph & 1))
            if changed:
                self.fliph = self.fliph ^ 1
            imgui.same_line()
            changed, value = imgui.checkbox("Flip Vert", to_bool(self.fliph & 2))
            if changed:
                self.fliph = self.fliph ^ 2
        changed, value = imgui.checkbox("Float in Space", to_bool(self.floatinspace))
        if changed:
            self.floatinspace = int(value)
        imgui.core.push_item_width(90)
        effect_keys = list(special_effects.keys())
        effect_index = effect_keys.index(self.specialeffect) if self.specialeffect in effect_keys else 0
        changed, value = imgui.combo("Special Effect", effect_index, list(special_effects.values()))
        imgui.core.pop_item_width()
        if changed:
            self.specialeffect = effect_keys[value]
        if usefulmod.enabled:
            umenu(self,imgui)


    def palette_menu(self, level):
        self.menu(level)
        imgui.separator()
        if imgui.selectable('Create Clone')[0]:
            return Ref(level, 0,0,self.id,0,0,0,0,0,0,0,0,0,0,0,0)
        if imgui.selectable('Create Infinite Exit')[0]:
            return Ref(level, 0,0,self.id,0,1,0,0,0,0,0,0,0,0,0,0)
        if imgui.selectable('Create Infinite Enter')[0]:
            while level.next_free in level.blocks:
                level.next_free += 1
            level.blocks[level.next_free] = Block(level,0,0,level.next_free,5,5,self.hue,self.sat,self.val,1,0,0,0,0,0,0,0)
            return Ref(level,0,0,level.next_free,1,0,0,1,0,self.id,0,0,0,0,0,0)
